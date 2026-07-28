import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents import multi_agent  # noqa: E402


class ProposedRecovery:
    def evaluate(self, mission_config, state, robustness_result, config):
        selected = copy.deepcopy(mission_config)
        selected["budgets"]["telecom"]["antenna_robustness_gain_reserve_db"] = 2.0
        return {
            "status": "proposed",
            "selected_config": selected,
            "selected_action": {"action_id": "antenna_aperture_reserve"},
            "recovery_demands": [
                {
                    "check_id": "telecom_link_margin",
                    "target_robust_margin": 1.0,
                }
            ],
            "unresolved_demands": [],
        }


class FailedPostRecovery:
    def evaluate(self, mission_config, state, config):
        return {
            "status": "fail",
            "governing_check_id": "telecom_link_margin",
            "governing_robust_margin": -0.5,
            "checks": [
                {"check_id": "telecom_link_margin", "robust_margin": -0.5}
            ],
        }


class PassingRecalculation:
    def run(self, context):
        return {"status": "pass"}


def main() -> int:
    mission = {
        "mission": {
            "mission_name": "Recovery transaction test",
            "unit_size": 12,
            "mission_lifetime_days": 365,
            "target_orbit": "LEO",
            "payload": "test",
            "model_file_name": "test.step",
        },
        "requirements": {"requirements": [{"requirement_id": "REQ-001"}]},
        "system_robustness": {"uncertainty": {"telecom_link_degradation_db": 1.0}},
        "budgets": {"telecom": {"required_margin_db": 3.0}},
    }
    baseline_state = {"system_robustness": {"status": "fail"}, "sentinel": {"value": 7}}
    context = multi_agent.AgentContext(
        agent_config={},
        mission_config=copy.deepcopy(mission),
        constraints={"constraints": {"robustness": {}}},
        verification_rules={},
        workflow_config={},
        design_input=multi_agent.MissionDesignInput.from_config(mission),
        capability_route={},
        state=copy.deepcopy(baseline_state),
    )
    multi_agent.RobustnessRecoveryEvaluator = ProposedRecovery
    multi_agent.SystemRobustnessEvaluator = FailedPostRecovery
    for name in (
        "TelecomAntennaAgent",
        "StructureCadAgent",
        "EngineeringSimulationAgent",
        "ThermalAgent",
        "MassAgent",
        "AttitudePayloadDynamicsAgent",
        "AttitudeSolarPowerAgent",
        "OperationsAgent",
        "PhysicsConstraintAgent",
        "PowerAgent",
        "TelecomAgent",
        "OrbitPropulsionAgent",
        "AdcsAgent",
    ):
        setattr(multi_agent, name, PassingRecalculation)

    result = multi_agent.RobustnessRecoveryAgent().run(context)
    assert result["status"] == "blocked"
    assert result["rolled_back"] is True
    assert result["unresolved_demands"] == result["recovery_demands"]
    assert result["immutable_inputs_preserved"] is True
    assert context.mission_config == mission
    assert context.state == baseline_state
    print("ROBUSTNESS RECOVERY TRANSACTION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
