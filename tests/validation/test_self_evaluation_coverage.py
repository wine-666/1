import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(ROOT / "scripts/validation/audit_self_evaluation_coverage.py"),
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    audit = json.loads(
        (ROOT / "doc/framework/llm_self_evaluation_coverage.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["status"] == "pass"
    assert audit["mission_count"] == 3
    assert audit["completed_count"] == 3
    assert audit["missing_count"] == 0
    for mission in audit["missions"]:
        assert mission["llm_self_evaluation_complete"] is True
        assert str(mission["llm_review_status"]).startswith("completed")
        for artifact in mission["artifacts"].values():
            assert artifact["exists"] is True
            assert artifact["size_bytes"] > 0
            assert len(artifact["sha256"]) == 64
    print("SELF-EVALUATION COVERAGE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
