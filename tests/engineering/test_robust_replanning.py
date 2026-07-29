import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.long_horizon_planning import LongHorizonPlanner  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402


def main() -> int:
    mission = copy.deepcopy(load_mission_profile("earth_observation_leo"))
    mission["long_horizon"]["robustness"] = {
        "enabled": True,
        "window_start_delay_min": 1,
        "window_end_advance_min": 1,
        "eclipse_margin_min": 1,
    }
    planner = LongHorizonPlanner()
    result = planner.run(mission)
    assert result["strategy"] == "constraint_optimization"
    assert result["mandatory_completion_ratio"] == 1.0
    assert result["optimization"]["post_solve_status"] == "pass"
    assert result["robustness"]["enabled"] is True
    assert result["robustness"]["verification_status"] == "pass"
    assert result["robustness"]["window_start_delay_min"] == 1
    assert result["robustness"]["eclipse_margin_min"] == 1

    replanned = planner.replan(
        mission,
        elapsed_min=1440,
        completed_request_ids=["eo_equator_mandatory"],
        current_battery_soc_percent=75.0,
        current_storage_gb=0.1,
    )
    assert replanned["rolling_replan"]["status"] == "pass"
    assert replanned["planning_epoch_min"] == 1440
    assert replanned["rolling_replan"]["completed_request_ids"] == [
        "eo_equator_mandatory"
    ]
    assert replanned["rolling_replan"]["initial_battery_soc_percent"] == 75.0
    assert replanned["rolling_replan"]["initial_storage_gb"] == 0.1
    assert all(
        decision["absolute_start_min"] >= 1440
        for decision in replanned["request_decisions"]
        if decision["status"] == "scheduled"
    )
    assert replanned["optimization"]["post_solve_status"] == "pass"
    print("ROBUST REPLANNING TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
