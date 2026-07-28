import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator  # noqa: E402
from spacecraft_design.engineering.platform_resizing import OperationalPlatformResizingEvaluator  # noqa: E402
from scripts.missions.run_large_earth_observation_stage_test import build_profile  # noqa: E402
from spacecraft_design.engineering.spacecraft_cad import DetailedSpacecraftCadBuilder  # noqa: E402


def main() -> int:
    initial = build_profile()
    coupled = CrossDomainCouplingEvaluator().synchronize(initial)["selected_config"]
    result = OperationalPlatformResizingEvaluator().synchronize(coupled)
    assert result["status"] == "pass", result["failed_checks"]
    assert result["sized_power"]["solar_array_power_w"] < 3200.0
    assert result["sized_power"]["battery_capacity_wh"] < 3000.0
    assert result["seed_comparison"]["seed_is_not_a_hard_limit"] is True
    assert result["physical_sizing"]["solar_array"]["required_active_area_m2"] < 16.0
    assert result["physical_sizing"]["optimized_total_mass_kg"] < 344.822151
    assert result["verification_timeline"]["unmet_load_wh"] == 0.0

    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        output = Path(directory) / "resized.step"
        cad = DetailedSpacecraftCadBuilder().build(
            12,
            output,
            "earth_observation",
            result["selected_config"],
        )
        assert cad["status"] == "pass", cad["failed_checks"]
        topology = cad["solar_array_topology"]
        assert topology["segments_per_wing"] >= 4
        assert topology["segment_length_mm"] <= 1800.0
        assert topology["segment_length_mm"] <= topology["maximum_stowed_segment_length_mm"]
        assert cad["internal_layout"]["status"] == "pass"
        clearance = next(
            item
            for item in cad["checks"]
            if item["check_id"] == "internal_component_clearance"
        )
        assert clearance["status"] == "pass", clearance
        stowed = cad["stowed_configuration"]
        assert stowed["status"] == "pass", stowed["failed_checks"]
        assert Path(stowed["model_file"]).is_file()
        assert {
            "propellant_tank_support_ring_lower",
            "propulsion_valve_manifold",
            "left_solar_root_hinge_pin",
            "left_solar_hold_down_release_lower",
        } <= set(cad["components"])
        containment = next(
            item
            for item in cad["checks"]
            if item["check_id"] == "internal_component_containment"
        )
        assert containment["status"] == "pass", containment
        assert cad["component_envelopes"]["propulsion_tank"]["size_mm"][2] < cad["bus_dimensions_mm"][2]
        assert cad["component_envelopes"]["reaction_wheel_cluster"]["size_mm"][2] < cad["bus_dimensions_mm"][2]
    print("PLATFORM RESIZING TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
