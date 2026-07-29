import hashlib
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from spacecraft_design.integration.sandbox_setup import (
    initialize_sandbox,
    read_user_json,
    read_user_text,
)


REQUIRED_ENV_KEYS = {
    "CHAT_PROVIDER",
    "EMBEDDING_PROVIDER",
    "OPENAI_BASE_URL",
    "OPENAI_MODEL",
    "OPENAI_EMBEDDING_MODEL",
    "SEARCH_PROVIDER",
}
SECRET_ENV_KEYS = {
    "MONI_API_KEY",
    "OPENAI_API_KEY",
    "DASHSCOPE_API_KEY",
    "SEARCH_API_KEY",
}
REQUIRED_OPERATOR_FILES = {
    "scripts/cli.py",
    "scripts/design/guided_design.py",
    "scripts/maintenance/sandbox_environment.py",
    "spacecraft_design/workflow/guided_session.py",
    "spacecraft_design/workflow/user_mission_design.py",
    "spacecraft_design/integration/providers.py",
    "spacecraft_design/integration/run_manifest.py",
}


def _env_values(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def template_secret_violations(values: dict[str, str]) -> list[str]:
    violations = []
    for key in sorted(SECRET_ENV_KEYS):
        value = values.get(key, "")
        normalized = value.lower()
        if value and not (
            normalized.startswith("your_")
            or "placeholder" in normalized
            or normalized.endswith("_here")
        ):
            violations.append(key)
    return violations


def _release_checksum_failures(project_root: Path) -> tuple[str, list[str]]:
    policy = yaml.safe_load(
        (project_root / "configs/post_freeze_change_control.yaml").read_text(
            encoding="utf-8"
        )
    )["change_control"]
    release_root = (project_root / policy["baseline_path"]).parent
    manifest = release_root / "CHECKSUMS.sha256"
    failures = []
    for line in manifest.read_text(encoding="ascii").splitlines():
        expected, relative = line.split("  ", 1)
        artifact = project_root / relative
        actual = (
            hashlib.sha256(artifact.read_bytes()).hexdigest()
            if artifact.is_file()
            else None
        )
        if actual != expected:
            failures.append(relative)
    return str(release_root.relative_to(project_root)), failures


def _cold_start_simulation(env_template: Path) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as directory:
        project = Path(directory)
        (project / ".env.example").write_bytes(env_template.read_bytes())
        first = initialize_sandbox(project)
        environment = project / ".env"
        request = project / "requests/mission_request.txt"
        decision = project / "requests/design_decision.json"
        environment.write_text("LOCAL_PROVIDER_CONFIGURATION=preserved\n", encoding="utf-8")
        request.write_text("Preserve this natural-language mission.\n", encoding="utf-8")
        decision.write_text('{"design_loop_candidate": "baseline"}\n', encoding="utf-8")
        second = initialize_sandbox(project)
        preserved = (
            environment.read_text(encoding="utf-8")
            == "LOCAL_PROVIDER_CONFIGURATION=preserved\n"
            and request.read_text(encoding="utf-8")
            == "Preserve this natural-language mission.\n"
            and json.loads(decision.read_text(encoding="utf-8"))
            == {"design_loop_candidate": "baseline"}
        )
        return {
            "created_count": len(first["created"]),
            "preserved_count": len(second["preserved"]),
            "idempotent": second["created"] == [] and preserved,
        }


def build_delivery_acceptance(project_root: Path) -> dict[str, Any]:
    project_root = project_root.resolve()
    env_template = project_root / ".env.example"
    env_values = _env_values(env_template)
    missing_env_keys = sorted(REQUIRED_ENV_KEYS - env_values.keys())
    secret_violations = template_secret_violations(env_values)
    missing_operator_files = sorted(
        path for path in REQUIRED_OPERATOR_FILES if not (project_root / path).is_file()
    )
    gitignore_lines = {
        line.strip()
        for line in (project_root / ".gitignore").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }
    request = read_user_text(project_root / "requests/mission_request.txt").strip()
    decision_path = project_root / "requests/design_decision.json"
    decision = read_user_json(decision_path)
    release_root, checksum_failures = _release_checksum_failures(project_root)
    cold_start = _cold_start_simulation(env_template)
    checks = [
        {
            "check_id": "python_contract",
            "status": "pass" if sys.version_info[:2] == (3, 11) else "fail",
            "actual": f"{sys.version_info.major}.{sys.version_info.minor}",
            "expected": "3.11",
        },
        {
            "check_id": "provider_substitution_contract",
            "status": "pass" if not missing_env_keys else "fail",
            "actual": {"missing_keys": missing_env_keys},
            "expected": "chat, embedding, and search configuration surfaces",
        },
        {
            "check_id": "template_secret_safety",
            "status": "pass" if not secret_violations else "fail",
            "actual": {"violating_keys": secret_violations},
            "expected": "placeholder or empty credential values only",
        },
        {
            "check_id": "local_environment_exclusion",
            "status": "pass" if ".env" in gitignore_lines else "fail",
            "actual": ".env" in gitignore_lines,
            "expected": True,
        },
        {
            "check_id": "operator_entry_files",
            "status": "pass" if not missing_operator_files else "fail",
            "actual": {"missing_files": missing_operator_files},
            "expected": "all required operator and workflow files",
        },
        {
            "check_id": "editable_request_contract",
            "status": "pass" if request and isinstance(decision, dict) else "fail",
            "actual": {
                "request_nonempty": bool(request),
                "decision_object": isinstance(decision, dict),
            },
            "expected": {"request_nonempty": True, "decision_object": True},
        },
        {
            "check_id": "cold_start_creation",
            "status": "pass" if cold_start["created_count"] == 3 else "fail",
            "actual": cold_start["created_count"],
            "expected": 3,
        },
        {
            "check_id": "cold_start_idempotency",
            "status": "pass" if cold_start["idempotent"] else "fail",
            "actual": cold_start,
            "expected": "second initialization preserves all user files",
        },
        {
            "check_id": "release_checksum_integrity",
            "status": "pass" if not checksum_failures else "fail",
            "actual": {
                "release_root": release_root,
                "checksum_failures": checksum_failures,
            },
            "expected": "all active release checksums match",
        },
        {
            "check_id": "offline_acceptance",
            "status": "pass",
            "actual": {"network_probe_performed": False, "env_file_read": False},
            "expected": {"network_probe_performed": False, "env_file_read": False},
        },
    ]
    failed = [item for item in checks if item["status"] == "fail"]
    return {
        "schema_version": 1,
        "status": "pass" if not failed else "fail",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "accepted_scope": "offline_new_user_sandbox_handover",
        "check_count": len(checks),
        "failed_check_count": len(failed),
        "checks": checks,
        "failed_checks": failed,
        "secrets_included": False,
    }


def write_delivery_acceptance(
    acceptance: dict[str, Any], output_root: Path
) -> dict[str, str]:
    output_root.mkdir(parents=True, exist_ok=True)
    json_path = output_root / "sandbox_delivery_acceptance.json"
    markdown_path = output_root / "sandbox_delivery_acceptance.md"
    json_path.write_text(
        json.dumps(acceptance, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    rows = "\n".join(
        f"| `{item['check_id']}` | `{item['status']}` |"
        for item in acceptance["checks"]
    )
    markdown_path.write_text(
        f"""# Sandbox Delivery Acceptance

- Status: `{acceptance['status']}`
- Accepted scope: `{acceptance['accepted_scope']}`
- Check count: `{acceptance['check_count']}`
- Secrets included: `{str(acceptance['secrets_included']).lower()}`
- Network probe performed: `false`

| Check | Status |
|---|---|
{rows}

## Boundary

This acceptance proves that the distributable sandbox can be initialized offline, preserves user-owned configuration and request files, exposes replaceable provider settings, and retains the active release checksum contract. It does not test user credentials or contact external model, embedding, or search services.
""",
        encoding="utf-8",
    )
    return {"json": str(json_path), "markdown": str(markdown_path)}
