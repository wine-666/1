import json
from pathlib import Path
from typing import Any

import yaml

from spacecraft_design.agents.multi_agent import WorkflowRunner
from spacecraft_design.workflow.requirements_engine import MissionRequirementCompiler
from spacecraft_design.integration.settings import PROJECT_ROOT


def compile_and_run_mission(
    requirement_text: str,
    incremental: bool = False,
) -> dict[str, Any]:
    compilation = MissionRequirementCompiler().compile(requirement_text)
    if compilation["conflicts"]:
        return {
            "status": "blocked",
            "request_id": compilation["request_id"],
            "conflicts": compilation["conflicts"],
            "gaps": compilation["gaps"],
        }
    profile = compilation["profile"]
    output_root = PROJECT_ROOT / profile["scenario"]["output_root"]
    input_dir = output_root / "inputs"
    input_dir.mkdir(parents=True, exist_ok=True)
    profile_path = input_dir / "compiled_mission_profile.yaml"
    profile_path.write_text(
        yaml.safe_dump(profile, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    compilation_path = input_dir / "requirements_compilation.json"
    compilation_path.write_text(
        json.dumps(
            {key: value for key, value in compilation.items() if key != "profile"},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    report = WorkflowRunner(profile).run(incremental=incremental)
    return {
        "status": "completed",
        "request_id": compilation["request_id"],
        "profile_path": str(profile_path),
        "compilation_path": str(compilation_path),
        "report_path": str(output_root / "docs" / "latest_multi_agent_report.md"),
        "state_path": str(output_root / "outputs" / "state" / "design_state.json"),
        "traceability_path": str(
            output_root / "outputs" / "state" / "requirements_traceability.json"
        ),
        "model_path": str(PROJECT_ROOT / profile["mission"]["model_file_name"]),
        "gaps": compilation["gaps"],
        "execution_mode": "incremental" if incremental else "full",
        "report": report,
    }
