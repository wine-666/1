import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.electrical_interface_integrity import (  # noqa: E402
    ElectricalInterfaceIntegrityEvaluator,
)


def approved(attribute: str, value: float) -> dict:
    return {
        "evidence_id": "EVID-TEST",
        "attribute": attribute,
        "value": value,
        "source_id": f"TEST-{attribute}",
    }


def fixture() -> tuple[dict, dict, dict]:
    profile = {
        "product_evidence": {
            "items": [
                {
                    "evidence_id": "EVID-TEST",
                    "electrical_interface_integrity": {
                        "power_routes": [
                            {
                                "route_id": "test_power",
                                "connector_pin_count_attribute": "power_pin_count",
                                "maximum_current_per_pin_attribute": "current_per_pin",
                                "contact_resistance_mohm_attribute": "contact_resistance",
                                "current_rating_reference_temperature_c_attribute": "current_reference_temperature",
                                "current_derating_percent_per_c_attribute": "current_derating_percent_per_c",
                                "contact_resistance_temperature_coefficient_per_c_attribute": "contact_temperature_coefficient",
                                "conductor_resistance_temperature_coefficient_per_c_attribute": "conductor_temperature_coefficient",
                                "bonding_resistance_mohm_attribute": "bonding_resistance",
                                "connector_operating_temperature_c": 40.0,
                                "conductor_resistance_reference_temperature_c": 20.0,
                                "minimum_net_conductor_area_mm2": 0.5,
                                "maximum_bonding_resistance_mohm": 5.0,
                                "allocated_supply_pins": 4,
                                "allocated_return_pins": 4,
                                "allocated_spare_pins": 2,
                                "pin_map": {
                                    "source": {
                                        "supply": ["P1", "P2", "P3", "P4"],
                                        "return": ["P5", "P6", "P7", "P8"],
                                        "spare": ["P9", "P10"],
                                    },
                                    "destination": {
                                        "supply": ["P1", "P2", "P3", "P4"],
                                        "return": ["P5", "P6", "P7", "P8"],
                                        "spare": ["P9", "P10"],
                                    },
                                },
                                "maximum_connector_voltage_drop_percent": 1.0,
                                "minimum_return_pin_ratio": 1.0,
                                "grounding_topology": "dedicated_return",
                                "required_grounding_topology": "dedicated_return",
                                "assumption_source_ids": ["TEST-POWER-INTEGRITY"],
                            }
                        ],
                        "data_routes": [
                            {
                                "route_id": "test_data",
                                "connector_pin_count_attribute": "data_pin_count",
                                "differential_impedance_attribute": "impedance",
                                "shielding_effectiveness_attribute": "shielding",
                                "allocated_signal_pins": 2,
                                "allocated_return_pins": 2,
                                "allocated_shield_pins": 2,
                                "pin_map": {
                                    "source": {
                                        "signal": ["P1", "P2"],
                                        "return": ["P3", "P4"],
                                        "shield": ["P5", "P6"],
                                    },
                                    "destination": {
                                        "signal": ["P1", "P2"],
                                        "return": ["P3", "P4"],
                                        "shield": ["P5", "P6"],
                                    },
                                },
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
                                "bonding_resistance_mohm_attribute": "bonding_resistance",
                                "maximum_bonding_resistance_mohm": 5.0,
                                "assumption_source_ids": ["TEST-DATA-INTEGRITY"],
                            }
                        ],
                    },
                }
            ]
        },
        "budgets": {"power": {"bus_power_w": 100.0}},
    }
    promotion = {
        "approved_patches": [
            approved("power_pin_count", 12),
            approved("current_per_pin", 5.0),
            approved("contact_resistance", 5.0),
            approved("current_reference_temperature", 25.0),
            approved("current_derating_percent_per_c", 0.5),
            approved("contact_temperature_coefficient", 0.004),
            approved("conductor_temperature_coefficient", 0.00393),
            approved("bonding_resistance", 2.0),
            approved("data_pin_count", 16),
            approved("impedance", 100.0),
            approved("shielding", 80.0),
        ]
    }
    routing = {
        "status": "applied",
        "electrical_routes": [
            {
                "route_id": "test_power",
                "current_a": 10.0,
                "voltage_v": 28.0,
                "connector_count": 2,
                "resistance_ohm": 0.02,
                "selected_conductor_area_mm2": 4.0,
            }
        ],
        "data_routes": [{"route_id": "test_data", "lane_count": 1}],
    }
    return profile, promotion, routing


