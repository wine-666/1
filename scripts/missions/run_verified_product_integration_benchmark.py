import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.multi_agent import WorkflowRunner  # noqa: E402
from scripts.missions.run_large_earth_observation_stage_test import (  # noqa: E402
    build_profile as build_large_earth_profile,
    component_review,
)


TASK_ROOT = ROOT / "tasks" / "verified_product_integration_benchmark"
FORMAL_TASK_ROOT = ROOT / "tasks" / "large_earth_observation_stage_test"
FIXTURE_CLASSIFICATION = "synthetic_fixture"
ENGINEERING_USE = "evaluation_only"


def fixture_record(
    value: Any,
    unit: str,
    source_suffix: str,
) -> dict[str, Any]:
    return {
        "value": value,
        "unit": unit,
        "source_id": f"BENCHMARK-FIXTURE-{source_suffix}",
        "source_priority": "P0",
        "evidence_classification": FIXTURE_CLASSIFICATION,
        "engineering_use": ENGINEERING_USE,
    }


def benchmark_pin_map(**groups: int) -> dict[str, dict[str, list[str]]]:
    endpoint: dict[str, list[str]] = {}
    next_pin = 1
    for role, count in groups.items():
        endpoint[role] = [f"P{pin}" for pin in range(next_pin, next_pin + count)]
        next_pin += count
    return {
        "source": {role: list(pins) for role, pins in endpoint.items()},
        "destination": {role: list(pins) for role, pins in endpoint.items()},
    }


