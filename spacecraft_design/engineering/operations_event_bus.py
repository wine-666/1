from __future__ import annotations

import copy
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from spacecraft_design.engineering.long_horizon_planning import LongHorizonPlanner


SUPPORTED_EVENT_TYPES = {
    "telemetry_update",
    "resource_update",
    "ground_station_cancellation",
    "target_availability_update",
    "conjunction_warning",
    "subsystem_fault",
    "subsystem_recovery",
}
SEVERITY_ORDER = {"info": 0, "warning": 1, "high": 2, "critical": 3}


@dataclass(frozen=True)
class OperationsEvent:
    event_id: str
    event_type: str
    occurred_at_min: int
    received_at: str
    source: str
    severity: str
    payload: dict[str, Any]
    affected_state_paths: tuple[str, ...] = ()
    requires_replan: bool = True

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "OperationsEvent":
        event_type = str(value.get("event_type", ""))
        severity = str(value.get("severity", "warning"))
        if not value.get("event_id"):
            raise ValueError("event_id is required")
        if event_type not in SUPPORTED_EVENT_TYPES:
            raise ValueError(f"Unsupported operations event type: {event_type}")
        if severity not in SEVERITY_ORDER:
            raise ValueError(f"Unsupported operations event severity: {severity}")
        occurred_at_min = int(value.get("occurred_at_min", -1))
        if occurred_at_min < 0:
            raise ValueError("occurred_at_min must be nonnegative")
        payload = value.get("payload", {})
        if not isinstance(payload, dict):
            raise ValueError("event payload must be an object")
        return cls(
            event_id=str(value["event_id"]),
            event_type=event_type,
            occurred_at_min=occurred_at_min,
            received_at=str(
                value.get("received_at")
                or datetime.now(timezone.utc).isoformat()
            ),
            source=str(value.get("source", "unknown")),
            severity=severity,
            payload=copy.deepcopy(payload),
            affected_state_paths=tuple(value.get("affected_state_paths", ())),
            requires_replan=bool(value.get("requires_replan", True)),
        )


