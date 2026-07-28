import copy
import sys
import tempfile
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.operations_runtime import (  # noqa: E402
    FdirStateMachine,
    OperationsMessageAdapter,
    OperationsRuntimeController,
    TelemetryMessageAdapter,
)


def telemetry(message_id: str, sequence: int, soc: float, storage_bytes: float) -> dict:
    return {
        "message_type": "telemetry",
        "message_id": message_id,
        "source": "spacecraft_bus",
        "sequence": sequence,
        "occurred_at_min": 1440 + sequence * 10,
        "received_at": "2026-07-22T00:00:00+00:00",
        "measurements": {
            "battery_soc": {"value": soc, "unit": "ratio", "quality": "valid"},
            "onboard_storage_used": {
                "value": storage_bytes,
                "unit": "byte",
                "quality": "valid",
            },
        },
    }


def main() -> int:
    mission = copy.deepcopy(load_mission_profile("earth_observation_leo"))
    runtime_config = yaml.safe_load(
        (ROOT / "configs" / "operations_runtime.yaml").read_text(encoding="utf-8")
    )
    degraded_state, degraded_events = FdirStateMachine(runtime_config).evaluate(
        mission,
        {
            "fdir_state": "nominal",
            "active_fdir_disabled_modes": [],
            "battery_soc_percent": 60.0,
            "storage_gb": 64.0,
        },
        elapsed_min=1440,
    )
    assert degraded_state == "degraded"
    assert degraded_events[0].payload["reason"] == "storage_at_or_above_mission_capacity"
    adapted = TelemetryMessageAdapter().adapt(
        telemetry("nominal", 1, 0.55, 200_000_000)
    )
    assert adapted.payload["battery_soc_percent"] == 55.0
    assert adapted.payload["storage_gb"] == 0.2

    operations_event = OperationsMessageAdapter().adapt(
        {
            "message_type": "operations_event",
            "source": "ground_segment",
            "event": {
                "event_id": "cloud-message",
                "event_type": "target_availability_update",
                "occurred_at_min": 1450,
                "severity": "high",
                "payload": {"source_id": "imaging_target_east", "available": False},
            },
        }
    )
    assert operations_event.source == "ground_segment"

    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        controller = OperationsRuntimeController(directory)
        nominal = controller.ingest(
            mission,
            [telemetry("nominal", 1, 0.55, 200_000_000)],
            elapsed_min=1450,
        )
        assert nominal["status"] == "pass"
        assert nominal["snapshot"]["fdir_state"] == "nominal"
        assert nominal["snapshot"]["revision"] == 1

        stale = controller.ingest(
            mission,
            [telemetry("stale", 1, 0.54, 300_000_000)],
            elapsed_min=1460,
        )
        assert stale["rejected_messages"][0]["reason"] == "stale_or_duplicate_sequence"

        safe = controller.ingest(
            mission,
            [telemetry("critical-soc", 2, 0.20, 300_000_000)],
            elapsed_min=1470,
        )
        assert safe["snapshot"]["fdir_state"] == "safe"
        assert "payload_imaging" in safe["snapshot"]["active_fdir_disabled_modes"]
        assert safe["status"] == "blocked"

        recovered_config = safe["event_bus"]["updated_mission_config"]
        recovered = controller.ingest(
            recovered_config,
            [telemetry("recovered-soc", 3, 0.60, 300_000_000)],
            elapsed_min=1480,
        )
        assert recovered["snapshot"]["fdir_state"] == "nominal"
        assert recovered["snapshot"]["active_fdir_disabled_modes"] == []
        assert recovered["status"] == "pass"
        assert (Path(directory) / "outputs/state/runtime_snapshot.json").is_file()

    invalid = telemetry("invalid-quality", 1, 0.5, 0.0)
    invalid["measurements"]["battery_soc"]["quality"] = "invalid"
    try:
        TelemetryMessageAdapter().adapt(invalid)
    except ValueError as error:
        assert "quality rejected" in str(error)
    else:
        raise AssertionError("Invalid telemetry quality was accepted")
    print("OPERATIONS RUNTIME TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
