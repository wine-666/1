import json
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.gates.capability_promotion import CapabilityPromotionEvaluator  # noqa: E402


TASK_ROOT = ROOT / "tasks" / "large_earth_observation_stage_test"
STATE_ROOT = TASK_ROOT / "outputs" / "state"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def matrix_markdown(
    contract: dict[str, Any], traceability: dict[str, Any]
) -> str:
    records = {
        item["requirement_id"]: item for item in traceability.get("records", [])
    }
    rows = []
    for requirement in contract.get("hard_requirements", []):
        requirement_id = requirement["requirement_id"]
        record = records.get(requirement_id, {})
        paths = "<br>".join(
            f"`{path}`" for path in requirement.get("mapped_paths", [])
        ) or "none"
        rules = "<br>".join(
            f"`{rule}`" for rule in requirement.get("verification_rules", [])
        ) or "none"
        failed_rules = [
            result["rule_id"]
            for result in record.get("verification_results", [])
            if result.get("status") != "pass"
        ]
        gap = ", ".join(failed_rules) or "no rule-level gap"
        statement = str(requirement.get("statement", "")).replace("|", "\\|")
        rows.append(
            f"| {requirement_id} | {requirement.get('category')} | {statement} | "
            f"{paths} | {rules} | {record.get('status', 'missing')} | {gap} |"
        )
    objectives = "\n".join(
        f"- {item['objective_id']}: {item['objective']}"
        for item in contract.get("soft_objectives", [])
    ) or "- none"
    open_items = "\n".join(
        f"- {item['open_item_id']}: {item['statement']}"
        for item in contract.get("open_items", [])
    ) or "- none"
    evidence_gaps = "\n".join(
        f"- {item}" for item in traceability.get("gaps", [])
    ) or "- none"
    return f"""# Engineering Requirements Verification Matrix

## Baseline
- Mission contract: `{contract.get('status')}`
- Hard requirements: `{contract.get('hard_requirement_count', 0)}`
- Traceable requirements: `{traceability.get('traceable_count', 0)}`
- Verified requirements: `{traceability.get('verified_count', 0)}`
- Traceability coverage: `{traceability.get('traceability_coverage', 0.0):.0%}`
- Verification coverage: `{traceability.get('verification_coverage', 0.0):.0%}`

## Verification Matrix
| Requirement ID | Category | Statement | Configuration Paths | Rules | Status | Gap |
|---|---|---|---|---|---|---|
{chr(10).join(rows)}

## Soft Objectives
{objectives}

## Traceability Gaps
{evidence_gaps}

## Engineering Open Items
{open_items}

## Interpretation
- A verified rule-level model is not equivalent to qualified hardware or flight certification.
- Task-specific dimensions and selections remain in task profiles and outputs.
- Only parameterized, physics-gated, cross-mission-audited capabilities enter the common core.
"""


def framework_markdown(audit: dict[str, Any], workflow_version: str) -> str:
    capability_rows = "\n".join(
        f"| `{item['capability_id']}` | `{item['status']}` | "
        f"`{item['module']}` | `{item['agent']}` | "
        f"{len(item.get('reference_missions', []))} |"
        for item in audit.get("capabilities", [])
    )
    return f"""# Dual-Track Autonomous Spacecraft Design Development

## Development Tracks
1. **Reusable workflow track** maintains mission contracts, capability routing, multi-Agent state exchange, conservation gates, verification, evidence policy, and report publication without embedding task constants.
2. **Engineering mission track** uses the large Earth-observation, lunar 12U, and LEO communications missions to expose repeatable model, evidence, interface, and release gaps.

## Bidirectional Feedback
- The reusable track supplies consistent inputs, negotiation state, physical vetoes, traceability, and release gates.
- Engineering missions supply reproducible failures, parameterized model candidates, coupled data, and verification evidence.
- Only reusable methods may be promoted; task dimensions, products, and results remain isolated in task profiles and outputs.

## Capability Promotion Gate
- The source module exists and declares parameterized inputs.
- Physical gates and explicit non-applicable behavior are documented.
- At least two mission families provide reference profiles, and every profile exists.
- The Agent is registered and integrated into the workflow.
- Common source contains no forbidden task directory or task identifier.

Policy version: `{audit.get('policy_version')}`. Overall status: `{audit.get('status')}`.

| Capability | Status | Module | Agent | Reference Missions |
|---|---|---|---|---:|
{capability_rows}

## Long-Term Isolation Baseline
- **Large Earth observation:** validates a hundred-kilogram-class platform, optical payload, high-rate data, power, propulsion, antenna, deployment, and structural coupling.
- **Lunar 12U:** validates a small platform, lunar central body, deep-space communication, and compact geometry without large-platform parameter leakage.
- **LEO communications:** validates communications-led capability composition without forcing optical-observation or lunar mission behavior.

## Current Baseline
- Reusable workflow version: `{workflow_version}`.
- Core workflow closure: complete for the formal PDR-support baseline.
- Formal Earth-observation release: `pass_with_gaps` for PDR support; CDR remains blocked.
- CAD maturity: interface-aware detailed envelope, not manufacturing release.
- Ground segment and reflector deployment support PDR analytical screening but retain explicit CDR blockers.

## Remaining Convergence Work
1. Run full end-to-end workflows for all three mission families under one release matrix.
2. Promote verified supplier parameters through the evidence gate instead of using provisional assumptions.
3. Close or formally defer manufacturing CAD, contact FEM, tolerance, routing, and maintainability scope.
4. Freeze schemas, Agent dependencies, verification semantics, and versioned delivery structure.

## Planned Final Cycles
- **Cycle 1:** capability-promotion expansion and documentation reconstruction.
- **Cycle 2:** complete three-family workflow regression and defect closure.
- **Cycle 3:** release freeze, reproducibility audit, and convergence package.
- **Buffer cycle:** used only if cross-family regression reveals a material defect.
"""


