import copy
import math
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.propulsion_architecture import PropulsionArchitectureEvaluator  # noqa: E402


def main() -> int:
    mission = load_mission_profile(
        ROOT
        / "tasks"
        / "large_earth_observation_stage_test"
        / "inputs"
        / "large_earth_observation_stage_profile.yaml"
    )
    result = PropulsionArchitectureEvaluator().optimize(copy.deepcopy(mission))
    assert result["status"] == "pass", result
    assert result["minimum_operational_thrust_n"] > 0.0
    selected = result["selected_architecture"]
    assert selected["architecture_family"] == "chemical_monopropellant_cluster"
    assert selected["thruster_count"] >= 4
    assert selected["single_failure_available_thrust_n"] >= result[
        "required_single_failure_thrust_n"
    ]
    synchronized = result["selected_config"]["budgets"]["propulsion"]
    assert synchronized["input_thrust_n"] == 5.0
    assert synchronized["thrust_n"] == selected["installed_total_thrust_n"]
    assert synchronized["unit_thrust_n"] == selected["unit_thrust_n"]
    expected_minimum = result["event_impulse_n_s"] / result["maneuver_window_s"]
    assert math.isclose(
        result["minimum_operational_thrust_n"], expected_minimum, rel_tol=1.0e-9
    )
    electric = next(
        candidate
        for candidate in result["candidates"]
        if candidate["candidate_id"] == "hall_electric_primary"
    )
    assert electric["status"] == "fail"
    assert "electric_propulsion_power_not_allocated" in electric[
        "rejection_reasons"
    ]

    user_mission = copy.deepcopy(mission)
    user_mission["scenario"]["design_decisions"] = {
        "propulsion_architecture": "chemical_monopropellant_4x5N"
    }
    user_result = PropulsionArchitectureEvaluator().optimize(user_mission)
    assert user_result["selected_architecture"]["candidate_id"] == (
        "chemical_monopropellant_4x5N"
    )
    assert user_result["selection_authority"] == (
        "user_with_deterministic_physics_and_redundancy_gates"
    )

    invalid_mission = copy.deepcopy(mission)
    invalid_mission["scenario"]["design_decisions"] = {
        "propulsion_architecture": "hall_electric_primary"
    }
    try:
        PropulsionArchitectureEvaluator().optimize(invalid_mission)
    except ValueError as error:
        assert "failed deterministic checks" in str(error)
    else:
        raise AssertionError("Failed propulsion candidate was user-selectable")
    print("PROPULSION ARCHITECTURE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
