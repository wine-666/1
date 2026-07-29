import copy
import math
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.product_assembly_integration import ProductAssemblyIntegrationEvaluator  # noqa: E402


def mission() -> dict:
    return {
        "product_evidence": {
            "items": [
                {
                    "evidence_id": "EVID-PROP",
                    "domain": "propulsion",
                    "assembly_integration": {
                        "quantity": {
                            "mode": "path",
                            "path": "budgets.propulsion.thruster_count",
                        },
                        "active_quantity": {"mode": "installed"},
                        "compatibility_checks": [
                            {
                                "attribute": "nominal_thrust_n",
                                "state_path": "budgets.propulsion.unit_thrust_n",
                                "tolerance": 1.0e-9,
                            }
                        ],
                        "aggregates": {
                            "installed_mass_kg": {
                                "attribute": "thruster_mass_kg",
                                "quantity": "installed",
                            },
                            "installed_thrust_n": {
                                "attribute": "nominal_thrust_n",
                                "quantity": "installed",
                            },
                        },
                    },
                },
                {
                    "evidence_id": "EVID-BAT",
                    "domain": "battery",
                    "assembly_integration": {
                        "quantity": {
                            "mode": "ceil_ratio",
                            "numerator_path": "budgets.power.battery_capacity_wh",
                            "denominator_attribute": "usable_energy_wh",
                            "spare_units": 1,
                        },
                        "active_quantity": {"mode": "installed"},
                        "aggregates": {
                            "installed_mass_kg": {
                                "attribute": "mass_kg",
                                "quantity": "installed",
                            },
                            "installed_energy_wh": {
                                "attribute": "usable_energy_wh",
                                "quantity": "installed",
                            },
                        },
                    },
                },
            ]
        },
        "budgets": {
            "propulsion": {"thruster_count": 4, "unit_thrust_n": 0.5},
            "power": {"battery_capacity_wh": 400.0},
        },
    }


def patch(evidence_id: str, attribute: str, value: float) -> dict:
    return {
        "evidence_id": evidence_id,
        "attribute": attribute,
        "value": value,
        "source_id": "DATASHEET-1",
        "candidate_id": f"{evidence_id}-candidate",
        "path": f"product_interfaces.{evidence_id}.{attribute}",
    }


def promotion() -> dict:
    return {
        "approved_patches": [
            patch("EVID-PROP", "nominal_thrust_n", 0.5),
            patch("EVID-PROP", "thruster_mass_kg", 1.2),
            patch("EVID-BAT", "usable_energy_wh", 150.0),
            patch("EVID-BAT", "mass_kg", 5.0),
        ]
    }


def main() -> int:
    evaluator = ProductAssemblyIntegrationEvaluator()
    baseline = mission()
    result = evaluator.integrate(baseline, promotion())
    assert result["status"] == "applied"
    assert result["transaction_status"] == (
        "committed_pending_budget_and_physics_verification"
    )
    assemblies = {item["evidence_id"]: item for item in result["assemblies"]}
    propulsion = assemblies["EVID-PROP"]
    assert propulsion["installed_quantity"] == 4
    assert math.isclose(propulsion["aggregate_attributes"]["installed_mass_kg"], 4.8)
    assert propulsion["aggregate_attributes"]["installed_thrust_n"] == 2.0
    battery = assemblies["EVID-BAT"]
    assert battery["installed_quantity"] == 4
    assert battery["aggregate_attributes"]["installed_mass_kg"] == 20.0
    assert battery["aggregate_attributes"]["installed_energy_wh"] == 600.0
    assert "product_assemblies" not in baseline
    assert result["selected_config"]["product_assemblies"]["battery"][
        "installed_quantity"
    ] == 4

    mismatch_profile = mission()
    mismatch_profile["budgets"]["propulsion"]["unit_thrust_n"] = 1.0
    mismatch = evaluator.integrate(mismatch_profile, promotion())
    assert mismatch["status"] == "rejected"
    assert mismatch["transaction_status"] == "rolled_back"
    assert mismatch["selected_config"] == mismatch_profile

    missing_rule_profile = mission()
    del missing_rule_profile["product_evidence"]["items"][0]["assembly_integration"]
    missing_rule = evaluator.integrate(missing_rule_profile, promotion())
    assert missing_rule["status"] == "rejected"

    hold = evaluator.integrate(mission(), {"approved_patches": []})
    assert hold["status"] == "hold"
    assert hold["transaction_status"] == "noop"
    assert evaluator.integrate({}, {})["status"] == "not_applicable"
    print("PRODUCT ASSEMBLY INTEGRATION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
