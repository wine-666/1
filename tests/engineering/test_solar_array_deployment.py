import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.solar_array_architecture import SolarArrayDeploymentEvaluator  # noqa: E402


def main() -> int:
    mission_config = {
        "platform": {
            "physical_assumptions": {
                "solar_array_topology": {
                    "deployment_verification": {
                        "available_drive_torque_nm_per_wing": 1.2,
                        "minimum_deployed_first_mode_hz": 0.5,
                    }
                }
            }
        }
    }
    architecture = {
        "applicable": True,
        "selected_topology": {
            "candidate_id": "branched_2x2",
            "deployed_span_per_wing_mm": 1941.0,
            "deployed_chord_per_wing_mm": 1632.0,
            "branch_synchronization_risk": 0.18,
        },
    }
    platform_resizing = {
        "physical_sizing": {"solar_array": {"minimum_mass_kg": 17.857143}}
    }
    evaluator = SolarArrayDeploymentEvaluator()
    result = evaluator.evaluate(mission_config, architecture, platform_resizing)
    assert result["status"] == "pass"
    assert result["drive_torque_margin_nm"] > 0.0
    assert result["deployed_first_mode_hz"] >= 0.5
    assert len(result["checks"]) == 6

    failed_config = copy.deepcopy(mission_config)
    failed_config["platform"]["physical_assumptions"]["solar_array_topology"][
        "deployment_verification"
    ]["available_drive_torque_nm_per_wing"] = 0.1
    failed = evaluator.evaluate(failed_config, architecture, platform_resizing)
    assert failed["status"] == "fail"
    assert any(
        check["check_id"] == "drive_torque_margin" and check["status"] == "fail"
        for check in failed["checks"]
    )
    print("SOLAR ARRAY DEPLOYMENT TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
