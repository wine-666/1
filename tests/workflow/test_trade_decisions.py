import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.workflow.trade_decisions import (  # noqa: E402
    apply_design_loop_decision,
    write_trade_decision_artifacts,
)


def candidate(candidate_id: str, converged: bool, score: float) -> dict:
    return {
        "candidate_id": candidate_id,
        "candidate_proposal": {
            "rationale": f"Rationale for {candidate_id}",
            "origin": "test",
            "architecture": {"id": candidate_id},
        },
        "converged": converged,
        "final_config": {"mission": {"mission_name": candidate_id}},
        "robustness": {"robust": converged},
        "score": score,
        "score_breakdown": {"test": score},
    }


def main() -> int:
    result = {
        "candidates": [
            candidate("baseline", True, 10.0),
            candidate("lower_mass", True, 12.0),
            candidate("invalid", False, 1.0),
        ],
        "selected_candidate": "baseline",
        "selected_config": {"mission": {"mission_name": "baseline"}},
        "selected_architecture": {"id": "baseline"},
        "selected_score": 10.0,
    }
    automatic = apply_design_loop_decision(result, {"scenario": {}})
    assert automatic["trade_decision"]["status"] == "selection_available"
    assert automatic["trade_decision"]["eligible_candidate_ids"] == [
        "baseline",
        "lower_mass",
    ]

    selected = apply_design_loop_decision(
        result,
        {
            "scenario": {
                "design_decisions": {"design_loop_candidate": "lower_mass"}
            }
        },
    )
    assert selected["selected_candidate"] == "lower_mass"
    assert selected["selected_config"]["mission"]["mission_name"] == "lower_mass"
    assert selected["trade_decision"]["selection_authority"] == "user"

    try:
        apply_design_loop_decision(
            result,
            {
                "scenario": {
                    "design_decisions": {"design_loop_candidate": "invalid"}
                }
            },
        )
    except ValueError as error:
        assert "did not pass design rules" in str(error)
    else:
        raise AssertionError("Non-converged user candidate was accepted")

    with tempfile.TemporaryDirectory() as directory:
        paths = write_trade_decision_artifacts(
            {"design_loop": selected},
            Path(directory),
        )
        assert paths is not None
        payload = json.loads(Path(paths["json"]).read_text(encoding="utf-8"))
        assert payload["schema_version"] == 1
        assert payload["decisions"][0]["selected_candidate"] == "lower_mass"
        assert Path(paths["markdown"]).is_file()

    print("TRADE DECISION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
