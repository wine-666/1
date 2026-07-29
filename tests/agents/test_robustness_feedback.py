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


def build_controller(design_space_config: dict) -> DesignLoopController:
    return DesignLoopController(
        loop_config=load_yaml("design_loop.yaml"),
        design_space_config=design_space_config,
        architecture_space_config=load_yaml("architecture_space.yaml"),
        interface_config=load_yaml("interfaces.yaml"),
        constraints=load_yaml("constraints.yaml"),
        verification_rules=load_yaml("verification_rules.yaml"),
        knowledge_config=load_yaml("knowledge_reasoning.yaml"),
        constraint_cards_path=ROOT / "doc" / "indexes" / "constraint_cards.jsonl",
    )


def main() -> int:
    result = build_controller(load_yaml("design_space.yaml")).run(
        load_mission_profile("lunar_orbiter")
    )
    selected = next(
        item
        for item in result["candidates"]
        if item["candidate_id"] == result["selected_candidate"]
    )
    if result["status"] != "robustly_converged" or not selected["robustness"]["robust"]:
        print("ROBUSTNESS FEEDBACK TEST FAILED: nominal design did not become robust")
        return 1
    if not selected["robustness_iterations"]:
        print("ROBUSTNESS FEEDBACK TEST FAILED: no feedback iterations recorded")
        return 1
    thermal = selected["final_config"]["budgets"]["thermal"]
    if thermal["radiating_area_m2"] <= 0.26 or thermal["heater_peak_power_w"] <= 40.0:
        print("ROBUSTNESS FEEDBACK TEST FAILED: thermal margins were not enhanced")
        return 1

    constrained_space = copy.deepcopy(load_yaml("design_space.yaml"))
    for variable in constrained_space["variables"]:
        if variable["path"] == "budgets.thermal.heater_peak_power_w":
            variable["maximum"] = 48.0
        if variable["path"] == "budgets.thermal.radiating_area_m2":
            variable["maximum"] = 0.29
    constrained_result = build_controller(constrained_space).run(
        load_mission_profile("lunar_orbiter")
    )
    constrained_selected = next(
        item
        for item in constrained_result["candidates"]
        if item["candidate_id"] == constrained_result["selected_candidate"]
    )
    if constrained_result["status"] == "robustly_converged":
        print("ROBUSTNESS FEEDBACK TEST FAILED: bounded design incorrectly converged")
        return 1
    constrained_thermal = constrained_selected["final_config"]["budgets"]["thermal"]
    if constrained_thermal["heater_peak_power_w"] > 48.0 or constrained_thermal["radiating_area_m2"] > 0.29:
        print("ROBUSTNESS FEEDBACK TEST FAILED: feedback exceeded design-space bounds")
        return 1
    stop_reasons = {
        item.get("stop_reason")
        for item in constrained_selected["robustness_iterations"]
    }
    if "no_supported_robustness_adjustment" not in stop_reasons:
        print("ROBUSTNESS FEEDBACK TEST FAILED: bounded stop reason missing")
        return 1
    print(
        "ROBUSTNESS FEEDBACK TEST PASSED: "
        f"robust_probability={selected['robustness']['all_rules_pass_probability']} "
        f"bounded_probability={constrained_selected['robustness']['all_rules_pass_probability']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
