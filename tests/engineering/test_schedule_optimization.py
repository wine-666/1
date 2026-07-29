import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.schedule_optimization import ConstraintScheduleOptimizer  # noqa: E402


def main() -> int:
    mission = copy.deepcopy(load_mission_profile("earth_observation_leo"))
    mission["long_horizon"] = {
        "duration_days": 10.0 / 1440.0,
        "downlink": {"source_id": "ground_station", "max_duration_min": 0},
        "optimizer": {
            "minimum_transition_min": 1,
            "thermal_mode_limits_min": {"payload_imaging": 6},
            "maximum_final_backlog_gb": 1.0,
        },
        "mission_requests": [
            {
                "id": "mandatory_calibration",
                "mode": "payload_imaging",
                "source_id": "calibration_window",
                "duration_min": 2,
                "priority": 100,
                "value": 10,
                "mandatory": True,
                "earliest_hour": 0,
                "deadline_hour": 1,
            },
            {
                "id": "high_value_target",
                "mode": "payload_imaging",
                "source_id": "shared_window",
                "duration_min": 4,
                "priority": 50,
                "value": 100,
                "mandatory": False,
                "earliest_hour": 0,
                "deadline_hour": 1,
            },
            {
                "id": "low_value_target",
                "mode": "payload_imaging",
                "source_id": "shared_window",
                "duration_min": 4,
                "priority": 90,
                "value": 40,
                "mandatory": False,
                "earliest_hour": 0,
                "deadline_hour": 1,
            },
        ],
    }
    environment = {
        "window_sets": {
            "calibration_window": [[0, 2]],
            "shared_window": [[3, 7]],
            "ground_station": [],
        },
        "eclipse_mask": [False] * 10,
    }
    result = ConstraintScheduleOptimizer().optimize(mission, environment, 10)
    assert result["status"] == "optimal", result
    selected_requests = {
        item["request_id"]
        for item in result["selected_candidates"]
        if item["kind"] == "request"
    }
    assert "mandatory_calibration" in selected_requests
    assert "high_value_target" in selected_requests
    assert "low_value_target" not in selected_requests
    assert result["thermal_constraints_active"] is True
    assert result["constraint_count"] > 0

    infeasible = copy.deepcopy(mission)
    infeasible["long_horizon"]["mission_requests"][0]["source_id"] = "missing"
    missing = ConstraintScheduleOptimizer().optimize(infeasible, environment, 10)
    assert missing["status"] == "infeasible"
    assert missing["missing_mandatory_requests"] == ["mandatory_calibration"]
    print("SCHEDULE OPTIMIZATION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