def synthetic_products() -> dict[str, dict[str, Any]]:
    return {
        "EVID-PLD-001": {
            "candidate_id": "benchmark_optical_payload_450mm",
            "attributes": {
                "aperture_mm": fixture_record(450.0, "mm", "PLD-APERTURE"),
                "mass_kg": fixture_record(80.0, "kg", "PLD-MASS"),
                "power_w": fixture_record(500.0, "W", "PLD-POWER"),
                "envelope_mm": fixture_record(
                    [600.0, 600.0, 900.0], "mm", "PLD-ENVELOPE"
                ),
                "mounting_interface": fixture_record(
                    "three_point_isostatic", "text", "PLD-MOUNT"
                ),
                "mounting_footprint_mm": fixture_record(
                    [500.0, 500.0], "mm", "PLD-MOUNT-FOOTPRINT"
                ),
                "service_keepout_mm": fixture_record(
                    [8.0, 8.0, 8.0], "mm", "PLD-SERVICE-KEEPOUT"
                ),
                "thermal_contact_area_mm2": fixture_record(
                    30000.0, "mm2", "PLD-THERMAL-CONTACT"
                ),
                "operating_temperature_c": fixture_record(
                    [-10.0, 40.0], "degC_range", "PLD-TEMPERATURE"
                ),
                "first_mode_hz": fixture_record(90.0, "Hz", "PLD-MODE"),
                "nominal_voltage_v": fixture_record(28.0, "V", "PLD-VOLTAGE"),
                "contact_conductance_w_m2_k": fixture_record(
                    600.0, "W/(m2*K)", "PLD-CONTACT-CONDUCTANCE"
                ),
                "required_data_rate_mbps": fixture_record(
                    800.0, "Mbps", "PLD-DATA-RATE"
                ),
                "connector_lane_rate_mbps": fixture_record(
                    1000.0, "Mbps", "PLD-LANE-RATE"
                ),
                "power_connector_pin_count": fixture_record(
                    12, "count", "PLD-POWER-PINS"
                ),
                "power_connector_max_current_per_pin_a": fixture_record(
                    5.0, "A", "PLD-POWER-PIN-CURRENT"
                ),
                "power_connector_contact_resistance_mohm": fixture_record(
                    5.0, "mohm", "PLD-POWER-CONTACT-RESISTANCE"
                ),
                "power_connector_current_reference_temperature_c": fixture_record(
                    25.0, "degC", "PLD-POWER-CURRENT-REFERENCE-TEMPERATURE"
                ),
                "power_connector_current_derating_percent_per_c": fixture_record(
                    0.5, "percent/degC", "PLD-POWER-CURRENT-DERATING"
                ),
                "power_connector_contact_temperature_coefficient_per_c": fixture_record(
                    0.004, "1/degC", "PLD-POWER-CONTACT-TEMPERATURE-COEFFICIENT"
                ),
                "power_conductor_temperature_coefficient_per_c": fixture_record(
                    0.00393, "1/degC", "PLD-POWER-CONDUCTOR-TEMPERATURE-COEFFICIENT"
                ),
                "connector_bonding_resistance_mohm": fixture_record(
                    2.0, "mohm", "PLD-CONNECTOR-BONDING-RESISTANCE"
                ),
                "data_connector_pin_count": fixture_record(
                    16, "count", "PLD-DATA-PINS"
                ),
                "data_differential_impedance_ohm": fixture_record(
                    100.0, "ohm", "PLD-DATA-IMPEDANCE"
                ),
                "data_shielding_effectiveness_db": fixture_record(
                    80.0, "dB", "PLD-DATA-SHIELDING"
                ),
            },
        },
        "EVID-PROP-001": {
            "candidate_id": "benchmark_green_monopropellant_thruster_0p5n",
            "attributes": {
                "nominal_thrust_n": fixture_record(0.5, "N", "PROP-THRUST"),
                "specific_impulse_s": fixture_record(230.0, "s", "PROP-ISP"),
                "mass_flow_kg_s": fixture_record(
                    0.0002216, "kg/s", "PROP-MASS-FLOW"
                ),
                "feed_pressure_mpa": fixture_record(
                    1.0, "MPa", "PROP-PRESSURE"
                ),
                "thruster_mass_kg": fixture_record(
                    3.5, "kg", "PROP-UNIT-MASS"
                ),
                "envelope_mm": fixture_record(
                    [120.0, 120.0, 240.0], "mm", "PROP-ENVELOPE"
                ),
                "thermal_interface": fixture_record(
                    "conductive_mount_with_controlled_soakback",
                    "text",
                    "PROP-THERMAL",
                ),
                "mounting_footprint_mm": fixture_record(
                    [80.0, 80.0], "mm", "PROP-MOUNT-FOOTPRINT"
                ),
                "service_keepout_mm": fixture_record(
                    [8.0, 8.0, 8.0], "mm", "PROP-SERVICE-KEEPOUT"
                ),
                "thermal_contact_area_mm2": fixture_record(
                    2500.0, "mm2", "PROP-THERMAL-CONTACT"
                ),
                "minimum_feed_pressure_mpa": fixture_record(
                    0.6, "MPa", "PROP-MINIMUM-PRESSURE"
                ),
                "propellant_density_kg_m3": fixture_record(
                    1100.0, "kg/m3", "PROP-DENSITY"
                ),
                "propellant_dynamic_viscosity_pa_s": fixture_record(
                    0.0015, "Pa*s", "PROP-VISCOSITY"
                ),
                "feed_line_inner_diameter_mm": fixture_record(
                    2.0, "mm", "PROP-LINE-ID"
                ),
                "feed_line_outer_diameter_mm": fixture_record(
                    3.0, "mm", "PROP-LINE-OD"
                ),
                "contact_conductance_w_m2_k": fixture_record(
                    500.0, "W/(m2*K)", "PROP-CONTACT-CONDUCTANCE"
                ),
            },
        },
        "EVID-PWR-001": {
            "candidate_id": "benchmark_battery_module_800wh",
            "attributes": {
                "usable_energy_wh": fixture_record(
                    800.0, "Wh", "PWR-USABLE-ENERGY"
                ),
                "nominal_voltage_v": fixture_record(
                    28.0, "V", "PWR-VOLTAGE"
                ),
                "mass_kg": fixture_record(12.0, "kg", "PWR-MASS"),
                "envelope_mm": fixture_record(
                    [360.0, 260.0, 180.0], "mm", "PWR-ENVELOPE"
                ),
                "continuous_power_w": fixture_record(
                    1200.0, "W", "PWR-CONTINUOUS-POWER"
                ),
                "cycle_life": fixture_record(
                    30000, "cycles", "PWR-CYCLE-LIFE"
                ),
                "operating_temperature_c": fixture_record(
                    [-10.0, 40.0], "degC_range", "PWR-TEMPERATURE"
                ),
                "mounting_footprint_mm": fixture_record(
                    [300.0, 220.0], "mm", "PWR-MOUNT-FOOTPRINT"
                ),
                "service_keepout_mm": fixture_record(
                    [8.0, 8.0, 8.0], "mm", "PWR-SERVICE-KEEPOUT"
                ),
                "thermal_contact_area_mm2": fixture_record(
                    12000.0, "mm2", "PWR-THERMAL-CONTACT"
                ),
                "contact_conductance_w_m2_k": fixture_record(
                    800.0, "W/(m2*K)", "PWR-CONTACT-CONDUCTANCE"
                ),
                "power_connector_pin_count": fixture_record(
                    32, "count", "PWR-POWER-PINS"
                ),
                "power_connector_max_current_per_pin_a": fixture_record(
                    5.0, "A", "PWR-POWER-PIN-CURRENT"
                ),
                "power_connector_contact_resistance_mohm": fixture_record(
                    3.0, "mohm", "PWR-POWER-CONTACT-RESISTANCE"
                ),
                "power_connector_current_reference_temperature_c": fixture_record(
                    25.0, "degC", "PWR-POWER-CURRENT-REFERENCE-TEMPERATURE"
                ),
                "power_connector_current_derating_percent_per_c": fixture_record(
                    0.5, "percent/degC", "PWR-POWER-CURRENT-DERATING"
                ),
                "power_connector_contact_temperature_coefficient_per_c": fixture_record(
                    0.004, "1/degC", "PWR-POWER-CONTACT-TEMPERATURE-COEFFICIENT"
                ),
                "power_conductor_temperature_coefficient_per_c": fixture_record(
                    0.00393, "1/degC", "PWR-POWER-CONDUCTOR-TEMPERATURE-COEFFICIENT"
                ),
                "connector_bonding_resistance_mohm": fixture_record(
                    1.0, "mohm", "PWR-CONNECTOR-BONDING-RESISTANCE"
                ),
            },
        },
    }


