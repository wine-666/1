import copy
import json
import sys
import tempfile
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.workflow.design_loop import evaluate_design  # noqa: E402
from spacecraft_design.workflow.design_space import DesignSpace  # noqa: E402
from spacecraft_design.gates.knowledge_engine import EvidenceResolver, UncertaintyEngine  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402


def load_yaml(name: str) -> dict:
    return yaml.safe_load((ROOT / "configs" / name).read_text(encoding="utf-8"))


def main() -> int:
    knowledge = load_yaml("knowledge_reasoning.yaml")
    design_space_config = copy.deepcopy(load_yaml("design_space.yaml"))
    target = next(
        item
        for item in design_space_config["variables"]
        if item["path"] == "budgets.power.solar_array_power_w"
    )
    target["bound_claims"] = [
        {
            "evidence_id": "direct_power_bound",
            "minimum": 80.0,
            "maximum": 140.0,
            "confidence": 0.9,
        },
        {
            "evidence_id": "direct_power_bound",
            "minimum": 10.0,
            "confidence": 0.9,
        },
        {
            "evidence_id": "direct_power_bound",
            "maximum": 120.0,
            "confidence": 0.2,
        },
    ]
    with tempfile.TemporaryDirectory() as temporary:
        cards_path = Path(temporary) / "cards.jsonl"
        cards_path.write_text(
            json.dumps(
                {
                    "id": "direct_power_bound",
                    "source": "test_standard",
                    "category": "power",
                    "statement": "The solar array capability shall remain in the validated range.",
                }
            )
            + "\n",
            encoding="utf-8",
        )
        report = EvidenceResolver(cards_path).resolve(design_space_config, knowledge)
    bounds = report["effective_bounds"]["budgets.power.solar_array_power_w"]
    variable = next(
        item
        for item in report["variables"]
        if item["path"] == "budgets.power.solar_array_power_w"
    )
    if bounds != {"minimum": 80.0, "maximum": 140.0}:
        print(f"KNOWLEDGE REASONING TEST FAILED: unexpected bounds {bounds}")
        return 1
    rejected_reasons = {
        item["reason"] for item in variable["rejected_bound_claims"]
    }
    if not {
        "minimum_expands_static_space",
        "confidence_below_direct_threshold",
    }.issubset(rejected_reasons):
        print("KNOWLEDGE REASONING TEST FAILED: unsafe claims were not rejected")
        return 1

    design_space = DesignSpace(design_space_config)
    design_space.apply_effective_bounds(report["effective_bounds"])
    accepted, _ = design_space.validate_patch(
        {
            "path": "budgets.power.solar_array_power_w",
            "value": 100.0,
            "confidence": 0.9,
        }
    )
    rejected, reason = design_space.validate_patch(
        {
            "path": "budgets.power.solar_array_power_w",
            "value": 70.0,
            "confidence": 0.9,
        }
    )
    if not accepted or rejected or reason != "value_out_of_bounds":
        print("KNOWLEDGE REASONING TEST FAILED: effective bounds not enforced")
        return 1

    mission = copy.deepcopy(load_mission_profile("lunar_orbiter"))
    mission["budgets"]["power"]["solar_array_power_w"] = 57.0
    robustness_space = DesignSpace(load_yaml("design_space.yaml"))
    variables = robustness_space.describe(mission)
    engine = UncertaintyEngine(knowledge)
    robustness = engine.evaluate(
        mission,
        variables,
        evaluator=lambda sample: evaluate_design(
            sample,
            load_yaml("constraints.yaml"),
            load_yaml("verification_rules.yaml"),
        ),
    )
    if robustness["all_rules_pass_probability"] >= 1.0 or robustness["robust"]:
        print("KNOWLEDGE REASONING TEST FAILED: marginal design treated as robust")
        return 1
    print(
        "KNOWLEDGE REASONING TEST PASSED: "
        f"bounds={bounds} pass_probability={robustness['all_rules_pass_probability']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