class OperationsEventBus:
    def __init__(
        self,
        *,
        audit_path: str | Path | None = None,
        minimum_replan_interval_min: int = 5,
    ) -> None:
        self.audit_path = Path(audit_path) if audit_path else None
        self.minimum_replan_interval_min = max(0, int(minimum_replan_interval_min))
        self.ledger = self._load_ledger()

    def process(
        self,
        mission_config: dict[str, Any],
        events: Iterable[OperationsEvent | dict[str, Any]],
        *,
        elapsed_min: int,
        completed_request_ids: list[str] | None = None,
        current_battery_soc_percent: float | None = None,
        current_storage_gb: float | None = None,
    ) -> dict[str, Any]:
        normalized = [
            event if isinstance(event, OperationsEvent) else OperationsEvent.from_dict(event)
            for event in events
        ]
        normalized.sort(
            key=lambda item: (item.occurred_at_min, -SEVERITY_ORDER[item.severity], item.event_id)
        )
        processed_ids = set(self.ledger.get("processed_event_ids", []))
        accepted = []
        duplicates = []
        for event in normalized:
            if event.event_id in processed_ids:
                duplicates.append(event.event_id)
                continue
            accepted.append(event)
            processed_ids.add(event.event_id)

        updated_config = copy.deepcopy(mission_config)
        runtime_state = {
            "battery_soc_percent": current_battery_soc_percent,
            "storage_gb": current_storage_gb,
            "completed_request_ids": list(completed_request_ids or []),
            "unavailable_sources": [],
            "disabled_modes": [],
            "degraded_capabilities": [],
        }
        applied_changes = []
        invalidated_steps: set[str] = set()
        for event in accepted:
            changes, steps = self._apply_event(updated_config, runtime_state, event)
            applied_changes.extend(changes)
            invalidated_steps.update(steps)

        replan_requested = any(event.requires_replan for event in accepted)
        critical = any(event.severity == "critical" for event in accepted)
        last_replan = self.ledger.get("last_replan_elapsed_min")
        debounce_active = (
            replan_requested
            and not critical
            and last_replan is not None
            and elapsed_min - int(last_replan) < self.minimum_replan_interval_min
        )
        replan_result = None
        if replan_requested and not debounce_active:
            replan_result = LongHorizonPlanner().replan(
                updated_config,
                elapsed_min=elapsed_min,
                completed_request_ids=runtime_state["completed_request_ids"],
                current_battery_soc_percent=runtime_state["battery_soc_percent"],
                current_storage_gb=runtime_state["storage_gb"],
            )
            invalidated_steps.update({"long_horizon", "verification", "document"})
            self.ledger["last_replan_elapsed_min"] = int(elapsed_min)

        publish_status = "not_requested"
        if replan_result is not None:
            publish_status = (
                "pass"
                if replan_result.get("rolling_replan", {}).get("status") == "pass"
                else "blocked"
            )
        elif debounce_active:
            publish_status = "deferred"

        audit_events = self.ledger.setdefault("events", [])
        handled_at = datetime.now(timezone.utc).isoformat()
        for event in accepted:
            audit_events.append({**asdict(event), "handled_at": handled_at})
        self.ledger["processed_event_ids"] = sorted(processed_ids)
        self._save_ledger()
        return {
            "schema_version": 1,
            "status": publish_status,
            "accepted_event_ids": [event.event_id for event in accepted],
            "duplicate_event_ids": duplicates,
            "event_count": len(accepted),
            "replan_requested": replan_requested,
            "replan_executed": replan_result is not None,
            "debounce_active": debounce_active,
            "runtime_state": runtime_state,
            "applied_changes": applied_changes,
            "invalidated_steps": sorted(invalidated_steps),
            "requires_full_workflow_refresh": bool(
                invalidated_steps
                & {"operations", "physics", "power", "orbit_propulsion"}
            ),
            "updated_mission_config": updated_config,
            "long_horizon": replan_result,
        }

    def _apply_event(
        self,
        mission_config: dict[str, Any],
        runtime_state: dict[str, Any],
        event: OperationsEvent,
    ) -> tuple[list[dict[str, Any]], set[str]]:
        payload = event.payload
        changes: list[dict[str, Any]] = []
        steps: set[str] = set()
        if event.event_type in {"telemetry_update", "resource_update"}:
            if "battery_soc_percent" in payload:
                runtime_state["battery_soc_percent"] = float(payload["battery_soc_percent"])
                changes.append({"path": "operations.assumptions.initial_battery_soc_percent", "value": runtime_state["battery_soc_percent"]})
                steps.update({"operations", "physics", "power"})
            if "storage_gb" in payload:
                runtime_state["storage_gb"] = float(payload["storage_gb"])
                changes.append({"path": "operations.assumptions.initial_storage_gb", "value": runtime_state["storage_gb"]})
                steps.update({"operations", "physics"})
            completed = payload.get("completed_request_ids", [])
            runtime_state["completed_request_ids"] = sorted(
                set(runtime_state["completed_request_ids"]) | set(completed)
            )
        elif event.event_type in {"ground_station_cancellation", "target_availability_update"}:
            source_id = str(payload["source_id"])
            available = bool(payload.get("available", False))
            if not available:
                self._remove_source(mission_config, source_id)
                runtime_state["unavailable_sources"].append(source_id)
                changes.append({"path": f"operations.environment.sources.{source_id}.available", "value": False})
                steps.update({"operations", "long_horizon"})
                replacement_source_id = payload.get("replacement_source_id")
                if (
                    event.event_type == "ground_station_cancellation"
                    and replacement_source_id
                    and mission_config["long_horizon"]["downlink"].get("source_id") == source_id
                ):
                    mission_config["long_horizon"]["downlink"]["source_id"] = str(
                        replacement_source_id
                    )
                    changes.append(
                        {
                            "path": "long_horizon.downlink.source_id",
                            "value": str(replacement_source_id),
                        }
                    )
        elif event.event_type == "conjunction_warning":
            request_id = str(payload.get("request_id", f"avoid_{event.event_id}"))
            start = int(payload.get("maneuver_start_min", event.occurred_at_min))
            duration = int(payload["duration_min"])
            deadline = int(payload.get("deadline_min", start + duration))
            source_id = f"runtime_window_{request_id}"
            mission_config["operations"]["environment"].setdefault(
                "runtime_window_sources", []
            ).append({"id": source_id, "windows": [[start, deadline]]})
            mission_config["long_horizon"].setdefault("mission_requests", []).append(
                {
                    "id": request_id,
                    "mode": str(payload.get("mode", "orbit_correction")),
                    "source_id": source_id,
                    "duration_min": duration,
                    "priority": int(payload.get("priority", 1000)),
                    "value": int(payload.get("value", 1000)),
                    "mandatory": True,
                    "earliest_hour": start / 60.0,
                    "deadline_hour": deadline / 60.0,
                }
            )
            changes.append({"path": f"long_horizon.mission_requests.{request_id}", "value": "mandatory_collision_avoidance"})
            steps.update({"operations", "physics", "power", "orbit_propulsion", "long_horizon"})
        elif event.event_type == "subsystem_fault":
            disabled_modes = [str(mode) for mode in payload.get("disabled_modes", [])]
            runtime_state["disabled_modes"].extend(disabled_modes)
            runtime_state["degraded_capabilities"].extend(
                str(item) for item in payload.get("degraded_capabilities", [])
            )
            existing_disabled = mission_config["long_horizon"].setdefault(
                "runtime_disabled_modes", []
            )
            mission_config["long_horizon"]["runtime_disabled_modes"] = sorted(
                set(existing_disabled) | set(disabled_modes)
            )
            changes.append({"path": "runtime.disabled_modes", "value": disabled_modes})
            steps.update({"operations", "physics", "power", "long_horizon"})
        elif event.event_type == "subsystem_recovery":
            recovered_modes = {
                str(mode) for mode in payload.get("recovered_modes", [])
            }
            disabled_modes = mission_config["long_horizon"].get(
                "runtime_disabled_modes", []
            )
            mission_config["long_horizon"]["runtime_disabled_modes"] = [
                mode for mode in disabled_modes if mode not in recovered_modes
            ]
            changes.append(
                {"path": "runtime.recovered_modes", "value": sorted(recovered_modes)}
            )
            steps.update({"operations", "physics", "power", "long_horizon"})
        return changes, steps

    @staticmethod
    def _remove_source(mission_config: dict[str, Any], source_id: str) -> None:
        environment = mission_config["operations"]["environment"]
        for key in ("surface_targets", "external_observers", "runtime_window_sources"):
            environment[key] = [
                item for item in environment.get(key, []) if item.get("id") != source_id
            ]

    def _load_ledger(self) -> dict[str, Any]:
        if self.audit_path is None or not self.audit_path.is_file():
            return {"schema_version": 1, "processed_event_ids": [], "events": []}
        try:
            value = json.loads(self.audit_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raise ValueError(f"Invalid operations event ledger: {self.audit_path}")
        if not isinstance(value, dict):
            raise ValueError(f"Invalid operations event ledger: {self.audit_path}")
        return value

    def _save_ledger(self) -> None:
        if self.audit_path is None:
            return
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        self.audit_path.write_text(
            json.dumps(self.ledger, ensure_ascii=False, indent=2), encoding="utf-8"
        )