def build_profile() -> dict[str, Any]:
    profile = build_large_earth_profile()
    profile["scenario"].update(
        {
            "id": "verified_product_integration_benchmark",
            "output_root": "tasks/verified_product_integration_benchmark",
            "maturity": "software_integration_benchmark",
            "evaluation_mode": ENGINEERING_USE,
            "fixture_classification": FIXTURE_CLASSIFICATION,
            "mission_goal": (
                "Exercise traceable product-to-assembly-to-budget-to-physics-to-CAD "
                "software integration without making an engineering product selection."
            ),
            "component_trade_evidence": (
                "tasks/verified_product_integration_benchmark/inputs/evidence/"
                "component_trade_review.json"
            ),
            "web_search_evidence": (
                "tasks/verified_product_integration_benchmark/inputs/evidence/"
                "synthetic_web_evidence.json"
            ),
        }
    )
    profile["mission"].update(
        {
            "mission_name": "Verified product integration software benchmark",
            "model_file_name": (
                "tasks/verified_product_integration_benchmark/outputs/cad/"
                "verified_product_integration_benchmark.step"
            ),
        }
    )
    profile["requirements"].update(
        {
            "request_id": "verified_product_integration_benchmark",
            "source_text": (
                "Evaluation-only synthetic fixture for product integration closure."
            ),
            "compiler": "verified_product_integration_benchmark_builder_v1",
        }
    )
    profile["simulation_overrides"]["backends"]["structure"]["fem"].update(
        {
            "enabled": False,
            "benchmark_note": (
                "External FEM is covered by the formal backend regression; this "
                "benchmark targets product transaction, analytical physics, and CAD."
            ),
        }
    )
    contract = profile["product_evidence"]
    contract.update(
        {
            "web_evidence_file": (
                "tasks/verified_product_integration_benchmark/inputs/evidence/"
                "synthetic_web_evidence.json"
            ),
            "fixture_classification": FIXTURE_CLASSIFICATION,
            "engineering_use": ENGINEERING_USE,
            "knowledge_indexing_allowed": False,
            "fixture_requirements": {"battery_capacity_wh": 3000.0},
            "budget_reconciliation_allowed_target_prefixes": [
                "budgets.mass.subsystems_kg.",
                "budgets.power.",
                "budgets.propulsion.",
            ],
        }
    )
    fixtures = synthetic_products()
    routing_contracts = {
        "EVID-PLD-001": {
            "new_attributes": {
                "nominal_voltage_v": "V",
                "contact_conductance_w_m2_k": "W/(m2*K)",
                "required_data_rate_mbps": "Mbps",
                "connector_lane_rate_mbps": "Mbps",
                "power_connector_pin_count": "count",
                "power_connector_max_current_per_pin_a": "A",
                "power_connector_contact_resistance_mohm": "mohm",
                "power_connector_current_reference_temperature_c": "degC",
                "power_connector_current_derating_percent_per_c": "percent/degC",
                "power_connector_contact_temperature_coefficient_per_c": "1/degC",
                "power_conductor_temperature_coefficient_per_c": "1/degC",
                "connector_bonding_resistance_mohm": "mohm",
                "data_connector_pin_count": "count",
                "data_differential_impedance_ohm": "ohm",
                "data_shielding_effectiveness_db": "dB",
            },
            "routing_integration": {
                "electrical": {
                    "power_attribute": "power_w",
                    "voltage_attribute": "nominal_voltage_v",
                    "route_length_mm": 2500.0,
                    "conductor_area_mm2": 4.0,
                    "allowable_current_density_a_mm2": 5.0,
                    "maximum_voltage_drop_percent": 3.0,
                    "minimum_bend_radius_mm": 25.0,
                    "routed_bend_radius_mm": 35.0,
                    "topology": {
                        "route_id": "payload_primary_power",
                        "source_component": "avionics_stack",
                        "target_component": "payload_camera",
                        "routing_strategy": "orthogonal_service_tray",
                        "maximum_support_spacing_mm": 300.0,
                        "connector_count": 2,
                        "connector_envelope_mm": [18.0, 14.0, 10.0],
                        "emc_class": "payload_power",
                        "tray_lane_offset_mm": 0.0,
                        "minimum_separation_by_class_mm": {
                            "high_speed_data": 20.0
                        },
                    },
                    "assumption_source_ids": ["BENCHMARK-ROUTING-PLD-ELECTRICAL"],
                },
                "data": {
                    "required_data_rate_attribute": "required_data_rate_mbps",
                    "connector_lane_rate_attribute": "connector_lane_rate_mbps",
                    "lane_count": 1,
                    "protocol_efficiency": 0.9,
                    "route_length_mm": 2500.0,
                    "cable_mass_per_m_kg": 0.08,
                    "cable_diameter_mm": 8.0,
                    "minimum_bend_radius_mm": 40.0,
                    "routed_bend_radius_mm": 50.0,
                    "topology": {
                        "route_id": "payload_primary_data",
                        "source_component": "payload_camera",
                        "target_component": "avionics_stack",
                        "routing_strategy": "orthogonal_service_tray",
                        "maximum_support_spacing_mm": 300.0,
                        "connector_count": 2,
                        "connector_envelope_mm": [22.0, 16.0, 12.0],
                        "emc_class": "high_speed_data",
                        "tray_lane_offset_mm": 20.0,
                        "minimum_separation_by_class_mm": {
                            "payload_power": 20.0,
                            "high_current_power": 40.0,
                        },
                    },
                    "assumption_source_ids": ["BENCHMARK-ROUTING-PLD-DATA"],
                },
                "thermal": {
                    "contact_conductance_attribute": "contact_conductance_w_m2_k",
                    "source_node": "payload",
                    "sink_node": "bus",
                    "maximum_contact_resistance_k_w": 0.1,
                    "assumption_source_ids": ["BENCHMARK-ROUTING-PLD-THERMAL"],
                },
            },
            "electrical_interface_integrity": {
                "power_routes": [
                    {
                        "route_id": "payload_primary_power",
                        "connector_pin_count_attribute": "power_connector_pin_count",
                        "maximum_current_per_pin_attribute": "power_connector_max_current_per_pin_a",
                        "contact_resistance_mohm_attribute": "power_connector_contact_resistance_mohm",
                        "current_rating_reference_temperature_c_attribute": "power_connector_current_reference_temperature_c",
                        "current_derating_percent_per_c_attribute": "power_connector_current_derating_percent_per_c",
                        "contact_resistance_temperature_coefficient_per_c_attribute": "power_connector_contact_temperature_coefficient_per_c",
                        "conductor_resistance_temperature_coefficient_per_c_attribute": "power_conductor_temperature_coefficient_per_c",
                        "bonding_resistance_mohm_attribute": "connector_bonding_resistance_mohm",
                        "connector_operating_temperature_c": 40.0,
                        "conductor_resistance_reference_temperature_c": 20.0,
                        "minimum_net_conductor_area_mm2": 0.5,
                        "maximum_bonding_resistance_mohm": 5.0,
                        "allocated_supply_pins": 4,
                        "allocated_return_pins": 4,
                        "allocated_spare_pins": 2,
                        "pin_map": benchmark_pin_map(
                            **{"supply": 4, "return": 4, "spare": 2}
                        ),
                        "maximum_connector_voltage_drop_percent": 1.0,
                        "minimum_return_pin_ratio": 1.0,
                        "grounding_topology": "dedicated_return",
                        "required_grounding_topology": "dedicated_return",
                        "assumption_source_ids": ["BENCHMARK-INTEGRITY-PLD-POWER"],
                    }
                ],
                "data_routes": [
                    {
                        "route_id": "payload_primary_data",
                        "connector_pin_count_attribute": "data_connector_pin_count",
                        "differential_impedance_attribute": "data_differential_impedance_ohm",
                        "shielding_effectiveness_attribute": "data_shielding_effectiveness_db",
                        "allocated_signal_pins": 2,
                        "allocated_return_pins": 2,
                        "allocated_shield_pins": 2,
                        "pin_map": benchmark_pin_map(
                            **{"signal": 2, "return": 2, "shield": 2}
                        ),
                        "target_differential_impedance_ohm": 100.0,
                        "impedance_tolerance_percent": 10.0,
                        "minimum_shielding_effectiveness_db": 60.0,
                        "minimum_return_pin_ratio": 1.0,
                        "shield_termination": "both_ends",
                        "required_shield_termination": "both_ends",
                        "grounding_topology": "dedicated_signal_return",
                        "required_grounding_topology": "dedicated_signal_return",
                        "shield_bonding_topology": "connector_shell_to_chassis",
                        "required_shield_bonding_topology": "connector_shell_to_chassis",
                        "bonding_resistance_mohm_attribute": "connector_bonding_resistance_mohm",
                        "maximum_bonding_resistance_mohm": 5.0,
                        "assumption_source_ids": ["BENCHMARK-INTEGRITY-PLD-DATA"],
                    }
                ],
            },
        },
        "EVID-PROP-001": {
            "new_attributes": {
                "minimum_feed_pressure_mpa": "MPa",
                "propellant_density_kg_m3": "kg/m3",
                "propellant_dynamic_viscosity_pa_s": "Pa*s",
                "feed_line_inner_diameter_mm": "mm",
                "feed_line_outer_diameter_mm": "mm",
                "contact_conductance_w_m2_k": "W/(m2*K)",
            },
            "routing_integration": {
                "propellant": {
                    "mass_flow_attribute": "mass_flow_kg_s",
                    "feed_pressure_attribute": "feed_pressure_mpa",
                    "minimum_feed_pressure_attribute": "minimum_feed_pressure_mpa",
                    "fluid_density_attribute": "propellant_density_kg_m3",
                    "dynamic_viscosity_attribute": "propellant_dynamic_viscosity_pa_s",
                    "line_inner_diameter_attribute": "feed_line_inner_diameter_mm",
                    "line_outer_diameter_attribute": "feed_line_outer_diameter_mm",
                    "route_length_mm": 1200.0,
                    "minor_loss_coefficient": 4.5,
                    "minimum_bend_radius_mm": 20.0,
                    "routed_bend_radius_mm": 30.0,
                    "tube_material_density_kg_m3": 4430.0,
                    "topology": {
                        "route_id": "propellant_primary_feed",
                        "source_component": "propulsion_tank",
                        "target_component": "propulsion_valve_manifold",
                        "routing_strategy": "orthogonal_direct",
                        "maximum_support_spacing_mm": 250.0,
                        "connector_count": 2,
                        "connector_envelope_mm": [20.0, 20.0, 14.0],
                    },
                    "assumption_source_ids": ["BENCHMARK-ROUTING-PROP-FEED"],
                },
                "thermal": {
                    "contact_conductance_attribute": "contact_conductance_w_m2_k",
                    "source_node": "bus",
                    "sink_node": "radiator",
                    "maximum_contact_resistance_k_w": 0.25,
                    "assumption_source_ids": ["BENCHMARK-ROUTING-PROP-THERMAL"],
                },
            },
        },
        "EVID-PWR-001": {
            "new_attributes": {
                "contact_conductance_w_m2_k": "W/(m2*K)",
                "power_connector_pin_count": "count",
                "power_connector_max_current_per_pin_a": "A",
                "power_connector_contact_resistance_mohm": "mohm",
                "power_connector_current_reference_temperature_c": "degC",
                "power_connector_current_derating_percent_per_c": "percent/degC",
                "power_connector_contact_temperature_coefficient_per_c": "1/degC",
                "power_conductor_temperature_coefficient_per_c": "1/degC",
                "connector_bonding_resistance_mohm": "mohm",
            },
            "routing_integration": {
                "electrical": {
                    "power_attribute": "continuous_power_w",
                    "voltage_attribute": "nominal_voltage_v",
                    "route_length_mm": 1500.0,
                    "conductor_area_mm2": 10.0,
                    "allowable_current_density_a_mm2": 5.0,
                    "maximum_voltage_drop_percent": 2.0,
                    "minimum_bend_radius_mm": 30.0,
                    "routed_bend_radius_mm": 40.0,
                    "topology": {
                        "route_id": "battery_primary_power",
                        "source_component": "battery_pack",
                        "target_component": "avionics_stack",
                        "routing_strategy": "orthogonal_service_tray",
                        "maximum_support_spacing_mm": 250.0,
                        "connector_count": 2,
                        "connector_envelope_mm": [24.0, 18.0, 14.0],
                        "emc_class": "high_current_power",
                        "tray_lane_offset_mm": -35.0,
                        "minimum_separation_by_class_mm": {
                            "high_speed_data": 40.0
                        },
                    },
                    "assumption_source_ids": ["BENCHMARK-ROUTING-PWR-ELECTRICAL"],
                },
                "thermal": {
                    "contact_conductance_attribute": "contact_conductance_w_m2_k",
                    "source_node": "battery",
                    "sink_node": "bus",
                    "maximum_contact_resistance_k_w": 0.05,
                    "assumption_source_ids": ["BENCHMARK-ROUTING-PWR-THERMAL"],
                },
            },
            "electrical_interface_integrity": {
                "power_routes": [
                    {
                        "route_id": "battery_primary_power",
                        "connector_pin_count_attribute": "power_connector_pin_count",
                        "maximum_current_per_pin_attribute": "power_connector_max_current_per_pin_a",
                        "contact_resistance_mohm_attribute": "power_connector_contact_resistance_mohm",
                        "current_rating_reference_temperature_c_attribute": "power_connector_current_reference_temperature_c",
                        "current_derating_percent_per_c_attribute": "power_connector_current_derating_percent_per_c",
                        "contact_resistance_temperature_coefficient_per_c_attribute": "power_connector_contact_temperature_coefficient_per_c",
                        "conductor_resistance_temperature_coefficient_per_c_attribute": "power_conductor_temperature_coefficient_per_c",
                        "bonding_resistance_mohm_attribute": "connector_bonding_resistance_mohm",
                        "connector_operating_temperature_c": 40.0,
                        "conductor_resistance_reference_temperature_c": 20.0,
                        "minimum_net_conductor_area_mm2": 0.5,
                        "maximum_bonding_resistance_mohm": 5.0,
                        "allocated_supply_pins": 12,
                        "allocated_return_pins": 12,
                        "allocated_spare_pins": 4,
                        "pin_map": benchmark_pin_map(
                            **{"supply": 12, "return": 12, "spare": 4}
                        ),
                        "maximum_connector_voltage_drop_percent": 1.0,
                        "minimum_return_pin_ratio": 1.0,
                        "grounding_topology": "dedicated_return",
                        "required_grounding_topology": "dedicated_return",
                        "assumption_source_ids": ["BENCHMARK-INTEGRITY-PWR-POWER"],
                    }
                ],
                "data_routes": [],
            },
        },
    }
    for item in contract["items"]:
        fixture = fixtures.get(item["evidence_id"])
        item.pop("selected_candidate", None)
        item.pop("verified_attributes", None)
        if fixture is None:
            continue
        routing = routing_contracts[item["evidence_id"]]
        for attribute, unit in routing["new_attributes"].items():
            if attribute not in item["required_attributes"]:
                item["required_attributes"].append(attribute)
            item["design_bindings"][attribute] = {
                "path": f"product_interfaces.{item['domain']}.{attribute}",
                "unit": unit,
            }
        item["routing_integration"] = routing["routing_integration"]
        if routing.get("electrical_interface_integrity"):
            item["electrical_interface_integrity"] = routing[
                "electrical_interface_integrity"
            ]
        if item["evidence_id"] == "EVID-PWR-001":
            item["assembly_integration"]["quantity"]["numerator_path"] = (
                "product_evidence.fixture_requirements.battery_capacity_wh"
            )
        item["selected_candidate"] = {
            "candidate_id": fixture["candidate_id"],
            "evidence_classification": FIXTURE_CLASSIFICATION,
            "engineering_use": ENGINEERING_USE,
        }
        item["verified_attributes"] = fixture["attributes"]
    return profile


