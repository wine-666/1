import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator  # noqa: E402


def main() -> int:
    evaluator = ObservationPerformanceEvaluator()
    for profile in ("earth_observation_leo", "lunar_orbiter"):
        result = evaluator.synchronize(load_mission_profile(profile))
        assert result["status"] == "pass"
        assert result["domain"] == "optical_imaging_payload"
        assert result["achieved_ground_resolution_m"] <= result[
            "target_ground_resolution_m"
        ]
        assert result["compressed_data_rate_mbps"] > 0
        assert result["snr"] >= result["selected_config"]["budgets"]["payload"][
            "minimum_snr"
        ]
        assert result["system_mtf_nyquist"] >= result["selected_config"]["budgets"][
            "payload"
        ]["minimum_mtf_nyquist"]
        assert result["selected_config"]["operations"]["assumptions"][
            "payload_compressed_data_rate_mbps"
        ] == result["compressed_data_rate_mbps"]

    invalid = copy.deepcopy(load_mission_profile("earth_observation_leo"))
    invalid["budgets"]["payload"]["focal_length_mm"] = 100.0
    failed = evaluator.synchronize(invalid)
    assert failed["status"] == "fail"
    assert "sampling_resolution" in {
        item["check_id"] for item in failed["failed_checks"]
    }

    low_snr = copy.deepcopy(load_mission_profile("earth_observation_leo"))
    low_snr["budgets"]["payload"]["tdi_stages"] = 1
    radiometric_failure = evaluator.synchronize(low_snr)
    assert radiometric_failure["status"] == "fail"
    assert "radiometric_snr" in {
        item["check_id"] for item in radiometric_failure["failed_checks"]
    }

    evidence_floor = copy.deepcopy(
        load_mission_profile("earth_observation_leo")
    )
    evidence_floor["budgets"]["payload"]["minimum_payload_mass_kg"] = 50.0
    evidence_floor["budgets"]["payload"]["minimum_payload_power_w"] = 500.0
    floor_result = evaluator.synchronize(evidence_floor)
    assert floor_result["required_payload_mass_kg"] == 50.0
    assert floor_result["required_payload_power_w"] == 500.0
    assert floor_result["evidence_mass_floor_active"]
    assert floor_result["evidence_power_floor_active"]
    print("OBSERVATION PERFORMANCE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
