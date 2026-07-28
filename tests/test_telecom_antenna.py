import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.telecom_antenna import (  # noqa: E402
    TelecomAntennaGeometryEvaluator,
    TelecomLinkBudgetEvaluator,
)


def fixture() -> dict:
    return {
        "budgets": {
            "telecom": {
                "antenna_architecture": "parabolic_reflector",
                "frequency_ghz": 26.0,
                "tx_antenna_gain_dbi": 35.0,
                "transmit_power_w": 80.0,
                "antenna_aperture_efficiency": 0.60,
                "antenna_diameter_margin_fraction": 0.05,
                "antenna_diameter_increment_mm": 10.0,
                "antenna_focal_ratio": 0.40,
                "maximum_antenna_pointing_error_deg": 0.20,
                "antenna_pointing_safety_factor": 2.0,
                "reflector_areal_density_kg_m2": 6.0,
                "feed_and_gimbal_mass_kg": 3.0,
                "maximum_stowed_antenna_protrusion_mm": 180.0,
                "gimbal_stack_depth_mm": 30.0,
                "antenna_assumption_source_ids": ["TEST-ANTENNA-SIZING"],
            },
            "mass": {"subsystems_kg": {"telecom": 18.0}},
        }
    }


def main() -> int:
    profile = fixture()
    baseline = copy.deepcopy(profile)
    result = TelecomAntennaGeometryEvaluator().evaluate(profile)
    assert result["status"] == "applied"
    assert result["transaction_status"] == "committed_pending_cad_verification"
    assert result["selected_diameter_mm"] == 280.0
    assert result["achieved_gain_dbi"] >= 35.0
    assert result["pointing_allowance_deg"] >= result["required_pointing_allowance_deg"]
    assert 0.2 < result["pointing_loss_db"] < 0.3
    assert result["effective_tx_gain_dbi"] >= 35.0
    assert result["effective_tx_gain_dbi"] < result["achieved_gain_dbi"]
    assert result["effective_eirp_dbw"] > 54.0
    assert result["estimated_mass_kg"] < 18.0
    assert result["estimated_stowed_protrusion_mm"] <= 180.0
    assert result["selected_config"]["telecom_antenna_geometry"][
        "selected_diameter_mm"
    ] == 280.0
    assert profile == baseline

    invalid_mass = fixture()
    invalid_mass["budgets"]["mass"]["subsystems_kg"]["telecom"] = 2.0
    assert TelecomAntennaGeometryEvaluator().evaluate(invalid_mass)[
        "status"
    ] == "rejected"

    invalid_pointing = fixture()
    invalid_pointing["budgets"]["telecom"][
        "maximum_antenna_pointing_error_deg"
    ] = 2.0
    assert TelecomAntennaGeometryEvaluator().evaluate(invalid_pointing)[
        "status"
    ] == "rejected"

    inconsistent_adcs = fixture()
    inconsistent_adcs["budgets"]["adcs"] = {
        "antenna_pointing_estimate_deg": 0.25
    }
    assert TelecomAntennaGeometryEvaluator().evaluate(inconsistent_adcs)[
        "status"
    ] == "rejected"

    rate_driven = fixture()
    rate_driven["budgets"]["telecom"].update(
        {
            "downlink_information_rate_mbps": 1200.0,
            "distance_km": 2500.0,
            "rx_antenna_gain_dbi": 50.0,
            "required_margin_db": 3.0,
            "receiver_system_noise_temperature_k": 500.0,
            "required_eb_n0_db": 8.0,
            "atmospheric_loss_db": 3.0,
            "polarization_loss_db": 0.5,
            "implementation_loss_db": 2.0,
        }
    )
    rate_result = TelecomAntennaGeometryEvaluator().evaluate(rate_driven)
    assert rate_result["status"] == "applied", rate_result
    assert rate_result["gain_requirement_source"] == "rate_eb_n0_link_contract"
    assert rate_result["selected_diameter_mm"] < 280.0
    physical_link = TelecomLinkBudgetEvaluator().evaluate(
        rate_result["selected_config"], rate_result["effective_tx_gain_dbi"]
    )
    assert physical_link["status"] == "pass"
    assert physical_link["link_margin_db"] >= 3.0
    assert physical_link["maximum_supported_rate_mbps"] >= 1200.0

    gain_floor_driven = copy.deepcopy(rate_driven)
    gain_floor_driven["budgets"]["telecom"][
        "minimum_physical_tx_gain_dbi"
    ] = 35.0
    gain_floor_result = TelecomAntennaGeometryEvaluator().evaluate(
        gain_floor_driven
    )
    assert gain_floor_result["status"] == "applied", gain_floor_result
    assert gain_floor_result["gain_requirement_source"] == (
        "rate_eb_n0_link_contract_with_physical_gain_floor"
    )
    assert gain_floor_result["link_required_gain_dbi"] < 35.0
    assert gain_floor_result["requested_gain_dbi"] == 35.0
    assert gain_floor_result["selected_diameter_mm"] == 280.0

    availability_driven = copy.deepcopy(rate_driven)
    availability_telecom = availability_driven["budgets"]["telecom"]
    availability_telecom.update(
        {
            "transmit_power_w": 40.0,
            "rx_antenna_gain_dbi": 45.0,
            "weather_availability_margin_db": 6.0,
            "antenna_deployment_mode": "deployable_dual_axis_reflector",
            "stowed_reflector_stack_depth_mm": 150.0,
        }
    )
    availability_result = TelecomAntennaGeometryEvaluator().evaluate(
        availability_driven
    )
    assert availability_result["status"] == "applied", availability_result
    assert availability_result["link_contract"][
        "weather_availability_margin_db"
    ] == 6.0
    assert availability_result["selected_diameter_mm"] == 480.0
    assert availability_result["estimated_stowed_protrusion_mm"] == 150.0
    assert availability_result["deployment_mode"] == (
        "deployable_dual_axis_reflector"
    )

    assert TelecomAntennaGeometryEvaluator().evaluate({"budgets": {}})[
        "status"
    ] == "not_applicable"
    print("TELECOM ANTENNA TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