def formal_task_fingerprints() -> dict[str, str]:
    relative_paths = [
        "inputs/large_earth_observation_stage_profile.yaml",
        "outputs/state/design_state.json",
        "outputs/state/evidence_parameter_promotion.json",
        "outputs/state/product_assembly_integration.json",
        "outputs/state/product_interface_budget.json",
    ]
    fingerprints = {}
    for relative_path in relative_paths:
        path = FORMAL_TASK_ROOT / relative_path
        if path.is_file():
            fingerprints[relative_path] = hashlib.sha256(path.read_bytes()).hexdigest()
    return fingerprints


def validate_benchmark_state(state: dict[str, Any]) -> dict[str, Any]:
    promotion = state["evidence_parameter_promotion"]
    assembly = state["product_assembly_integration"]
    budget = state["product_interface_budget"]
    geometry = state["product_geometry_allocation"]
    installed_interfaces = state["product_installed_interface"]
    routing = state["cross_domain_routing"]
    integrity = state["electrical_interface_integrity"]
    propulsion = next(
        item for item in assembly["assemblies"] if item["evidence_id"] == "EVID-PROP-001"
    )
    battery = next(
        item for item in assembly["assemblies"] if item["evidence_id"] == "EVID-PWR-001"
    )
    checks = {
        "promotion_nonempty": promotion["approved_patch_count"] > 0,
        "promotion_fixture_labeled": all(
            patch["source_priority"] == "P0"
            and patch["evidence_classification"] == FIXTURE_CLASSIFICATION
            and patch["engineering_use"] == ENGINEERING_USE
            for patch in promotion["approved_patches"]
        ),
        "three_assemblies_integrated": len(assembly["assemblies"]) == 3,
        "propulsion_four_by_half_newton": (
            propulsion["installed_quantity"] == 4
            and propulsion["aggregate_attributes"]["installed_total_thrust_n"] == 2.0
        ),
        "battery_five_modules": battery["installed_quantity"] == 5,
        "budget_transaction_committed": (
            budget["transaction_status"]
            == "committed_pending_downstream_verification"
            and len(budget["budget_patches"]) > 0
        ),
        "product_minima_survive_recoupling": all(
            item["status"] == "pass"
            for item in budget["downstream_budget_minima"]
        ),
        "three_product_geometry_allocations": (
            geometry["transaction_status"]
            == "committed_pending_physics_and_cad_verification"
            and len(geometry["allocations"]) == 3
        ),
        "product_volume_minima_applied": (
            geometry["volume_minima_l"]["payload"] == 340.2
            and geometry["volume_minima_l"]["power"] == 92.664
            and geometry["volume_minima_l"]["propulsion"] == 15.2064
        ),
        "three_installed_interfaces_allocated": (
            installed_interfaces["transaction_status"]
            == "committed_pending_cad_verification"
            and len(installed_interfaces["interfaces"]) == 3
        ),
        "cad_product_envelopes_passed": bool(
            state["structure"].get("product_geometry_checks")
        )
        and all(
            item["status"] == "pass"
            for item in state["structure"]["product_geometry_checks"]
        ),
        "cad_installed_interfaces_passed": bool(
            state["structure"].get("product_installed_interface_checks")
        )
        and all(
            item["status"] == "pass"
            for item in state["structure"]["product_installed_interface_checks"]
        ),
        "cross_domain_routing_committed": (
            routing["transaction_status"]
            == "committed_pending_cad_and_thermal_verification"
            and len(routing["electrical_routes"]) == 2
            and len(routing["data_routes"]) == 1
            and len(routing["propellant_routes"]) == 1
            and len(routing["thermal_contacts"]) == 3
        ),
        "cross_domain_routing_physics_passed": all(
            item["status"] == "pass"
            for key in (
                "electrical_routes",
                "data_routes",
                "propellant_routes",
                "thermal_contacts",
            )
            for item in routing[key]
        ),
        "cad_cross_domain_routing_passed": bool(
            state["structure"].get("cross_domain_routing_checks")
        )
        and all(
            item["status"] == "pass"
            for item in state["structure"]["cross_domain_routing_checks"]
        ),
        "cad_route_centerlines_reconciled": (
            len(state["structure"].get("cad_route_geometry", [])) == 4
            and all(
                item["status"] == "pass"
                and item["length_margin_mm"] >= 0.0
                and item["maximum_actual_support_spacing_mm"]
                <= item["maximum_allowed_support_spacing_mm"]
                for item in state["structure"]["cad_route_geometry"]
            )
        ),
        "data_route_and_emc_passed": (
            routing["data_routes"][0]["capacity_margin_mbps"] >= 0.0
            and len(state["structure"].get("emc_separation_checks", [])) == 3
            and all(
                item["status"] == "pass"
                for item in state["structure"]["emc_separation_checks"]
            )
            and all(
                len(item["connector_components"]) == 2
                for item in state["structure"]["cad_route_geometry"]
            )
        ),
        "electrical_interface_integrity_committed": (
            integrity["transaction_status"]
            == "committed_pending_thermal_energy_and_cad_verification"
            and len(integrity["power_interfaces"]) == 2
            and len(integrity["data_interfaces"]) == 1
            and all(
                item["status"] == "pass"
                for item in [
                    *integrity["power_interfaces"],
                    *integrity["data_interfaces"],
                ]
            )
        ),
        "distribution_loss_coupled_to_bus_power": (
            integrity["connector_loss_w"] > 0.0
            and integrity["wire_loss_w"] > 0.0
            and abs(
                integrity["adjusted_bus_power_w"]
                - integrity["original_bus_power_w"]
                - integrity["electrical_distribution_loss_w"]
            )
            <= 1.0e-9
        ),
        "connector_pin_maps_and_netlists_closed": all(
            len(item["netlist"]) == item["used_pin_count"]
            and len({net["net_id"] for net in item["netlist"]})
            == item["used_pin_count"]
            and len(
                {
                    pin
                    for pins in item["pin_map"]["source"].values()
                    for pin in pins
                }
            )
            == item["used_pin_count"]
            for item in [
                *integrity["power_interfaces"],
                *integrity["data_interfaces"],
            ]
        ),
        "temperature_derating_and_grounding_closed": (
            all(
                0.0 < item["current_derating_factor"] < 1.0
                and item["current_capacity_a"] >= item["current_a"]
                and item["grounding_topology"] == "dedicated_return"
                for item in integrity["power_interfaces"]
            )
            and all(
                item["grounding_topology"] == "dedicated_signal_return"
                and item["shield_bonding_topology"]
                == "connector_shell_to_chassis"
                for item in integrity["data_interfaces"]
            )
        ),
        "per_net_wire_resistance_and_heating_closed": all(
            item["hot_wire_loop_resistance_ohm"]
            > item["reference_wire_loop_resistance_ohm"]
            and abs(
                sum(net["wire_loss_w"] for net in item["netlist"])
                - item["wire_loss_w"]
            )
            <= 1.0e-8
            and all(
                net["conductor_area_mm2"]
                >= item["minimum_net_conductor_area_mm2"]
                and net["hot_resistance_ohm"] >= net["reference_resistance_ohm"]
                for net in item["netlist"]
            )
            for item in integrity["power_interfaces"]
        ),
        "bonding_impedance_closed": all(
            item["bonding_resistance_mohm"]
            <= item["maximum_bonding_resistance_mohm"]
            for item in [
                *integrity["power_interfaces"],
                *integrity["data_interfaces"],
            ]
        ),
        "cad_electrical_interface_integrity_passed": (
            len(
                state["structure"].get(
                    "electrical_interface_integrity_checks", []
                )
            )
            == 3
            and all(
                item["status"] == "pass"
                for item in state["structure"][
                    "electrical_interface_integrity_checks"
                ]
            )
            and {
                item["actual"]["route_id"]
                for item in state["structure"][
                    "electrical_interface_integrity_checks"
                ]
            }
            == {
                item["route_id"]
                for item in [
                    *integrity["power_interfaces"],
                    *integrity["data_interfaces"],
                ]
            }
        ),
        "thermal_product_contacts_applied": (
            state["thermal"]["conductance_network_w_k"]["bus_payload"] > 0.8
            and state["thermal"]["conductance_network_w_k"]["bus_battery"] > 1.2
            and state["thermal"]["conductance_network_w_k"]["bus_radiator"] > 1.8
        ),
        "physics_passed": state["physics"]["status"] == "pass",
        "verification_passed": state["verification"]["status"] == "pass",
        "cad_created": Path(state["structure"]["model_file"]).is_file(),
    }
    failed = [check_id for check_id, passed in checks.items() if not passed]
    if failed:
        raise RuntimeError("Benchmark closure checks failed: " + ", ".join(failed))
    return checks


