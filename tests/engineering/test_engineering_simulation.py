import copy
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.engineering_simulation import (  # noqa: E402
    EngineeringSimulationEvaluator,
    StructuralJointEvaluator,
)
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402


def main() -> int:
    config = yaml.safe_load(
        (ROOT / "configs" / "simulation.yaml").read_text(encoding="utf-8")
    )
    evaluator = EngineeringSimulationEvaluator()
    for profile in ("earth_observation_leo", "lunar_orbiter"):
        result = evaluator.evaluate(load_mission_profile(profile), config)
        assert result["status"] == "pass"
        assert result["orbit_numerical"]["specific_energy_drift"] <= 1.0e-8
        assert result["orbit_numerical"]["radius_drift_percent"] <= 0.05
        assert result["orbit_gmat"]["status"] == "pass"
        assert result["orbit_gmat"]["radius_difference_percent"] <= 0.05
        assert result["structure_screening"]["yield_safety_factor"] >= 1.5
        assert result["structure_screening"]["ultimate_safety_factor"] >= 1.4
        assert result["structure_screening"]["local_buckling_safety_factor"] >= 1.4
        assert result["structure_screening"]["global_buckling_safety_factor"] >= 1.4
        assert len(result["structure_screening"]["load_cases"]) == 2
        assert result["structure_screening"]["first_mode_hz"] >= 25.0
        assert result["structure_screening"]["bus_dimensions_mm"] == [
            100.0,
            200.0,
            300.0,
        ]
        joint = result["structure_joint_screening"]
        assert joint["status"] == "pass"
        assert joint["model"] == "deck_fastener_preload_and_potted_insert_screening"
        assert joint["fasteners_per_deck"] == 16
        assert joint["governing_safety_factor"] >= 1.4
        assert joint["mass_closure"]["status"] == "pass"
        assert joint["mass_closure"]["estimated_joint_hardware_mass_kg"] > 0
        assert not joint["failed_checks"]
        assert result["structure_fem"]["status"] == "pass"
        assert result["structure_fem"]["assembly_mesh"]["tetrahedron_count"] > 0
        assert result["structure_fem"]["equivalent_bus"]["yield_safety_factor"] >= 1.5
        assert result["structure_fem"]["equivalent_bus"]["first_mode_hz"] >= 25.0
        assert result["structure_fem"]["equivalent_bus"]["maximum_displacement_mm"] > 0
        assert result["structure_fem"]["equivalent_bus"]["maximum_von_mises_stress_mpa"] > 0
        assert abs(result["structure_fem"]["equivalent_bus"]["mass_residual_kg"]) <= 1.0e-6
        assert result["structure_fem"]["mesh_convergence"]["status"] == "pass"
        assert result["structure_fem"]["modal_correlation"]["status"] == "pass"
        shell = result["structure_fem"]["connected_shell_bus"]
        assert shell["status"] == "pass"
        assert shell["node_count"] > 0
        assert shell["bus_shell_element_count"] > 0
        assert shell["deck_shell_element_count"] > 0
        assert shell["joint_model"] == "distributed_deck_edge_beam_connectors"
        assert shell["joint_connector_element_count"] > 0
        assert shell["mass_element_count"] > 0
        assert abs(shell["mass_residual_kg"]) <= 1.0e-6
        assert shell["first_mode_hz"] >= 25.0
        assert shell["correlated_global_mode_index"] > 0
        assert shell["analytical_mode_difference_percent"] <= 25.0
        assert shell["maximum_displacement_mm"] > 0
        assert shell["maximum_von_mises_stress_mpa"] > 0
        assert shell["softened_joint_case"]["status"] == "pass"
        assert shell["softened_joint_case"]["first_mode_hz"] >= 25.0
        assert shell["softened_joint_case"]["mode_drop_percent"] <= 30.0

    weak_structure = copy.deepcopy(config)
    weak_structure["structure_screening"]["wall_thickness_mm"] = 0.02
    rejected = evaluator.evaluate(
        load_mission_profile("earth_observation_leo"), weak_structure
    )
    assert rejected["status"] == "fail"
    assert rejected["structure_screening"]["status"] == "fail"

    joint_config = config["structure_joint_screening"]
    low_preload = copy.deepcopy(joint_config)
    low_preload["preload_per_fastener_n"] = 50.0
    preload_rejected = StructuralJointEvaluator().evaluate(
        load_mission_profile("earth_observation_leo"), low_preload
    )
    assert preload_rejected["status"] == "fail"
    assert any(
        check["check_id"].endswith("friction_slip")
        and check["status"] == "fail"
        for check in preload_rejected["failed_checks"]
    )

    excessive_hardware = copy.deepcopy(joint_config)
    excessive_hardware["potted_insert_diameter_mm"] = 80.0
    mass_rejected = StructuralJointEvaluator().evaluate(
        load_mission_profile("earth_observation_leo"), excessive_hardware
    )
    assert mass_rejected["status"] == "fail"
    assert any(
        check["check_id"] == "joint_hardware_within_structure_mass_budget"
        for check in mass_rejected["failed_checks"]
    )
    print("ENGINEERING SIMULATION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
