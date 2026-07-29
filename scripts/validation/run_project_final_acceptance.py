import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = ROOT / "doc/framework"
JSON_OUTPUT = FRAMEWORK / "project_final_acceptance.json"
MARKDOWN_OUTPUT = FRAMEWORK / "project_final_acceptance.md"


def release_root() -> Path:
    policy = yaml.safe_load(
        (ROOT / "configs/post_freeze_change_control.yaml").read_text(encoding="utf-8")
    )["change_control"]
    return (ROOT / policy["baseline_path"]).parent


def check(check_id: str, passed: bool, actual: Any, expected: Any) -> dict[str, Any]:
    return {
        "check_id": check_id,
        "status": "pass" if passed else "fail",
        "actual": actual,
        "expected": expected,
    }


def run(command: list[str]) -> dict[str, Any]:
    completed = subprocess.run(command, cwd=ROOT, check=False)
    return {"command": command, "return_code": completed.returncode}


def verify_checksums() -> bool:
    manifest = release_root() / "CHECKSUMS.sha256"
    for line in manifest.read_text(encoding="ascii").splitlines():
        expected, relative = line.split("  ", 1)
        actual = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
        if actual != expected:
            return False
    return True


def markdown(acceptance: dict[str, Any]) -> str:
    mission_rows = "\n".join(
        f"| {item['mission_id']} | `{item['status']}` | `{item['core_closure_ratio']}` | `{item['pdr_support_status']}` | `{item['cdr_readiness_status']}` |"
        for item in acceptance["missions"]
    )
    capability_rows = "\n".join(
        f"| `{item['capability_id']}` | `{item['status']}` |"
        for item in acceptance["promoted_capabilities"]
    )
    check_rows = "\n".join(
        f"| `{item['check_id']}` | `{item['status']}` |"
        for item in acceptance["checks"]
    )
    return f"""# Project Final Acceptance

- Status: `{acceptance['status']}`
- Accepted scope: `{acceptance['accepted_scope']}`
- Workflow version: `{acceptance['workflow_version']}`
- Frozen-interface drift: `{acceptance['post_freeze_drift_count']}`
- External/release-level closure actions: `{acceptance['external_closure_action_count']}`

## Mission Acceptance
| Mission | Status | Core Closure | PDR Support | CDR Readiness |
|---|---|---:|---|---|
{mission_rows}

## Promoted Reusable Capabilities
| Capability | Status |
|---|---|
{capability_rows}

## Acceptance Checks
| Check | Status |
|---|---|
{check_rows}

## Final Boundary

The autonomous design workflow is accepted as a converged, reproducible PDR-support system that generates traceable engineering state, reports, and CAD envelopes across Earth observation, lunar observation, and LEO communications. It is not accepted as an unattended CDR, manufacturing, qualification, regulatory, procurement, or flight-release authority. Those closures require the explicit external actions in `task_capability_closure_plan.md`.
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run final project acceptance checks.")
    parser.add_argument(
        "--full-validation",
        action="store_true",
        help="Run the cross-family matrix, quick regression suite, and encoding gate.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    validation_runs = []
    validation_runs.append(
        run([sys.executable, "scripts/validation/audit_self_evaluation_coverage.py"])
    )
    validation_runs.append(
        run([sys.executable, "scripts/validation/validate_sandbox_delivery.py"])
    )
    validation_runs.append(
        run([sys.executable, "scripts/release/generate_task_capability_closure_plan.py"])
    )
    validation_runs.append(run([sys.executable, "scripts/release/generate_convergence_release.py"]))
    validation_runs.append(run([sys.executable, "scripts/release/audit_post_freeze_changes.py"]))
    if args.full_validation:
        validation_runs.extend(
            [
                run(
                    [
                        sys.executable,
                        "scripts/release/run_cross_family_release_matrix.py",
                        "--refresh-stale",
                    ]
                ),
                run([sys.executable, "scripts/validation/run_tests.py", "quick"]),
                run([sys.executable, "scripts/validation/check_text_encoding.py"]),
            ]
        )

    matrix = json.loads((FRAMEWORK / "cross_family_release_matrix.json").read_text(encoding="utf-8"))
    release = json.loads(
        (release_root() / "reproducibility_audit.json").read_text(encoding="utf-8")
    )
    drift = json.loads((FRAMEWORK / "post_freeze_change_audit.json").read_text(encoding="utf-8"))
    closure = json.loads((FRAMEWORK / "task_capability_closure_plan.json").read_text(encoding="utf-8"))
    self_reviews = json.loads(
        (FRAMEWORK / "llm_self_evaluation_coverage.json").read_text(encoding="utf-8")
    )
    sandbox_delivery = json.loads(
        (FRAMEWORK / "sandbox_delivery_acceptance.json").read_text(encoding="utf-8")
    )
    capability = json.loads(
        (
            ROOT
            / "tasks/large_earth_observation_stage_test/outputs/state/capability_promotion_audit.json"
        ).read_text(encoding="utf-8")
    )
    checks = [
        check("validation_commands", all(item["return_code"] == 0 for item in validation_runs), validation_runs, "all return_code=0"),
        check("cross_family_matrix", matrix["status"] == "pass", matrix["status"], "pass"),
        check("release_reproducibility", release["status"] == "pass", release["status"], "pass"),
        check("post_freeze_drift", drift["drift_count"] == 0, drift["drift_count"], 0),
        check("capability_promotion", capability["status"] == "pass", capability["status"], "pass"),
        check("task_closure_plan", closure["status"] == "pass", closure["status"], "pass"),
        check(
            "formal_llm_self_evaluation_coverage",
            self_reviews["status"] == "pass"
            and self_reviews["completed_count"] == self_reviews["mission_count"],
            {
                "status": self_reviews["status"],
                "completed_count": self_reviews["completed_count"],
                "mission_count": self_reviews["mission_count"],
            },
            "pass with all formal missions complete",
        ),
        check(
            "offline_sandbox_delivery",
            sandbox_delivery["status"] == "pass"
            and sandbox_delivery["failed_check_count"] == 0,
            {
                "status": sandbox_delivery["status"],
                "failed_check_count": sandbox_delivery["failed_check_count"],
            },
            "pass with zero failed checks",
        ),
        check("release_checksums", verify_checksums(), "verified" if verify_checksums() else "mismatch", "verified"),
        check(
            "mission_core_closure",
            all(item["status"] == "pass" and item["core_closure_ratio"] == 1.0 for item in matrix["missions"]),
            [{"mission_id": item["mission_id"], "status": item["status"], "core_closure_ratio": item["core_closure_ratio"]} for item in matrix["missions"]],
            "all pass with core_closure_ratio=1.0",
        ),
    ]
    failed = [item for item in checks if item["status"] == "fail"]
    acceptance = {
        "status": "accepted_for_project_convergence" if not failed else "blocked",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "accepted_scope": "reproducible_multi_mission_autonomous_pdr_support",
        "workflow_version": release["workflow_version"],
        "full_validation_requested": args.full_validation,
        "validation_runs": validation_runs,
        "missions": matrix["missions"],
        "promoted_capabilities": capability["capabilities"],
        "post_freeze_drift_count": drift["drift_count"],
        "external_closure_action_count": closure["total_action_count"],
        "checks": checks,
        "failed_checks": failed,
        "non_claims": [
            "unattended_cdr_release",
            "manufacturing_release",
            "qualification_or_flight_release",
            "supplier_or_procurement_approval",
            "regulatory_or_spectrum_approval",
        ],
    }
    JSON_OUTPUT.write_text(json.dumps(acceptance, ensure_ascii=False, indent=2), encoding="utf-8")
    MARKDOWN_OUTPUT.write_text(markdown(acceptance), encoding="utf-8")
    print(json.dumps({"status": acceptance["status"], "check_count": len(checks), "failed_check_count": len(failed), "external_closure_action_count": closure["total_action_count"]}, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
