import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.workflow.architecture_space import ArchitectureSpace  # noqa: E402
from spacecraft_design.workflow.design_loop import DesignLoopController  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402


def load_yaml(name: str) -> dict:
    return yaml.safe_load((ROOT / "configs" / name).read_text(encoding="utf-8"))


class UnsafeArchitectureProvider:
    name = "unsafe_architecture_provider"

    def propose_candidates(self, mission_config, design_space, architecture_space):
        valid = architecture_space.baseline()
        unsafe = architecture_space.baseline()
        unsafe["subsystems"].pop("thermal")
        unsafe["subsystems"]["telecom"] = "commercial_model_x"
        unsafe["interfaces"] = ["unknown_bus"]
        unsafe["mode_transitions"] = [["payload_imaging", "high_gain_downlink"]]
        unsafe["vendor"] = "forbidden vendor field"
        patch = {
            "path": "budgets.power.solar_array_power_w",
            "value": 110.0,
            "rationale": "合法参数补丁。",
            "confidence": 0.8,
        }
        return [
            {
                "candidate_id": "valid_architecture",
                "rationale": "合法架构候选。",
                "architecture": valid,
                "patches": [patch],
            },
            {
                "candidate_id": "unsafe_architecture",
                "rationale": "应被拒绝的架构候选。",
                "architecture": unsafe,
                "patches": [patch],
            },
        ]

    def propose_adjustments(self, mission_config, failed_rules, design_space):
        return []


def main() -> int:
    architecture_space = ArchitectureSpace(
        load_yaml("architecture_space.yaml"), load_yaml("interfaces.yaml")
    )
    direct_result = architecture_space.validate(
        {
            "subsystems": {"payload": "unknown_payload"},
            "interfaces": [],
            "modes": [],
            "mode_transitions": [["safe", "payload_imaging"]],
            "model": "forbidden",
        }
    )
    expected_errors = {
        "forbidden_model_or_vendor_field",
        "subsystem_set_mismatch",
        "required_interfaces_missing",
        "required_modes_missing",
    }
    if direct_result["status"] != "rejected" or not expected_errors.issubset(
        set(direct_result["errors"])
    ):
        print("ARCHITECTURE SAFETY TEST FAILED: direct validation missed errors")
        return 1

    controller = DesignLoopController(
        loop_config=load_yaml("design_loop.yaml"),
        design_space_config=load_yaml("design_space.yaml"),
        architecture_space_config=load_yaml("architecture_space.yaml"),
        interface_config=load_yaml("interfaces.yaml"),
        constraints=load_yaml("constraints.yaml"),
        verification_rules=load_yaml("verification_rules.yaml"),
        knowledge_config=load_yaml("knowledge_reasoning.yaml"),
        constraint_cards_path=ROOT / "doc" / "indexes" / "constraint_cards.jsonl",
        proposal_provider=UnsafeArchitectureProvider(),
    )
    result = controller.run(load_mission_profile("lunar_orbiter"))
    candidate_ids = {item["candidate_id"] for item in result["candidates"]}
    if "valid_architecture" not in candidate_ids or "unsafe_architecture" in candidate_ids:
        print("ARCHITECTURE SAFETY TEST FAILED: candidate filtering is incorrect")
        return 1
    rejection = next(
        (
            item
            for item in result["proposal_fallbacks"]
            if item.get("candidate_id") == "unsafe_architecture"
        ),
        None,
    )
    if not rejection or "forbidden_model_or_vendor_field" not in rejection["errors"]:
        print("ARCHITECTURE SAFETY TEST FAILED: rejection audit missing")
        return 1
    print(
        "ARCHITECTURE SAFETY TEST PASSED: "
        f"candidates={sorted(candidate_ids)} rejected_errors={len(rejection['errors'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
