import argparse
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "configs" / "release_freeze.yaml"


def release_output_root(freeze: dict[str, Any]) -> Path:
    version = str(freeze["workflow_version"])
    return ROOT / "doc" / "framework" / f"convergence_release_v{version}"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check(check_id: str, passed: bool, actual: Any, expected: Any) -> dict[str, Any]:
    return {
        "check_id": check_id,
        "status": "pass" if passed else "fail",
        "actual": actual,
        "expected": expected,
    }


def frozen_interfaces(freeze: dict[str, Any]) -> list[dict[str, Any]]:
    records = freeze.get("frozen_interfaces")
    if records is not None:
        normalized = []
        seen_ids = set()
        seen_paths = set()
        for record in records:
            interface_id = record["id"]
            path = record["path"]
            if interface_id in seen_ids:
                raise ValueError(f"duplicate frozen interface id: {interface_id}")
            if path in seen_paths:
                raise ValueError(f"duplicate frozen interface path: {path}")
            seen_ids.add(interface_id)
            seen_paths.add(path)
            normalized.append(
                {
                    "interface_id": interface_id,
                    "path": path,
                    "legacy_paths": list(record.get("legacy_paths", [])),
                }
            )
        return normalized
    return [
        {"interface_id": path, "path": path, "legacy_paths": []}
        for path in freeze.get("frozen_interface_files", [])
    ]


def workflow_audit() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    workflow = yaml.safe_load((ROOT / "configs" / "workflow.yaml").read_text(encoding="utf-8"))
    agents = yaml.safe_load((ROOT / "configs" / "agents.yaml").read_text(encoding="utf-8"))
    steps = workflow["steps"]
    step_ids = [step["id"] for step in steps]
    registered_agents = set(agents["agents"])
    seen = set()
    dependency_errors = []
    unregistered_agents = []
    for step in steps:
        for dependency in step.get("depends_on", []):
            if dependency not in seen:
                dependency_errors.append({"step": step["id"], "dependency": dependency})
        if step["agent"] not in registered_agents:
            unregistered_agents.append({"step": step["id"], "agent": step["agent"]})
        seen.add(step["output_key"])
    checks = [
        check("workflow_step_ids_unique", len(step_ids) == len(set(step_ids)), step_ids, "all_unique"),
        check("workflow_dependencies_ordered", not dependency_errors, dependency_errors, []),
        check("workflow_agents_registered", not unregistered_agents, unregistered_agents, []),
    ]
    return checks, {"step_count": len(steps), "registered_agent_count": len(registered_agents)}


