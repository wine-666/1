import json
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.design_review import (  # noqa: E402
    DesignReviewAgent,
    write_design_review,
)


class FakeReviewProvider:
    provider_id = "fake_review"
    model = "fake-review-model"

    def complete_json(
        self,
        *,
        system_prompt: str,
        user_payload: dict[str, Any],
        instruction: str = "",
    ) -> dict[str, Any]:
        assert "authoritative" in system_prompt
        assert "design_state" in user_payload
        return {
            "summary": "The preliminary design closes deterministic gates.",
            "maturity_assessment": "PDR support with external evidence gaps.",
            "scores": {"physics": 95, "evidence": 70, "invalid": 120},
            "findings": [
                {
                    "finding_id": "REV-001",
                    "category": "physics",
                    "severity": "low",
                    "statement": "Physics gate passed.",
                    "evidence_paths": ["physics.status"],
                    "recommendation": "Preserve deterministic verification.",
                },
                {
                    "finding_id": "REV-003",
                    "category": "traceability",
                    "severity": "major",
                    "statement": "Indexed evidence is accepted when it exists.",
                    "evidence_paths": ["requirements_traceability.records[0].status"],
                    "recommendation": "Close the remaining records.",
                },
                {
                    "finding_id": "REV-002",
                    "category": "supplier",
                    "severity": "high",
                    "statement": "Unsupported supplier claim.",
                    "evidence_paths": ["invented.supplier.qualification"],
                    "recommendation": "Obtain real evidence.",
                },
            ],
            "recommended_actions": ["Close external evidence gaps."],
            "limitations": "No manufacturing authority.",
        }


def main() -> int:
    state = {
        "mission": {"mission_name": "test"},
        "physics": {"status": "pass"},
        "verification": {"status": "pass"},
        "requirements_traceability": {"records": [{"status": "verified"}]},
        "convergence_assessment": {"pdr_support_status": "pass_with_gaps"},
    }
    review = DesignReviewAgent(FakeReviewProvider()).evaluate(state)
    assert review["status"] == "completed_with_unsupported_findings"
    assert review["authority"] == "advisory_only"
    assert review["deterministic_gates_remain_authoritative"] is True
    assert len(review["supported_findings"]) == 2
    assert len(review["unsupported_findings"]) == 1
    assert review["scores"]["invalid"] == 100.0
    assert review["supported_findings"][1]["severity"] == "high"
    assert review["limitations"] == ["No manufacturing authority."]
    assert review["unsupported_findings"][0]["missing_evidence_paths"] == [
        "invented.supplier.qualification"
    ]

    with tempfile.TemporaryDirectory() as directory:
        paths = write_design_review(review, Path(directory), render_pdf=False)
        payload = json.loads(Path(paths["json"]).read_text(encoding="utf-8"))
        markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
        assert payload["model"] == "fake-review-model"
        assert "Rejected Unsupported Findings" in markdown
        assert "advisory_only" in markdown
        assert paths["pdf"] is None
        assert paths["pdf_status"]["status"] == "not_requested"

    print("DESIGN REVIEW TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
