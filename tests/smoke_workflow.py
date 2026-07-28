import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents import multi_agent  # noqa: E402


def fake_retrieve(query: str, top_k: int = 3, allow_web_search: bool = True) -> dict:
    return {
        "query": query,
        "local_results": [
            {
                "source_priority": "P1",
                "source": "smoke_test_reference",
                "chunk_index": 0,
                "text": "Local knowledge-base placeholder evidence for smoke tests.",
            }
        ],
        "web_search": {
            "enabled": False,
            "results": [],
            "note": "smoke test disabled web search",
        },
    }


def main() -> int:
    multi_agent.retrieve = fake_retrieve
    report = multi_agent.WorkflowRunner().run()
    required_files = [
        Path("tasks/lunar_6u_observation/docs/latest_multi_agent_report.md"),
        Path("tasks/lunar_6u_observation/outputs/state/design_state.json"),
        Path("tasks/lunar_6u_observation/outputs/state/workflow_trace.json"),
        Path("tasks/lunar_6u_observation/outputs/state/design_iterations.json"),
        Path("tasks/lunar_6u_observation/outputs/state/knowledge_gaps.json"),
        Path("tasks/lunar_6u_observation/outputs/state/operations_timeline.json"),
        Path("tasks/lunar_6u_observation/outputs/state/long_horizon_plan.json"),
        Path("tasks/lunar_6u_observation/outputs/state/specialist_negotiation.json"),
        Path("tasks/lunar_6u_observation/outputs/state/cross_domain_coupling.json"),
        Path("tasks/lunar_6u_observation/outputs/state/observation_performance.json"),
        Path("tasks/lunar_6u_observation/outputs/state/solar_array_architecture.json"),
        Path("tasks/lunar_6u_observation/outputs/state/solar_array_deployment.json"),
        Path("tasks/lunar_6u_observation/outputs/state/propulsion_geometry.json"),
        Path("tasks/lunar_6u_observation/outputs/state/engineering_simulation.json"),
        Path("tasks/lunar_6u_observation/outputs/state/physics_constraints.json"),
        Path("tasks/lunar_6u_observation/outputs/state/system_robustness.json"),
        Path("tasks/lunar_6u_observation/outputs/state/robustness_recovery.json"),
        Path("tasks/lunar_6u_observation/outputs/state/task_open_item_closure.json"),
        Path("tasks/lunar_6u_observation/outputs/state/convergence_assessment.json"),
        Path("tasks/lunar_6u_observation/outputs/cad/lunar_6u_observation_with_solar_arrays.step"),
    ]
    missing = [str(path) for path in required_files if not path.exists()]
    if missing:
        print(f"SMOKE WORKFLOW FAILED: missing {missing}")
        return 1
    required_sections = {
        "## Verification": "verification",
        "## Transient Thermal": "thermal",
        "## Attitude-Payload Dynamics": "attitude-payload dynamics",
        "## Attitude-Coupled Solar Power": "attitude-coupled solar power",
        "## Solar Array Architecture": "solar array architecture",
        "## Solar Array Deployment": "solar array deployment",
        "## Propulsion Flowpath Geometry": "propulsion geometry",
        "## Autonomous Design": "design loop",
        "## Coupled Operations": "operations timeline",
        "## Physics Veto": "physics veto",
        "## System Robustness": "system robustness",
        "## Robustness Recovery": "robustness recovery",
        "## Task Open-Item Closure": "task open-item closure",
        "## Convergence Assessment": "convergence assessment",
        "## Subsystem Results": "subsystem results",
        "Long-horizon mandatory completion": "long-horizon",
        "Negotiation status": "negotiation",
        "Observation status": "observation performance",
    }
    missing_sections = [label for marker, label in required_sections.items() if marker not in report]
    if missing_sections:
        print(f"SMOKE WORKFLOW FAILED: report missing {missing_sections}")
        return 1
    state = json.loads(
        Path("tasks/lunar_6u_observation/outputs/state/design_state.json").read_text(
            encoding="utf-8"
        )
    )
    convergence = state["convergence_assessment"]
    open_item_closure = state["task_open_item_closure"]
    assert open_item_closure["status"] == "pass"
    assert open_item_closure["declared_item_count"] == (
        open_item_closure["closed_item_count"]
        + open_item_closure["open_item_count"]
    )
    assert convergence["status"] == "convergence_ready"
    assert convergence["can_begin_convergence"] is True
    assert convergence["pdr_support_status"] in {"pass", "pass_with_gaps"}
    assert convergence["cdr_readiness_status"] == "blocked"
    assert convergence["cdr_blockers"]
    print("SMOKE WORKFLOW PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
