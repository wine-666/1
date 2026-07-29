import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator  # noqa: E402
from tests.support.hybrid_mission import hybrid_mission  # noqa: E402


def main() -> int:
    valid = ObservationPerformanceEvaluator().synchronize(hybrid_mission())
    closure = valid["interface_closure"]
    assert valid["status"] == "pass", valid["failed_checks"]
    assert closure["status"] == "pass", closure["failed_checks"]
    assert set(closure["evidence_by_payload"]) == {
        "optical_imaging",
        "scalable_multibeam_communications",
    }
    assert closure["required_mounting_area_m2"] > 0.0
    assert closure["required_mounting_area_m2"] < (
        closure["available_mounting_area_m2"]
    )
    for evidence in closure["evidence_by_payload"].values():
        assert evidence["mount_frequency_hz"] >= 80.0
        assert evidence["allocated_data_capacity_mbps"] >= (
            evidence["required_data_rate_mbps"]
        )
        assert evidence["harness_mass_kg"] > 0.0

    insufficient_data = hybrid_mission()
    insufficient_data["budgets"]["payload_interfaces"]["interfaces"][
        "scalable_multibeam_communications"
    ]["allocated_data_capacity_mbps"] = 1000.0
    data_result = ObservationPerformanceEvaluator().synchronize(
        insufficient_data
    )
    assert data_result["status"] == "fail"
    assert any(
        item["check_id"].endswith(":data_channel_capacity")
        for item in data_result["failed_checks"]
    )

    incompatible_emc = hybrid_mission()
    interface_config = incompatible_emc["budgets"]["payload_interfaces"]
    interface_config["required_simultaneous_groups"] = [[
        "optical_imaging",
        "scalable_multibeam_communications",
    ]]
    interface_config["interfaces"]["scalable_multibeam_communications"][
        "emc_margin_db"
    ] = 3.0
    emc_result = ObservationPerformanceEvaluator().synchronize(
        incompatible_emc
    )
    assert emc_result["status"] == "fail"
    assert emc_result["interface_closure"]["scheduling_constraints"]

    print("PAYLOAD INTERFACE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
