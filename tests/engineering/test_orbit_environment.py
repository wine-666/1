import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.orbit_environment import AnalyticalOrbitEnvironment  # noqa: E402
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator  # noqa: E402


def main() -> int:
    summaries = {}
    for profile in ["earth_observation_leo", "lunar_orbiter"]:
        mission = load_mission_profile(profile)
        environment = AnalyticalOrbitEnvironment().generate(mission)
        timeline = MissionTimelineSimulator().simulate(mission)
        assert environment["maturity"] == "analysis_assumption"
        assert environment["period_error_abs_percent"] <= 5.0
        assert environment["eclipse_windows"]
        required_sources = {
            item["source_id"]
            for item in mission["operations"]["schedule"]["opportunity_sources"]
        }
        assert all(environment["window_sets"][source] for source in required_sources)
        assert timeline["schedule_strategy"] == "environment_windows"
        assert timeline["unscheduled_opportunities"] == 0
        scheduled = [
            item for item in timeline["schedule_decisions"]
            if item["status"] == "scheduled_opportunity"
        ]
        imaging = next(item for item in scheduled if item["mode"] == "payload_imaging")
        downlink = next(item for item in scheduled if item["mode"] == "high_gain_downlink")
        assert downlink["start_min"] >= imaging["start_min"] + imaging["duration_min"]
        summaries[profile] = {
            "period_min": environment["computed_orbit_period_min"],
            "windows": environment["window_sets"],
            "eclipse": environment["eclipse_windows"],
        }
    print(f"ORBIT ENVIRONMENT TEST PASSED: {summaries}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
