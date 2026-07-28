import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
MATRIX_PATH = ROOT / "doc/framework/cross_family_release_matrix.json"
JSON_OUTPUT = ROOT / "doc/framework/task_capability_closure_plan.json"
MARKDOWN_OUTPUT = ROOT / "doc/framework/task_capability_closure_plan.md"


def classify(text: str) -> tuple[str, str]:
    lowered = text.lower()
    if any(token in lowered for token in ("licens", "spectrum", "regulat", "interference coordination")):
        return "regulatory_evidence", "mission_owner_and_regulatory_specialist"
    if any(token in lowered for token in ("rain", "gateway", "ground", "network availability", "handover", "coverage")):
        return "mission_analysis", "communications_and_operations_team"
    if any(token in lowered for token in ("qualification", "test", "shock", "random vibration", "acoustic")):
        return "qualification_evidence", "supplier_and_test_team"
    if any(token in lowered for token in ("cad", "manufactur", "tolerance", "fastener", "connector", "routing")):
        return "detailed_engineering", "mechanical_and_integration_team"
    if any(token in lowered for token in ("supplier", "vendor", "datasheet", "product", "terminal", "gnss", "sdr", "payload")):
        return "supplier_evidence", "procurement_and_subsystem_specialist"
    if any(token in lowered for token in ("uncertainty", "correlation", "robustness")):
        return "model_correlation", "analysis_and_test_team"
    return "engineering_evidence", "responsible_subsystem_specialist"


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")[:60]


def action(
    mission_id: str,
    source_id: str,
    statement: str,
    source_type: str,
    priority: str,
) -> dict[str, Any]:
    category, owner = classify(statement)
    return {
        "action_id": f"{mission_id}:{source_type}:{slug(source_id)}",
        "mission_id": mission_id,
        "source_type": source_type,
        "source_id": source_id,
        "priority": priority,
        "category": category,
        "responsible_role": owner,
        "statement": statement,
        "required_input": (
            "Traceable external document, analysis result, drawing, model, or test record "
            "that directly resolves the stated gap."
        ),
        "acceptance_rule": (
            "Evidence must identify source, revision, applicability, verified parameters, "
            "uncertainty or tolerance, and the workflow gate/state that it closes."
        ),
        "automation_boundary": (
            "The workflow may ingest, compare, propagate, and verify supplied evidence; "
            "it must not fabricate supplier, regulatory, manufacturing, or test approval."
        ),
        "status": "external_or_release_level_input_required",
    }


def mission_plan(matrix_item: dict[str, Any]) -> dict[str, Any]:
    state_path = Path(matrix_item["state_path"])
    state = json.loads(state_path.read_text(encoding="utf-8"))
    convergence = state.get("convergence_assessment", {})
    open_items = state.get("task_open_item_closure", {}).get("open_items", [])
    actions = []
    for item in open_items:
        actions.append(
            action(
                matrix_item["mission_id"],
                item["open_item_id"],
                item["statement"],
                "declared_open_item",
                "high",
            )
        )
    for blocker in convergence.get("cdr_blockers", []):
        blocker_id = blocker["blocker_id"]
        if blocker_id == "mission_contract_open_items":
            continue
        statement = json.dumps(blocker, ensure_ascii=False, sort_keys=True)
        actions.append(
            action(
                matrix_item["mission_id"],
                blocker_id,
                statement,
                "cdr_blocker",
                "medium",
            )
        )
    evidence = state.get("product_evidence", {})
    for item in evidence.get("items", []):
        missing = item.get("missing_attributes", [])
        if not missing:
            continue
        statement = (
            f"{item.get('domain')} candidate lacks verified attributes: "
            + ", ".join(missing)
        )
        actions.append(
            action(
                matrix_item["mission_id"],
                item.get("evidence_id", item.get("domain", "product_evidence")),
                statement,
                "product_parameter_gap",
                "high",
            )
        )
    unique_actions = {item["action_id"]: item for item in actions}
    ordered = sorted(
        unique_actions.values(),
        key=lambda item: ({"high": 0, "medium": 1, "low": 2}[item["priority"]], item["action_id"]),
    )
    return {
        "mission_id": matrix_item["mission_id"],
        "scenario_id": matrix_item["scenario_id"],
        "workflow_status": matrix_item["status"],
        "pdr_support_status": matrix_item["pdr_support_status"],
        "cdr_readiness_status": matrix_item["cdr_readiness_status"],
        "core_closure_ratio": matrix_item["core_closure_ratio"],
        "action_count": len(ordered),
        "actions": ordered,
    }


def markdown(plan: dict[str, Any]) -> str:
    sections = []
    for mission in plan["missions"]:
        rows = "\n".join(
            f"| `{item['priority']}` | `{item['category']}` | {item['statement']} | `{item['responsible_role']}` |"
            for item in mission["actions"]
        ) or "| - | - | No external closure actions identified. | - |"
        sections.append(
            f"""## {mission['mission_id']}

- Workflow: `{mission['workflow_status']}`
- PDR support: `{mission['pdr_support_status']}`
- CDR readiness: `{mission['cdr_readiness_status']}`
- Closure actions: `{mission['action_count']}`

| Priority | Category | Required Closure | Responsible Role |
|---|---|---|---|
{rows}
"""
        )
    return f"""# Task Capability and Evidence Closure Plan

- Status: `{plan['status']}`
- Project workflow scope: `{plan['project_workflow_scope']}`
- Total external/release-level actions: `{plan['total_action_count']}`

The reusable autonomous workflow and PDR-support path are converged. The actions below define evidence needed to deepen individual missions without allowing AI-generated text to impersonate supplier, regulatory, manufacturing, qualification, or test authority.

{''.join(sections)}
"""


def main() -> int:
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    missions = [mission_plan(item) for item in matrix["missions"]]
    total_actions = sum(item["action_count"] for item in missions)
    plan = {
        "status": "pass" if matrix.get("status") == "pass" else "fail",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project_workflow_scope": "converged_pdr_support_with_explicit_cdr_boundaries",
        "total_action_count": total_actions,
        "missions": missions,
        "policy": {
            "no_fabricated_closure": True,
            "physical_and_verification_gates_immutable": True,
            "task_evidence_can_be_ingested_without_common_workflow_change": True,
        },
    }
    JSON_OUTPUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    MARKDOWN_OUTPUT.write_text(markdown(plan), encoding="utf-8")
    print(json.dumps({"status": plan["status"], "mission_count": len(missions), "total_action_count": total_actions}, indent=2))
    return 0 if plan["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