def product_evidence_markdown(
    evidence: dict[str, Any],
    parameter_promotion: dict[str, Any],
    assembly_integration: dict[str, Any],
    interface_budget: dict[str, Any],
) -> str:
    rows = []
    for item in evidence.get("items", []):
        missing = ", ".join(item.get("missing_attributes", [])) or "none"
        rows.append(
            f"| {item.get('evidence_id')} | {item.get('domain')} | "
            f"`{item.get('maturity')}` | {item.get('official_candidate_count', 0)} | "
            f"{missing} |"
        )
    return f"""# Product Evidence Maturity Report

## Release Decision
- Release target: `{evidence.get('release_target')}`
- Evidence gate: `{evidence.get('release_gate_status')}`
- Candidate coverage: `{evidence.get('candidate_coverage', 0.0):.0%}`
- Parameter-promotion gate: `{parameter_promotion.get('release_gate_status')}`
- Approved parameter patches: `{parameter_promotion.get('approved_patch_count', 0)}`
- Assembly transaction: `{assembly_integration.get('transaction_status')}`
- Interface-budget transaction: `{interface_budget.get('transaction_status')}`

| Evidence ID | Domain | Maturity | Official Candidates | Missing Attributes |
|---|---|---|---:|---|
{chr(10).join(rows)}

## Policy Boundary
- Web and model results discover and compare candidates; they do not directly become engineering parameters.
- Product values require traceable source priority, complete required attributes, and unit consistency.
- Approved values first enter the isolated `product_interfaces` namespace and still require downstream physical reverification.
- `pass_with_gaps` supports PDR work only and cannot be represented as CDR, procurement, qualification, or manufacturing release.
"""


def main() -> int:
    workflow_version = str(
        yaml.safe_load((ROOT / "configs/workflow.yaml").read_text(encoding="utf-8"))[
            "workflow"
        ]["version"]
    )
    contract = load_json(STATE_ROOT / "mission_design_contract.json")
    traceability = load_json(STATE_ROOT / "requirements_traceability.json")
    product_evidence = load_json(STATE_ROOT / "product_evidence.json")
    parameter_promotion = load_json(
        STATE_ROOT / "evidence_parameter_promotion.json"
    )
    assembly_integration = load_json(
        STATE_ROOT / "product_assembly_integration.json"
    )
    interface_budget = load_json(STATE_ROOT / "product_interface_budget.json")
    audit = CapabilityPromotionEvaluator(
        ROOT, ROOT / "configs" / "capability_promotion.yaml"
    ).evaluate()

    audit_path = STATE_ROOT / "capability_promotion_audit.json"
    audit_path.write_text(
        json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    matrix_path = (
        TASK_ROOT / "docs" / "engineering_requirements_verification_matrix_zh.md"
    )
    matrix_path.write_text(
        matrix_markdown(contract, traceability), encoding="utf-8"
    )
    framework_path = ROOT / "doc" / "framework" / "dual_track_development.md"
    framework_path.write_text(
        framework_markdown(audit, workflow_version), encoding="utf-8"
    )
    evidence_report_path = TASK_ROOT / "docs" / "product_evidence_maturity_zh.md"
    evidence_report_path.write_text(
        product_evidence_markdown(
            product_evidence,
            parameter_promotion,
            assembly_integration,
            interface_budget,
        ),
        encoding="utf-8",
    )

    print(
        json.dumps(
            {
                "status": audit["status"],
                "capability_count": len(audit["capabilities"]),
                "matrix_path": str(matrix_path),
                "audit_path": str(audit_path),
                "framework_path": str(framework_path),
                "product_evidence_report_path": str(evidence_report_path),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if audit["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
