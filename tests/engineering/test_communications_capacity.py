import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.communications_capacity import CommunicationsCapacityEvaluator  # noqa: E402
from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402


def main() -> int:
    evaluator = CommunicationsCapacityEvaluator()
    mission = load_mission_profile("leo_communications_demo")
    baseline = evaluator.synchronize(mission)
    assert baseline["status"] == "pass", baseline["failed_checks"]
    assert baseline["domain"] == "scalable_multibeam_communications_payload"
    assert baseline["aggregate_capacity_mbps"] >= 1000.0
    assert baseline["simultaneous_active_beams"] >= 16
    assert baseline["digital_processing_power_w"] == 250.0
    assert baseline["required_payload_mass_kg"] > 7.0
    assert baseline["minimum_solar_array_power_w"] > 600.0

    higher_capacity = copy.deepcopy(mission)
    higher_capacity["budgets"]["payload"][
        "target_aggregate_capacity_mbps"
    ] = 10000.0
    scaled = evaluator.synchronize(higher_capacity)
    assert scaled["status"] == "pass"
    assert scaled["required_active_beams"] > baseline["required_active_beams"]
    assert (
        scaled["digital_processing_power_w"]
        > baseline["digital_processing_power_w"]
    )
    assert scaled["required_payload_mass_kg"] > baseline[
        "required_payload_mass_kg"
    ]
    assert scaled["minimum_solar_array_power_w"] > baseline[
        "minimum_solar_array_power_w"
    ]

    coupled = CrossDomainCouplingEvaluator().synchronize(mission)
    sizing = coupled["physical_sizing"]
    assert sizing["optimized_total_mass_kg"] > 25.0
    assert sizing["actual_bus_volume_l"] > 100.0
    assert sizing["solar_array"]["required_active_area_m2"] > 3.0

    legacy_task_profile = load_mission_profile(
        ROOT / "tasks" / "leo_communications_demo" / "inputs" / "mission_profile.yaml"
    )
    legacy_result = evaluator.synchronize(legacy_task_profile)
    assert legacy_result["status"] == "pass", legacy_result["failed_checks"]
    assert legacy_result["digital_processing_power_w"] == 35.0
    assert legacy_result["total_rf_output_power_w"] > 0.0

    print("COMMUNICATIONS CAPACITY TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
