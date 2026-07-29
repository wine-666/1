import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.attitude_payload_dynamics import AttitudePayloadDynamicsEvaluator  # noqa: E402
from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402


def main() -> int:
    evaluator = AttitudePayloadDynamicsEvaluator()
    for profile in ("earth_observation_leo", "lunar_orbiter"):
        mission = CrossDomainCouplingEvaluator().synchronize(
            load_mission_profile(profile)
        )["selected_config"]
        result = evaluator.evaluate(mission)
        assert result["status"] == "pass", (profile, result)
        assert result["transition_count"] > 0
        assert result["imaging_segment_count"] > 0
        assert result["total_stable_imaging_time_s"] > 0
        assert result["momentum_margin_nms"] >= 0

    invalid = copy.deepcopy(mission)
    invalid["budgets"]["adcs"]["reaction_wheel_torque_nm"] = 1e-7
    failed = evaluator.evaluate(invalid)
    assert failed["status"] == "fail"
    assert failed["failed_transition_count"] > 0

    jitter_failure = copy.deepcopy(mission)
    jitter_failure["budgets"]["payload"]["jitter_estimate_urad"] = 1000.0
    failed_jitter = evaluator.evaluate(jitter_failure)
    assert failed_jitter["status"] == "fail"
    assert failed_jitter["failed_imaging_segment_count"] > 0

    print("ATTITUDE PAYLOAD DYNAMICS TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
