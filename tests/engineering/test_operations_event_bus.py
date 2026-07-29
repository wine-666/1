import copy
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.operations_event_bus import OperationsEventBus  # noqa: E402


def event(event_id: str, event_type: str, payload: dict, **overrides: object) -> dict:
    value = {
        "event_id": event_id,
        "event_type": event_type,
        "occurred_at_min": 1440,
        "received_at": "2026-07-22T00:00:00+00:00",
        "source": "test",
        "severity": "high",
        "payload": payload,
        "requires_replan": True,
    }
    value.update(overrides)
    return value


def main() -> int:
    mission = copy.deepcopy(load_mission_profile("earth_observation_leo"))
    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        ledger = Path(directory) / "event_ledger.json"
        resource_result = OperationsEventBus(audit_path=ledger).process(
            mission,
            [event("soc-low", "resource_update", {"battery_soc_percent": 55.0, "storage_gb": 0.2})],
            elapsed_min=1440,
        )
        assert resource_result["status"] == "pass"
        assert resource_result["replan_executed"] is True
        assert resource_result["long_horizon"]["rolling_replan"]["initial_battery_soc_percent"] == 55.0
        assert "power" in resource_result["invalidated_steps"]

        deferred_result = OperationsEventBus(audit_path=ledger).process(
            mission,
            [event("storage-followup", "resource_update", {"storage_gb": 0.3})],
            elapsed_min=1442,
        )
        assert deferred_result["status"] == "deferred"
        assert deferred_result["debounce_active"] is True
        assert deferred_result["replan_executed"] is False

        duplicate_result = OperationsEventBus(audit_path=ledger).process(
            mission,
            [event("soc-low", "resource_update", {"battery_soc_percent": 55.0})],
            elapsed_min=1450,
        )
        assert duplicate_result["event_count"] == 0
        assert duplicate_result["duplicate_event_ids"] == ["soc-low"]
        assert duplicate_result["replan_executed"] is False

    mission_with_backup = copy.deepcopy(mission)
    mission_with_backup["operations"]["environment"]["surface_targets"].append(
        {"id": "backup_station", "latitude_deg": 10.0, "longitude_deg": 120.0, "minimum_elevation_deg": 5.0}
    )
    cancelled = OperationsEventBus().process(
        mission_with_backup,
        [event("station-off", "ground_station_cancellation", {"source_id": "ground_station", "replacement_source_id": "backup_station"})],
        elapsed_min=1440,
        current_storage_gb=0.1,
    )
    assert cancelled["long_horizon"]["window_counts"].get("ground_station", 0) == 0
    assert cancelled["updated_mission_config"]["long_horizon"]["downlink"]["source_id"] == "backup_station"
    assert cancelled["long_horizon"]["window_counts"]["backup_station"] > 0

    clouded = OperationsEventBus().process(
        mission,
        [event("cloud-east", "target_availability_update", {"source_id": "imaging_target_east", "available": False})],
        elapsed_min=1440,
    )
    east = next(item for item in clouded["long_horizon"]["request_decisions"] if item["id"] == "eo_east_priority")
    assert east["status"] == "unscheduled"

    conjunction = OperationsEventBus().process(
        mission,
        [event("conjunction-1", "conjunction_warning", {"request_id": "collision_avoidance_1", "maneuver_start_min": 1500, "deadline_min": 1515, "duration_min": 5}, severity="critical")],
        elapsed_min=1440,
    )
    maneuver = next(item for item in conjunction["long_horizon"]["request_decisions"] if item["id"] == "collision_avoidance_1")
    assert maneuver["status"] == "scheduled"
    assert maneuver["absolute_start_min"] >= 1500
    assert "orbit_propulsion" in conjunction["invalidated_steps"]

    mandatory_cloud = OperationsEventBus().process(
        mission,
        [event("cloud-mandatory", "target_availability_update", {"source_id": "imaging_target", "available": False})],
        elapsed_min=1440,
    )
    assert mandatory_cloud["status"] == "blocked"

    unrelated = OperationsEventBus().process(
        mission,
        [event("informational", "telemetry_update", {}, requires_replan=False, severity="info")],
        elapsed_min=1440,
    )
    assert unrelated["replan_executed"] is False
    assert unrelated["invalidated_steps"] == []
    print("OPERATIONS EVENT BUS TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
