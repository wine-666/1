import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.gates.evidence_parameter_promotion import EvidenceParameterPromotionEvaluator  # noqa: E402


def profile() -> dict:
    return {
        "product_evidence": {
            "release_target": "pdr_support",
            "items": [
                {
                    "evidence_id": "EVID-TEST-001",
                    "domain": "test_product",
                    "required_attributes": ["mass_kg", "power_w"],
                    "verified_attributes": {},
                    "design_bindings": {
                        "mass_kg": {
                            "path": "product_interfaces.test_product.mass_kg",
                            "unit": "kg",
                        },
                        "power_w": {
                            "path": "product_interfaces.test_product.power_w",
                            "unit": "W",
                        },
                    },
                }
            ],
        }
    }


def evidence_state() -> dict:
    return {
        "items": [
            {
                "evidence_id": "EVID-TEST-001",
                "maturity": "official_source_identified",
            }
        ]
    }


def main() -> int:
    evaluator = EvidenceParameterPromotionEvaluator()

    hold = evaluator.evaluate(profile(), evidence_state())
    assert hold["release_gate_status"] == "pass_with_gaps"
    assert hold["approved_patch_count"] == 0
    assert hold["items"][0]["status"] == "hold"

    web_profile = profile()
    web_item = web_profile["product_evidence"]["items"][0]
    web_item["selected_candidate"] = {"candidate_id": "web_candidate"}
    web_item["verified_attributes"] = {
        "mass_kg": {
            "value": 5.0,
            "unit": "kg",
            "source_id": "WEB-1",
            "source_priority": "P4",
        },
        "power_w": {
            "value": 20.0,
            "unit": "W",
            "source_id": "WEB-1",
            "source_priority": "P4",
        },
    }
    web_result = evaluator.evaluate(web_profile, evidence_state())
    assert web_result["approved_patch_count"] == 0
    assert web_result["items"][0]["status"] == "rejected"
    assert all(
        finding["reason"] == "source_priority_not_promotable"
        for finding in web_result["items"][0]["rejected_attributes"]
    )

    cdr_profile = copy.deepcopy(web_profile)
    cdr_profile["product_evidence"]["release_target"] = "cdr_release"
    assert evaluator.evaluate(cdr_profile, evidence_state())["release_gate_status"] == "blocked"

    datasheet_profile = profile()
    datasheet_item = datasheet_profile["product_evidence"]["items"][0]
    datasheet_item["selected_candidate"] = {"candidate_id": "qualified_candidate"}
    datasheet_item["verified_attributes"] = {
        "mass_kg": {
            "value": 4.5,
            "unit": "kg",
            "source_id": "DATASHEET-1",
            "source_priority": "P3",
        },
        "power_w": {
            "value": 18.0,
            "unit": "W",
            "source_id": "DATASHEET-1",
            "source_priority": "P3",
        },
    }
    approved = evaluator.evaluate(datasheet_profile, evidence_state())
    assert approved["release_gate_status"] == "pass"
    assert approved["approved_patch_count"] == 2
    assert all(
        patch["path"].startswith("product_interfaces.test_product.")
        for patch in approved["approved_patches"]
    )

    assert evaluator.evaluate({}, {})["release_gate_status"] == "not_applicable"
    print("EVIDENCE PARAMETER PROMOTION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
