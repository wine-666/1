import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.solar_power_coupling import AttitudeSolarPowerEvaluator  # noqa: E402
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator  # noqa: E402


def main() -> int:
    evaluator = AttitudeSolarPowerEvaluator()
    for profile in ("earth_observation_leo", "lunar_orbiter"):
        mission = CrossDomainCouplingEvaluator().synchronize(
            load_mission_profile(profile)
        )["selected_config"]
        result = evaluator.evaluate(mission)
        assert result["status"] == "pass", (profile, result)
        assert result["generated_energy_wh"] > 0
        assert 0 <= result["average_sunlit_incidence_factor"] <= 1
        timeline = MissionTimelineSimulator().simulate(
            mission, generation_profile_w=result["generation_profile_w"]
        )
        assert abs(
            timeline["energy_accounting"]["solar_energy_wh"]
            - result["generated_energy_wh"]
        ) <= 1e-6

    tracking_failure = copy.deepcopy(mission)
    tracking_failure["budgets"]["power"]["solar_array_tracking_limit_deg"] = 0.0
    tracking_failure["budgets"]["power"][
        "maximum_tracking_saturation_fraction"
    ] = 0.0
    failed = evaluator.evaluate(tracking_failure)
    assert failed["status"] == "fail"
    assert failed["tracking_saturation_fraction"] > 0

    print("SOLAR POWER COUPLING TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
