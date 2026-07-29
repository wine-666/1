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


def main() -> int:
    mission = copy.deepcopy(load_mission_profile("lunar_orbiter"))
    mission["budgets"]["power"]["solar_array_power_w"] = 30.0
    mission["budgets"]["power"]["battery_capacity_wh"] = 20.0
    mission["budgets"]["thermal"]["radiating_area_m2"] = 0.12
    mission["budgets"]["thermal"]["heater_peak_power_w"] = 2.0
    mission["budgets"]["adcs"]["payload_pointing_estimate_deg"] = 0.8
    mission["budgets"]["adcs"]["max_slew_rate_deg_s"] = 0.1

    controller = DesignLoopController(
        loop_config=load_yaml("design_loop.yaml"),
        design_space_config=load_yaml("design_space.yaml"),
        architecture_space_config=load_yaml("architecture_space.yaml"),
        interface_config=load_yaml("interfaces.yaml"),
        constraints=load_yaml("constraints.yaml"),
        verification_rules=load_yaml("verification_rules.yaml"),
        knowledge_config=load_yaml("knowledge_reasoning.yaml"),
        constraint_cards_path=ROOT / "doc" / "indexes" / "constraint_cards.jsonl",
    )
    result = controller.run(mission)
    selected = next(
        item
        for item in result["candidates"]
        if item["candidate_id"] == result["selected_candidate"]
    )
    if not selected["converged"]:
        print("DESIGN LOOP TEST FAILED: selected candidate did not converge")
        return 1
    if len(selected["iterations"]) < 2:
        print("DESIGN LOOP TEST FAILED: infeasible design was not iterated")
        return 1
    adjustments = [
        action
        for iteration in selected["iterations"]
        for action in iteration["adjustments"]
    ]
    if not adjustments:
        print("DESIGN LOOP TEST FAILED: no design adjustments were recorded")
        return 1
    print(
        "DESIGN LOOP TEST PASSED: "
        f"candidate={selected['candidate_id']} "
        f"iterations={len(selected['iterations'])} "
        f"adjustments={len(adjustments)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
