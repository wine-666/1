import json
from pathlib import Path
from typing import Any

import yaml

from spacecraft_design.agents.multi_agent import WorkflowRunner
from spacecraft_design.agents.design_review import DesignReviewAgent, write_design_review
from spacecraft_design.workflow.requirements_engine import MissionRequirementCompiler
from spacecraft_design.integration.settings import PROJECT_ROOT
from spacecraft_design.workflow.trade_decisions import write_trade_decision_artifacts
from spacecraft_design.integration.run_manifest import write_run_manifest


def compile_and_run_mission(
    requirement_text: str,
    incremental: bool = False,
    design_decisions: dict[str, Any] | None = None,
    llm_review: bool = False,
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
    if design_decisions:
        profile["scenario"]["design_decisions"] = design_decisions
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
    runner = WorkflowRunner(profile)
    report = runner.run(incremental=incremental)
    trade_paths = write_trade_decision_artifacts(runner.context.state, output_root)
    review_paths = None
    review_status = "not_requested"
    if llm_review:
        review = DesignReviewAgent().evaluate(runner.context.state)
        review_paths = write_design_review(review, output_root)
        review_status = review["status"]
    model_path = PROJECT_ROOT / profile["mission"]["model_file_name"]
    state_path = output_root / "outputs" / "state" / "design_state.json"
    report_path = output_root / "docs" / "latest_multi_agent_report.md"
    execution_mode = "incremental" if incremental else "full"
    manifest_path = write_run_manifest(
        output_root=output_root,
        request_id=compilation["request_id"],
        execution_mode=execution_mode,
        artifacts={
            "compiled_profile": profile_path,
            "requirements_compilation": compilation_path,
            "design_state": state_path,
            "design_report": report_path,
            "cad_model": model_path,
            "trade_decision": (trade_paths or {}).get("json"),
            "llm_self_evaluation_json": (review_paths or {}).get("json"),
            "llm_self_evaluation_markdown": (review_paths or {}).get("markdown"),
            "llm_self_evaluation_pdf": (review_paths or {}).get("pdf"),
        },
    )
    return {
        "status": "completed",
        "request_id": compilation["request_id"],
        "profile_path": str(profile_path),
        "compilation_path": str(compilation_path),
        "report_path": str(report_path),
        "state_path": str(state_path),
        "traceability_path": str(
            output_root / "outputs" / "state" / "requirements_traceability.json"
        ),
        "model_path": str(model_path),
        "gaps": compilation["gaps"],
        "execution_mode": execution_mode,
        "trade_decision_paths": trade_paths,
        "llm_review_status": review_status,
        "llm_review_paths": review_paths,
        "run_manifest_path": manifest_path,
        "report": report,
    }
