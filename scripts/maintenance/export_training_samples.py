import json
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "configs"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def build_samples(state: dict[str, Any], workflow: dict[str, Any]) -> list[dict[str, Any]]:
    samples = []
    mission = state.get("mission", {})
    for step in workflow["steps"]:
        output_key = step["output_key"]
        if output_key not in state:
            continue
        samples.append(
            {
                "sample_type": "agent_supervision_draft",
                "workflow": workflow["workflow"]["name"],
                "workflow_version": workflow["workflow"]["version"],
                "step_id": step["id"],
                "agent": step["agent"],
                "input_context": {
                    "mission_name": mission.get("mission_name"),
                    "target_orbit": mission.get("target_orbit"),
                    "payload": mission.get("payload"),
                    "depends_on": step.get("depends_on", []),
                },
                "expected_output": state[output_key],
                "review_status": "raw_unreviewed",
            }
        )
    return samples


def main() -> int:
    workflow = load_yaml(CONFIG_DIR / "workflow.yaml")
    state_path = ROOT / workflow["workflow"]["save_state_path"]
    output_path = state_path.parent / "training_samples.jsonl"

    if not state_path.exists():
        print(f"missing {state_path}; run tests/smoke_workflow.py or main.py first")
        return 1

    state = load_json(state_path)
    samples = build_samples(state, workflow)
    output_path.write_text(
        "\n".join(json.dumps(sample, ensure_ascii=False) for sample in samples) + "\n",
        encoding="utf-8",
    )
    print(f"training samples: {output_path} ({len(samples)} records)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
