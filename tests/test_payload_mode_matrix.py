import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator  # noqa: E402
from spacecraft_design.engineering.payload_modes import PayloadModeMatrixEvaluator  # noqa: E402
from spacecraft_design.workflow.requirements_engine import MissionRequirementCompiler  # noqa: E402
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator  # noqa: E402


def compiled_dual_payload() -> tuple[dict, dict]:
    profile = MissionRequirementCompiler().compile(
        "Design an Earth observation satellite with a broadband "
        "communications payload in a 550 km orbit."
    )["profile"]
    performance = ObservationPerformanceEvaluator().synchronize(profile)
    return performance["selected_config"], performance


def main() -> int:
    mission, performance = compiled_dual_payload()
    result = PayloadModeMatrixEvaluator().synchronize(mission, performance)
    assert result["status"] == "pass", result["failed_checks"]
    assert set(result["resolved_modes"]) == {
        "payload_optical_imaging",
        "payload_multibeam_communications",
    }
    selected = result["selected_config"]
    timeline = MissionTimelineSimulator().simulate(selected)
    resolved_modes = {item["mode"] for item in timeline["resolved_timeline"]}
    assert "payload_optical_imaging" in resolved_modes
    assert "payload_multibeam_communications" in resolved_modes
    assert set(timeline["generated_data_by_payload_gb"]) == {
        "optical_imaging",
        "scalable_multibeam_communications",
    }
    assert timeline["unmet_load_wh"] == 0.0
    assert timeline["overflow_gb"] == 0.0

    incompatible = copy.deepcopy(mission)
    incompatible["operations"]["payload_mode_matrix"][
        "simultaneous_groups"
    ] = [
        {
            "mode": "payload_joint_operation",
            "payload_models": [
                "optical_imaging",
                "scalable_multibeam_communications",
            ],
            "active_loads": ["bus", "thermal", "adcs", "telecom"],
        }
    ]
    failed = PayloadModeMatrixEvaluator().synchronize(
        incompatible, performance
    )
    assert failed["status"] == "fail"
    assert any(
        item["check_id"] == "simultaneous_group_1:attitude"
        for item in failed["failed_checks"]
    )

    print("PAYLOAD MODE MATRIX TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
