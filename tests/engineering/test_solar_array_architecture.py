import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.solar_array_architecture import SolarArrayArchitectureEvaluator  # noqa: E402


def mission_config() -> dict:
    return {
        "scenario": {"family": "earth_observation"},
        "mission": {"mission_name": "architecture test"},
        "platform": {
            "physical_assumptions": {
                "solar_array_topology": {
                    "selection_mode": "deterministic",
                    "maximum_panel_width_mm": 1100.0,
                    "maximum_segment_length_mm": 1800.0,
                    "inter_segment_hinge_gap_mm": 12.0,
                    "inter_row_hinge_gap_mm": 12.0,
                    "stowed_edge_margin_mm": 40.0,
                }
            }
        },
        "physical_sizing": {
            "bus_dimensions_mm": [900.0, 900.0, 1250.0],
            "solar_array": {"required_active_area_m2": 6.25},
        },
    }


def main() -> int:
    source = mission_config()
    result = SolarArrayArchitectureEvaluator().optimize(copy.deepcopy(source))
    assert result["status"] == "pass", result
    assert result["topology_policy"] == "no_preferred_layout_select_best_feasible_trade"
    selected = result["selected_topology"]
    feasible_ids = {
        candidate["candidate_id"]
        for candidate in result["candidates"]
        if candidate["status"] == "pass"
    }
    assert selected["candidate_id"] in feasible_ids
    assert selected["segment_length_mm"] <= 1170.0
    assert any(
        candidate["candidate_id"] == "branched_2x2"
        for candidate in result["candidates"]
    )
    resolved = result["selected_config"]["platform"]["physical_assumptions"][
        "solar_array_topology"
    ]["resolved_topology"]
    assert resolved == selected
    assert "resolved_topology" not in source["platform"]["physical_assumptions"][
        "solar_array_topology"
    ]

    user_source = mission_config()
    user_source["scenario"]["design_decisions"] = {
        "solar_array_topology": "branched_2x3"
    }
    user_result = SolarArrayArchitectureEvaluator().optimize(user_source)
    assert user_result["selected_topology"]["candidate_id"] == "branched_2x3"
    assert user_result["selection_authority"] == (
        "user_with_deterministic_physics_gates"
    )
    assert user_result["trade_decision"]["status"] == "user_selected"
    print("SOLAR ARRAY ARCHITECTURE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
