import sys
import tempfile
import copy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.spacecraft_cad import DetailedSpacecraftCadBuilder  # noqa: E402
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator  # noqa: E402


def main() -> int:
    result = CrossDomainCouplingEvaluator().synchronize(
        load_mission_profile("leo_communications_demo")
    )
    sizing = result["physical_sizing"]
    assert sizing["status"] == "pass", sizing["failed_checks"]
    assert sizing["volume_limit_active"] is False
    assert sizing["legacy_unit_size_geometry_ignored"] is True
    assert sizing["actual_bus_volume_l"] > 12.0
    assert sizing["mass_limit_active"] is False
    assert sizing["mass_limit_kg"] is None
    assert sizing["reference_mass_kg"] == 25.0
    assert sizing["battery"]["minimum_pack_volume_l"] >= 1.0
    assert sizing["propulsion"]["minimum_tank_internal_volume_l"] > 0.7
    assert sizing["solar_array"]["required_active_area_m2"] > 0.7

    mission = result["selected_config"]
    with_propulsion = MissionTimelineSimulator().simulate(mission)
    without_propulsion = copy.deepcopy(mission)
    without_propulsion["operations"]["schedule"]["mode_definitions"][
        "orbit_correction"
    ]["active_loads"].remove("propulsion")
    without_propulsion_result = MissionTimelineSimulator().simulate(
        without_propulsion
    )
    assert with_propulsion["energy_accounting"]["load_energy_wh"] > without_propulsion_result[
        "energy_accounting"
    ]["load_energy_wh"]
    assert (
        with_propulsion["energy_accounting"]["load_energy_wh"]
        - without_propulsion_result["energy_accounting"]["load_energy_wh"]
        >= 1.6
    )
    with tempfile.TemporaryDirectory() as temporary_directory:
        output = Path(temporary_directory) / "mass_optimized.step"
        cad = DetailedSpacecraftCadBuilder().build(
            12, output, "leo_communications", mission
        )
        assert cad["status"] == "pass", cad["failed_checks"]
        assert cad["bus_dimensions_mm"] == sizing["bus_dimensions_mm"]
        assert "propulsion_control_module" in cad["components"]
        assert {
            envelope["material"]
            for envelope in cad["component_envelopes"].values()
        } >= {
            "aluminum_7075_t6",
            "cfrp_aluminum_honeycomb",
            "lithium_ion_pack_fr4_aluminum",
            "titanium_6al4v_tank_and_aluminum_valves",
        }
        check_ids = {item["check_id"] for item in cad["checks"]}
        assert "battery_volume_density_closure" in check_ids
        assert "propellant_tank_volume_closure" in check_ids
        assert "propulsion_envelope_volume_closure" in check_ids

    print("PHYSICAL SIZING TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
