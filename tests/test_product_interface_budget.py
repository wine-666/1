import copy
import math
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.product_interface_budget import ProductInterfaceBudgetReconciler  # noqa: E402


def mission() -> dict:
    return {
        "product_evidence": {
            "release_target": "pdr_support",
            "budget_reconciliation_allowed_target_prefixes": [
                "budgets.mass.subsystems_kg.",
                "budgets.power.",
            ],
            "items": [
                {
                    "evidence_id": "EVID-TEST-001",
                    "budget_reconciliation": [
                        {
                            "attribute": "mass_kg",
                            "target_path": "budgets.mass.subsystems_kg.payload",
                            "mode": "minimum",
                            "factor": 1.2,
                        },
                        {
                            "attribute": "power_w",
                            "target_path": "budgets.power.payload_power_w",
                            "mode": "minimum",
                            "factor": 1.1,
                        },
                    ],
                }
            ],
        },
        "budgets": {
            "mass": {
                "system_limit_kg": None,
                "subsystems_kg": {"payload": 10.0, "structure": 5.0},
            },
            "power": {"payload_power_w": 100.0},
        },
    }


def promotion() -> dict:
    return {
        "approved_patches": [
            {
                "path": "product_interfaces.test.mass_kg",
                "value": 12.0,
                "unit": "kg",
                "source_id": "DATASHEET-1",
                "source_priority": "P3",
                "candidate_id": "candidate-1",
                "evidence_id": "EVID-TEST-001",
                "attribute": "mass_kg",
            },
            {
                "path": "product_interfaces.test.power_w",
                "value": 80.0,
                "unit": "W",
                "source_id": "DATASHEET-1",
                "source_priority": "P3",
                "candidate_id": "candidate-1",
                "evidence_id": "EVID-TEST-001",
                "attribute": "power_w",
            },
        ]
    }


def main() -> int:
    reconciler = ProductInterfaceBudgetReconciler()
    baseline = mission()
    result = reconciler.reconcile(baseline, promotion())
    selected = result["selected_config"]
    assert result["status"] == "applied"
    assert result["transaction_status"] == "committed_pending_downstream_verification"
    assert selected["product_interfaces"]["test"]["mass_kg"] == 12.0
    assert math.isclose(
        selected["budgets"]["mass"]["subsystems_kg"]["payload"],
        14.4,
    )
    assert selected["budgets"]["power"]["payload_power_w"] == 100.0
    assert baseline["budgets"]["mass"]["subsystems_kg"]["payload"] == 10.0
    assert "product_interfaces" not in baseline

    assembly_profile = mission()
    assembly_profile["product_evidence"]["items"][0]["budget_reconciliation"] = [
        {
            "assembly_attribute": "installed_mass_kg",
            "target_path": "budgets.mass.subsystems_kg.payload",
            "mode": "minimum",
            "factor": 1.2,
        }
    ]
    assembly_state = {
        "assemblies": [
            {
                "evidence_id": "EVID-TEST-001",
                "status": "pass",
                "aggregate_attributes": {"installed_mass_kg": 12.0},
                "source_ids": ["DATASHEET-1"],
            }
        ]
    }
    assembly_result = reconciler.reconcile(
        assembly_profile,
        promotion(),
        assembly_state,
    )
    assert assembly_result["status"] == "applied"
    assert math.isclose(
        assembly_result["selected_config"]["budgets"]["mass"]["subsystems_kg"][
            "payload"
        ],
        14.4,
    )

    constrained = mission()
    constrained["budgets"]["mass"]["system_limit_kg"] = 18.0
    rejected = reconciler.reconcile(constrained, promotion())
    assert rejected["status"] == "rejected"
    assert rejected["transaction_status"] == "rolled_back"
    assert "product_interfaces" not in rejected["selected_config"]
    assert rejected["selected_config"] == constrained

    invalid = mission()
    invalid["product_evidence"]["items"][0]["budget_reconciliation"][0][
        "target_path"
    ] = "scenario.required_delta_v_m_s"
    invalid_result = reconciler.reconcile(invalid, promotion())
    assert invalid_result["transaction_status"] == "rolled_back"

    hold = reconciler.reconcile(mission(), {"approved_patches": []})
    assert hold["status"] == "hold"
    assert hold["release_gate_status"] == "pass_with_gaps"

    assert reconciler.reconcile({}, {})["status"] == "not_applicable"
    print("PRODUCT INTERFACE BUDGET TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
