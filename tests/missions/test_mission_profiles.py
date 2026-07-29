import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.workflow.design_loop import evaluate_design  # noqa: E402
from spacecraft_design.missions.mission_profiles import available_profiles, load_mission_profile  # noqa: E402
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator  # noqa: E402


def load_yaml(name: str) -> dict:
    return yaml.safe_load((ROOT / "configs" / name).read_text(encoding="utf-8"))


def main() -> int:
    profiles = available_profiles()
    assert {"lunar_orbiter", "earth_observation_leo"}.issubset(profiles)
    summaries = {}
    for profile in ["lunar_orbiter", "earth_observation_leo"]:
        config = load_mission_profile(profile)
        operations = MissionTimelineSimulator().simulate(config)
        evaluation = evaluate_design(
            config, load_yaml("constraints.yaml"), load_yaml("verification_rules.yaml")
        )
        assert config["scenario"]["id"] == profile
        assert operations["simulation_duration_hours"] == 24
        assert evaluation["state"]["operations"]["unmet_load_wh"] == 0
        assert operations["schedule_strategy"] == "environment_windows"
        assert operations["unscheduled_opportunities"] == 0
        assert operations["environment"]["period_error_abs_percent"] <= 5.0
        assert not evaluation["failed_rules"]
        summaries[profile] = {
            "central_body": config["scenario"]["central_body"],
            "orbit_period_min": config["operations"]["assumptions"]["orbit_period_min"],
            "telecom_distance_km": config["budgets"]["telecom"]["distance_km"],
            "generated_data_gb": operations["generated_data_gb"],
        }
    assert summaries["lunar_orbiter"]["central_body"] == "moon"
    assert summaries["earth_observation_leo"]["central_body"] == "earth"
    assert summaries["lunar_orbiter"]["telecom_distance_km"] != summaries["earth_observation_leo"]["telecom_distance_km"]
    print(f"MISSION PROFILE TEST PASSED: {summaries}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
