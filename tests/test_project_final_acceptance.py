import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    completed = subprocess.run(
        [sys.executable, "scripts/validation/run_project_final_acceptance.py"],
        cwd=ROOT,
        check=False,
    )
    assert completed.returncode == 0
    result = json.loads(
        (ROOT / "doc/framework/project_final_acceptance.json").read_text(
            encoding="utf-8"
        )
    )
    assert result["status"] == "accepted_for_project_convergence"
    assert len(result["missions"]) == 3
    assert len(result["promoted_capabilities"]) == 7
    assert result["post_freeze_drift_count"] == 0
    assert result["external_closure_action_count"] > 0
    assert "unattended_cdr_release" in result["non_claims"]
    print("PROJECT FINAL ACCEPTANCE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