def mission_audit(matrix: dict[str, Any], required_state_keys: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    checks = []
    records = []
    for mission in matrix["missions"]:
        state_path = Path(mission["state_path"])
        report_path = Path(mission["report_path"])
        cad_path = Path(mission["cad_path"])
        task_root = state_path.parents[2]
        review_json_path = task_root / "outputs/state/llm_self_evaluation.json"
        review_markdown_path = task_root / "docs/llm_self_evaluation.md"
        review_pdf_path = task_root / "docs/llm_self_evaluation.pdf"
        state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
        missing_keys = [key for key in required_state_keys if key not in state]
        fingerprint = state.get("engineering_simulation", {}).get("backend_registry", {}).get(
            "external_tool_fingerprints", {}
        )
        mission_checks = [
            check("matrix_release_status", mission["status"] == "pass", mission["status"], "pass"),
            check("state_exists", state_path.is_file(), str(state_path), "existing file"),
            check("report_exists", report_path.is_file(), str(report_path), "existing file"),
            check("cad_exists", cad_path.is_file(), str(cad_path), "existing file"),
            check(
                "llm_self_evaluation_json_exists",
                review_json_path.is_file(),
                str(review_json_path),
                "existing file",
            ),
            check(
                "llm_self_evaluation_markdown_exists",
                review_markdown_path.is_file(),
                str(review_markdown_path),
                "existing file",
            ),
            check(
                "llm_self_evaluation_pdf_exists",
                review_pdf_path.is_file(),
                str(review_pdf_path),
                "existing file",
            ),
            check("required_state_keys", not missing_keys, missing_keys, []),
            check(
                "external_tool_fingerprint_recorded",
                bool(fingerprint.get("inventory_fingerprint")),
                fingerprint.get("inventory_fingerprint"),
                "non-empty SHA-256 fingerprint",
            ),
        ]
        checks.extend(
            {**item, "mission_id": mission["mission_id"]} for item in mission_checks
        )
        records.append(
            {
                "mission_id": mission["mission_id"],
                "scenario_id": mission["scenario_id"],
                "state_path": str(state_path),
                "state_sha256": sha256(state_path) if state_path.is_file() else None,
                "report_path": str(report_path),
                "report_sha256": sha256(report_path) if report_path.is_file() else None,
                "cad_path": str(cad_path),
                "cad_sha256": sha256(cad_path) if cad_path.is_file() else None,
                "llm_self_evaluation_json_path": str(review_json_path),
                "llm_self_evaluation_json_sha256": (
                    sha256(review_json_path) if review_json_path.is_file() else None
                ),
                "llm_self_evaluation_markdown_path": str(review_markdown_path),
                "llm_self_evaluation_markdown_sha256": (
                    sha256(review_markdown_path)
                    if review_markdown_path.is_file()
                    else None
                ),
                "llm_self_evaluation_pdf_path": str(review_pdf_path),
                "llm_self_evaluation_pdf_sha256": (
                    sha256(review_pdf_path) if review_pdf_path.is_file() else None
                ),
                "external_tool_inventory_fingerprint": fingerprint.get("inventory_fingerprint"),
                "external_tool_result_fingerprint": fingerprint.get("active_result_fingerprint"),
            }
        )
    return checks, records


def markdown(audit: dict[str, Any]) -> str:
    check_rows = "\n".join(
        f"| {item.get('mission_id', 'release')} | `{item['check_id']}` | `{item['status']}` |"
        for item in audit["checks"]
    )
    mission_rows = "\n".join(
        f"| {item['mission_id']} | `{item['state_sha256']}` | `{item['report_sha256']}` | `{item['cad_sha256']}` | `{item['llm_self_evaluation_pdf_sha256']}` |"
        for item in audit["mission_artifacts"]
    )
    return f"""# Convergence Release Reproducibility Audit

- Status: `{audit['status']}`
- Workflow version: `{audit['workflow_version']}`
- Freeze contract: `{audit['freeze_contract_version']}`
- Python: `{audit['environment']['python_version']}`
- Platform: `{audit['environment']['platform']}`

## Release Checks
| Scope | Check | Status |
|---|---|---|
{check_rows}

## Mission Artifact Fingerprints
| Mission | State SHA-256 | Report SHA-256 | CAD SHA-256 | LLM Self-Evaluation PDF SHA-256 |
|---|---|---|---|---|
{mission_rows}

## Release Meaning
This package freezes software interfaces, configuration semantics, mission artifact fingerprints, and external-tool provenance for reproducibility. It supports a converged PDR workflow baseline; it does not convert explicit CDR blockers into manufacturing or flight release evidence.
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate the convergence release reproducibility package."
    )
    parser.add_argument(
        "--rebaseline",
        action="store_true",
        help="Deliberately replace the immutable schema-freeze hash baseline.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    freeze = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))["release"]
    output_root = release_output_root(freeze)
    baseline_path = output_root / "schema_freeze_baseline.json"
    matrix_path = ROOT / freeze["release_matrix"]
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    checks = [
        check("required_python", platform.python_version().startswith(freeze["required_python"] + "."), platform.python_version(), freeze["required_python"]),
        check("release_matrix_status", matrix.get("status") == "pass", matrix.get("status"), "pass"),
        check(
            "required_missions",
            {item["mission_id"] for item in matrix["missions"]} == set(freeze["required_missions"]),
            sorted(item["mission_id"] for item in matrix["missions"]),
            sorted(freeze["required_missions"]),
        ),
    ]
    workflow_checks, workflow_summary = workflow_audit()
    checks.extend(workflow_checks)
    mission_checks, mission_records = mission_audit(matrix, freeze["required_state_keys"])
    checks.extend(mission_checks)
    frozen_files = []
    for interface in frozen_interfaces(freeze):
        relative_path = interface["path"]
        path = ROOT / relative_path
        checks.append(
            check(
                f"frozen_interface:{interface['interface_id']}",
                path.is_file(),
                str(path),
                "existing file",
            )
        )
        if path.is_file():
            frozen_files.append(
                {
                    "interface_id": interface["interface_id"],
                    "path": relative_path,
                    "legacy_paths": interface["legacy_paths"],
                    "sha256": sha256(path),
                    "size_bytes": path.stat().st_size,
                }
            )
    failed = [item for item in checks if item["status"] == "fail"]
    audit = {
        "status": "pass" if not failed else "fail",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "workflow_version": freeze["workflow_version"],
        "freeze_contract_version": freeze["freeze_contract_version"],
        "capability_promotion_policy_version": freeze["capability_promotion_policy_version"],
        "environment": {"python_executable": sys.executable, "python_version": platform.python_version(), "platform": platform.platform()},
        "workflow": workflow_summary,
        "frozen_interface_files": frozen_files,
        "mission_artifacts": mission_records,
        "checks": checks,
        "failed_checks": failed,
    }
    output_root.mkdir(parents=True, exist_ok=True)
    json_path = output_root / "reproducibility_audit.json"
    markdown_path = output_root / "README.md"
    json_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown_path.write_text(markdown(audit), encoding="utf-8")
    if args.rebaseline:
        baseline_path.write_text(
            json.dumps(
                {
                    "freeze_contract_version": freeze["freeze_contract_version"],
                    "workflow_version": freeze["workflow_version"],
                    "initialized_at": audit["generated_at"],
                    "frozen_interface_files": frozen_files,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    if not baseline_path.is_file():
        raise FileNotFoundError(
            f"Release baseline does not exist: {baseline_path}. "
            "Run with --rebaseline only after approved validation."
        )
    checksum_targets = [
        CONFIG_PATH,
        matrix_path,
        json_path,
        markdown_path,
        baseline_path,
    ]
    checksum_targets.extend(ROOT / item["path"] for item in frozen_files)
    checksums = "\n".join(
        f"{sha256(path)}  {path.relative_to(ROOT).as_posix()}" for path in checksum_targets
    )
    (output_root / "CHECKSUMS.sha256").write_text(checksums + "\n", encoding="ascii")
    print(json.dumps({"status": audit["status"], "output_root": str(output_root), "check_count": len(checks), "failed_check_count": len(failed)}, indent=2))
    return 0 if audit["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
