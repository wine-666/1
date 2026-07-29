import copy
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.agents.specialist_negotiation import SpecialistNegotiationController  # noqa: E402


def main() -> int:
    design_space = yaml.safe_load(
        (ROOT / "configs" / "design_space.yaml").read_text(encoding="utf-8")
    )
    mission = load_mission_profile("earth_observation_leo")
    mission["budgets"]["telecom"]["transmit_power_w"] = 0.5
    mission["budgets"]["telecom"]["tx_antenna_gain_dbi"] = 0.0
    mission["budgets"]["power"]["solar_array_power_w"] = 20.0
    mission["budgets"]["power"]["battery_capacity_wh"] = 20.0
    result = SpecialistNegotiationController(design_space, max_rounds=8).run(mission)
    assert result["design_revision"] > 0
    assert result["selected_config"]["budgets"]["telecom"]["transmit_power_w"] > 0.5
    assert result["selected_config"]["budgets"]["power"]["solar_array_power_w"] > 20.0
    assert any(
        message["sender"] == "TelecomAgent" and message["message_type"] == "finding"
        for message in result["message_bus"]
    )
    assert any(
        message["sender"] == "PhysicsConstraintAgent"
        for message in result["message_bus"]
    )
    assert result["physics"]["status"] == "pass"
    coupling = result["cross_domain_coupling"]
    selected = result["selected_config"]
    assert selected["budgets"]["power"]["telecom_power_w"] == coupling[
        "telecom_power"
    ]["required_bus_power_w"]
    assert selected["budgets"]["mass"]["subsystems_kg"]["propulsion"] == coupling[
        "propulsion_mass"
    ]["required_subsystem_mass_kg"]
    assert coupling["telecom_power"]["waste_heat_w"] > 0
    assert all(
        value > 0
        for value in coupling["geometry_dynamics"]["principal_inertia_kg_m2"]
    )
    assert all(
        item["validation"] in {"accepted", "no_value_change", "value_out_of_bounds"}
        for round_item in result["rounds"]
        for item in round_item["accepted_patches"] + round_item["rejected_patches"]
    )

    low_snr = load_mission_profile("earth_observation_leo")
    low_snr["budgets"]["payload"]["tdi_stages"] = 1
    low_snr_result = SpecialistNegotiationController(
        design_space, max_rounds=8
    ).run(low_snr)
    assert low_snr_result["status"] == "consensus"
    assert low_snr_result["selected_config"]["budgets"]["payload"][
        "tdi_stages"
    ] > 1
    assert any(
        message["sender"] == "PayloadPerformanceAgent"
        and message["message_type"] == "finding"
        for message in low_snr_result["message_bus"]
    )
    assert low_snr_result["physics"]["observation_performance"]["status"] == "pass"
    print(
        "SPECIALIST NEGOTIATION TEST PASSED: "
        f"status={result['status']} revisions={result['design_revision']} "
        f"rounds={len(result['rounds'])} messages={len(result['message_bus'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
