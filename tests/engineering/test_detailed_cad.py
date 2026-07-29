import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.cad_layout import Envelope, ZonedInternalLayoutOptimizer  # noqa: E402
from spacecraft_design.engineering.spacecraft_cad import DetailedSpacecraftCadBuilder, form_factor_dimensions_mm  # noqa: E402
from spacecraft_design.engineering.telecom_antenna import TelecomAntennaGeometryEvaluator  # noqa: E402


def main() -> int:
    assert form_factor_dimensions_mm(3) == (100.0, 100.0, 300.0)
    assert form_factor_dimensions_mm(6) == (100.0, 200.0, 300.0)
    assert form_factor_dimensions_mm(12) == (200.0, 200.0, 300.0)
    assert all(
        form_factor_dimensions_mm(unit_size)[2] <= 300.0
        for unit_size in (3, 6, 12)
    )
    layout = ZonedInternalLayoutOptimizer().optimize(
        (320.0, 320.0, 440.0),
        {
            "battery_pack": (185.6, 198.4, 48.0),
            "avionics_stack": (198.4, 198.4, 42.0),
            "reaction_wheel_cluster": (115.2, 115.2, 98.0),
            "propulsion_tank": (140.8, 140.8, 70.0),
            "propulsion_control_module": (89.6, 108.8, 77.0),
            "propulsion_valve_manifold": (72.0, 48.0, 34.0),
        },
        Envelope((176.0, 176.0, 100.6), (0.0, 0.0, 157.7)),
        Envelope((90.0, 90.0, 24.0), (0.0, 0.0, -206.0)),
        clearance_mm=12.0,
    )
    assert layout["status"] == "pass", layout
    assert layout["packing_axis"] == "adaptive_shelf_layers"
    assert layout["vertical_clearance_to_payload_mm"] >= 12.0
    unresolved = ZonedInternalLayoutOptimizer().optimize(
        (120.0, 120.0, 160.0),
        {
            "battery_pack": (100.0, 100.0, 80.0),
            "avionics_stack": (100.0, 100.0, 80.0),
            "reaction_wheel_cluster": (100.0, 100.0, 80.0),
            "propulsion_tank": (100.0, 100.0, 80.0),
            "propulsion_control_module": (100.0, 100.0, 80.0),
            "propulsion_valve_manifold": (100.0, 100.0, 80.0),
        },
        Envelope((100.0, 100.0, 40.0), (0.0, 0.0, 50.0)),
        Envelope((80.0, 80.0, 40.0), (0.0, 0.0, -50.0)),
        clearance_mm=12.0,
    )
    assert unresolved["status"] == "fail"
    assert unresolved["missing_component_centers"]
    with tempfile.TemporaryDirectory() as temporary_directory:
        for unit_size in (6, 12):
            output = Path(temporary_directory) / f"detailed_{unit_size}u.step"
            result = DetailedSpacecraftCadBuilder().build(unit_size, output)
            assert result["status"] == "pass", result["failed_checks"]
            assert output.is_file() and output.stat().st_size > 10000
            assert result["component_count"] >= 25
            assert result["bus_dimensions_mm"][2] == 300.0
            assert not result["failed_checks"]
            assert "reaction_wheel_cluster" in result["components"]
            assert "left_solar_array_drive" in result["components"]
            assert "right_solar_array_drive" in result["components"]
            assert result["stowed_configuration"]["status"] == "pass"
            assert Path(result["stowed_configuration"]["model_file"]).is_file()
        communications_output = Path(temporary_directory) / "communications_12u.step"
        communications = DetailedSpacecraftCadBuilder().build(
            12, communications_output, "leo_communications"
        )
        assert communications["status"] == "pass"
        assert "ka_band_phased_array_panel" in communications["components"]
        assert "broadband_sdr_processor" in communications["components"]
        assert "payload_camera" not in communications["components"]
        antenna_profile = {
            "physical_sizing": {"bus_dimensions_mm": [1150.0, 950.0, 1350.0]},
            "budgets": {
                "mass": {"subsystems_kg": {"telecom": 18.0}},
                "payload": {"aperture_mm": 450.0},
                "propulsion": {"thrust_n": 5.0, "specific_impulse_s": 220.0},
                "telecom": {
                    "antenna_architecture": "parabolic_reflector",
                    "frequency_ghz": 26.0,
                    "tx_antenna_gain_dbi": 35.0,
                    "transmit_power_w": 80.0,
                    "antenna_aperture_efficiency": 0.60,
                    "antenna_diameter_margin_fraction": 0.05,
                    "antenna_diameter_increment_mm": 10.0,
                    "antenna_focal_ratio": 0.40,
                    "maximum_antenna_pointing_error_deg": 0.20,
                    "antenna_pointing_safety_factor": 2.0,
                    "reflector_areal_density_kg_m2": 6.0,
                    "feed_and_gimbal_mass_kg": 3.0,
                    "maximum_stowed_antenna_protrusion_mm": 180.0,
                    "gimbal_stack_depth_mm": 30.0,
                    "antenna_assumption_source_ids": ["TEST-ANTENNA-SIZING"],
                },
            },
        }
        antenna_result = TelecomAntennaGeometryEvaluator().evaluate(antenna_profile)
        assert antenna_result["status"] == "applied"
        large_output = Path(temporary_directory) / "large_observation.step"
        large_observation = DetailedSpacecraftCadBuilder().build(
            12,
            large_output,
            "earth_observation",
            antenna_result["selected_config"],
        )
        aperture_check = next(
            check
            for check in large_observation["checks"]
            if check["check_id"] == "optical_aperture_envelope"
        )
        assert aperture_check["status"] == "pass"
        assert aperture_check["actual"] >= 450.0
        thruster = large_observation["propulsion_geometry"]
        assert thruster["status"] == "pass"
        assert 1.8 < thruster["nozzle_throat_diameter_mm"] < 2.0
        assert 10.0 < thruster["nozzle_exit_diameter_mm"] < 20.0
        assert 20.0 < thruster["nozzle_length_mm"] < 30.0
        assert 20.0 < thruster["expansion_ratio"] < 100.0
        assert "main_thruster_mounting_flange" in large_observation["components"]
        assert "main_thruster_chamber" in large_observation["components"]
        antenna = large_observation["telecom_antenna_geometry"]
        assert antenna["selected_diameter_mm"] == 280.0
        assert antenna["cad_geometry_id"] == antenna["geometry_id"]
        assert "ka_band_high_gain_reflector" in antenna["cad_components"]
        assert "ka_band_feed_horn" in antenna["cad_components"]
        assert "ka_band_azimuth_gimbal" in antenna["cad_components"]
        assert all(check["status"] == "pass" for check in antenna["cad_checks"])
        assert all(
            check["status"] == "pass"
            for check in large_observation["stowed_configuration"][
                "telecom_antenna_geometry"
            ]["cad_checks"]
        )
    print("DETAILED CAD TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