def main() -> int:
    profile, promotion, routing = fixture()
    baseline = copy.deepcopy(profile)
    result = ElectricalInterfaceIntegrityEvaluator().evaluate(
        profile, promotion, routing
    )
    assert result["status"] == "applied"
    assert result["transaction_status"] == "committed_pending_thermal_energy_and_cad_verification"
    assert result["power_interfaces"][0]["connector_loss_w"] == 0.53
    assert result["power_interfaces"][0]["wire_loss_w"] == 2.1572
    assert result["power_interfaces"][0]["current_derating_factor"] == 0.925
    assert result["power_interfaces"][0]["current_capacity_a"] == 18.5
    assert len(result["power_interfaces"][0]["netlist"]) == 10
    assert result["data_interfaces"][0]["status"] == "pass"
    assert len(result["data_interfaces"][0]["netlist"]) == 6
    assert result["wire_loss_w"] == 2.1572
    assert result["electrical_distribution_loss_w"] == 2.6872
    assert result["selected_config"]["budgets"]["power"]["bus_power_w"] == 102.6872
    assert profile == baseline

    invalid_ampacity, invalid_promotion, invalid_routing = fixture()
    next(
        item
        for item in invalid_promotion["approved_patches"]
        if item["attribute"] == "current_per_pin"
    )["value"] = 1.0
    assert ElectricalInterfaceIntegrityEvaluator().evaluate(
        invalid_ampacity, invalid_promotion, invalid_routing
    )["status"] == "rejected"

    invalid_impedance, invalid_promotion, invalid_routing = fixture()
    next(
        item
        for item in invalid_promotion["approved_patches"]
        if item["attribute"] == "impedance"
    )["value"] = 125.0
    rejected = ElectricalInterfaceIntegrityEvaluator().evaluate(
        invalid_impedance, invalid_promotion, invalid_routing
    )
    assert rejected["status"] == "rejected"
    assert rejected["selected_config"] == invalid_impedance

    invalid_temperature, invalid_promotion, invalid_routing = fixture()
    rule = invalid_temperature["product_evidence"]["items"][0][
        "electrical_interface_integrity"
    ]["power_routes"][0]
    rule["connector_operating_temperature_c"] = 150.0
    assert ElectricalInterfaceIntegrityEvaluator().evaluate(
        invalid_temperature, invalid_promotion, invalid_routing
    )["status"] == "rejected"

    invalid_pin_map, invalid_promotion, invalid_routing = fixture()
    rule = invalid_pin_map["product_evidence"]["items"][0][
        "electrical_interface_integrity"
    ]["power_routes"][0]
    rule["pin_map"]["source"]["return"][0] = "P1"
    assert ElectricalInterfaceIntegrityEvaluator().evaluate(
        invalid_pin_map, invalid_promotion, invalid_routing
    )["status"] == "rejected"

    invalid_bond, invalid_promotion, invalid_routing = fixture()
    next(
        item
        for item in invalid_promotion["approved_patches"]
        if item["attribute"] == "bonding_resistance"
    )["value"] = 8.0
    assert ElectricalInterfaceIntegrityEvaluator().evaluate(
        invalid_bond, invalid_promotion, invalid_routing
    )["status"] == "rejected"

    assert ElectricalInterfaceIntegrityEvaluator().evaluate({}, {}, {})[
        "status"
    ] == "not_applicable"
    hold_profile, hold_promotion, _ = fixture()
    assert ElectricalInterfaceIntegrityEvaluator().evaluate(
        hold_profile, hold_promotion, {"status": "hold"}
    )["status"] == "hold"
    print("ELECTRICAL INTERFACE INTEGRITY TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
