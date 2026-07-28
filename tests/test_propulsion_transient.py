import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.propulsion_transient import PropulsionTransientEvaluator  # noqa: E402


def main() -> int:
    evaluator = PropulsionTransientEvaluator()
    mission = CrossDomainCouplingEvaluator().synchronize(
        load_mission_profile("leo_communications_demo")
    )["selected_config"]
    result = evaluator.evaluate(mission)
    assert result["status"] == "pass", result["failed_checks"]
    assert result["transient_applicable"] is True
    assert result["delta_v_margin_m_s"] > 0
    assert result["propellant_margin_kg"] >= 0.05
    assert (
        result["scheduled_event"]["burn_duration_s"]
        < result["scheduled_event"]["maneuver_window_s"]
    )
    assert result["scheduled_event"]["window_margin_s"] > 0.0
    assert result["scheduled_event"]["propellant_consumed_kg"] > 0
    assert result["scheduled_event"]["electrical_energy_wh"] == 1.666666667
    assert result["scheduled_event"]["thermal_energy_j"] == 6000.0

    redundant = copy.deepcopy(mission)
    redundant["budgets"]["propulsion"].update(
        {
            "thrust_design_factor": 1.5,
            "single_failure_available_thrust_n": 1.0,
        }
    )
    redundant_result = evaluator.evaluate(redundant)
    assert redundant_result["status"] == "pass"
    assert redundant_result["single_failure_available_thrust_n"] >= redundant_result[
        "required_single_failure_thrust_n"
    ]

    low_thrust = copy.deepcopy(mission)
    low_thrust["budgets"]["propulsion"]["thrust_n"] = 0.005
    low_thrust_result = evaluator.evaluate(low_thrust)
    assert low_thrust_result["status"] == "fail"
    assert "scheduled_burn_window" in {
        item["check_id"] for item in low_thrust_result["failed_checks"]
    }

    failed_redundancy = copy.deepcopy(redundant)
    failed_redundancy["budgets"]["propulsion"][
        "single_failure_available_thrust_n"
    ] = 0.001
    failed_redundancy_result = evaluator.evaluate(failed_redundancy)
    assert failed_redundancy_result["status"] == "fail"
    assert "single_thruster_failure_burn_window" in {
        item["check_id"] for item in failed_redundancy_result["failed_checks"]
    }

    insufficient_reserve = copy.deepcopy(mission)
    insufficient_reserve["budgets"]["propulsion"][
        "minimum_propellant_reserve_kg"
    ] = 0.2
    reserve_result = evaluator.evaluate(insufficient_reserve)
    assert reserve_result["status"] == "fail"
    assert "lifetime_propellant_reserve" in {
        item["check_id"] for item in reserve_result["failed_checks"]
    }

    legacy = evaluator.evaluate(load_mission_profile("earth_observation_leo"))
    assert legacy["status"] == "pass"
    assert legacy["transient_applicable"] is False
    assert legacy["transient_status"] == "pass"
    assert legacy["scope"] == "correction_and_maintenance"

    print("PROPULSION TRANSIENT TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
