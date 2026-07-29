from typing import Any

from spacecraft_design.engineering.simulation_backends import (
    GmatOrbitEvaluator,
    NumericalOrbitEvaluator,
    SimulationBackendRegistry,
)
from spacecraft_design.engineering.structural_screening import (
    EquivalentStructureEvaluator,
    StructuralJointEvaluator,
)
from spacecraft_design.engineering.structural_fem import StructuralFemEvaluator


class EngineeringSimulationEvaluator:
    def evaluate(
        self, mission_config: dict[str, Any], simulation_config: dict[str, Any]
    ) -> dict[str, Any]:
        orbit = NumericalOrbitEvaluator().evaluate(
            mission_config, simulation_config["orbit_numerical"]
        )
        gmat_config = simulation_config["backends"]["orbit"].get("gmat", {})
        orbit_gmat = GmatOrbitEvaluator().evaluate(
            mission_config, orbit, gmat_config
        )
        structure = EquivalentStructureEvaluator().evaluate(
            mission_config, simulation_config["structure_screening"]
        )
        structure_joint = StructuralJointEvaluator().evaluate(
            mission_config, simulation_config["structure_joint_screening"]
        )
        structure_fem_config = simulation_config["backends"]["structure"].get("fem", {})
        structure_fem = StructuralFemEvaluator().evaluate(
            mission_config, structure, structure_fem_config
        )
        return {
            "agent": "EngineeringSimulationAgent",
            "status": "pass"
            if orbit["status"] == "pass"
            and orbit_gmat["status"] in {"pass", "disabled", "unavailable"}
            and structure["status"] == "pass"
            and structure_joint["status"] in {"pass", "disabled"}
            and structure_fem["status"] in {"pass", "disabled", "unavailable"}
            else "fail",
            "backend_registry": SimulationBackendRegistry().inspect(simulation_config),
            "orbit_numerical": orbit,
            "orbit_gmat": orbit_gmat,
            "structure_screening": structure,
            "structure_joint_screening": structure_joint,
            "structure_fem": structure_fem,
        }
