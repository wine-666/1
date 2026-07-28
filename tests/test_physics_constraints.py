import copy
import json
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator  # noqa: E402
from spacecraft_design.gates.physics_constraints import (  # noqa: E402
    PhysicsConstraintEvaluator,
    RobustnessRecoveryEvaluator,
    SystemRobustnessEvaluator,
)


def main() -> int:
    mission = load_mission_profile("earth_observation_leo")
    unsynchronized = PhysicsConstraintEvaluator().evaluate(mission)
    assert unsynchronized["status"] == "fail"
    assert {item["check_id"] for item in unsynchronized["failed_checks"]} >= {
        "telecom_bus_power_coupling",
        "propellant_mass_coupling",
    }

    mission = CrossDomainCouplingEvaluator().synchronize(mission)["selected_config"]
    result = PhysicsConstraintEvaluator().evaluate(mission)
    assert result["status"] == "pass"
    assert result["energy_conservation_residual_wh"] <= 1e-6
    assert result["data_conservation_residual_gb"] <= 1e-6
    assert not result["failed_checks"]

    invalid = copy.deepcopy(mission)
    invalid["budgets"]["thermal"]["emissivity"] = 1.2
    invalid_result = PhysicsConstraintEvaluator().evaluate(invalid)
    assert invalid_result["status"] == "fail"
    assert "radiative_properties_bounded" in {
        item["check_id"] for item in invalid_result["failed_checks"]
    }

    invalid_power = copy.deepcopy(mission)
    invalid_power["budgets"]["power"]["telecom_power_w"] += 1.0
    invalid_power_result = PhysicsConstraintEvaluator().evaluate(invalid_power)
    assert invalid_power_result["status"] == "fail"
    assert "telecom_bus_power_coupling" in {
        item["check_id"] for item in invalid_power_result["failed_checks"]
    }

    payload_power_tamper = copy.deepcopy(mission)
    payload_power_tamper["budgets"]["power"]["payload_power_w"] += 1.0
    payload_power_result = PhysicsConstraintEvaluator().evaluate(
        payload_power_tamper
    )
    assert payload_power_result["status"] == "fail"
    assert "payload_power_coupling" in {
        item["check_id"] for item in payload_power_result["failed_checks"]
    }

    payload_mass_tamper = copy.deepcopy(mission)
    payload_mass_tamper["budgets"]["mass"]["subsystems_kg"]["payload"] += 0.1
    payload_mass_result = PhysicsConstraintEvaluator().evaluate(payload_mass_tamper)
    assert payload_mass_result["status"] == "fail"
    assert "payload_mass_coupling" in {
        item["check_id"] for item in payload_mass_result["failed_checks"]
    }

    payload_heat_tamper = copy.deepcopy(mission)
    payload_heat_tamper["budgets"]["thermal"]["payload_dissipation_w"] += 1.0
    payload_heat_result = PhysicsConstraintEvaluator().evaluate(payload_heat_tamper)
    assert payload_heat_result["status"] == "fail"
    assert "payload_heat_coupling" in {
        item["check_id"] for item in payload_heat_result["failed_checks"]
    }

    propulsion_power_tamper = copy.deepcopy(mission)
    propulsion_power_tamper["budgets"]["power"]["propulsion_power_w"] = 1.0
    propulsion_power_result = PhysicsConstraintEvaluator().evaluate(
        propulsion_power_tamper
    )
    assert propulsion_power_result["status"] == "fail"
    assert "propulsion_power_coupling" in {
        item["check_id"] for item in propulsion_power_result["failed_checks"]
    }

    wheel_failure = copy.deepcopy(mission)
    wheel_failure["budgets"]["adcs"]["reaction_wheel_torque_nm"] = 1e-7
    wheel_result = PhysicsConstraintEvaluator().evaluate(wheel_failure)
    assert wheel_result["status"] == "fail"
    assert "attitude_payload_dynamics_status" in {
        item["check_id"] for item in wheel_result["failed_checks"]
    }

    formal_root = ROOT / "tasks" / "large_earth_observation_stage_test"
    formal_state = json.loads(
        (formal_root / "outputs" / "state" / "design_state.json").read_text(
            encoding="utf-8"
        )
    )
    formal_mission = yaml.safe_load(
        (formal_root / "inputs" / "large_earth_observation_stage_profile.yaml").read_text(
            encoding="utf-8"
        )
    )
    robustness_config = yaml.safe_load(
        (ROOT / "configs" / "constraints.yaml").read_text(encoding="utf-8")
    )["constraints"]["robustness"]
    robustness = SystemRobustnessEvaluator().evaluate(
        formal_mission, formal_state, robustness_config
    )
    assert robustness["status"] == "pass", robustness["failed_checks"]
    mass_check = next(
        item for item in robustness["checks"] if item["check_id"] == "mass_growth_margin"
    )
    assert mass_check["status"] == "not_applicable"

    telecom_failure_mission = copy.deepcopy(formal_mission)
    telecom_failure_mission["system_robustness"]["uncertainty"][
        "telecom_link_degradation_db"
    ] = 4.0
    telecom_failure = SystemRobustnessEvaluator().evaluate(
        telecom_failure_mission, formal_state, robustness_config
    )
    assert telecom_failure["status"] == "fail"
    assert "telecom_link_margin" in {
        item["check_id"] for item in telecom_failure["failed_checks"]
    }

    battery_failure_mission = copy.deepcopy(formal_mission)
    battery_failure_mission["system_robustness"]["uncertainty"][
        "battery_capacity_loss_fraction"
    ] = 0.90
    battery_failure = SystemRobustnessEvaluator().evaluate(
        battery_failure_mission, formal_state, robustness_config
    )
    assert battery_failure["status"] == "fail"
    assert "battery_energy_margin" in {
        item["check_id"] for item in battery_failure["failed_checks"]
    }

    hard_mass_state = copy.deepcopy(formal_state)
    hard_mass_state["mass"]["mass_limit_active"] = True
    hard_mass_state["mass"]["system_limit_kg"] = (
        hard_mass_state["mass"]["total_mass_kg"] * 1.05
    )
    hard_mass_failure = SystemRobustnessEvaluator().evaluate(
        formal_mission, hard_mass_state, robustness_config
    )
    assert hard_mass_failure["status"] == "fail"
    assert "mass_growth_margin" in {
        item["check_id"] for item in hard_mass_failure["failed_checks"]
    }

    narrow_state = copy.deepcopy(formal_state)
    narrow_state["telecom"]["link_margin_db"] = 4.101
    narrow_state["telecom_antenna"]["selected_diameter_mm"] = 100.0
    narrow_state["telecom_antenna"]["estimated_mass_kg"] -= 0.020734511
    narrow_robustness = SystemRobustnessEvaluator().evaluate(
        formal_mission, narrow_state, robustness_config
    )
    assert narrow_robustness["governing_check_id"] == "telecom_link_margin"
    recovery = RobustnessRecoveryEvaluator().evaluate(
        formal_mission,
        narrow_state,
        narrow_robustness,
        robustness_config,
    )
    assert recovery["status"] == "proposed"
    assert recovery["selected_action"]["action_id"] == "antenna_aperture_reserve"
    assert recovery["selected_action"]["selected_antenna_diameter_mm"] == 640.0
    assert recovery["selected_action"]["robust_margin_db"] >= 1.0
    assert recovery["selected_action"]["transmit_power_delta_w"] == 0.0
    recovered_config = recovery["selected_config"]
    assert recovered_config["budgets"]["telecom"]["required_margin_db"] == 3.0
    assert recovered_config["system_robustness"]["uncertainty"] == formal_mission[
        "system_robustness"
    ]["uncertainty"]

    unsupported_robustness = copy.deepcopy(narrow_robustness)
    unsupported_robustness["status"] = "fail"
    power_check = next(
        item
        for item in unsupported_robustness["checks"]
        if item["check_id"] == "power_generation_margin"
    )
    power_check["status"] = "fail"
    power_check["robust_margin"] = -1.0
    unsupported_recovery = RobustnessRecoveryEvaluator().evaluate(
        formal_mission,
        narrow_state,
        unsupported_robustness,
        robustness_config,
    )
    assert unsupported_recovery["status"] == "blocked"
    assert unsupported_recovery["unresolved_demands"]

    solar_failure_mission = copy.deepcopy(formal_mission)
    solar_failure_mission["budgets"]["power"]["solar_array_power_w"] = formal_state[
        "power"
    ]["solar_array_power_w"]
    solar_failure_mission["system_robustness"]["uncertainty"][
        "solar_generation_loss_fraction"
    ] = 0.55
    solar_failure = SystemRobustnessEvaluator().evaluate(
        solar_failure_mission, formal_state, robustness_config
    )
    assert [item["check_id"] for item in solar_failure["failed_checks"]] == [
        "power_generation_margin"
    ]
    solar_recovery = RobustnessRecoveryEvaluator().evaluate(
        solar_failure_mission,
        formal_state,
        solar_failure,
        robustness_config,
    )
    assert solar_recovery["status"] == "proposed"
    assert solar_recovery["selected_action"]["action_id"] == (
        "solar_array_power_reserve"
    )
    assert solar_recovery["selected_action"]["recalculation_route"] == "solar_power"
    assert solar_recovery["selected_config"]["budgets"]["power"][
        "solar_array_power_w"
    ] > solar_failure_mission["budgets"]["power"]["solar_array_power_w"]
    assert solar_recovery["selected_config"]["requirements"] == formal_mission[
        "requirements"
    ]
    assert solar_recovery["selected_config"]["system_robustness"]["uncertainty"] == (
        solar_failure_mission["system_robustness"]["uncertainty"]
    )

    battery_failure_mission = copy.deepcopy(formal_mission)
    battery_failure_mission["budgets"]["power"]["battery_capacity_wh"] = formal_state[
        "power"
    ]["battery_capacity_wh"]
    battery_failure_mission["system_robustness"]["uncertainty"][
        "battery_capacity_loss_fraction"
    ] = 0.60
    battery_failure = SystemRobustnessEvaluator().evaluate(
        battery_failure_mission, formal_state, robustness_config
    )
    assert [item["check_id"] for item in battery_failure["failed_checks"]] == [
        "battery_energy_margin"
    ]
    battery_recovery = RobustnessRecoveryEvaluator().evaluate(
        battery_failure_mission,
        formal_state,
        battery_failure,
        robustness_config,
    )
    assert battery_recovery["status"] == "proposed"
    assert battery_recovery["selected_action"]["action_id"] == (
        "battery_capacity_reserve"
    )
    assert battery_recovery["selected_action"]["recalculation_route"] == "battery"
    assert battery_recovery["selected_config"]["budgets"]["power"][
        "battery_capacity_wh"
    ] > battery_failure_mission["budgets"]["power"]["battery_capacity_wh"]

    bounded_config = copy.deepcopy(robustness_config)
    bounded_config["recovery"]["maximum_battery_capacity_growth_fraction"] = 0.05
    bounded_mission = copy.deepcopy(battery_failure_mission)
    bounded_mission["system_robustness"]["recovery"][
        "maximum_battery_capacity_growth_fraction"
    ] = 0.05
    bounded_recovery = RobustnessRecoveryEvaluator().evaluate(
        bounded_mission,
        formal_state,
        battery_failure,
        bounded_config,
    )
    assert bounded_recovery["status"] == "blocked"
    assert bounded_recovery["unresolved_demands"]
    assert "exceeded" in bounded_recovery["candidates"][0]["rejection_reasons"][0]
    print("PHYSICS CONSTRAINT TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
