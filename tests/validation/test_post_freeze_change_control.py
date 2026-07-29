import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    completed = subprocess.run(
        [sys.executable, "scripts/release/audit_post_freeze_changes.py"],
        cwd=ROOT,
        check=False,
    )
    assert completed.returncode == 0
    audit = json.loads(
        (ROOT / "doc/framework/post_freeze_change_audit.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["status"] == "pass"
    assert audit["drift_count"] == 0
    assert audit["frozen_file_count"] >= 20
    print("POST-FREEZE CHANGE CONTROL TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
