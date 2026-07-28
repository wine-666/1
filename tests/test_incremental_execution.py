import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.workflow.incremental_execution import IncrementalExecutionSession  # noqa: E402


WORKFLOW = {
    "workflow": {
        "version": "test-1",
        "save_state_path": "outputs/state/design_state.json",
        "save_execution_cache_path": "outputs/state/execution_cache.json",
    },
    "steps": [
        {"id": "a", "agent": "a", "output_key": "a"},
        {"id": "b", "agent": "b", "depends_on": ["a"], "output_key": "b"},
        {"id": "c", "agent": "c", "depends_on": ["b"], "output_key": "c"},
        {
            "id": "document",
            "agent": "document",
            "depends_on": ["c"],
            "cache_dependency_mode": "all_previous",
            "output_key": "report",
        },
    ],
}

INCREMENTAL = {
    "invalidation_rules": [
        {"path_prefix": "budgets.power", "steps": ["b"]},
        {"path_prefix": "long_horizon", "steps": ["c"]},
    ],
    "always_run_steps": [],
}


def seed_cache(root: Path, mission: dict, state: dict) -> None:
    state_path = root / WORKFLOW["workflow"]["save_state_path"]
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state), encoding="utf-8")
    session = IncrementalExecutionSession(
        workflow_config=WORKFLOW,
        incremental_config=INCREMENTAL,
        mission_config=mission,
        output_root=root,
        project_root=root,
        requested=False,
    )
    for step in WORKFLOW["steps"]:
        session.record_execution(step, state[step["output_key"]])
    session.save_manifest(state)


def main() -> int:
    with tempfile.TemporaryDirectory() as temporary_directory:
        root = Path(temporary_directory)
        mission = {
            "budgets": {"power": {"battery_capacity_wh": 100}},
            "long_horizon": {"duration_days": 7},
        }
        state = {
            "a": {"value": 1},
            "b": {"value": 2},
            "c": {"value": 3},
            "report": "stable report",
        }
        seed_cache(root, mission, state)

        long_horizon_change = {
            **mission,
            "long_horizon": {"duration_days": 8},
        }
        session = IncrementalExecutionSession(
            workflow_config=WORKFLOW,
            incremental_config=INCREMENTAL,
            mission_config=long_horizon_change,
            output_root=root,
            project_root=root,
            requested=True,
        )
        assert session.reusable_output(WORKFLOW["steps"][0]) == state["a"]
        assert session.reusable_output(WORKFLOW["steps"][1]) == state["b"]
        assert session.reusable_output(WORKFLOW["steps"][2]) is None
        session.record_execution(WORKFLOW["steps"][2], state["c"])
        assert session.reusable_output(WORKFLOW["steps"][3]) == state["report"]

        power_change = {
            **mission,
            "budgets": {"power": {"battery_capacity_wh": 120}},
        }
        session = IncrementalExecutionSession(
            workflow_config=WORKFLOW,
            incremental_config=INCREMENTAL,
            mission_config=power_change,
            output_root=root,
            project_root=root,
            requested=True,
        )
        assert session.reusable_output(WORKFLOW["steps"][0]) == state["a"]
        assert session.reusable_output(WORKFLOW["steps"][1]) is None
        session.record_execution(WORKFLOW["steps"][1], {"value": 20})
        assert session.reusable_output(WORKFLOW["steps"][2]) is None
        assert session.reusable_output(WORKFLOW["steps"][3]) is None

        unknown_change = {**mission, "unmapped": True}
        session = IncrementalExecutionSession(
            workflow_config=WORKFLOW,
            incremental_config=INCREMENTAL,
            mission_config=unknown_change,
            output_root=root,
            project_root=root,
            requested=True,
        )
        assert session.full_recompute_reason == "unmapped_config_change"
        assert len(session.direct_invalidated_steps) == len(WORKFLOW["steps"])

        artifact_state = {**state, "a": {"model_file": "missing.step"}}
        seed_cache(root, mission, artifact_state)
        session = IncrementalExecutionSession(
            workflow_config=WORKFLOW,
            incremental_config=INCREMENTAL,
            mission_config=mission,
            output_root=root,
            project_root=root,
            requested=True,
        )
        assert session.reusable_output(WORKFLOW["steps"][0]) is None
        assert session.reasons["a"] == "required_artifact_missing"

        manifest_path = root / WORKFLOW["workflow"]["save_execution_cache_path"]
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["runtime_fingerprint"] = "stale"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        session = IncrementalExecutionSession(
            workflow_config=WORKFLOW,
            incremental_config=INCREMENTAL,
            mission_config=mission,
            output_root=root,
            project_root=root,
            requested=True,
        )
        assert session.full_recompute_reason == "runtime_source_or_config_changed"
    print("INCREMENTAL EXECUTION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
