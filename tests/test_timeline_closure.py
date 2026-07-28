import copy
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.workflow.design_loop import DesignLoopController, evaluate_design  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator  # noqa: E402


def load_yaml(name: str) -> dict:
    return yaml.safe_load((ROOT / "configs" / name).read_text(encoding="utf-8"))


def build_controller() -> DesignLoopController:
    return DesignLoopController(
        loop_config=load_yaml("design_loop.yaml"),
        design_space_config=load_yaml("design_space.yaml"),
        architecture_space_config=load_yaml("architecture_space.yaml"),
        interface_config=load_yaml("interfaces.yaml"),
        constraints=load_yaml("constraints.yaml"),
        verification_rules=load_yaml("verification_rules.yaml"),
        knowledge_config=load_yaml("knowledge_reasoning.yaml"),
        constraint_cards_path=ROOT / "doc" / "indexes" / "constraint_cards.jsonl",
    )


def main() -> int:
    mission = load_mission_profile("lunar_orbiter")
    baseline = MissionTimelineSimulator().simulate(mission)
    assert baseline["battery_soc_margin_percent"] >= 0
    assert baseline["unmet_load_wh"] == 0
    assert baseline["overflow_gb"] == 0
    assert baseline["data_backlog_growth_gb"] == 0

    data_failure = copy.deepcopy(mission)
    data_failure["operations"]["assumptions"]["downlink_effective_rate_mbps"] = 0.2
    initial = evaluate_design(data_failure, load_yaml("constraints.yaml"), load_yaml("verification_rules.yaml"))
    assert "operations_data_backlog" in {item["rule_id"] for item in initial["failed_rules"]}
    data_result = build_controller().run(data_failure)
    assert data_result["selected_config"]["operations"]["assumptions"]["downlink_effective_rate_mbps"] > 0.2

    power_failure = copy.deepcopy(mission)
    power_failure["budgets"]["power"]["solar_array_power_w"] = 20.0
    power_failure["budgets"]["power"]["battery_capacity_wh"] = 20.0
    initial_power = MissionTimelineSimulator().simulate(power_failure)
    assert initial_power["battery_soc_margin_percent"] < 0 or initial_power["unmet_load_wh"] > 0
    power_result = build_controller().run(power_failure)
    selected_power = power_result["selected_config"]["budgets"]["power"]
    assert selected_power["solar_array_power_w"] > 20.0 or selected_power["battery_capacity_wh"] > 20.0

    bounded = copy.deepcopy(data_failure)
    controller = build_controller()
    controller.design_space.effective_bounds["operations.assumptions.downlink_effective_rate_mbps"]["maximum"] = 0.2
    result = controller.run(bounded)
    assert result["selected_config"]["operations"]["assumptions"]["downlink_effective_rate_mbps"] <= 0.2

    print("TIMELINE CLOSURE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
