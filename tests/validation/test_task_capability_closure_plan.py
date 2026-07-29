import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    completed = subprocess.run(
        [sys.executable, "scripts/release/generate_task_capability_closure_plan.py"],
        cwd=ROOT,
        check=False,
    )
    assert completed.returncode == 0
    plan = json.loads(
        (ROOT / "doc/framework/task_capability_closure_plan.json").read_text(
            encoding="utf-8"
        )
    )
    assert plan["status"] == "pass"
    assert len(plan["missions"]) == 3
    assert plan["total_action_count"] > 0
    communications = next(
        item for item in plan["missions"] if item["mission_id"] == "leo_communications"
    )
    assert communications["action_count"] >= 4
    assert all(
        item["status"] == "external_or_release_level_input_required"
        for mission in plan["missions"]
        for item in mission["actions"]
    )
    print("TASK CAPABILITY CLOSURE PLAN TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
