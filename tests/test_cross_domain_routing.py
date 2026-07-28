import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.cross_domain_routing import CrossDomainRoutingEvaluator  # noqa: E402


def patch(evidence_id: str, attribute: str, value: float) -> dict:
    return {
        "evidence_id": evidence_id,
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
                    "routing_integration": {
                        "electrical": {
                            "power_attribute": "power_w",
                            "voltage_attribute": "voltage_v",
                            "route_length_mm": 1000.0,
                            "conductor_area_mm2": 2.0,
                            "allowable_current_density_a_mm2": 5.0,
                            "maximum_voltage_drop_percent": 3.0,
                            "minimum_bend_radius_mm": 20.0,
                            "routed_bend_radius_mm": 25.0,
                            "topology": {
                                "route_id": "test_power",
                                "source_component": "avionics_stack",
                                "target_component": "payload_camera",
                                "routing_strategy": "orthogonal_service_tray",
                                "maximum_support_spacing_mm": 250.0,
                                "connector_count": 2,
                                "connector_envelope_mm": [12.0, 12.0, 8.0],
                                "emc_class": "payload_power",
                                "tray_lane_offset_mm": 0.0,
                                "minimum_separation_by_class_mm": {},
                            },
                            "assumption_source_ids": ["TEST-ELECTRICAL-ASSUMPTION"],
                        },
                        "data": {
                            "required_data_rate_attribute": "required_data_rate",
                            "connector_lane_rate_attribute": "lane_rate",
                            "lane_count": 1,
                            "protocol_efficiency": 0.9,
                            "route_length_mm": 1200.0,
                            "cable_mass_per_m_kg": 0.08,
                            "cable_diameter_mm": 8.0,
                            "minimum_bend_radius_mm": 30.0,
                            "routed_bend_radius_mm": 40.0,
                            "topology": {
                                "route_id": "test_data",
                                "source_component": "payload_camera",
                                "target_component": "avionics_stack",
                                "routing_strategy": "orthogonal_service_tray",
                                "maximum_support_spacing_mm": 250.0,
                                "connector_count": 2,
                                "connector_envelope_mm": [14.0, 12.0, 8.0],
                                "emc_class": "high_speed_data",
                                "tray_lane_offset_mm": 25.0,
                                "minimum_separation_by_class_mm": {
                                    "payload_power": 20.0
                                },
                            },
                            "assumption_source_ids": ["TEST-DATA-ASSUMPTION"],
                        },
                        "thermal": {
                            "contact_conductance_attribute": "contact_coefficient",
                            "source_node": "payload",
                            "sink_node": "bus",
                            "maximum_contact_resistance_k_w": 0.25,
                            "assumption_source_ids": ["TEST-THERMAL-ASSUMPTION"],
                        },
                    },
                }
            ]
        },
        "budgets": {"thermal": {}},
    }
    promotion = {
        "approved_patches": [
            patch("EVID-TEST", "power_w", 100.0),
            patch("EVID-TEST", "voltage_v", 28.0),
            patch("EVID-TEST", "contact_coefficient", 500.0),
            patch("EVID-TEST", "required_data_rate", 800.0),
            patch("EVID-TEST", "lane_rate", 1000.0),
        ]
    }
    interfaces = {
        "interfaces": [
            {
                "evidence_id": "EVID-TEST",
                "target_component": "payload_camera",
                "aggregate_thermal_contact_area_mm2": 10000.0,
                "status": "pass",
            }
        ]
    }
    return profile, promotion, interfaces


