import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.gates.product_evidence import ProductEvidenceEvaluator  # noqa: E402
from scripts.missions.run_large_earth_observation_stage_test import build_profile  # noqa: E402


def main() -> int:
    evaluator = ProductEvidenceEvaluator(ROOT)
    profile = build_profile()
    result = evaluator.evaluate(profile)

    assert result["item_count"] == 5
    assert result["method_evidence_complete"]
    assert result["release_gate_status"] in {"pass", "pass_with_gaps"}
    assert all(item["missing_attributes"] for item in result["items"])
    assert all(
        item["maturity"] not in {"interface_data_verified", "qualification_ready"}
        for item in result["items"]
    )
    candidate_item = next(
        item for item in result["items"] if item["relevant_candidates"]
    )
    candidate = candidate_item["relevant_candidates"][0]
    selected_profile = copy.deepcopy(profile)
    selected_profile["scenario"]["design_decisions"] = {
        f"product_candidate:{candidate_item['evidence_id']}": candidate[
            "candidate_id"
        ]
    }
    selected_result = evaluator.evaluate(selected_profile)
    selected_item = next(
        item
        for item in selected_result["items"]
        if item["evidence_id"] == candidate_item["evidence_id"]
    )
    assert selected_item["preferred_candidate"]["candidate_id"] == candidate[
        "candidate_id"
    ]
    assert selected_item["preferred_candidate_authority"] == (
        "user_evidence_priority"
    )
    assert selected_item["verified_attributes"] == {}
    assert selected_item["missing_attributes"]

    cdr_profile = copy.deepcopy(profile)
    cdr_profile["product_evidence"]["release_target"] = "cdr_release"
    cdr_profile["product_evidence"]["required_maturity"] = "qualification_ready"
    cdr_result = evaluator.evaluate(cdr_profile)
    assert cdr_result["release_gate_status"] == "blocked"

    not_applicable = evaluator.evaluate({})
    assert not_applicable["release_gate_status"] == "not_applicable"

    print("PRODUCT EVIDENCE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
