import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.message_transports import (  # noqa: E402
    InMemoryMessageTransport,
    ReliableJsonLinesMessageTransport,
)
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.operations_runtime import OperationsRuntimeController  # noqa: E402
from spacecraft_design.integration.transport_plugins import MqttMessageTransport, TransportPluginRegistry  # noqa: E402


def telemetry(message_id: str, sequence: int) -> dict:
    return {
        "message_type": "telemetry",
        "message_id": message_id,
        "source": "reliable_test",
        "sequence": sequence,
        "occurred_at_min": 1450 + sequence,
        "measurements": {
            "battery_soc": {"value": 60.0, "unit": "percent", "quality": "valid"},
            "onboard_storage_used": {"value": 0.1, "unit": "GB", "quality": "valid"},
        },
    }


def main() -> int:
    memory = InMemoryMessageTransport([telemetry("memory", 1)])
    first = memory.receive_deliveries()
    assert first[0].attempt == 1
    memory.reject(first[0].delivery_id)
    retry = memory.receive_deliveries()
    assert retry[0].delivery_id == first[0].delivery_id
    assert retry[0].attempt == 2
    memory.acknowledge(retry[0].delivery_id)
    assert memory.receive_deliveries() == []

    registry = TransportPluginRegistry()
    assert registry.available() == ["memory", "mqtt", "reliable_jsonl"]
    custom = object()
    registry.register("custom", lambda config: custom)
    assert registry.create("custom") is custom
    mqtt = registry.create(
        "mqtt", {"host": "127.0.0.1", "topic": "cubesat/test", "qos": 1}
    )
    assert isinstance(mqtt, MqttMessageTransport)

    mission = load_mission_profile("earth_observation_leo")
    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        root = Path(directory)
        spool = root / "messages.jsonl"
        checkpoint = root / "checkpoint.json"
        spool.write_text(
            json.dumps(telemetry("jsonl-1", 1)) + "\n"
            + json.dumps(telemetry("jsonl-2", 2)) + "\n",
            encoding="utf-8",
        )
        reliable_jsonl = ReliableJsonLinesMessageTransport(spool, checkpoint)
        batch = reliable_jsonl.receive_deliveries()
        assert len(batch) == 2
        for delivery in reversed(batch):
            reliable_jsonl.reject(delivery.delivery_id)
        replay = reliable_jsonl.receive_deliveries()
        assert [item.delivery_id for item in replay] == [item.delivery_id for item in batch]
        assert all(item.attempt == 2 for item in replay)
        for delivery in replay:
            reliable_jsonl.acknowledge(delivery.delivery_id)
        assert checkpoint.is_file()
        restored = ReliableJsonLinesMessageTransport(spool, checkpoint)
        assert restored.receive_deliveries() == []

        controller = OperationsRuntimeController(root / "runtime")
        controller.config["reliable_delivery"]["initial_backoff_seconds"] = 0.0
        controller.config["reliable_delivery"]["maximum_attempts"] = 2
        valid_transport = InMemoryMessageTransport([telemetry("controller", 3)])
        result = controller.poll_reliable_transport(
            mission,
            valid_transport,
            elapsed_min=1460,
        )
        assert result["transport_received_count"] == 1
        assert result["acknowledged_delivery_ids"] == ["memory:0"]
        assert valid_transport.receive_deliveries() == []

        invalid_transport = InMemoryMessageTransport(
            [{"message_type": "telemetry", "message_id": "invalid", "occurred_at_min": 1470}]
        )
        try:
            controller.poll_reliable_transport(
                mission,
                invalid_transport,
                elapsed_min=1470,
            )
        except ValueError as error:
            assert "measurements" in str(error)
            assert error.delivery_failure_audit["requeued"][0]["next_attempt"] == 2
        else:
            raise AssertionError("Invalid reliable delivery did not fail")
        try:
            controller.poll_reliable_transport(
                mission,
                invalid_transport,
                elapsed_min=1480,
            )
        except ValueError as error:
            assert len(error.delivery_failure_audit["dead_lettered"]) == 1
        else:
            raise AssertionError("Maximum-attempt delivery was not dead-lettered")
        dead_letter_path = root / "runtime/outputs/state/dead_letters.jsonl"
        dead_letter = json.loads(dead_letter_path.read_text(encoding="utf-8"))
        assert dead_letter["attempt"] == 2
        assert dead_letter["payload_sha256"]
        assert invalid_transport.receive_deliveries() == []
    print("RELIABLE TRANSPORT TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
