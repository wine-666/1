import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.gates.mission_design_contract import TaskOpenItemClosureEvaluator  # noqa: E402


def main() -> int:
    mission_config = {
        "design_contract": {
            "open_item_closure": [
                {
                    "open_item_id": "OPEN-STATE-001",
                    "method": "state_conditions",
                    "conditions": [
                        {
                            "path": "propulsion_architecture.selected_architecture.architecture_family",
                            "allowed": ["chemical_monopropellant_cluster"],
                        }
                    ],
                },
                {
                    "open_item_id": "OPEN-EVIDENCE-001",
                    "method": "product_evidence",
                    "minimum_maturity": "candidate_discovered",
                    "required_domains": ["battery_module"],
                },
            ]
        }
    }
    state = {
        "mission_design_contract": {
            "open_items": [
                {"open_item_id": "OPEN-STATE-001", "statement": "conditional option"},
                {"open_item_id": "OPEN-EVIDENCE-001", "statement": "battery evidence"},
                {"open_item_id": "OPEN-UNCONFIGURED-001", "statement": "must remain open"},
            ]
        },
        "propulsion_architecture": {
            "selected_architecture": {
                "architecture_family": "chemical_monopropellant_cluster"
            }
        },
        "product_evidence": {
            "items": [
                {
                    "domain": "battery_module",
                    "status": "pass",
                    "maturity": "official_source_identified",
                }
            ]
        },
    }
    result = TaskOpenItemClosureEvaluator().evaluate(mission_config, state)
    assert result["status"] == "pass"
    assert result["declared_item_count"] == 3
    assert result["closed_item_count"] == 2
    assert result["open_item_count"] == 1
    assert result["open_items"][0]["open_item_id"] == "OPEN-UNCONFIGURED-001"
    assert result["open_items"][0]["closure_reason"] == "no_explicit_closure_contract"

    state["product_evidence"]["items"][0]["status"] = "fail"
    failed_evidence = TaskOpenItemClosureEvaluator().evaluate(mission_config, state)
    assert failed_evidence["closed_item_count"] == 1
    assert failed_evidence["open_item_count"] == 2
    print("TASK OPEN ITEM CLOSURE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
