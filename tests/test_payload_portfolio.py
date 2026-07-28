import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator  # noqa: E402


def hybrid_mission() -> dict:
    communications = load_mission_profile("leo_communications_demo")
    observation = load_mission_profile("earth_observation_leo")
    mission = copy.deepcopy(communications)
    mission["scenario"]["requested_capabilities"] = [
        "optical_observation"
    ]
    mission["mission"]["payload"] = (
        "optical imaging and multibeam communications payload portfolio"
    )
    mission["budgets"]["payload"] = copy.deepcopy(
        observation["budgets"]["payload"]
    )
    mission["budgets"]["payloads"] = {
        "optical_imaging": copy.deepcopy(
            observation["budgets"]["payload"]
        ),
        "scalable_multibeam_communications": copy.deepcopy(
            communications["budgets"]["payload"]
        ),
    }
    mission["budgets"]["payload_portfolio"] = {
        "primary_model": "optical_imaging",
        "platform_hot_case_internal_power_w": 42.0,
        "allowable_radiator_heat_flux_w_m2": 250.0,
        "solar_array_design_factor": 1.25,
    }
    mission["budgets"]["payload_interfaces"] = {
        "maturity": "test_assumption",
        "bus_voltage_v": 28.0,
        "harness_design_current_density_a_mm2": 3.0,
        "conductor_density_kg_m3": 8960.0,
        "harness_route_factor": 1.5,
        "mounting_decks": 2,
        "available_area_fraction_per_deck": 0.70,
        "minimum_mount_frequency_hz": 80.0,
        "minimum_emc_margin_db": 6.0,
        "required_simultaneous_groups": [],
        "interfaces": {
            "optical_imaging": {
                "footprint_mm": [180.0, 180.0],
                "mounting_points": 6,
                "mount_stiffness_n_m_per_point": 1.0e6,
                "harness_length_m": 0.8,
                "power_feed_efficiency": 0.97,
                "allocated_data_capacity_mbps": 1000.0,
                "emc_margin_db": 12.0,
                "simultaneous_operation_allowed": True,
            },
            "scalable_multibeam_communications": {
                "footprint_mm": [240.0, 240.0],
                "mounting_points": 8,
                "mount_stiffness_n_m_per_point": 1.0e6,
                "harness_length_m": 1.1,
                "power_feed_efficiency": 0.96,
                "allocated_data_capacity_mbps": 5000.0,
                "emc_margin_db": 10.0,
                "simultaneous_operation_allowed": True,
            },
        },
    }
    mission["operations"]["payload_mode_matrix"] = {
        "maturity": "test_assumption",
        "modes": {
            "optical_imaging": {
                "mode": "payload_optical_imaging",
                "attitude_target": "payload_target",
                "active_loads": ["bus", "thermal", "adcs"],
                "stability_gate": "optical_imaging",
            },
            "scalable_multibeam_communications": {
                "mode": "payload_multibeam_communications",
                "attitude_target": "earth_service_region",
                "active_loads": ["bus", "thermal", "adcs", "telecom"],
                "stability_gate": "communications_pointing",
            },
        },
        "simultaneous_groups": [],
    }
    communication_targets = mission["operations"]["environment"][
        "surface_targets"
    ]
    observation_targets = observation["operations"]["environment"][
        "surface_targets"
    ]
    mission["operations"]["environment"]["surface_targets"] = [
        *copy.deepcopy(observation_targets),
        *[
            copy.deepcopy(target)
            for target in communication_targets
            if target["id"]
            not in {item["id"] for item in observation_targets}
        ],
    ]
    mission["operations"]["schedule"]["opportunity_sources"] = [
        {
            "mode": "payload_optical_imaging",
            "duration_min": 6,
            "priority": 100,
            "source_id": "imaging_target",
        },
        {
            "mode": "payload_multibeam_communications",
            "duration_min": 3,
            "priority": 95,
            "source_id": "telemetry_service_region",
        },
        {
            "mode": "high_gain_downlink",
            "duration_min": 3,
            "priority": 90,
            "source_id": "user_gateway",
            "after_mode": "payload_optical_imaging",
        },
    ]
    return mission


def main() -> int:
    mission = hybrid_mission()
    result = ObservationPerformanceEvaluator().synchronize(mission)
    assert result["status"] == "pass", result["failed_checks"]
    assert result["domain"] == "multi_payload_portfolio"
    assert set(result["performance_models"]) == {
        "optical_imaging",
        "scalable_multibeam_communications",
    }
    payload_results = result["payload_results"]
    expected_mass = sum(
        item["required_payload_mass_kg"] for item in payload_results.values()
    ) + result["interface_closure"]["interface_mass_kg"]
    expected_power = sum(
        item["required_payload_power_w"] for item in payload_results.values()
    ) + result["interface_closure"]["interface_power_loss_w"]
    expected_heat = sum(
        item["required_payload_heat_w"] for item in payload_results.values()
    ) + result["interface_closure"]["interface_power_loss_w"]
    assert abs(result["required_payload_mass_kg"] - expected_mass) < 1.0e-6
    assert abs(result["required_payload_power_w"] - expected_power) < 1.0e-6
    assert abs(result["required_payload_heat_w"] - expected_heat) < 1.0e-6
    assert result["required_payload_power_w"] > 250.0
    assert result["required_payload_mass_kg"] > 7.0
    assert result["interface_closure"]["status"] == "pass"
    assert result["interface_closure"]["interface_mass_kg"] > 0.0
    assert result["interface_closure"]["interface_power_loss_w"] > 0.0
    assert result["selected_config"]["budgets"]["power"][
        "solar_array_power_w"
    ] > 666.0

    coupled = CrossDomainCouplingEvaluator().synchronize(mission)
    assert coupled["status"] == "pass"
    assert coupled["observation_performance"]["domain"] == (
        "multi_payload_portfolio"
    )
    assert coupled["physical_sizing"]["optimized_total_mass_kg"] > 30.0

    print("PAYLOAD PORTFOLIO TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
