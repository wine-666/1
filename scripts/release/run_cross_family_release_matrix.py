import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.agents.multi_agent import WorkflowRunner  # noqa: E402
from scripts.missions.run_large_earth_observation_stage_test import (  # noqa: E402
    build_profile as build_large_earth_profile,
)
from scripts.missions.run_lunar_12u_stage_test import (  # noqa: E402
    build_profile as build_lunar_12u_profile,
)


OUTPUT_ROOT = ROOT / "doc" / "framework"
JSON_OUTPUT = OUTPUT_ROOT / "cross_family_release_matrix.json"
MARKDOWN_OUTPUT = OUTPUT_ROOT / "cross_family_release_matrix.md"


MISSION_CONTRACTS: dict[str, dict[str, Any]] = {
    "large_earth_observation": {
        "profile_factory": build_large_earth_profile,
        "expected_family": "earth_observation",
        "expected_body": "earth",
        "expected_platform_class": "hundred_kg_high_resolution_eo_platform",
        "expected_antenna_status": "applied",
        "expected_ground_status": "pass",
        "expected_deployment_status": "pass",
    },
    "lunar_12u_observation": {
        "profile_factory": build_lunar_12u_profile,
        "expected_family": "planetary_observation",
        "expected_body": "moon",
        "expected_platform_class": "constrained_12u_lunar_observer",
        "expected_antenna_status": "not_applicable",
        "expected_ground_status": "not_applicable",
        "expected_deployment_status": "not_applicable",
    },
    "leo_communications": {
        "profile_factory": lambda: load_mission_profile(
            ROOT / "tasks" / "leo_communications_demo" / "inputs" / "mission_profile.yaml"
        ),
        "expected_family": "leo_communications",
        "expected_body": "earth",
        "expected_platform_class": "unconstrained_volume_smallsat",
        "expected_antenna_status": "not_applicable",
        "expected_ground_status": "not_applicable",
        "expected_deployment_status": "not_applicable",
    },
}


def check(
    check_id: str, passed: bool, actual: Any, expected: Any
) -> dict[str, Any]:
    return {
        "check_id": check_id,
        "status": "pass" if passed else "fail",
        "actual": actual,
        "expected": expected,
    }


def evaluate_mission(
    mission_id: str,
    contract: dict[str, Any],
    profile: dict[str, Any],
    state: dict[str, Any],
) -> dict[str, Any]:
    scenario = profile["scenario"]
    platform = profile.get("platform", {})
    route = state.get("capability_route", {})
    convergence = state.get("convergence_assessment", {})
    checks = [
        check(
            "mission_family_isolation",
            route.get("mission_family") == contract["expected_family"],
            route.get("mission_family"),
            contract["expected_family"],
        ),
        check(
            "central_body_isolation",
            route.get("central_body") == contract["expected_body"],
            route.get("central_body"),
            contract["expected_body"],
        ),
        check(
            "platform_class_isolation",
            platform.get("class") == contract["expected_platform_class"],
            platform.get("class"),
            contract["expected_platform_class"],
        ),
        check(
            "mission_design_contract",
            state.get("mission_design_contract", {}).get("status") == "pass",
            state.get("mission_design_contract", {}).get("status"),
            "pass",
        ),
        check(
            "physics_closure",
            state.get("physics", {}).get("status") == "pass",
            state.get("physics", {}).get("status"),
            "pass",
        ),
        check(
            "engineering_simulation",
            state.get("engineering_simulation", {}).get("status") == "pass",
            state.get("engineering_simulation", {}).get("status"),
            "pass",
        ),
        check(
            "final_verification",
            state.get("verification", {}).get("status") == "pass",
            state.get("verification", {}).get("status"),
            "pass",
        ),
        check(
            "workflow_convergence",
            convergence.get("status") == "convergence_ready",
            convergence.get("status"),
            "convergence_ready",
        ),
        check(
            "pdr_support",
            convergence.get("pdr_support_status") in {"pass", "pass_with_gaps"},
            convergence.get("pdr_support_status"),
            ["pass", "pass_with_gaps"],
        ),
        check(
            "telecom_antenna_isolation",
            state.get("telecom_antenna", {}).get("status")
            == contract["expected_antenna_status"],
            state.get("telecom_antenna", {}).get("status"),
            contract["expected_antenna_status"],
        ),
        check(
            "ground_segment_isolation",
            state.get("ground_segment_evidence", {}).get("status")
            == contract["expected_ground_status"],
            state.get("ground_segment_evidence", {}).get("status"),
            contract["expected_ground_status"],
        ),
        check(
            "antenna_deployment_isolation",
            state.get("telecom_antenna_deployment", {}).get("status")
            == contract["expected_deployment_status"],
            state.get("telecom_antenna_deployment", {}).get("status"),
            contract["expected_deployment_status"],
        ),
    ]
    failed_checks = [item for item in checks if item["status"] == "fail"]
    output_root = ROOT / scenario["output_root"]
    return {
        "mission_id": mission_id,
        "status": "pass" if not failed_checks else "fail",
        "scenario_id": scenario["id"],
        "mission_family": route.get("mission_family"),
        "central_body": route.get("central_body"),
        "platform_class": platform.get("class"),
        "output_root": str(output_root),
        "state_path": str(output_root / "outputs" / "state" / "design_state.json"),
        "report_path": str(output_root / "docs" / "latest_multi_agent_report.md"),
        "cad_path": state.get("structure", {}).get("model_file"),
        "core_closure_ratio": convergence.get("core_closure_ratio"),
        "pdr_support_status": convergence.get("pdr_support_status"),
        "cdr_readiness_status": convergence.get("cdr_readiness_status"),
        "open_item_count": state.get("task_open_item_closure", {}).get(
            "open_item_count"
        ),
        "checks": checks,
        "failed_checks": failed_checks,
    }


