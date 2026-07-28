from __future__ import annotations

import copy
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import yaml

from spacecraft_design.engineering.operations_event_bus import OperationsEvent, OperationsEventBus
from spacecraft_design.integration.ccsds_packets import CcsdsSpacePacketAdapter
from spacecraft_design.integration.message_transports import MessageTransport, ReliableMessageTransport
from spacecraft_design.integration.settings import PROJECT_ROOT
from spacecraft_design.integration.delivery_failure import DeadLetterStore, DeliveryFailurePolicy


class TelemetryMessageAdapter:
    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config = config or yaml.safe_load(
            (PROJECT_ROOT / "configs" / "operations_runtime.yaml").read_text(
                encoding="utf-8"
            )
        )

    def adapt(self, message: dict[str, Any]) -> OperationsEvent:
        if message.get("message_type") != "telemetry":
            raise ValueError("Telemetry adapter requires message_type=telemetry")
        message_id = str(message.get("message_id", ""))
        if not message_id:
            raise ValueError("Telemetry message_id is required")
        measurements = message.get("measurements")
        if not isinstance(measurements, dict):
            raise ValueError("Telemetry measurements must be an object")
        payload: dict[str, Any] = {}
        affected = []
        for source_name, sample in measurements.items():
            mapping = self.config["telemetry"]["mappings"].get(source_name)
            if mapping is None:
                continue
            if not isinstance(sample, dict) or "value" not in sample:
                raise ValueError(f"Telemetry sample must contain value: {source_name}")
            if sample.get("quality", "valid") not in mapping.get(
                "accepted_quality", ["valid"]
            ):
                raise ValueError(f"Telemetry quality rejected: {source_name}")
            value = self._convert(
                float(sample["value"]),
                str(sample.get("unit", mapping["canonical_unit"])),
                str(mapping["canonical_unit"]),
            )
            minimum = mapping.get("minimum")
            maximum = mapping.get("maximum")
            if minimum is not None and value < float(minimum):
                raise ValueError(f"Telemetry below valid range: {source_name}")
            if maximum is not None and value > float(maximum):
                raise ValueError(f"Telemetry above valid range: {source_name}")
            payload[str(mapping["field"])] = round(value, 9)
            affected.append(str(mapping["state_path"]))
        return OperationsEvent.from_dict(
            {
                "event_id": f"telemetry:{message_id}",
                "event_type": "telemetry_update",
                "occurred_at_min": int(message["occurred_at_min"]),
                "received_at": message.get("received_at"),
                "source": message.get("source", "telemetry"),
                "severity": "info",
                "payload": payload,
                "affected_state_paths": affected,
                "requires_replan": bool(payload),
            }
        )

    @staticmethod
    def _convert(value: float, source_unit: str, target_unit: str) -> float:
        if source_unit == target_unit:
            return value
        conversions = {
            ("ratio", "percent"): 100.0,
            ("byte", "GB"): 1.0 / 1_000_000_000.0,
            ("MB", "GB"): 1.0 / 1000.0,
        }
        factor = conversions.get((source_unit, target_unit))
        if factor is None:
            raise ValueError(f"Unsupported telemetry unit conversion: {source_unit}->{target_unit}")
        return value * factor


class OperationsMessageAdapter:
    def adapt(self, message: dict[str, Any]) -> OperationsEvent:
        if message.get("message_type") != "operations_event":
            raise ValueError("Operations adapter requires message_type=operations_event")
        event = copy.deepcopy(message.get("event", {}))
        event.setdefault("source", message.get("source", "operations_message"))
        event.setdefault("received_at", message.get("received_at"))
        return OperationsEvent.from_dict(event)


class RuntimeSnapshotStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load(self) -> dict[str, Any]:
        if not self.path.is_file():
            return {
                "schema_version": 1,
                "revision": 0,
                "fdir_state": "nominal",
                "battery_soc_percent": None,
                "storage_gb": None,
                "completed_request_ids": [],
                "source_sequences": {},
                "active_fdir_disabled_modes": [],
            }
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raise ValueError(f"Invalid runtime snapshot: {self.path}")
        if not isinstance(value, dict):
            raise ValueError(f"Invalid runtime snapshot: {self.path}")
        return value

    def save(self, snapshot: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = copy.deepcopy(snapshot)
        payload["revision"] = int(payload.get("revision", 0)) + 1
        payload["saved_at"] = datetime.now(timezone.utc).isoformat()
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        temporary.replace(self.path)
        snapshot.update(payload)


class FdirStateMachine:
    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config["fdir"]

    def evaluate(
        self,
        mission_config: dict[str, Any],
        snapshot: dict[str, Any],
        *,
        elapsed_min: int,
    ) -> tuple[str, list[OperationsEvent]]:
        active_rule = self._active_rule(mission_config, snapshot)
        disabled_modes: list[str] = []
        next_state = "nominal"
        reason = None
        severity = "info"
        if active_rule is not None:
            next_state = str(active_rule["state"])
            reason = str(active_rule["id"])
            severity = str(active_rule["severity"])
            configured_modes = active_rule.get("actions", {}).get(
                "disable_modes", []
            )
            disabled_modes = (
                self._data_generating_modes(mission_config)
                if configured_modes == "$data_generating_modes"
                else [str(mode) for mode in configured_modes]
            )

        previous_state = str(snapshot.get("fdir_state", "nominal"))
        previous_disabled = list(snapshot.get("active_fdir_disabled_modes", []))
        if next_state == previous_state and sorted(disabled_modes) == sorted(previous_disabled):
            return next_state, []
        event_id = f"fdir:{elapsed_min}:{previous_state}:{next_state}"
        if next_state == "nominal":
            event_type = "subsystem_recovery"
            payload = {"recovered_modes": previous_disabled, "reason": "resource_boundaries_recovered"}
            severity = "info"
        else:
            event_type = "subsystem_fault"
            payload = {
                "disabled_modes": disabled_modes,
                "degraded_capabilities": [reason],
                "reason": reason,
            }
        event = OperationsEvent.from_dict(
            {
                "event_id": event_id,
                "event_type": event_type,
                "occurred_at_min": elapsed_min,
                "source": "fdir_state_machine",
                "severity": severity,
                "payload": payload,
                "affected_state_paths": ["runtime.fdir_state", "runtime.disabled_modes"],
                "requires_replan": True,
            }
        )
        return next_state, [event]

    def _active_rule(
        self,
        mission_config: dict[str, Any],
        snapshot: dict[str, Any],
    ) -> dict[str, Any] | None:
        triggered = []
        for rule in self.config.get("rules", []):
            measurement = snapshot.get(str(rule["measurement"]))
            if measurement is None:
                continue
            threshold = self._get_nested(mission_config, str(rule["threshold_path"]))
            operator = str(rule["operator"])
            matches = {
                "le": float(measurement) <= float(threshold),
                "ge": float(measurement) >= float(threshold),
            }.get(operator)
            if matches is None:
                raise ValueError(f"Unsupported FDIR operator: {operator}")
            if matches:
                triggered.append(rule)
        if not triggered:
            return None
        return max(triggered, key=lambda item: int(item.get("priority", 0)))

    @staticmethod
    def _get_nested(value: dict[str, Any], path: str) -> Any:
        current: Any = value
        for part in path.split("."):
            if not isinstance(current, dict) or part not in current:
                raise ValueError(f"FDIR threshold path is missing: {path}")
            current = current[part]
        return current

    @staticmethod
    def _data_generating_modes(mission_config: dict[str, Any]) -> list[str]:
        definitions = mission_config["operations"]["schedule"]["mode_definitions"]
        modes = [
            mode
            for mode, definition in definitions.items()
            if float(definition.get("generated_data_rate_mbps", 0.0)) > 0.0
            or mode == "payload_imaging"
        ]
        return sorted(set(modes))


class OperationsRuntimeController:
    def __init__(self, output_root: str | Path) -> None:
        self.output_root = Path(output_root)
        self.config = yaml.safe_load(
            (PROJECT_ROOT / "configs" / "operations_runtime.yaml").read_text(
                encoding="utf-8"
            )
        )
        self.telemetry_adapter = TelemetryMessageAdapter(self.config)
        self.operations_adapter = OperationsMessageAdapter()
        self.ccsds_adapter = CcsdsSpacePacketAdapter(self.config)
        self.snapshot_store = RuntimeSnapshotStore(
            self.output_root / "outputs/state/runtime_snapshot.json"
        )

    def ingest(
        self,
        mission_config: dict[str, Any],
        messages: Iterable[dict[str, Any]],
        *,
        elapsed_min: int,
    ) -> dict[str, Any]:
        snapshot = self.snapshot_store.load()
        events = []
        rejected_messages = []
        for message in messages:
            source = str(message.get("source", "unknown"))
            sequence = message.get("sequence")
            previous_sequence = snapshot["source_sequences"].get(source)
            if (
                sequence is not None
                and previous_sequence is not None
                and not self._sequence_is_newer(message, int(sequence), int(previous_sequence))
            ):
                rejected_messages.append(
                    {"message_id": message.get("message_id"), "reason": "stale_or_duplicate_sequence"}
                )
                continue
            adapter = (
                self.telemetry_adapter
                if message.get("message_type") == "telemetry"
                else self.operations_adapter
            )
            event = adapter.adapt(message)
            events.append(event)
            if sequence is not None:
                snapshot["source_sequences"][source] = int(sequence)
            self._apply_telemetry(snapshot, event)

        next_fdir_state, fdir_events = FdirStateMachine(self.config).evaluate(
            mission_config, snapshot, elapsed_min=elapsed_min
        )
        events.extend(fdir_events)
        bus_result = OperationsEventBus(
            audit_path=self.output_root / "outputs/state/operations_event_ledger.json",
            minimum_replan_interval_min=int(
                self.config["event_bus"]["minimum_replan_interval_min"]
            ),
        ).process(
            mission_config,
            events,
            elapsed_min=elapsed_min,
            completed_request_ids=snapshot["completed_request_ids"],
            current_battery_soc_percent=snapshot["battery_soc_percent"],
            current_storage_gb=snapshot["storage_gb"],
        )
        snapshot.update(bus_result["runtime_state"])
        snapshot["fdir_state"] = next_fdir_state
        snapshot["active_fdir_disabled_modes"] = bus_result["updated_mission_config"][
            "long_horizon"
        ].get("runtime_disabled_modes", [])
        snapshot["last_event_status"] = bus_result["status"]
        self.snapshot_store.save(snapshot)
        return {
            "status": bus_result["status"],
            "normalized_event_ids": [event.event_id for event in events],
            "rejected_messages": rejected_messages,
            "snapshot": snapshot,
            "event_bus": bus_result,
        }

    @staticmethod
    def _sequence_is_newer(
        message: dict[str, Any], current: int, previous: int
    ) -> bool:
        if "ccsds" not in message:
            return current > previous
        modulus = 1 << 14
        delta = (current - previous) % modulus
        return 0 < delta <= modulus // 2

    def ingest_ccsds_packets(
        self,
        mission_config: dict[str, Any],
        packets: Iterable[bytes],
        *,
        elapsed_min: int,
    ) -> dict[str, Any]:
        messages = [self.ccsds_adapter.adapt(packet) for packet in packets]
        return self.ingest(mission_config, messages, elapsed_min=elapsed_min)

    def poll_transport(
        self,
        mission_config: dict[str, Any],
        transport: MessageTransport,
        *,
        elapsed_min: int,
        max_messages: int = 100,
    ) -> dict[str, Any]:
        received = transport.receive(max_messages=max_messages)
        messages = [
            self.ccsds_adapter.adapt(item) if isinstance(item, bytes) else item
            for item in received
        ]
        result = self.ingest(mission_config, messages, elapsed_min=elapsed_min)
        result["transport_received_count"] = len(received)
        return result

    def poll_reliable_transport(
        self,
        mission_config: dict[str, Any],
        transport: ReliableMessageTransport,
        *,
        elapsed_min: int,
        max_messages: int = 100,
    ) -> dict[str, Any]:
        deliveries = transport.receive_deliveries(max_messages=max_messages)
        try:
            messages = [
                self.ccsds_adapter.adapt(item.payload)
                if isinstance(item.payload, bytes)
                else item.payload
                for item in deliveries
            ]
            result = self.ingest(mission_config, messages, elapsed_min=elapsed_min)
        except Exception as error:
            failure_config = self.config["reliable_delivery"]
            failure_audit = DeliveryFailurePolicy(
                failure_config,
                DeadLetterStore(
                    self.output_root / failure_config["dead_letter_path"],
                    include_payload=bool(failure_config.get("include_payload", True)),
                ),
            ).handle(transport, deliveries, error)
            setattr(error, "delivery_failure_audit", failure_audit)
            raise
        for delivery in deliveries:
            transport.acknowledge(delivery.delivery_id)
        result["transport_received_count"] = len(deliveries)
        result["acknowledged_delivery_ids"] = [
            delivery.delivery_id for delivery in deliveries
        ]
        return result

    @staticmethod
    def _apply_telemetry(snapshot: dict[str, Any], event: OperationsEvent) -> None:
        if event.event_type != "telemetry_update":
            return
        if "battery_soc_percent" in event.payload:
            snapshot["battery_soc_percent"] = float(event.payload["battery_soc_percent"])
        if "storage_gb" in event.payload:
            snapshot["storage_gb"] = float(event.payload["storage_gb"])
        completed = event.payload.get("completed_request_ids", [])
        snapshot["completed_request_ids"] = sorted(
            set(snapshot["completed_request_ids"]) | set(completed)
        )