def main() -> int:
    profile, promotion, interfaces = fixture()
    baseline = copy.deepcopy(profile)
    result = CrossDomainRoutingEvaluator().allocate(profile, promotion, interfaces)
    assert result["status"] == "applied"
    assert result["transaction_status"] == "committed_pending_cad_and_thermal_verification"
    assert result["electrical_routes"][0]["status"] == "pass"
    assert result["electrical_routes"][0]["preliminary_clamp_count"] == 5
    assert result["data_routes"][0]["capacity_margin_mbps"] == 100.0
    assert result["thermal_contacts"][0]["contact_conductance_w_k"] == 5.0
    assert result["selected_config"]["budgets"]["thermal"][
        "product_contact_conductance_w_k"
    ]["payload_bus"] == 5.0
    assert profile == baseline

    invalid_drop, invalid_promotion, invalid_interfaces = fixture()
    invalid_drop["product_evidence"]["items"][0]["routing_integration"][
        "electrical"
    ]["maximum_voltage_drop_percent"] = 0.001
    rejected = CrossDomainRoutingEvaluator().allocate(
        invalid_drop, invalid_promotion, invalid_interfaces
    )
    assert rejected["status"] == "rejected"
    assert rejected["transaction_status"] == "rolled_back"
    assert rejected["selected_config"] == invalid_drop

    invalid_bend, invalid_promotion, invalid_interfaces = fixture()
    invalid_bend["product_evidence"]["items"][0]["routing_integration"][
        "electrical"
    ]["routed_bend_radius_mm"] = 10.0
    assert CrossDomainRoutingEvaluator().allocate(
        invalid_bend, invalid_promotion, invalid_interfaces
    )["status"] == "rejected"

    invalid_topology, invalid_promotion, invalid_interfaces = fixture()
    del invalid_topology["product_evidence"]["items"][0]["routing_integration"][
        "electrical"
    ]["topology"]
    assert CrossDomainRoutingEvaluator().allocate(
        invalid_topology, invalid_promotion, invalid_interfaces
    )["status"] == "rejected"

    invalid_resistance, invalid_promotion, invalid_interfaces = fixture()
    invalid_resistance["product_evidence"]["items"][0]["routing_integration"][
        "thermal"
    ]["maximum_contact_resistance_k_w"] = 0.1
    assert CrossDomainRoutingEvaluator().allocate(
        invalid_resistance, invalid_promotion, invalid_interfaces
    )["status"] == "rejected"

    invalid_capacity, invalid_promotion, invalid_interfaces = fixture()
    next(
        item
        for item in invalid_promotion["approved_patches"]
        if item["attribute"] == "lane_rate"
    )["value"] = 500.0
    assert CrossDomainRoutingEvaluator().allocate(
        invalid_capacity, invalid_promotion, invalid_interfaces
    )["status"] == "rejected"

    missing_thermal, missing_promotion, missing_interfaces = fixture()
    missing_promotion["approved_patches"] = [
        item
        for item in missing_promotion["approved_patches"]
        if item["attribute"] != "contact_coefficient"
    ]
    assert CrossDomainRoutingEvaluator().allocate(
        missing_thermal, missing_promotion, missing_interfaces
    )["status"] == "rejected"

    propellant_profile = {
        "product_evidence": {
            "items": [
                {
                    "evidence_id": "EVID-PROP",
                    "routing_integration": {
                        "propellant": {
                            "mass_flow_attribute": "mass_flow",
                            "feed_pressure_attribute": "feed_pressure",
                            "minimum_feed_pressure_attribute": "minimum_pressure",
                            "fluid_density_attribute": "density",
                            "dynamic_viscosity_attribute": "viscosity",
                            "line_inner_diameter_attribute": "inner_diameter",
                            "line_outer_diameter_attribute": "outer_diameter",
                            "route_length_mm": 100000.0,
                            "minor_loss_coefficient": 20.0,
                            "minimum_bend_radius_mm": 10.0,
                            "routed_bend_radius_mm": 12.0,
                            "tube_material_density_kg_m3": 4430.0,
                            "topology": {
                                "route_id": "test_propellant",
                                "source_component": "propulsion_tank",
                                "target_component": "propulsion_valve_manifold",
                                "routing_strategy": "orthogonal_direct",
                                "maximum_support_spacing_mm": 250.0,
                                "connector_count": 2,
                                "connector_envelope_mm": [12.0, 12.0, 8.0],
                            },
                            "assumption_source_ids": ["TEST-PROP-ASSUMPTION"],
                        }
                    },
                }
            ]
        },
        "budgets": {"thermal": {}},
    }
    propellant_promotion = {
        "approved_patches": [
            patch("EVID-PROP", "mass_flow", 0.01),
            patch("EVID-PROP", "feed_pressure", 0.7),
            patch("EVID-PROP", "minimum_pressure", 0.6),
            patch("EVID-PROP", "density", 1000.0),
            patch("EVID-PROP", "viscosity", 0.001),
            patch("EVID-PROP", "inner_diameter", 1.0),
            patch("EVID-PROP", "outer_diameter", 2.0),
        ]
    }
    propellant_interfaces = {
        "interfaces": [
            {
                "evidence_id": "EVID-PROP",
                "target_component": "main_thruster_hardware_body",
                "aggregate_thermal_contact_area_mm2": 1000.0,
                "status": "pass",
            }
        ]
    }
    pressure_rejected = CrossDomainRoutingEvaluator().allocate(
        propellant_profile, propellant_promotion, propellant_interfaces
    )
    assert pressure_rejected["status"] == "rejected"
    assert pressure_rejected["propellant_routes"][0]["pressure_margin_pa"] < 0.0

    assert CrossDomainRoutingEvaluator().allocate({}, {}, {})["status"] == "not_applicable"
    hold_profile, hold_promotion, _ = fixture()
    assert CrossDomainRoutingEvaluator().allocate(
        hold_profile, hold_promotion, {}
    )["status"] == "hold"
    print("CROSS DOMAIN ROUTING TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
