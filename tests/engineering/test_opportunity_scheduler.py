import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.operations_schedule import OpportunityWindowScheduler  # noqa: E402
from spacecraft_design.engineering.orbit_environment import AnalyticalOrbitEnvironment  # noqa: E402
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator  # noqa: E402
from spacecraft_design.workflow.requirements_engine import MissionRequirementCompiler  # noqa: E402
from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator  # noqa: E402
from spacecraft_design.engineering.payload_modes import PayloadModeMatrixEvaluator  # noqa: E402


def main() -> int:
    mission = load_mission_profile("earth_observation_leo")
    result = MissionTimelineSimulator().simulate(mission)
    assert result["schedule_strategy"] == "environment_windows"
    assert result["unscheduled_opportunities"] == 0
    scheduled = {
        item["mode"]: item
        for item in result["schedule_decisions"]
        if item["status"] == "scheduled_opportunity"
    }
    assert scheduled["payload_imaging"]["start_min"] == 19
    assert scheduled["high_gain_downlink"]["start_min"] == 68

    conflict = copy.deepcopy(mission["operations"])
    opportunities = AnalyticalOrbitEnvironment().generate(mission)["opportunities"]
    opportunities.append(
        {
            "mode": "payload_imaging",
            "duration_min": 20,
            "priority": 80,
            "windows": [[70, 90]],
        }
    )
    conflict_result = OpportunityWindowScheduler().build(conflict, opportunities)
    assert conflict_result["unscheduled_count"] == 1
    assert any(
        item["status"] == "unscheduled"
        for item in conflict_result["decisions"]
    )

    hybrid = MissionRequirementCompiler().compile(
        "Design an Earth observation satellite with a broadband "
        "communications payload in a 550 km orbit."
    )["profile"]
    hybrid_performance = ObservationPerformanceEvaluator().synchronize(hybrid)
    hybrid = PayloadModeMatrixEvaluator().synchronize(
        hybrid_performance["selected_config"], hybrid_performance
    )["selected_config"]
    hybrid_environment = AnalyticalOrbitEnvironment().generate(hybrid)
    hybrid_schedule = OpportunityWindowScheduler().build(
        hybrid["operations"],
        hybrid_environment["opportunities"],
    )
    hybrid_modes = {item["mode"] for item in hybrid_schedule["timeline"]}
    assert "payload_optical_imaging" in hybrid_modes
    assert "payload_multibeam_communications" in hybrid_modes
    assert hybrid_schedule["timeline"][-1]["duration_min"] >= 2
    assert any(
        item["status"] == "extended_to_remove_short_orbit_tail"
        for item in hybrid_schedule["decisions"]
    )
    print("OPPORTUNITY SCHEDULER TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
