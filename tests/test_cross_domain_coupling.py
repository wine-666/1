import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402


def main() -> int:
    evaluator = CrossDomainCouplingEvaluator()
    baseline = load_mission_profile("earth_observation_leo")
    baseline_result = evaluator.synchronize(baseline)
    assert baseline_result["geometry_dynamics"]["bus_dimensions_mm"] == [
        100.0,
        200.0,
        300.0,
    ]

    modified = copy.deepcopy(baseline)
    modified["budgets"]["telecom"]["transmit_power_w"] *= 2.0
    modified["budgets"]["propulsion"]["propellant_mass_kg"] += 0.4
    modified_result = evaluator.synchronize(modified)

    assert modified_result["telecom_power"]["required_bus_power_w"] > baseline_result[
        "telecom_power"
    ]["required_bus_power_w"]
    assert modified_result["telecom_power"]["waste_heat_w"] > baseline_result[
        "telecom_power"
    ]["waste_heat_w"]
    assert modified_result["propulsion_mass"]["required_subsystem_mass_kg"] == (
        baseline_result["propulsion_mass"]["required_subsystem_mass_kg"] + 0.4
    )
    assert modified_result["geometry_dynamics"] != baseline_result[
        "geometry_dynamics"
    ]
    assert modified_result["selected_config"]["budgets"]["thermal"][
        "telecom_waste_heat_w"
    ] == modified_result["telecom_power"]["waste_heat_w"]
    observation = modified_result["observation_performance"]
    assert modified_result["selected_config"]["budgets"]["mass"][
        "subsystems_kg"
    ]["payload"] == observation["required_payload_mass_kg"]
    assert modified_result["selected_config"]["budgets"]["power"][
        "payload_power_w"
    ] == observation["required_payload_power_w"]
    print("CROSS DOMAIN COUPLING TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