def run_mission(
    mission_id: str,
    contract: dict[str, Any],
    *,
    use_existing: bool,
    refresh_stale: bool,
) -> dict[str, Any]:
    profile_factory: Callable[[], dict[str, Any]] = contract["profile_factory"]
    profile = profile_factory()
    output_root = ROOT / profile["scenario"]["output_root"]
    state_path = output_root / "outputs" / "state" / "design_state.json"
    existing_result = None
    if state_path.is_file():
        existing_state = json.loads(state_path.read_text(encoding="utf-8"))
        existing_result = evaluate_mission(
            mission_id, contract, profile, existing_state
        )
    if use_existing:
        if not state_path.is_file():
            raise FileNotFoundError(f"missing existing mission state: {state_path}")
        existing_result["execution_source"] = "existing_state"
        return existing_result
    if refresh_stale and existing_result and existing_result["status"] == "pass":
        existing_result["execution_source"] = "reused_passing_state"
        return existing_result

    runner = WorkflowRunner(profile)
    execution_error = None
    try:
        runner.run()
    except Exception as exc:
        execution_error = str(exc)
        diagnostic_path = (
            output_root
            / "outputs"
            / "state"
            / "cross_family_diagnostic_state.json"
        )
        diagnostic_path.parent.mkdir(parents=True, exist_ok=True)
        diagnostic_path.write_text(
            json.dumps(runner.context.state, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    result = evaluate_mission(mission_id, contract, profile, runner.context.state)
    result["execution_source"] = "full_rerun"
    result["execution_error"] = execution_error
    result["diagnostic_state_path"] = (
        str(
            output_root
            / "outputs"
            / "state"
            / "cross_family_diagnostic_state.json"
        )
        if execution_error
        else None
    )
    if execution_error:
        result["status"] = "fail"
    return result


def cross_mission_checks(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    output_roots = [item["output_root"] for item in results]
    scenario_ids = [item["scenario_id"] for item in results]
    platform_classes = [item["platform_class"] for item in results]
    state_paths = [item["state_path"] for item in results]
    return [
        check(
            "unique_scenario_ids",
            len(set(scenario_ids)) == len(scenario_ids),
            scenario_ids,
            "all_unique",
        ),
        check(
            "unique_output_roots",
            len(set(output_roots)) == len(output_roots),
            output_roots,
            "all_unique",
        ),
        check(
            "unique_state_paths",
            len(set(state_paths)) == len(state_paths),
            state_paths,
            "all_unique",
        ),
        check(
            "distinct_platform_classes",
            len(set(platform_classes)) == len(platform_classes),
            platform_classes,
            "all_unique",
        ),
    ]


def markdown(matrix: dict[str, Any]) -> str:
    mission_rows = "\n".join(
        f"| {item['mission_id']} | {item['mission_family']} | {item['central_body']} | "
        f"{item['platform_class']} | `{item['status']}` | "
        f"`{item['pdr_support_status']}` | `{item['cdr_readiness_status']}` | "
        f"{item['open_item_count']} |"
        for item in matrix["missions"]
    )
    failed_lines = []
    for item in matrix["missions"]:
        for failed in item["failed_checks"]:
            failed_lines.append(
                f"- {item['mission_id']}/{failed['check_id']}: "
                f"actual={failed['actual']}, expected={failed['expected']}"
            )
    for failed in matrix["failed_cross_mission_checks"]:
        failed_lines.append(
            f"- cross_mission/{failed['check_id']}: "
            f"actual={failed['actual']}, expected={failed['expected']}"
        )
    failures = "\n".join(failed_lines) or "- none"
    return f"""# Cross-Family End-to-End Release Matrix

- Generated at: `{matrix['generated_at']}`
- Workflow version: `{matrix['workflow_version']}`
- Execution mode: `{matrix['execution_mode']}`
- Overall status: `{matrix['status']}`

| Mission | Family | Body | Platform Class | Status | PDR | CDR | Open Items |
|---|---|---|---|---|---|---|---:|
{mission_rows}

## Cross-Mission Isolation
{chr(10).join(f"- {item['check_id']}: `{item['status']}`" for item in matrix['cross_mission_checks'])}

## Failures
{failures}

## Interpretation
- `pass_with_gaps` supports PDR workflow use but does not imply CDR or manufacturing release.
- Mission-specific parameters and outputs remain isolated even when common Agents are shared.
- A failure in any mission or isolation check blocks the cross-family release matrix.
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run and audit the three-family end-to-end release matrix."
    )
    parser.add_argument(
        "--use-existing",
        action="store_true",
        help="Audit existing state files without rerunning workflows.",
    )
    parser.add_argument(
        "--refresh-stale",
        action="store_true",
        help="Reuse passing current states and rerun only missions that fail the release matrix.",
    )
    parser.add_argument(
        "--mission",
        action="append",
        choices=tuple(MISSION_CONTRACTS),
        help="Run only the selected mission contract; repeat for multiple missions.",
    )
    args = parser.parse_args()
    selected_contracts = {
        mission_id: contract
        for mission_id, contract in MISSION_CONTRACTS.items()
        if not args.mission or mission_id in set(args.mission)
    }
    results = [
        run_mission(
            mission_id,
            contract,
            use_existing=args.use_existing,
            refresh_stale=args.refresh_stale,
        )
        for mission_id, contract in selected_contracts.items()
    ]
    isolation_checks = cross_mission_checks(results)
    failed_isolation = [
        item for item in isolation_checks if item["status"] == "fail"
    ]
    status = (
        "pass"
        if all(item["status"] == "pass" for item in results)
        and not failed_isolation
        else "fail"
    )
    workflow_version = yaml.safe_load(
        (ROOT / "configs" / "workflow.yaml").read_text(encoding="utf-8")
    )["workflow"]["version"]
    matrix = {
        "status": status,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "workflow_version": workflow_version,
        "execution_mode": (
            "existing_state_audit"
            if args.use_existing
            else "refresh_stale"
            if args.refresh_stale
            else "full_rerun"
        ),
        "missions": results,
        "cross_mission_checks": isolation_checks,
        "failed_cross_mission_checks": failed_isolation,
    }
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    JSON_OUTPUT.write_text(
        json.dumps(matrix, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    MARKDOWN_OUTPUT.write_text(markdown(matrix), encoding="utf-8")
    print(json.dumps(matrix, ensure_ascii=False, indent=2))
    return 0 if status == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