def write_report(state: dict[str, Any], checks: dict[str, Any]) -> Path:
    assembly = state["product_assembly_integration"]
    budget = state["product_interface_budget"]
    geometry = state["product_geometry_allocation"]
    lines = [
        "# 已验证产品集成基准报告",
        "",
        "> 用途：仅用于软件闭环验证。全部产品参数均为 synthetic_fixture，",
        "> 不得用于工程选型、采购、鉴定或知识库索引。",
        "",
        "## 闭环结果",
        "",
        f"- 参数提升补丁：{state['evidence_parameter_promotion']['approved_patch_count']} 条",
        f"- 数量感知总成：{len(assembly['assemblies'])} 类",
        f"- 预算协调补丁：{len(budget['budget_patches'])} 条",
        f"- 产品几何分配：{len(geometry['allocations'])} 类",
        f"- 产品体积下限：{geometry['volume_minima_l']}",
        f"- 物理约束：{state['physics']['status']}",
        f"- 最终验证：{state['verification']['status']}",
        "",
        "## 自动检查",
        "",
    ]
    lines.extend(
        f"- {check_id}: {'通过' if passed else '失败'}"
        for check_id, passed in checks.items()
    )
    lines.extend(
        [
            "",
            "## 隔离原则",
            "",
            "- 基准输出使用独立任务目录。",
            "- 合成 P0 表示受控测试夹具，不表示真实产品证据。",
            "- 未定义数量规则的计算机和展开机构保持未选择状态。",
            "- 基准输入禁止进入正式知识库和向量索引。",
        ]
    )
    report_path = TASK_ROOT / "docs" / "product_integration_benchmark_zh.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def main() -> int:
    before = formal_task_fingerprints()
    profile = build_profile()
    input_dir = TASK_ROOT / "inputs"
    evidence_dir = input_dir / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    profile_path = input_dir / "verified_product_integration_benchmark_profile.yaml"
    profile_path.write_text(
        yaml.safe_dump(profile, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    review = component_review()
    review.update(
        {
            "fixture_classification": FIXTURE_CLASSIFICATION,
            "engineering_use": ENGINEERING_USE,
            "knowledge_indexing_allowed": False,
        }
    )
    (evidence_dir / "component_trade_review.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (evidence_dir / "synthetic_web_evidence.json").write_text(
        json.dumps(
            {
                "fixture_classification": FIXTURE_CLASSIFICATION,
                "engineering_use": ENGINEERING_USE,
                "knowledge_indexing_allowed": False,
                "queries": {},
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    runner = WorkflowRunner(profile)
    try:
        report = runner.run(incremental=True)
    except Exception:
        diagnostic_path = TASK_ROOT / "outputs" / "benchmark_failure_state.json"
        diagnostic_path.parent.mkdir(parents=True, exist_ok=True)
        diagnostic_path.write_text(
            json.dumps(runner.context.state, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        raise
    state_path = TASK_ROOT / "outputs" / "state" / "design_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    checks = validate_benchmark_state(state)
    (TASK_ROOT / "outputs" / "benchmark_failure_state.json").unlink(
        missing_ok=True
    )
    after = formal_task_fingerprints()
    if before != after:
        raise RuntimeError("Formal large Earth-observation task changed during benchmark.")
    benchmark_report = write_report(state, checks)
    result = {
        "status": "completed",
        "fixture_classification": FIXTURE_CLASSIFICATION,
        "engineering_use": ENGINEERING_USE,
        "profile_path": str(profile_path),
        "state_path": str(state_path),
        "workflow_report_path": str(
            TASK_ROOT / "docs" / "latest_multi_agent_report.md"
        ),
        "benchmark_report_path": str(benchmark_report),
        "cad_path": str(
            TASK_ROOT / "outputs" / "cad" / "verified_product_integration_benchmark.step"
        ),
        "formal_task_unchanged": True,
        "checks": checks,
        "workflow_report_length": len(report),
    }
    result_path = TASK_ROOT / "outputs" / "benchmark_result.json"
    result_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
