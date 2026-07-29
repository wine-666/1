import copy
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.workflow.design_loop import DesignLoopController  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402


def load_yaml(name: str) -> dict:
    return yaml.safe_load((ROOT / "configs" / name).read_text(encoding="utf-8"))


class FakeAIProposalProvider:
    name = "fake_ai"

    def propose_candidates(self, mission_config, design_space, architecture_space):
        return [
            {
                "candidate_id": "ai_energy_candidate",
                "rationale": "增加发电裕度。",
                "architecture": architecture_space.baseline(),
                "patches": [
                    {
                        "path": "budgets.power.solar_array_power_w",
                        "value": 100.0,
                        "rationale": "提高太阳阵能力。",
                        "confidence": 0.8,
                    },
                    {
                        "path": "mission.target_orbit",
                        "value": 10,
                        "rationale": "尝试越权修改任务。",
                        "confidence": 0.9,
                    },
                ],
            }
        ]

    def propose_adjustments(self, mission_config, failed_rules, design_space):
        if any(item["rule_id"] == "power_generation_margin_non_negative" for item in failed_rules):
            return [
                {
                    "path": "budgets.power.solar_array_power_w",
                    "value": 70.0,
                    "rationale": "修复发电功率不足。",
                    "confidence": 0.85,
                },
                {
                    "path": "operations.assumptions.storage_capacity_gb",
                    "value": 500.0,
                    "rationale": "越界值应被拒绝。",
                    "confidence": 0.95,
                },
                {
                    "path": "budgets.thermal.radiating_area_m2",
                    "value": mission_config["budgets"]["thermal"]["radiating_area_m2"],
                    "rationale": "无变化补丁应被拒绝。",
                    "confidence": 0.9,
                },
                {
                    "path": "budgets.adcs.max_slew_rate_deg_s",
                    "value": 1.2,
                    "rationale": "低置信度补丁应被拒绝。",
                    "confidence": 0.1,
                },
            ]
        return []


def main() -> int:
    mission = copy.deepcopy(load_mission_profile("lunar_orbiter"))
    mission["budgets"]["power"]["solar_array_power_w"] = 30.0
    controller = DesignLoopController(
        loop_config=load_yaml("design_loop.yaml"),
        design_space_config=load_yaml("design_space.yaml"),
        architecture_space_config=load_yaml("architecture_space.yaml"),
        interface_config=load_yaml("interfaces.yaml"),
        constraints=load_yaml("constraints.yaml"),
        verification_rules=load_yaml("verification_rules.yaml"),
        knowledge_config=load_yaml("knowledge_reasoning.yaml"),
        constraint_cards_path=ROOT / "doc" / "indexes" / "constraint_cards.jsonl",
        proposal_provider=FakeAIProposalProvider(),
    )
    result = controller.run(mission)
    if result["proposal_provider"] != "fake_ai":
        print("PROPOSAL SAFETY TEST FAILED: fake provider was not used")
        return 1
    candidate = next(
        item for item in result["candidates"] if item["candidate_id"] == "ai_energy_candidate"
    )
    if len(candidate["candidate_proposal"]["accepted"]) != 1:
        print("PROPOSAL SAFETY TEST FAILED: valid candidate patch was not accepted")
        return 1
    if not candidate["candidate_proposal"]["rejected"]:
        print("PROPOSAL SAFETY TEST FAILED: unauthorized candidate patch was not rejected")
        return 1
    baseline = next(item for item in result["candidates"] if item["candidate_id"] == "baseline")
    attempts = [
        iteration["proposal_attempt"]
        for iteration in baseline["iterations"]
        if iteration["proposal_attempt"] is not None
    ]
    accepted = [item for attempt in attempts for item in attempt["accepted"]]
    rejected = [item for attempt in attempts for item in attempt["rejected"]]
    reasons = {item["validation"] for item in rejected}
    if not accepted or not baseline["converged"]:
        print("PROPOSAL SAFETY TEST FAILED: valid AI adjustment did not converge")
        return 1
    expected_reasons = {
        "value_out_of_bounds",
        "confidence_below_minimum",
        "no_value_change",
    }
    if not expected_reasons.issubset(reasons):
        print(f"PROPOSAL SAFETY TEST FAILED: missing rejection reasons {expected_reasons - reasons}")
        return 1
    print(
        "PROPOSAL SAFETY TEST PASSED: "
        f"accepted={len(accepted)} rejected={len(rejected)} reasons={sorted(reasons)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
