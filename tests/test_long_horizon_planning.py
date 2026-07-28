import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.long_horizon_planning import LongHorizonPlanner  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402


def main() -> int:
    results = {}
    for profile in ["earth_observation_leo", "lunar_orbiter"]:
        mission = load_mission_profile(profile)
        result = LongHorizonPlanner().run(mission)
        assert result["strategy"] == "constraint_optimization"
        assert result["optimization"]["status"] == "optimal"
        assert result["optimization"]["fallback_used"] is False
        assert result["optimization"]["post_solve_status"] == "pass"
        assert result["duration_days"] == 7
        assert result["mandatory_completion_ratio"] == 1.0
        assert result["battery_soc_margin_percent"] >= 0
        assert result["unmet_load_wh"] == 0
        assert result["overflow_gb"] == 0
        assert result["data_backlog_growth_gb"] == 0
        assert result["downlinked_data_gb"] == result["generated_data_gb"]
        results[profile] = {
            "scheduled": result["scheduled_request_count"],
            "total": result["total_request_count"],
            "value_ratio": result["value_ratio"],
            "minimum_soc": result["minimum_battery_soc_percent"],
        }
    assert results["earth_observation_leo"]["scheduled"] == 3
    assert results["lunar_orbiter"]["scheduled"] == 2
    print(f"LONG HORIZON PLANNING TEST PASSED: {results}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
