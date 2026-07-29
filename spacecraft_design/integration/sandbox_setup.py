import json
import shutil
import sys
from pathlib import Path
from typing import Any

from spacecraft_design.integration.providers import provider_environment_report


REQUEST_TEMPLATE = (
    "Design an Earth-observation spacecraft in a 550 km sun-synchronous orbit. "
    "The mission shall provide multispectral imaging with 5 m ground resolution "
    "for a two-year mission lifetime."
)


def read_user_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def read_user_json(path: Path) -> Any:
    return json.loads(read_user_text(path))


def initialize_sandbox(project_root: Path) -> dict[str, object]:
    project_root = project_root.resolve()
    template = project_root / ".env.example"
    environment = project_root / ".env"
    request_path = project_root / "requests" / "mission_request.txt"
    decision_path = project_root / "requests" / "design_decision.json"
    if not template.is_file():
        raise FileNotFoundError(f"Sandbox environment template is missing: {template}")
    created = []
    preserved = []
    if environment.exists():
        preserved.append(str(environment))
    else:
        shutil.copy2(template, environment)
        created.append(str(environment))
    if request_path.exists():
        preserved.append(str(request_path))
    else:
        request_path.parent.mkdir(parents=True, exist_ok=True)
        request_path.write_text(REQUEST_TEMPLATE + "\n", encoding="utf-8")
        created.append(str(request_path))
    if decision_path.exists():
        preserved.append(str(decision_path))
    else:
        decision_path.write_text("{}\n", encoding="utf-8")
        created.append(str(decision_path))
    return {
        "status": "initialized",
        "project_root": str(project_root),
        "created": created,
        "preserved": preserved,
        "next_steps": [
            "Replace placeholders in .env with local provider settings.",
            "Edit requests/mission_request.txt.",
            "Leave requests/design_decision.json empty for automatic selection.",
            "Run sandbox-validate before the first design.",
        ],
    }


def validate_sandbox(project_root: Path) -> dict[str, object]:
    project_root = project_root.resolve()
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
    provider_report = provider_environment_report()
    checks = [
        {
            "check_id": "python_3_11",
            "status": "pass" if python_version == "3.11" else "fail",
            "actual": python_version,
        },
        {
            "check_id": "environment_file",
            "status": "pass" if (project_root / ".env").is_file() else "fail",
            "actual": str(project_root / ".env"),
        },
        {
            "check_id": "request_file",
            "status": (
                "pass"
                if (project_root / "requests" / "mission_request.txt").is_file()
                else "fail"
            ),
            "actual": str(project_root / "requests" / "mission_request.txt"),
        },
        {
            "check_id": "decision_file",
            "status": (
                "pass"
                if (project_root / "requests" / "design_decision.json").is_file()
                else "fail"
            ),
            "actual": str(project_root / "requests" / "design_decision.json"),
        },
        {
            "check_id": "chat_provider",
            "status": (
                "pass" if provider_report["chat"]["status"] == "ready" else "fail"
            ),
            "actual": provider_report["chat"]["status"],
        },
        {
            "check_id": "embedding_provider",
            "status": (
                "pass"
                if provider_report["embedding"]["status"] == "ready"
                else "fail"
            ),
            "actual": provider_report["embedding"]["status"],
        },
    ]
    failed = [check for check in checks if check["status"] == "fail"]
    return {
        "status": "ready" if not failed else "configuration_required",
        "checks": checks,
        "providers": provider_report,
        "failed_checks": failed,
        "network_probe_performed": False,
    }
