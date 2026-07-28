import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.telecom_antenna_deployment import (  # noqa: E402
    GroundSegmentEvidenceEvaluator,
    TelecomAntennaDeploymentEvaluator,
)


def mission_fixture() -> dict:
    return {
        "budgets": {
            "telecom": {
                "antenna_architecture": "parabolic_reflector",
                "frequency_ghz": 26.0,
                "rx_antenna_gain_dbi": 45.0,
                "maximum_antenna_pointing_error_deg": 0.2,
                "ground_station_architecture": "dual_site_medium_gateway_network",
                "ground_station_count": 2,
                "ground_terminal_aperture_m": 0.8,
                "ground_terminal_aperture_efficiency": 0.65,
                "ground_terminal_gain_consistency_tolerance_db": 0.5,
                "ground_station_candidate_site_ids": ["site_a", "site_b"],
                "ground_link_availability_target": 0.99,
                "ground_rain_model": "ITU-R_P.618_screening",
                "ground_segment_evidence_maturity": "pdr_assumption_pending_site_and_terminal_selection",
                "ground_segment_source_ids": ["TEST-GROUND-CONTRACT"],
                "antenna_deployment_verification": {
                    "moving_mass_fraction": 0.8,
                    "hinge_axis_offset_m": 0.4,
                    "available_drive_torque_nm": 1.5,
                    "allowable_hold_down_moment_nm": 500.0,
                    "cable_service_loop_radius_mm": 45.0,
                    "minimum_cable_bend_radius_mm": 30.0,
                    "deployed_rotational_stiffness_nm_rad": 250.0,
                    "minimum_deployed_first_mode_hz": 1.0,
                    "antenna_structural_jitter_allocation_deg": 0.05,
                    "source_ids": ["TEST-DEPLOYMENT-CONTRACT"],
                },
            }
        }
    }


def antenna_fixture() -> dict:
    return {
        "release_gate_status": "pass",
        "deployment_mode": "deployable_dual_axis_reflector",
        "selected_diameter_mm": 640.0,
        "estimated_mass_kg": 4.930194526,
        "source_ids": ["TEST-ANTENNA"],
    }


def structure_fixture() -> dict:
    return {
        "status": "pass",
        "telecom_antenna_geometry": {
            "cad_checks": [
                {
                    "check_id": "telecom_antenna_patch_clearance",
                    "status": "pass",
                    "actual": 193.0,
                },
                {
                    "check_id": "telecom_antenna_payload_and_solar_root_clearance",
                    "status": "pass",
                    "actual": 80.0,
                },
            ]
        },
    }


def assert_failed(result: dict, check_id: str) -> None:
    assert result["status"] == "fail", result
    assert any(
        check["check_id"] == check_id and check["status"] == "fail"
        for check in result["checks"]
    )


def main() -> int:
    mission = mission_fixture()
    ground = GroundSegmentEvidenceEvaluator().evaluate(mission)
    assert ground["status"] == "pass", ground
    assert ground["release_gate_status"] == "pass"
    assert ground["cdr_release_status"] == "blocked"
    assert ground["physical_terminal_gain_dbi"] >= 44.5
    assert ground["cdr_blockers"]

    missing_ground = mission_fixture()
    del missing_ground["budgets"]["telecom"]["ground_station_candidate_site_ids"]
    missing_result = GroundSegmentEvidenceEvaluator().evaluate(missing_ground)
    assert missing_result["status"] == "fail"
    assert "ground_station_candidate_site_ids" in missing_result["missing_fields"]

    inconsistent_ground = mission_fixture()
    inconsistent_ground["budgets"]["telecom"]["ground_terminal_aperture_m"] = 0.3
    assert_failed(
        GroundSegmentEvidenceEvaluator().evaluate(inconsistent_ground),
        "terminal_aperture_gain_consistency",
    )

    evaluator = TelecomAntennaDeploymentEvaluator()
    result = evaluator.evaluate(
        mission,
        antenna_fixture(),
        structure_fixture(),
        {"status": "pass"},
    )
    assert result["status"] == "pass", result
    assert result["drive_torque_margin_nm"] > 0.0
    assert result["hold_down_moment_margin_nm"] > 0.0
    assert result["deployed_first_mode_hz"] >= 1.0
    assert result["line_of_sight_jitter_deg"] <= 0.05
    assert len(result["checks"]) == 9

    low_torque = mission_fixture()
    low_torque["budgets"]["telecom"]["antenna_deployment_verification"][
        "available_drive_torque_nm"
    ] = 0.1
    assert_failed(
        evaluator.evaluate(low_torque, antenna_fixture(), structure_fixture(), {"status": "pass"}),
        "drive_torque_margin",
    )

    latch_failure = mission_fixture()
    latch_config = latch_failure["budgets"]["telecom"]["antenna_deployment_verification"]
    latch_config["latch_residual_rate_deg_s"] = 50.0
    latch_config["allowable_latch_torque_nm"] = 0.1
    assert_failed(
        evaluator.evaluate(latch_failure, antenna_fixture(), structure_fixture(), {"status": "pass"}),
        "latch_shock_torque",
    )

    cable_failure = mission_fixture()
    cable_failure["budgets"]["telecom"]["antenna_deployment_verification"][
        "cable_service_loop_radius_mm"
    ] = 10.0
    assert_failed(
        evaluator.evaluate(cable_failure, antenna_fixture(), structure_fixture(), {"status": "pass"}),
        "cable_service_loop_bend_radius",
    )

    flexible_failure = mission_fixture()
    flexible_failure["budgets"]["telecom"]["antenna_deployment_verification"][
        "deployed_rotational_stiffness_nm_rad"
    ] = 5.0
    flexible_result = evaluator.evaluate(
        flexible_failure, antenna_fixture(), structure_fixture(), {"status": "pass"}
    )
    assert_failed(flexible_result, "deployed_reflector_first_mode")
    assert any(
        check["check_id"] == "antenna_line_of_sight_jitter"
        and check["status"] == "fail"
        for check in flexible_result["checks"]
    )

    fixed_antenna = copy.deepcopy(antenna_fixture())
    fixed_antenna["deployment_mode"] = "body_mounted_gimbal_parked"
    assert evaluator.evaluate(
        mission, fixed_antenna, structure_fixture(), {"status": "pass"}
    )["status"] == "not_applicable"

    lunar_isolation = {"budgets": {"telecom": {}}}
    assert GroundSegmentEvidenceEvaluator().evaluate(lunar_isolation)[
        "status"
    ] == "not_applicable"
    print("TELECOM ANTENNA DEPLOYMENT TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
