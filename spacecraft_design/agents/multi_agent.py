import copy
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

import yaml

from spacecraft_design.workflow.design_loop import DesignLoopController
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator
from spacecraft_design.missions.mission_profiles import DEFAULT_PROFILE, load_mission_profile
from spacecraft_design.missions.mission_routing import MissionCapabilityRouter
from spacecraft_design.gates.mission_design_contract import (
    MissionDesignContractEvaluator,
    TaskOpenItemClosureEvaluator,
)
from spacecraft_design.agents.capability_resource_arbitration import CapabilityResourceArbitrator
from spacecraft_design.gates.product_evidence import ProductEvidenceEvaluator
from spacecraft_design.gates.evidence_parameter_promotion import EvidenceParameterPromotionEvaluator
from spacecraft_design.integration.product_interface_budget import (
    ProductInterfaceBudgetReconciler,
    get_nested,
    set_nested,
)
from spacecraft_design.engineering.physical_sizing import MassVolumeSizingEvaluator
from spacecraft_design.integration.product_assembly_integration import ProductAssemblyIntegrationEvaluator
from spacecraft_design.integration.product_geometry_allocation import ProductGeometryAllocationEvaluator
from spacecraft_design.integration.product_installed_interface import ProductInstalledInterfaceEvaluator
from spacecraft_design.agents.cross_domain_routing import CrossDomainRoutingEvaluator
from spacecraft_design.integration.electrical_interface_integrity import ElectricalInterfaceIntegrityEvaluator
from spacecraft_design.engineering.long_horizon_planning import LongHorizonPlanner
from spacecraft_design.workflow.incremental_execution import IncrementalExecutionSession
from spacecraft_design.engineering.operations_event_bus import OperationsEventBus
from spacecraft_design.engineering.operations_runtime import OperationsRuntimeController
from spacecraft_design.integration.message_transports import MessageTransport, ReliableMessageTransport
from spacecraft_design.gates.physics_constraints import (
    PhysicsConstraintEvaluator,
    RobustnessRecoveryEvaluator,
    SystemRobustnessEvaluator,
)
from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator
from spacecraft_design.integration.payload_interfaces import PayloadInterfaceEvaluator
from spacecraft_design.engineering.payload_modes import PayloadModeMatrixEvaluator
from spacecraft_design.engineering.platform_resizing import OperationalPlatformResizingEvaluator
from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator
from spacecraft_design.agents.specialist_negotiation import SpecialistNegotiationController
from spacecraft_design.engineering.engineering_simulation import EngineeringSimulationEvaluator
from spacecraft_design.engineering.transient_thermal import MultiNodeThermalEvaluator
from spacecraft_design.engineering.attitude_payload_dynamics import AttitudePayloadDynamicsEvaluator
from spacecraft_design.engineering.solar_power_coupling import AttitudeSolarPowerEvaluator
from spacecraft_design.engineering.solar_array_architecture import (
    SolarArrayArchitectureEvaluator,
    SolarArrayDeploymentEvaluator,
)
from spacecraft_design.engineering.propulsion_transient import PropulsionTransientEvaluator
from spacecraft_design.engineering.propulsion_architecture import PropulsionArchitectureEvaluator
from spacecraft_design.engineering.propulsion_nozzle import PropulsionNozzleEvaluator
from spacecraft_design.engineering.telecom_antenna import (
    TelecomAntennaGeometryEvaluator,
    TelecomLinkBudgetEvaluator,
)
from spacecraft_design.engineering.telecom_antenna_deployment import (
    GroundSegmentEvidenceEvaluator,
    TelecomAntennaDeploymentEvaluator,
)
from spacecraft_design.engineering.spacecraft_cad import DetailedSpacecraftCadBuilder
from rag.hybrid_retriever import retrieve
from rag.web_search import web_search
from spacecraft_design.integration.settings import PROJECT_ROOT
from rag.common import CONSTRAINT_CARDS_FILE


class EphemerisSourceResolver:
    def resolve(self, config: dict[str, Any]) -> dict[str, Any]:
        source = config.get("ephemeris_source", {})
        enabled = source.get("web_discovery_enabled", False) or os.getenv(
            "EPHEMERIS_WEB_DISCOVERY", "0"
        ).lower() in {"1", "true", "yes"}
        if not enabled:
            return {"mode": "offline_analytical", "status": "not_requested", "results": [], "note": "Deterministic analytical propagation used; no numerical ephemeris fetched."}
        try:
            payload = web_search(source["discovery_query"], max_results=5)
            return {"mode": "web_source_discovery", "status": "available" if payload.get("results") else "no_results", "provider": payload.get("provider"), "results": payload.get("results", []), "note": "Search results are provenance candidates only and are not parsed as numerical ephemeris."}
        except Exception as exc:
            return {"mode": "offline_analytical", "status": "fallback", "results": [], "error": str(exc), "note": "Web discovery failed; deterministic analytical propagation retained."}


class TraceabilityBuilder:
    def build(self, mission_config: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
        payload = mission_config.get("requirements", {})
        rule_results = {item["rule_id"]: item for item in state.get("verification", {}).get("rule_results", [])}
        records = []
        for requirement in payload.get("requirements", []):
            paths = requirement.get("mapped_paths", [])
            rules = requirement.get("verification_rules", [])
            mapped = {path: get_nested(mission_config, path) for path in paths}
            verification = [rule_results[rule] for rule in rules if rule in rule_results]
            if requirement.get("status") == "knowledge_gap_unmodeled": status = "unverified_gap"
            elif rules and len(verification) != len(rules): status = "verification_missing"
            elif verification and all(item["status"] == "pass" for item in verification): status = "verified"
            elif verification: status = "failed"
            elif mapped: status = "allocated_unverified"
            else: status = "unmapped"
            records.append({"requirement_id": requirement["requirement_id"], "statement": requirement["statement"], "category": requirement["category"], "source": requirement.get("source", "user"), "mapped_values": mapped, "verification_rules": rules, "verification_results": verification, "status": status})
        verified = sum(item["status"] == "verified" for item in records)
        traceable = sum(item["status"] in {"verified", "allocated_unverified", "failed"} for item in records)
        return {"request_id": payload.get("request_id"), "requirement_count": len(records), "traceable_count": traceable, "verified_count": verified, "traceability_coverage": round(traceable / len(records), 4) if records else 0.0, "verification_coverage": round(verified / len(records), 4) if records else 0.0, "gaps": payload.get("gaps", []), "conflicts": payload.get("conflicts", []), "records": records}
from spacecraft_design.integration.tools import (
    calculate_link_budget,
    calculate_mass_budget,
    calculate_power_budget,
    evaluate_adcs_pointing,
    estimate_delta_v,
)


CONFIG_DIR = PROJECT_ROOT / "configs"


def load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def merge_nested_config(
    base: dict[str, Any], overrides: dict[str, Any]
) -> dict[str, Any]:
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merge_nested_config(base[key], value)
        else:
            base[key] = value
    return base


def get_nested(data: dict[str, Any], dotted_key: str) -> Any:
    current: Any = data
    for part in dotted_key.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


@dataclass(frozen=True)
class MissionDesignInput:
    mission_name: str
    unit_size: int
    mission_lifetime_days: int
    target_orbit: str
    payload: str
    model_file_name: str

    @classmethod
    def from_config(cls, config: dict[str, Any]) -> "MissionDesignInput":
        mission = config["mission"]
        return cls(
            mission_name=mission["mission_name"],
            unit_size=int(mission["unit_size"]),
            mission_lifetime_days=int(mission["mission_lifetime_days"]),
            target_orbit=mission["target_orbit"],
            payload=mission["payload"],
            model_file_name=mission["model_file_name"],
        )


@dataclass
class AgentContext:
    agent_config: dict[str, Any]
    mission_config: dict[str, Any]
    constraints: dict[str, Any]
    verification_rules: dict[str, Any]
    workflow_config: dict[str, Any]
    design_input: MissionDesignInput
    capability_route: dict[str, Any]
    state: dict[str, Any] = field(default_factory=dict)
    trace: list[dict[str, Any]] = field(default_factory=list)


class WorkflowAgent(Protocol):
    def run(self, context: AgentContext) -> Any:
        ...


class KnowledgeAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        config = context.agent_config["agents"]["knowledge"]
        evidence = []
        queries = context.mission_config["scenario"].get("knowledge_queries")
        if not queries:
            queries = context.capability_route.get(
                "default_knowledge_queries", config.get("default_queries", [])
            )
        for query in queries:
            payload = retrieve(query, top_k=3, allow_web_search=True)
            evidence.append(
                {
                    "query": query,
                    "constraint_results": payload.get("constraint_results", []),
                    "local_results": payload["local_results"],
                    "web_search": payload["web_search"],
                }
            )
        return {
            "agent": "KnowledgeAgent",
            "role": config["role"],
            "strategy": (
                "Constraint cards first; evidence chunks remain traceable; case reports "
                "must not be copied; WebSearch is reserved for current external evidence."
            ),
            "evidence": evidence,
        }


class CapabilityRouterAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return {"agent": "CapabilityRouterAgent", **context.capability_route}


class CapabilityResourceArbitrationAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return CapabilityResourceArbitrator().evaluate(
            context.mission_config,
            context.capability_route,
        )


class MissionAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        design_input = context.design_input
        telecom_constraints = context.constraints["constraints"]["telecom"]
        scenario = context.mission_config["scenario"]
        arbitration = context.state.get("capability_arbitration", {})
        return {
            "agent": "MissionAgent",
            "scenario_id": scenario["id"],
            "central_body": scenario["central_body"],
            "mission_name": design_input.mission_name,
            "mission_goal": scenario["mission_goal"],
            "target_orbit": design_input.target_orbit,
            "mission_lifetime_days": design_input.mission_lifetime_days,
            "payload": design_input.payload,
            "capabilities": list(context.capability_route["capabilities"]),
            "resource_domains": arbitration.get("resource_domains", []),
            "scheduling_constraints": arbitration.get(
                "scheduling_constraints", []
            ),
            "key_constraints": [
                "No fixed mass or deployer-volume gate is active; wet mass is "
                "an optimization objective after physical closure.",
                f"{scenario['communication_context']} shall retain at least "
                f"{telecom_constraints['minimum_link_margin_db']} dB link margin.",
                *scenario.get("key_constraints", []),
            ],
        }


class MissionDesignContractAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return MissionDesignContractEvaluator().evaluate(
            context.mission_config,
            context.capability_route,
        )


class TaskOpenItemClosureAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return TaskOpenItemClosureEvaluator().evaluate(
            context.mission_config,
            context.state,
        )


class ProductEvidenceAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return ProductEvidenceEvaluator(PROJECT_ROOT).evaluate(
            context.mission_config
        )


class EvidenceParameterPromotionAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return EvidenceParameterPromotionEvaluator().evaluate(
            context.mission_config,
            context.state.get("product_evidence", {}),
        )


class ProductInterfaceBudgetAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = ProductInterfaceBudgetReconciler().reconcile(
            context.mission_config,
            context.state.get("evidence_parameter_promotion", {}),
            context.state.get("product_assembly_integration", {}),
        )
        selected_config = result.pop("selected_config")
        if result["status"] == "applied":
            committed_minima = {
                patch["path"]: patch["value"]
                for patch in result["budget_patches"]
            }
            context.mission_config = selected_config
            recoupled = CrossDomainCouplingEvaluator().synchronize(
                context.mission_config
            )
            context.mission_config = recoupled.pop("selected_config")
            context.state["cross_domain_coupling"] = recoupled
            resized = OperationalPlatformResizingEvaluator().synchronize(
                context.mission_config
            )
            context.mission_config = resized.pop("selected_config")
            minimum_checks = []
            for path, minimum_value in committed_minima.items():
                current_value = get_nested(context.mission_config, path)
                if isinstance(current_value, (int, float)):
                    set_nested(
                        context.mission_config,
                        path,
                        max(float(current_value), float(minimum_value)),
                    )
                actual_value = get_nested(context.mission_config, path)
                minimum_checks.append(
                    {
                        "path": path,
                        "minimum_value": minimum_value,
                        "actual_value": actual_value,
                        "status": (
                            "pass"
                            if isinstance(actual_value, (int, float))
                            and float(actual_value) >= float(minimum_value)
                            else "fail"
                        ),
                    }
                )
            context.mission_config, physical_sizing = (
                MassVolumeSizingEvaluator().synchronize(context.mission_config)
            )
            resized["physical_sizing"] = physical_sizing
            resized["product_budget_minima_reapplied"] = minimum_checks
            context.state["platform_resizing"] = resized
            solar = SolarArrayArchitectureEvaluator().optimize(
                context.mission_config
            )
            context.mission_config = solar.pop("selected_config")
            context.state["solar_array_architecture"] = solar
            result["downstream_recoupling"] = {
                "cross_domain_coupling": recoupled["status"],
                "platform_resizing": resized["status"],
                "solar_array_architecture": solar["status"],
            }
            result["downstream_budget_minima"] = minimum_checks
            context.design_input = MissionDesignInput.from_config(
                context.mission_config
            )
        return result


class ProductAssemblyIntegrationAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = ProductAssemblyIntegrationEvaluator().integrate(
            context.mission_config,
            context.state.get("evidence_parameter_promotion", {}),
        )
        selected_config = result.pop("selected_config")
        if result["status"] == "applied":
            context.mission_config = selected_config
            context.design_input = MissionDesignInput.from_config(selected_config)
        return result


class ProductGeometryAllocationAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = ProductGeometryAllocationEvaluator().allocate(
            context.mission_config,
            context.state.get("evidence_parameter_promotion", {}),
            context.state.get("product_assembly_integration", {}),
        )
        selected_config = result.pop("selected_config")
        if result["status"] == "applied":
            context.mission_config = selected_config
            recoupled = CrossDomainCouplingEvaluator().synchronize(
                context.mission_config
            )
            context.mission_config = recoupled.pop("selected_config")
            context.state["cross_domain_coupling"] = recoupled
            platform_resizing = context.state.get("platform_resizing", {})
            platform_resizing["physical_sizing"] = recoupled["physical_sizing"]
            platform_resizing["product_geometry_reflow"] = True
            context.state["platform_resizing"] = platform_resizing
            solar = SolarArrayArchitectureEvaluator().optimize(
                context.mission_config
            )
            context.mission_config = solar.pop("selected_config")
            context.state["solar_array_architecture"] = solar
            result["downstream_recoupling"] = {
                "cross_domain_coupling": recoupled["status"],
                "physical_sizing": recoupled["physical_sizing"]["status"],
                "solar_array_architecture": solar["status"],
            }
            context.design_input = MissionDesignInput.from_config(
                context.mission_config
            )
        return result


class ProductInstalledInterfaceAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = ProductInstalledInterfaceEvaluator().allocate(
            context.mission_config,
            context.state.get("evidence_parameter_promotion", {}),
            context.state.get("product_geometry_allocation", {}),
        )
        selected_config = result.pop("selected_config")
        if result["status"] == "applied":
            context.mission_config = selected_config
            context.design_input = MissionDesignInput.from_config(selected_config)
        return result


class CrossDomainRoutingAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = CrossDomainRoutingEvaluator().allocate(
            context.mission_config,
            context.state.get("evidence_parameter_promotion", {}),
            context.state.get("product_installed_interface", {}),
        )
        selected_config = result.pop("selected_config")
        if result["status"] == "applied":
            context.mission_config = selected_config
            context.design_input = MissionDesignInput.from_config(selected_config)
        return result


class ElectricalInterfaceIntegrityAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = ElectricalInterfaceIntegrityEvaluator().evaluate(
            context.mission_config,
            context.state.get("evidence_parameter_promotion", {}),
            context.state.get("cross_domain_routing", {}),
        )
        selected_config = result.pop("selected_config")
        if result["status"] == "applied":
            context.mission_config = selected_config
            context.design_input = MissionDesignInput.from_config(selected_config)
        return result


class DesignLoopAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        loop_config = load_yaml(CONFIG_DIR / "design_loop.yaml")
        proposal_mode = context.mission_config.get("scenario", {}).get(
            "proposal_mode"
        )
        if proposal_mode:
            loop_config["proposal"]["mode"] = proposal_mode
        controller = DesignLoopController(
            loop_config=loop_config,
            design_space_config=load_yaml(CONFIG_DIR / "design_space.yaml"),
            architecture_space_config=load_yaml(CONFIG_DIR / "architecture_space.yaml"),
            interface_config=load_yaml(CONFIG_DIR / "interfaces.yaml"),
            constraints=context.constraints,
            verification_rules=context.verification_rules,
            knowledge_config=load_yaml(CONFIG_DIR / "knowledge_reasoning.yaml"),
            constraint_cards_path=CONSTRAINT_CARDS_FILE,
        )
        result = controller.run(context.mission_config)
        context.mission_config = result["selected_config"]
        context.design_input = MissionDesignInput.from_config(context.mission_config)
        return result


class NegotiationCoordinatorAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        controller = SpecialistNegotiationController(
            load_yaml(CONFIG_DIR / "design_space.yaml")
        )
        result = controller.run(context.mission_config)
        context.mission_config = result["selected_config"]
        context.design_input = MissionDesignInput.from_config(context.mission_config)
        return result


class CrossDomainCouplingAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = CrossDomainCouplingEvaluator().synchronize(context.mission_config)
        context.mission_config = result["selected_config"]
        context.design_input = MissionDesignInput.from_config(context.mission_config)
        return {
            key: value for key, value in result.items() if key != "selected_config"
        }


class ObservationPerformanceAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = ObservationPerformanceEvaluator().synchronize(context.mission_config)
        context.mission_config = result["selected_config"]
        return {
            key: value for key, value in result.items() if key != "selected_config"
        }


class PayloadInterfaceAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        performance = context.state.get("observation_performance", {})
        closure = performance.get("interface_closure")
        if closure is not None:
            return closure
        return PayloadInterfaceEvaluator().synchronize(
            context.mission_config,
            performance.get("payload_results", {}),
        )


class PayloadModeMatrixAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        performance = context.state.get("observation_performance", {})
        closure = performance.get("mode_matrix_closure")
        if closure is not None:
            return closure
        result = PayloadModeMatrixEvaluator().synchronize(
            context.mission_config,
            performance,
        )
        context.mission_config = result["selected_config"]
        return {
            key: value for key, value in result.items()
            if key != "selected_config"
        }


class OperationalPlatformResizingAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = OperationalPlatformResizingEvaluator().synchronize(
            context.mission_config
        )
        context.mission_config = result.pop("selected_config")
        if result.get("applicable", False):
            recoupled = CrossDomainCouplingEvaluator().synchronize(
                context.mission_config
            )
            context.mission_config = recoupled.pop("selected_config")
            context.state["cross_domain_coupling"] = recoupled
            result["recoupled_geometry_dynamics"] = recoupled[
                "geometry_dynamics"
            ]
        context.design_input = MissionDesignInput.from_config(context.mission_config)
        return result


class SolarArrayArchitectureAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = SolarArrayArchitectureEvaluator().optimize(context.mission_config)
        context.mission_config = result.pop("selected_config")
        context.design_input = MissionDesignInput.from_config(context.mission_config)
        return result


class SolarArrayDeploymentAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return SolarArrayDeploymentEvaluator().evaluate(
            context.mission_config,
            context.state["solar_array_architecture"],
            context.state["platform_resizing"],
        )


class PropulsionArchitectureAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = PropulsionArchitectureEvaluator().optimize(context.mission_config)
        context.mission_config = result.pop("selected_config")
        context.design_input = MissionDesignInput.from_config(context.mission_config)
        return result


class PropulsionGeometryAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = PropulsionNozzleEvaluator().synchronize(context.mission_config)
        context.mission_config = result.pop("selected_config")
        context.design_input = MissionDesignInput.from_config(context.mission_config)
        return result


class TelecomAntennaAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = TelecomAntennaGeometryEvaluator().evaluate(context.mission_config)
        selected_config = result.pop("selected_config")
        if result["status"] == "applied":
            context.mission_config = selected_config
            context.design_input = MissionDesignInput.from_config(selected_config)
        return result


class GroundSegmentEvidenceAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return GroundSegmentEvidenceEvaluator().evaluate(context.mission_config)


class TelecomAntennaDeploymentAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return TelecomAntennaDeploymentEvaluator().evaluate(
            context.mission_config,
            context.state["telecom_antenna"],
            context.state["structure"],
            context.state["attitude_payload_dynamics"],
        )


class EngineeringSimulationAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        simulation_config = load_yaml(CONFIG_DIR / "simulation.yaml")
        merge_nested_config(
            simulation_config,
            context.mission_config.get("simulation_overrides", {}),
        )
        return EngineeringSimulationEvaluator().evaluate(
            context.mission_config,
            simulation_config,
        )


class PhysicsConstraintAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return PhysicsConstraintEvaluator().evaluate(
            context.mission_config,
            context.state.get("thermal"),
            context.state.get("attitude_payload_dynamics"),
            context.state.get("attitude_solar_power"),
            context.state.get("propulsion_geometry"),
        )


class SystemRobustnessAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return SystemRobustnessEvaluator().evaluate(
            context.mission_config,
            context.state,
            context.constraints["constraints"]["robustness"],
        )


class RobustnessRecoveryAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        robustness_config = context.constraints["constraints"]["robustness"]
        baseline_config = copy.deepcopy(context.mission_config)
        baseline_design_input = context.design_input
        baseline_state = copy.deepcopy(context.state)
        result = RobustnessRecoveryEvaluator().evaluate(
            context.mission_config,
            context.state,
            context.state["system_robustness"],
            robustness_config,
        )
        selected_config = result.pop("selected_config")
        if result["status"] != "proposed":
            return result
        context.mission_config = selected_config
        context.design_input = MissionDesignInput.from_config(selected_config)
        action_id = result["selected_action"]["action_id"]
        if action_id == "solar_array_power_reserve":
            context.mission_config, physical_sizing = (
                MassVolumeSizingEvaluator().synchronize(context.mission_config)
            )
            platform_state = copy.deepcopy(context.state.get("platform_resizing", {}))
            platform_state["physical_sizing"] = physical_sizing
            platform_state["robustness_recovery_reflow"] = True
            context.state["platform_resizing"] = platform_state
            recalculations = [
                ("cross_domain_coupling", CrossDomainCouplingAgent),
                ("solar_array_architecture", SolarArrayArchitectureAgent),
                ("solar_array_deployment", SolarArrayDeploymentAgent),
                ("mass", MassAgent),
                ("attitude_payload_dynamics", AttitudePayloadDynamicsAgent),
                ("attitude_solar_power", AttitudeSolarPowerAgent),
                ("operations", OperationsAgent),
                ("power", PowerAgent),
                ("physics", PhysicsConstraintAgent),
            ]
        elif action_id == "battery_capacity_reserve":
            context.mission_config, physical_sizing = (
                MassVolumeSizingEvaluator().synchronize(context.mission_config)
            )
            platform_state = copy.deepcopy(context.state.get("platform_resizing", {}))
            platform_state["physical_sizing"] = physical_sizing
            platform_state["robustness_recovery_reflow"] = True
            context.state["platform_resizing"] = platform_state
            recalculations = [
                ("cross_domain_coupling", CrossDomainCouplingAgent),
                ("mass", MassAgent),
                ("attitude_payload_dynamics", AttitudePayloadDynamicsAgent),
                ("attitude_solar_power", AttitudeSolarPowerAgent),
                ("operations", OperationsAgent),
                ("power", PowerAgent),
                ("physics", PhysicsConstraintAgent),
            ]
        else:
            recalculations = [
                ("telecom_antenna", TelecomAntennaAgent),
                ("ground_segment_evidence", GroundSegmentEvidenceAgent),
                ("structure", StructureCadAgent),
                ("engineering_simulation", EngineeringSimulationAgent),
                ("thermal", ThermalAgent),
                ("mass", MassAgent),
                ("attitude_payload_dynamics", AttitudePayloadDynamicsAgent),
                ("telecom_antenna_deployment", TelecomAntennaDeploymentAgent),
                ("attitude_solar_power", AttitudeSolarPowerAgent),
                ("operations", OperationsAgent),
                ("physics", PhysicsConstraintAgent),
                ("power", PowerAgent),
                ("telecom", TelecomAgent),
                ("propulsion", OrbitPropulsionAgent),
                ("adcs", AdcsAgent),
            ]
        for state_key, agent_class in recalculations:
            context.state[state_key] = agent_class().run(context)
        post_recovery = SystemRobustnessEvaluator().evaluate(
            context.mission_config,
            context.state,
            robustness_config,
        )
        context.state["system_robustness"] = post_recovery
        demands_closed = all(
            next(
                check["robust_margin"]
                for check in post_recovery["checks"]
                if check["check_id"] == demand["check_id"]
            )
            >= demand["target_robust_margin"]
            for demand in result["recovery_demands"]
        )
        recalculations_passed = all(
            context.state[state_key].get("status")
            not in {"fail", "failed", "blocked", "error", "hold"}
            for state_key, _ in recalculations
        )
        immutable_inputs_preserved = (
            context.mission_config.get("requirements")
            == baseline_config.get("requirements")
            and context.mission_config.get("system_robustness", {}).get("uncertainty")
            == baseline_config.get("system_robustness", {}).get("uncertainty")
        )
        recovery_passed = (
            post_recovery["status"] == "pass"
            and demands_closed
            and recalculations_passed
            and immutable_inputs_preserved
        )
        result["status"] = (
            "pass"
            if recovery_passed
            else "blocked"
        )
        result["post_recovery_status"] = post_recovery["status"]
        result["post_recovery_governing_check_id"] = post_recovery.get(
            "governing_check_id"
        )
        result["post_recovery_governing_robust_margin"] = post_recovery.get(
            "governing_robust_margin"
        )
        result["recalculated_state_keys"] = [
            state_key for state_key, _ in recalculations
        ]
        result["recalculation_route"] = result["selected_action"].get(
            "recalculation_route", "telecom_geometry"
        )
        result["recalculations_passed"] = recalculations_passed
        result["immutable_inputs_preserved"] = immutable_inputs_preserved
        result["unresolved_demands"] = [] if demands_closed else result["recovery_demands"]
        result["rolled_back"] = not recovery_passed
        if not recovery_passed:
            result["attempted_post_recovery_status"] = post_recovery["status"]
            result["unresolved_demands"] = result["recovery_demands"]
            context.mission_config = baseline_config
            context.design_input = baseline_design_input
            context.state.clear()
            context.state.update(baseline_state)
        return result


class OperationsAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        thermal = context.state.get("thermal", {})
        attitude = context.state.get("attitude_payload_dynamics", {})
        solar_power = context.state.get("attitude_solar_power", {})
        result = MissionTimelineSimulator().simulate(
            context.mission_config,
            thermal.get("heater_load_profile_w"),
            attitude.get("stable_imaging_fraction_by_start_min"),
            solar_power.get("generation_profile_w"),
        )
        return {"agent": "OperationsAgent", **result}


class LongHorizonPlanningAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = LongHorizonPlanner().run(context.mission_config)
        result["ephemeris_source"] = EphemerisSourceResolver().resolve(
            context.mission_config["long_horizon"]
        )
        return {"agent": "LongHorizonPlanningAgent", **result}


class MassAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        mass = context.mission_config["budgets"]["mass"]
        subsystems = mass["subsystems_kg"]
        mass_limit = mass.get("system_limit_kg")
        tool_inputs = {
                "payload_mass_kg": subsystems["payload"],
                "structure_mass_kg": subsystems["structure"],
                "power_mass_kg": subsystems["power"],
                "adcs_mass_kg": subsystems["adcs"],
                "telecom_mass_kg": subsystems["telecom"],
                "propulsion_mass_kg": subsystems["propulsion"],
                "cdh_mass_kg": subsystems["cdh"],
                "thermal_mass_kg": subsystems["thermal"],
        }
        if mass_limit is not None:
            tool_inputs["system_limit_kg"] = mass_limit
        tool_result = calculate_mass_budget.invoke(tool_inputs)
        total_mass = sum(subsystems.values())
        margin = (
            float(mass_limit) - total_mass
            if mass_limit is not None
            else None
        )
        return {
            "agent": "MassAgent",
            "subsystems_kg": subsystems,
            "total_mass_kg": round(total_mass, 3),
            "mass_limit_active": mass_limit is not None,
            "system_limit_kg": mass_limit,
            "reference_mass_kg": mass.get("reference_mass_kg"),
            "margin_kg": round(margin, 3) if margin is not None else None,
            "optimization_objective": mass.get(
                "objective", "minimize_wet_mass_after_physical_closure"
            ),
            "status": (
                "pass"
                if margin is None or margin >= 0
                else "fail"
            ),
            "tool_result": tool_result,
        }


class PowerAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        power = context.mission_config["budgets"]["power"]
        static_tool_result = calculate_power_budget.invoke(power)
        thermal = context.state.get("thermal", {})
        simulation_hours = float(
            context.mission_config["operations"]["assumptions"]["simulation_duration_hours"]
        )
        average_heater_load_w = float(thermal.get("heater_energy_wh", 0.0)) / simulation_hours
        solar_power = context.state.get("attitude_solar_power", {})
        static_all_loads_w = (
            power["payload_power_w"]
            + power["bus_power_w"]
            + power["telecom_power_w"]
            + power["adcs_power_w"]
            + power["thermal_power_w"]
            + float(power.get("propulsion_power_w", 0.0))
            + average_heater_load_w
        )
        operations = context.state.get("operations", {})
        average_load_w = (
            float(operations["energy_accounting"]["load_energy_wh"])
            / simulation_hours
            if operations
            else static_all_loads_w
        )
        effective_generation_w = float(
            solar_power.get("average_generation_w", power["solar_array_power_w"])
        )
        generation_margin_w = effective_generation_w - average_load_w
        eclipse_energy_wh = average_load_w * power["eclipse_duration_min"] / 60.0
        battery_margin_wh = power["battery_capacity_wh"] - eclipse_energy_wh
        time_domain_result = {
            "average_load_w": round(average_load_w, 3),
            "effective_average_generation_w": round(effective_generation_w, 6),
            "generation_margin_w": round(generation_margin_w, 3),
            "eclipse_energy_wh": round(eclipse_energy_wh, 3),
            "battery_capacity_wh": power["battery_capacity_wh"],
            "battery_margin_wh": round(battery_margin_wh, 3),
            "status": "pass" if generation_margin_w >= 0 and battery_margin_wh >= 0 else "fail",
        }
        tool_result = (
            "Time-domain power result: "
            f"average load {time_domain_result['average_load_w']} W; "
            f"effective average generation {time_domain_result['effective_average_generation_w']} W; "
            f"generation margin {time_domain_result['generation_margin_w']} W; "
            f"eclipse energy {time_domain_result['eclipse_energy_wh']} Wh; "
            f"battery margin {time_domain_result['battery_margin_wh']} Wh; "
            f"status {time_domain_result['status']}."
        )
        return {
            "agent": "PowerAgent",
            "average_load_w": time_domain_result["average_load_w"],
            "static_all_loads_w": round(static_all_loads_w, 3),
            "average_heater_load_w": round(average_heater_load_w, 6),
            "peak_heater_load_w": float(thermal.get("peak_heater_power_w", 0.0)),
            "solar_array_power_w": power["solar_array_power_w"],
            "effective_average_generation_w": time_domain_result["effective_average_generation_w"],
            "generation_margin_w": time_domain_result["generation_margin_w"],
            "eclipse_energy_wh": time_domain_result["eclipse_energy_wh"],
            "battery_capacity_wh": power["battery_capacity_wh"],
            "battery_margin_wh": time_domain_result["battery_margin_wh"],
            "status": time_domain_result["status"],
            "static_tool_result": static_tool_result,
            "time_domain_result": time_domain_result,
            "tool_result": tool_result,
        }


class TelecomAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        telecom = context.mission_config["budgets"]["telecom"]
        antenna_geometry = context.mission_config.get("telecom_antenna_geometry", {})
        effective_tx_gain_dbi = float(
            antenna_geometry.get(
                "effective_tx_gain_dbi", telecom["tx_antenna_gain_dbi"]
            )
        )
        link_inputs = {
            "transmit_power_w": telecom["transmit_power_w"],
            "tx_antenna_gain_dbi": effective_tx_gain_dbi,
            "rx_antenna_gain_dbi": telecom["rx_antenna_gain_dbi"],
            "frequency_ghz": telecom["frequency_ghz"],
            "distance_km": telecom["distance_km"],
            "required_margin_db": telecom["required_margin_db"],
        }
        tool_result = calculate_link_budget.invoke(link_inputs)
        import math

        physical_link = TelecomLinkBudgetEvaluator().evaluate(
            context.mission_config, effective_tx_gain_dbi
        )

        free_space_loss_db = (
            92.45
            + 20.0 * math.log10(float(telecom["distance_km"]))
            + 20.0 * math.log10(float(telecom["frequency_ghz"]))
        )
        received_power_dbw = (
            10.0 * math.log10(float(telecom["transmit_power_w"]))
            + effective_tx_gain_dbi
            + float(telecom["rx_antenna_gain_dbi"])
            - free_space_loss_db
        )
        legacy_link_margin_db = received_power_dbw - (-160.0)
        physical_link_active = physical_link.get("model") == "rate_eb_n0_g_over_t"
        link_margin_db = float(
            physical_link.get("link_margin_db", legacy_link_margin_db)
        )
        return {
            "agent": "TelecomAgent",
            "assumptions": telecom,
            "boresight_tx_gain_dbi": round(
                float(
                    antenna_geometry.get(
                        "achieved_gain_dbi", telecom["tx_antenna_gain_dbi"]
                    )
                ),
                9,
            ),
            "pointing_loss_db": round(
                float(antenna_geometry.get("pointing_loss_db", 0.0)), 9
            ),
            "fixed_antenna_rf_loss_db": round(
                float(antenna_geometry.get("fixed_rf_loss_db", 0.0)), 9
            ),
            "effective_tx_antenna_gain_dbi": round(effective_tx_gain_dbi, 9),
            "effective_eirp_dbw": round(
                10.0 * math.log10(float(telecom["transmit_power_w"]))
                + effective_tx_gain_dbi,
                9,
            ),
            "antenna_geometry_id": antenna_geometry.get("geometry_id"),
            "link_model": physical_link.get(
                "model", "legacy_received_power_threshold"
            ),
            "physical_link": physical_link,
            "carrier_to_noise_density_db_hz": physical_link.get(
                "carrier_to_noise_density_db_hz"
            ),
            "achieved_eb_n0_db": physical_link.get("achieved_eb_n0_db"),
            "maximum_supported_rate_mbps": physical_link.get(
                "maximum_supported_rate_mbps"
            ),
            "tool_result": tool_result,
            "free_space_loss_db": round(free_space_loss_db, 3),
            "received_power_dbw": round(received_power_dbw, 3),
            "link_margin_db": round(link_margin_db, 3),
            "required_margin_db": float(telecom["required_margin_db"]),
            "status": (
                physical_link["status"]
                if physical_link_active
                else (
                    "pass"
                    if link_margin_db >= float(telecom["required_margin_db"])
                    else "fail"
                )
            ),
        }


class OrbitPropulsionAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = PropulsionTransientEvaluator().evaluate(
            context.mission_config
        )
        return {
            **result,
            "assumptions": context.mission_config["budgets"]["propulsion"],
            "mvp_assumption": context.mission_config["scenario"][
                "propulsion_assumption"
            ],
        }


class ThermalAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return MultiNodeThermalEvaluator().evaluate(context.mission_config)


class AttitudePayloadDynamicsAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return AttitudePayloadDynamicsEvaluator().evaluate(context.mission_config)


class AttitudeSolarPowerAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        return AttitudeSolarPowerEvaluator().evaluate(
            context.mission_config,
            context.state.get("attitude_payload_dynamics"),
        )


class AdcsAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        adcs = context.mission_config["budgets"]["adcs"]
        tool_result = evaluate_adcs_pointing.invoke(
            {
                "payload_pointing_requirement_deg": adcs[
                    "payload_pointing_requirement_deg"
                ],
                "payload_pointing_estimate_deg": adcs[
                    "payload_pointing_estimate_deg"
                ],
                "antenna_pointing_requirement_deg": adcs[
                    "antenna_pointing_requirement_deg"
                ],
                "antenna_pointing_estimate_deg": adcs[
                    "antenna_pointing_estimate_deg"
                ],
                "required_slew_rate_deg_s": adcs["required_slew_rate_deg_s"],
                "max_slew_rate_deg_s": adcs["max_slew_rate_deg_s"],
            }
        )
        payload_margin_deg = (
            adcs["payload_pointing_requirement_deg"]
            - adcs["payload_pointing_estimate_deg"]
        )
        antenna_margin_deg = (
            adcs["antenna_pointing_requirement_deg"]
            - adcs["antenna_pointing_estimate_deg"]
        )
        slew_margin_deg_s = adcs["max_slew_rate_deg_s"] - adcs[
            "required_slew_rate_deg_s"
        ]
        return {
            "agent": "AdcsAgent",
            "assumptions": adcs,
            "payload_pointing_margin_deg": round(payload_margin_deg, 3),
            "antenna_pointing_margin_deg": round(antenna_margin_deg, 3),
            "slew_rate_margin_deg_s": round(slew_margin_deg_s, 3),
            "mode_conflict_policy": (
                "payload_imaging and high_gain_downlink execute in separate time slots "
                "to prevent simultaneous payload, Earth, and Sun pointing conflicts."
            ),
            "status": "pass"
            if payload_margin_deg >= 0
            and antenna_margin_deg >= 0
            and slew_margin_deg_s >= 0
            else "fail",
            "tool_result": tool_result,
        }


class StructureCadAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        design_input = context.design_input
        model_path = PROJECT_ROOT / design_input.model_file_name
        selected_topology = context.state.get("solar_array_architecture", {}).get(
            "selected_topology"
        )
        if selected_topology:
            topology = (
                context.mission_config.setdefault("platform", {})
                .setdefault("physical_assumptions", {})
                .setdefault("solar_array_topology", {})
            )
            topology["resolved_topology"] = copy.deepcopy(selected_topology)
        result = DetailedSpacecraftCadBuilder().build(
            design_input.unit_size,
            model_path,
            context.mission_config.get("scenario", {}).get(
                "family", "earth_observation"
            ),
            context.mission_config,
        )
        cad_constraints = context.constraints["constraints"]["cad"]
        geometry = context.state.get("cross_domain_coupling", {}).get(
            "geometry_dynamics", {}
        )
        return {
            "agent": "StructureCadAgent",
            **result,
            "solar_array_status": cad_constraints["solar_array_status"],
            "mass_properties": geometry,
            "tool_result": (
                f"Detailed STEP assembly generated with {result['component_count']} "
                f"components and {len(result['checks'])} geometry checks."
            ),
        }


class VerificationAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        rule_results = [
            self._evaluate_rule(rule, context.state)
            for rule in context.verification_rules["rules"]
        ]
        failed = [item for item in rule_results if item["status"] == "fail"]
        findings = [item["message"] for item in failed]
        findings.extend(
            [
                "Directional telecom requires ADCS transitions among Earth, payload, and Sun pointing.",
                "CAD includes interface-aware detailed envelopes; fastener preload, connector geometry, harness bend radius, release internals, and joint stiffness remain release-level work.",
            ]
        )
        return {
            "agent": "VerificationAgent",
            "status": "pass" if not failed else "review",
            "rule_results": rule_results,
            "findings": findings,
        }

    @staticmethod
    def _evaluate_rule(rule: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
        actual = get_nested(state, rule["state_key"])
        expected = rule.get("value")
        operator = rule["operator"]
        if actual is None and rule.get("skip_if_missing", False):
            return {
                "rule_id": rule["id"],
                "title": rule["title"],
                "severity": rule["severity"],
                "status": "pass",
                "applicable": False,
                "actual": None,
                "expected": expected,
                "message": "not applicable: no user mass limit",
            }
        if operator == ">=":
            passed = actual is not None and actual >= expected
        elif operator == "<=":
            passed = actual is not None and actual <= expected
        elif operator == "==":
            passed = actual == expected
        elif operator == "contains_all":
            passed = isinstance(actual, list) and all(item in actual for item in expected)
        elif operator == "in":
            passed = actual in expected
        else:
            raise ValueError(f"Unsupported rule operator: {operator}")
        return {
            "rule_id": rule["id"],
            "title": rule["title"],
            "severity": rule["severity"],
            "status": "pass" if passed else "fail",
            "applicable": True,
            "actual": actual,
            "expected": expected,
            "message": "pass" if passed else rule["fail_message"],
        }


class WorkflowConvergenceAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        state = context.state
        config = context.constraints["constraints"]["convergence"]
        checks = [
            self._status_check("mission_contract", state["mission_design_contract"]["status"], ["pass"]),
            self._status_check("specialist_consensus", state["negotiation"]["status"], ["consensus"]),
            self._status_check("physics_closure", state["physics"]["status"], ["pass"]),
            self._status_check("robustness_closure", state["system_robustness"]["status"], ["pass"]),
            self._status_check(
                "robustness_recovery",
                state["robustness_recovery"]["status"],
                ["pass", "not_required"],
            ),
            self._status_check(
                "engineering_simulation",
                state["engineering_simulation"]["status"],
                ["pass"],
            ),
            self._status_check(
                "solar_array_deployment",
                state["solar_array_deployment"]["status"],
                ["pass", "not_applicable"],
            ),
            self._status_check(
                "ground_segment_evidence",
                state["ground_segment_evidence"]["status"],
                ["pass", "not_applicable"],
            ),
            self._status_check(
                "telecom_antenna_deployment",
                state["telecom_antenna_deployment"]["status"],
                ["pass", "not_applicable"],
            ),
            self._status_check("cad_geometry", state["structure"]["status"], ["pass"]),
            self._status_check("final_verification", state["verification"]["status"], ["pass"]),
        ]
        missing_state_keys = [
            key for key in config["required_state_keys"] if key not in state
        ]
        traceability_required = bool(context.mission_config.get("requirements"))
        traceability_status = (
            "pass"
            if traceability_required and "requirements_traceability" in state
            else "not_applicable"
            if not traceability_required
            else "fail"
        )
        if traceability_status == "fail":
            missing_state_keys.append("requirements_traceability")
        core_failed = [item for item in checks if item["status"] == "fail"]
        evidence_statuses = {
            "product_evidence": state["product_evidence"].get("release_gate_status"),
            "parameter_promotion": state["evidence_parameter_promotion"].get(
                "release_gate_status"
            ),
            "system_robustness": state["system_robustness"].get(
                "evidence_gate_status"
            ),
        }
        pdr_allowed = set(config["pdr_allowed_evidence_gate_status"])
        cdr_allowed = set(config["cdr_required_evidence_gate_status"])
        pdr_evidence_failed = {
            key: value
            for key, value in evidence_statuses.items()
            if value not in pdr_allowed
        }
        cdr_evidence_gaps = {
            key: value
            for key, value in evidence_statuses.items()
            if value not in cdr_allowed
        }
        open_item_closure = state["task_open_item_closure"]
        mission_open_items = list(open_item_closure.get("open_items", []))
        recovery_unresolved = list(
            state["robustness_recovery"].get("unresolved_demands", [])
        )
        structure_maturity = state["structure"].get("maturity")
        cdr_blockers = []
        if mission_open_items:
            cdr_blockers.append(
                {
                    "blocker_id": "mission_contract_open_items",
                    "count": len(mission_open_items),
                }
            )
        if cdr_evidence_gaps:
            cdr_blockers.append(
                {
                    "blocker_id": "evidence_not_cdr_closed",
                    "statuses": cdr_evidence_gaps,
                }
            )
        if structure_maturity not in set(config["cdr_structure_maturity"]):
            cdr_blockers.append(
                {
                    "blocker_id": "structure_not_cdr_maturity",
                    "actual": structure_maturity,
                    "required": config["cdr_structure_maturity"],
                }
            )
        ground_cdr_status = state["ground_segment_evidence"].get(
            "cdr_release_status"
        )
        if ground_cdr_status not in {"pass", "not_applicable"}:
            cdr_blockers.append(
                {
                    "blocker_id": "ground_segment_not_cdr_verified",
                    "actual": ground_cdr_status,
                    "open_items": state["ground_segment_evidence"].get(
                        "cdr_blockers", []
                    ),
                }
            )
        antenna_deployment_maturity = state["telecom_antenna_deployment"].get(
            "maturity"
        )
        if state["telecom_antenna_deployment"].get("status") != "not_applicable" and (
            antenna_deployment_maturity
            not in {"qualification_correlated", "flight_qualified"}
        ):
            cdr_blockers.append(
                {
                    "blocker_id": "antenna_deployment_not_cdr_verified",
                    "actual": antenna_deployment_maturity,
                }
            )
        if recovery_unresolved:
            cdr_blockers.append(
                {
                    "blocker_id": "unresolved_robustness_recovery",
                    "count": len(recovery_unresolved),
                }
            )
        can_begin = not core_failed and not missing_state_keys and not pdr_evidence_failed
        pdr_status = (
            "pass"
            if can_begin and not cdr_evidence_gaps and not mission_open_items
            else "pass_with_gaps"
            if can_begin
            else "blocked"
        )
        return {
            "agent": "WorkflowConvergenceAgent",
            "status": "convergence_ready" if can_begin else "not_ready",
            "target_scope": config["target_scope"],
            "can_begin_convergence": can_begin,
            "pdr_support_status": pdr_status,
            "cdr_readiness_status": "pass" if can_begin and not cdr_blockers else "blocked",
            "core_closure_ratio": round(
                sum(item["status"] == "pass" for item in checks) / len(checks), 6
            ),
            "checks": checks,
            "failed_checks": core_failed,
            "missing_state_keys": missing_state_keys,
            "requirements_traceability_status": traceability_status,
            "evidence_statuses": evidence_statuses,
            "pdr_evidence_failures": pdr_evidence_failed,
            "mission_contract_open_item_count": len(mission_open_items),
            "mission_contract_closed_item_count": open_item_closure.get(
                "closed_item_count", 0
            ),
            "unresolved_recovery_count": len(recovery_unresolved),
            "structure_maturity": structure_maturity,
            "cdr_blockers": cdr_blockers,
            "recommended_freeze_scope": [
                "workflow_state_interfaces",
                "agent_registry_and_dependencies",
                "physics_and_robustness_gate_semantics",
                "mission_profile_schema",
                "versioned_delivery_structure",
            ] if can_begin else [],
            "remaining_development_scope": [
                "supplier_evidence_and_parameter_promotion",
                "test_derived_uncertainty_and_model_correlation",
                "additional_domain_recovery_actions_beyond_telecom_and_power_storage",
                "manufacturing_interfaces_and_qualification",
            ],
            "decision": (
                "Begin workflow and PDR-support convergence; retain CDR and "
                "manufacturing blockers as open engineering work."
                if can_begin
                else "Do not freeze the workflow baseline until core failures close."
            ),
        }

    @staticmethod
    def _status_check(
        check_id: str, actual: Any, allowed: list[Any]
    ) -> dict[str, Any]:
        return {
            "check_id": check_id,
            "status": "pass" if actual in allowed else "fail",
            "actual": actual,
            "allowed": allowed,
        }


class DocumentAgent:
    def run(self, context: AgentContext) -> str:
        state = context.state
        mission = state["mission"]
        design_contract = state["mission_design_contract"]
        product_evidence = state["product_evidence"]
        parameter_promotion = state["evidence_parameter_promotion"]
        interface_budget = state["product_interface_budget"]
        product_assembly = state["product_assembly_integration"]
        product_geometry = state["product_geometry_allocation"]
        installed_interfaces = state["product_installed_interface"]
        thermal = state["thermal"]
        attitude = state["attitude_payload_dynamics"]
        solar_power = state["attitude_solar_power"]
        solar_architecture = state["solar_array_architecture"]
        solar_deployment = state["solar_array_deployment"]
        ground_segment = state["ground_segment_evidence"]
        antenna_deployment = state["telecom_antenna_deployment"]
        propulsion_architecture = state["propulsion_architecture"]
        propulsion_geometry = state["propulsion_geometry"]
        operations = state["operations"]
        physics = state["physics"]
        robustness = state["system_robustness"]
        recovery = state["robustness_recovery"]
        open_item_closure = state["task_open_item_closure"]
        convergence = state["convergence_assessment"]
        verification = state["verification"]
        rule_lines = "\n".join(
            f"- {item['rule_id']}: {item['status']} "
            f"(actual={item['actual']}, expected={item['expected']})"
            for item in verification["rule_results"]
        )
        return f"""# {mission['mission_name']} Multi-Agent Design Report

## Mission
- Goal: {mission['mission_goal']}
- Target orbit: {mission['target_orbit']}
- Payload: {mission['payload']}
- Mission lifetime: {mission['mission_lifetime_days']} days

## Autonomous Design
- Mission-contract status: {design_contract['status']}
- Hard requirements: {design_contract['hard_requirement_count']}
- Soft objectives: {len(design_contract['soft_objectives'])}
- Open items: {len(design_contract['open_items'])}
- Closed open items: {open_item_closure['closed_item_count']}
- Remaining open items: {open_item_closure['open_item_count']}
- Product-evidence release gate: {product_evidence['release_gate_status']}
- Product-evidence candidate coverage: {product_evidence.get('candidate_coverage', 1.0):.1%}
- Product-evidence open items: {len(product_evidence.get('open_items', []))}
- Evidence-parameter promotion gate: {parameter_promotion['release_gate_status']}
- Evidence-approved parameter patches: {parameter_promotion.get('approved_patch_count', 0)}
- Product-interface budget transaction: {interface_budget['transaction_status']}
- Product-interface budget patches: {len(interface_budget.get('budget_patches', []))}
- Product-assembly integration: {product_assembly['transaction_status']}
- Quantity-aware product assemblies: {len(product_assembly.get('assemblies', []))}
- Product-geometry transaction: {product_geometry['transaction_status']}
- Product-geometry allocations: {len(product_geometry.get('allocations', []))}
- Product installed-interface transaction: {installed_interfaces['transaction_status']}
- Product installed interfaces: {len(installed_interfaces.get('interfaces', []))}
- Selected candidate: {state['design_loop']['selected_candidate']}
- Design-loop status: {state['design_loop']['status']}
- Negotiation status: {state['negotiation']['status']}
- Observation status: {state['observation_performance']['status']}
- Payload interface status: {state['payload_interfaces']['status']}
- Engineering simulation status: {state['engineering_simulation']['status']}

## Coupled Operations
- Schedule strategy: {operations['schedule_strategy']}
- Minimum battery SOC: {operations['minimum_battery_soc_percent']}%
- Heater energy coupled to timeline: {thermal['heater_energy_wh']} Wh
- Additional electrical load: {operations['additional_load_energy_wh']} Wh
- Unmet electrical load: {operations['unmet_load_wh']} Wh
- Storage margin: {operations['storage_margin_gb']} GB

## Transient Thermal
- Model: {thermal['model']}
- Status: {thermal['status']}
- Node minimum temperatures: {thermal['node_minimum_temperatures_c']} degC
- Node maximum temperatures: {thermal['node_maximum_temperatures_c']} degC
- Peak heater power: {thermal['peak_heater_power_w']} W
- Heater duty cycle: {thermal['heater_duty_cycle']}
- Thermal energy accounting: {thermal['thermal_energy_accounting']}

## Attitude-Payload Dynamics
- Model: {attitude['model']}
- Status: {attitude['status']}
- Transition count: {attitude['transition_count']}
- Failed transitions: {attitude['failed_transition_count']}
- Stable imaging time: {attitude['total_stable_imaging_time_s']} s
- Wheel torque margin: {attitude['torque_margin_nm']} N*m
- Wheel momentum margin: {attitude['momentum_margin_nms']} N*m*s

## Attitude-Coupled Solar Power
- Model: {solar_power['model']}
- Status: {solar_power['status']}
- Generated energy: {solar_power['generated_energy_wh']} Wh
- Effective average generation: {solar_power['average_generation_w']} W
- Average sunlit incidence factor: {solar_power['average_sunlit_incidence_factor']}
- Tracking saturation fraction: {solar_power['tracking_saturation_fraction']}

## Solar Array Architecture
- Selection authority: {solar_architecture['selection_authority']}
- Selected topology: {solar_architecture['selected_topology']['candidate_id']}
- Layout: {solar_architecture['selected_topology']['layout']}
- Panels per wing: {solar_architecture['selected_topology']['panels_per_wing']}
- Deployed span per wing: {solar_architecture['selected_topology']['deployed_span_per_wing_mm']} mm
- Deployed chord per wing: {solar_architecture['selected_topology']['deployed_chord_per_wing_mm']} mm
- Model selection: {solar_architecture['model_selection']}

## Solar Array Deployment
- Status: {solar_deployment['status']}
- Maturity: {solar_deployment['maturity']}
- Required drive torque: {solar_deployment.get('required_drive_torque_nm')} N*m
- Drive torque margin: {solar_deployment.get('drive_torque_margin_nm')} N*m
- Latch torque: {solar_deployment.get('predicted_latch_torque_nm')} N*m
- Sweep clearance: {solar_deployment.get('sweep_clearance_mm')} mm
- Cable service-loop radius: {solar_deployment.get('cable_service_loop_radius_mm')} mm
- Deployed first mode: {solar_deployment.get('deployed_first_mode_hz')} Hz
- Failed checks: {solar_deployment.get('failed_checks')}

## Ground Segment Evidence
- Status: {ground_segment['status']}
- PDR release gate: {ground_segment['release_gate_status']}
- CDR release status: {ground_segment['cdr_release_status']}
- Architecture: {ground_segment.get('architecture')}
- Station count: {ground_segment.get('station_count')}
- Terminal aperture: {ground_segment.get('terminal_aperture_m')} m
- Physical terminal gain: {ground_segment.get('physical_terminal_gain_dbi')} dBi
- Availability target: {ground_segment.get('availability_target')}
- Evidence maturity: {ground_segment.get('evidence_maturity')}
- CDR blockers: {ground_segment.get('cdr_blockers')}

## Telecom Antenna Deployment
- Status: {antenna_deployment['status']}
- Maturity: {antenna_deployment.get('maturity')}
- Required drive torque: {antenna_deployment.get('required_drive_torque_nm')} N*m
- Drive torque margin: {antenna_deployment.get('drive_torque_margin_nm')} N*m
- Hold-down moment margin: {antenna_deployment.get('hold_down_moment_margin_nm')} N*m
- Latch torque: {antenna_deployment.get('predicted_latch_torque_nm')} N*m
- Sweep clearance: {antenna_deployment.get('sweep_clearance_mm')} mm
- Deployed first mode: {antenna_deployment.get('deployed_first_mode_hz')} Hz
- Structural line-of-sight jitter: {antenna_deployment.get('line_of_sight_jitter_deg')} deg
- Failed checks: {antenna_deployment.get('failed_checks')}

## Propulsion Architecture
- Status: {propulsion_architecture.get('status')}
- Model: {propulsion_architecture.get('model')}
- Minimum operational thrust: {propulsion_architecture.get('minimum_operational_thrust_n')} N
- Required single-failure thrust: {propulsion_architecture.get('required_single_failure_thrust_n')} N
- Selected architecture: {propulsion_architecture.get('selected_architecture')}
- Candidate trade: {propulsion_architecture.get('candidates')}

## Propulsion Flowpath Geometry
- Status: {propulsion_geometry.get('status')}
- Model: {propulsion_geometry.get('model')}
- Propellant model: {propulsion_geometry.get('propellant_model')}
- Mass flow: {propulsion_geometry.get('mass_flow_kg_s')} kg/s
- Chamber pressure: {propulsion_geometry.get('chamber_pressure_pa')} Pa
- Throat diameter: {propulsion_geometry.get('nozzle_throat_diameter_mm')} mm
- Flow exit diameter: {propulsion_geometry.get('nozzle_exit_diameter_mm')} mm
- Expansion ratio: {propulsion_geometry.get('expansion_ratio')}
- Minimum regulated tank pressure: {propulsion_geometry.get('minimum_tank_regulated_pressure_pa')} Pa
- Failed checks: {propulsion_geometry.get('failed_checks')}

## Physics Veto
- Status: {physics['status']}
- Electrical conservation residual: {physics['energy_conservation_residual_wh']} Wh
- Thermal conservation residual: {physics['thermal_energy_conservation_residual_j']} J
- Heater coupling residual: {physics['heater_energy_coupling_residual_wh']} Wh
- Solar generation coupling residual: {physics['solar_energy_coupling_residual_wh']} Wh
- Failed checks: {physics['failed_checks']}

## System Robustness
- Status: {robustness['status']}
- Maturity: {robustness['maturity']}
- Evidence gate: {robustness['evidence_gate_status']}
- Governing domain: {robustness['governing_domain']}
- Governing check: {robustness['governing_check_id']}
- Governing robust margin: {robustness['governing_robust_margin']}
- Failed checks: {robustness['failed_checks']}

## Robustness Recovery
- Status: {recovery['status']}
- Reason: {recovery['reason']}
- Selected action: {recovery.get('selected_action')}
- Applied patches: {recovery.get('applied_patches')}
- Post-recovery governing check: {recovery.get('post_recovery_governing_check_id')}
- Post-recovery robust margin: {recovery.get('post_recovery_governing_robust_margin')}

## Task Open-Item Closure
- Status: {open_item_closure['status']}
- Declared items: {open_item_closure['declared_item_count']}
- Closed items: {open_item_closure['closed_item_count']}
- Remaining open items: {open_item_closure['open_item_count']}
- Closure ratio: {open_item_closure['closure_ratio']}
- Closed-item evidence: {open_item_closure['closed_items']}
- Remaining-item evidence: {open_item_closure['open_items']}

## Convergence Assessment
- Status: {convergence['status']}
- Target scope: {convergence['target_scope']}
- Can begin convergence: {convergence['can_begin_convergence']}
- PDR support: {convergence['pdr_support_status']}
- CDR readiness: {convergence['cdr_readiness_status']}
- Core closure ratio: {convergence['core_closure_ratio']}
- CDR blockers: {convergence['cdr_blockers']}
- Decision: {convergence['decision']}

## Subsystem Results
- Mass: {state['mass']['status']}
- Power: {state['power']['status']}
- Telecom: {state['telecom']['status']}
- Propulsion: {state['propulsion']['status']}
- ADCS: {state['adcs']['status']}
- Structure: {state['structure']['status']}
- CAD component count: {state['structure']['component_count']}
- CAD geometry checks: {state['structure']['checks']}
- Long-horizon mandatory completion: {state['long_horizon']['mandatory_completion_ratio']}
- Long-horizon strategy: {state['long_horizon'].get('strategy')}
- Long-horizon mission value ratio: {state['long_horizon'].get('value_ratio')}
- Long-horizon optimization: {state['long_horizon'].get('optimization', {}).get('status')}
- Long-horizon post-solve replay: {state['long_horizon'].get('optimization', {}).get('post_solve_status')}
- Long-horizon robustness: {state['long_horizon'].get('robustness')}
- External tool fingerprints: {state['engineering_simulation'].get('backend_registry', {}).get('external_tool_fingerprints')}

## Verification
{rule_lines}
"""


AGENT_REGISTRY: dict[str, type[WorkflowAgent]] = {
    "capability_router": CapabilityRouterAgent,
    "resource_arbitration": CapabilityResourceArbitrationAgent,
    "mission_design_contract": MissionDesignContractAgent,
    "task_open_item_closure": TaskOpenItemClosureAgent,
    "product_evidence": ProductEvidenceAgent,
    "evidence_parameter_promotion": EvidenceParameterPromotionAgent,
    "product_interface_budget": ProductInterfaceBudgetAgent,
    "product_assembly_integration": ProductAssemblyIntegrationAgent,
    "product_geometry_allocation": ProductGeometryAllocationAgent,
    "product_installed_interface": ProductInstalledInterfaceAgent,
    "cross_domain_routing": CrossDomainRoutingAgent,
    "electrical_interface_integrity": ElectricalInterfaceIntegrityAgent,
    "knowledge": KnowledgeAgent,
    "mission": MissionAgent,
    "design_loop": DesignLoopAgent,
    "negotiation": NegotiationCoordinatorAgent,
    "cross_domain_coupling": CrossDomainCouplingAgent,
    "observation_performance": ObservationPerformanceAgent,
    "payload_interfaces": PayloadInterfaceAgent,
    "payload_modes": PayloadModeMatrixAgent,
    "platform_resizing": OperationalPlatformResizingAgent,
    "solar_array_architecture": SolarArrayArchitectureAgent,
    "solar_array_deployment": SolarArrayDeploymentAgent,
    "propulsion_architecture": PropulsionArchitectureAgent,
    "propulsion_geometry": PropulsionGeometryAgent,
    "telecom_antenna": TelecomAntennaAgent,
    "ground_segment_evidence": GroundSegmentEvidenceAgent,
    "telecom_antenna_deployment": TelecomAntennaDeploymentAgent,
    "engineering_simulation": EngineeringSimulationAgent,
    "physics": PhysicsConstraintAgent,
    "system_robustness": SystemRobustnessAgent,
    "robustness_recovery": RobustnessRecoveryAgent,
    "operations": OperationsAgent,
    "long_horizon": LongHorizonPlanningAgent,
    "mass": MassAgent,
    "power": PowerAgent,
    "telecom": TelecomAgent,
    "orbit_propulsion": OrbitPropulsionAgent,
    "thermal": ThermalAgent,
    "attitude_payload_dynamics": AttitudePayloadDynamicsAgent,
    "attitude_solar_power": AttitudeSolarPowerAgent,
    "adcs": AdcsAgent,
    "structure_cad": StructureCadAgent,
    "verification": VerificationAgent,
    "convergence_assessment": WorkflowConvergenceAgent,
    "document": DocumentAgent,
}


class WorkflowRunner:
    def __init__(self, mission_profile: str | Path | dict[str, Any] = DEFAULT_PROFILE) -> None:
        mission_config = (
            mission_profile
            if isinstance(mission_profile, dict)
            else load_mission_profile(mission_profile)
        )
        capability_route = MissionCapabilityRouter().resolve(mission_config)
        workflow_config = load_yaml(CONFIG_DIR / "workflow.yaml")
        capability_route["execution_plan"] = self._build_execution_plan(
            workflow_config,
            capability_route,
        )
        self.context = AgentContext(
            agent_config=load_yaml(CONFIG_DIR / "agents.yaml"),
            mission_config=mission_config,
            constraints=load_yaml(CONFIG_DIR / "constraints.yaml"),
            verification_rules=load_yaml(CONFIG_DIR / "verification_rules.yaml"),
            workflow_config=workflow_config,
            design_input=MissionDesignInput.from_config(mission_config),
            capability_route=capability_route,
        )

    def run(self, incremental: bool = False) -> str:
        output_root = (
            PROJECT_ROOT / self.context.mission_config["scenario"]["output_root"]
        )
        incremental_session = IncrementalExecutionSession(
            workflow_config=self.context.workflow_config,
            incremental_config=load_yaml(
                CONFIG_DIR / "incremental_execution.yaml"
            ),
            mission_config=self.context.mission_config,
            output_root=output_root,
            project_root=PROJECT_ROOT,
            requested=incremental,
        )
        for step in self.context.workflow_config["steps"]:
            if not step.get("enabled", True):
                continue
            self._check_dependencies(step)
            output = incremental_session.reusable_output(step)
            if output is None:
                output = self._run_step(step)
                incremental_session.record_execution(step, output)
            else:
                timestamp = datetime.now(timezone.utc).isoformat()
                self.context.trace.append(
                    {
                        "step_id": step["id"],
                        "agent": step["agent"],
                        "output_key": step["output_key"],
                        "started_at": timestamp,
                        "finished_at": timestamp,
                        "skipped": True,
                        "cache_hit": True,
                        "output_summary": self._summarize_output(output),
                    }
                )
            self.context.state[step["output_key"]] = output
            if (
                step["output_key"] == "capability_arbitration"
                and output.get("status") != "pass"
            ):
                raise RuntimeError(
                    "Capability resource arbitration failed before design: "
                    + json.dumps(output.get("conflicts", []), ensure_ascii=False)
                )
            if (
                step["output_key"] == "verification"
                and self.context.mission_config.get("requirements")
            ):
                self.context.state["requirements_traceability"] = TraceabilityBuilder().build(
                    self.context.mission_config, self.context.state
                )
        self.context.state["incremental_execution"] = incremental_session.audit()
        report = self.context.state.get("report", "")
        verification = self.context.state.get("verification", {})
        if verification.get("status") != "pass":
            raise RuntimeError(
                "Final multi-agent verification failed; design publication blocked: "
                + "; ".join(verification.get("findings", []))
            )
        self._save_outputs(report)
        incremental_session.save_manifest(self.context.state)
        return report

    def process_operations_events(
        self,
        events: list[dict[str, Any]],
        *,
        elapsed_min: int,
        completed_request_ids: list[str] | None = None,
        current_battery_soc_percent: float | None = None,
        current_storage_gb: float | None = None,
    ) -> dict[str, Any]:
        output_root = (
            PROJECT_ROOT / self.context.mission_config["scenario"]["output_root"]
        )
        result = OperationsEventBus(
            audit_path=output_root / "outputs/state/operations_event_ledger.json"
        ).process(
            self.context.mission_config,
            events,
            elapsed_min=elapsed_min,
            completed_request_ids=completed_request_ids,
            current_battery_soc_percent=current_battery_soc_percent,
            current_storage_gb=current_storage_gb,
        )
        self.context.state["operations_event_bus"] = {
            key: value
            for key, value in result.items()
            if key != "updated_mission_config"
        }
        if result["long_horizon"] is not None:
            self.context.state["long_horizon"] = result["long_horizon"]
        event_state_path = output_root / "outputs/state/operations_event_state.json"
        event_state_path.parent.mkdir(parents=True, exist_ok=True)
        event_state_path.write_text(
            json.dumps(self.context.state["operations_event_bus"], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return result

    def ingest_operations_messages(
        self,
        messages: list[dict[str, Any]],
        *,
        elapsed_min: int,
    ) -> dict[str, Any]:
        output_root = (
            PROJECT_ROOT / self.context.mission_config["scenario"]["output_root"]
        )
        result = OperationsRuntimeController(output_root).ingest(
            self.context.mission_config,
            messages,
            elapsed_min=elapsed_min,
        )
        self.context.state["operations_runtime"] = result
        return result

    def poll_operations_transport(
        self,
        transport: MessageTransport,
        *,
        elapsed_min: int,
        max_messages: int = 100,
    ) -> dict[str, Any]:
        output_root = (
            PROJECT_ROOT / self.context.mission_config["scenario"]["output_root"]
        )
        result = OperationsRuntimeController(output_root).poll_transport(
            self.context.mission_config,
            transport,
            elapsed_min=elapsed_min,
            max_messages=max_messages,
        )
        self.context.state["operations_runtime"] = result
        return result

    def poll_reliable_operations_transport(
        self,
        transport: ReliableMessageTransport,
        *,
        elapsed_min: int,
        max_messages: int = 100,
    ) -> dict[str, Any]:
        output_root = (
            PROJECT_ROOT / self.context.mission_config["scenario"]["output_root"]
        )
        result = OperationsRuntimeController(output_root).poll_reliable_transport(
            self.context.mission_config,
            transport,
            elapsed_min=elapsed_min,
            max_messages=max_messages,
        )
        self.context.state["operations_runtime"] = result
        return result

    def _run_step(self, step: dict[str, Any]) -> Any:
        agent_id = step["agent"]
        if agent_id not in self.context.capability_route["active_agents"]:
            output = {
                "agent": agent_id,
                "status": "not_applicable",
                "reason": "agent_not_required_by_active_capabilities",
                "active_capabilities": list(
                    self.context.capability_route["capabilities"]
                ),
            }
            timestamp = datetime.now(timezone.utc).isoformat()
            self.context.trace.append(
                {
                    "step_id": step["id"],
                    "agent": agent_id,
                    "output_key": step["output_key"],
                    "started_at": timestamp,
                    "finished_at": timestamp,
                    "skipped": True,
                    "output_summary": self._summarize_output(output),
                }
            )
            return output
        agent_class = AGENT_REGISTRY.get(agent_id)
        if agent_class is None:
            raise ValueError(f"Unknown agent in workflow: {agent_id}")

        started_at = datetime.now(timezone.utc).isoformat()
        output = agent_class().run(self.context)
        finished_at = datetime.now(timezone.utc).isoformat()
        self.context.trace.append(
            {
                "step_id": step["id"],
                "agent": agent_id,
                "output_key": step["output_key"],
                "started_at": started_at,
                "finished_at": finished_at,
                "output_summary": self._summarize_output(output),
            }
        )
        return output

    def _check_dependencies(self, step: dict[str, Any]) -> None:
        missing = [
            dependency
            for dependency in step.get("depends_on", [])
            if dependency not in self.context.state
        ]
        if missing:
            raise RuntimeError(f"Step {step['id']} missing dependencies: {missing}")

    @staticmethod
    def _build_execution_plan(
        workflow_config: dict[str, Any],
        capability_route: dict[str, Any],
    ) -> list[dict[str, Any]]:
        active_agents = set(capability_route["active_agents"])
        reasons = capability_route["agent_activation_reasons"]
        return [
            {
                "step_id": step["id"],
                "agent": step["agent"],
                "active": bool(step.get("enabled", True))
                and step["agent"] in active_agents,
                "activation_reasons": list(reasons.get(step["agent"], [])),
                "input_state_keys": list(step.get("depends_on", [])),
                "output_state_key": step["output_key"],
            }
            for step in workflow_config["steps"]
        ]

    def _save_outputs(self, report: str) -> None:
        workflow = self.context.workflow_config["workflow"]
        output_root = PROJECT_ROOT / self.context.mission_config["scenario"]["output_root"]
        for key, content in {
            "save_state_path": self.context.state,
            "save_trace_path": self.context.trace,
        }.items():
            output_path = output_root / workflow[key]
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(content, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

        loop_path = output_root / workflow["save_design_iterations_path"]
        loop_path.parent.mkdir(parents=True, exist_ok=True)
        loop_path.write_text(
            json.dumps(self.context.state.get("design_loop", {}), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        knowledge_gap_path = output_root / workflow["save_knowledge_gap_path"]
        knowledge_gap_path.parent.mkdir(parents=True, exist_ok=True)
        knowledge_gap_path.write_text(
            json.dumps(
                self.context.state.get("design_loop", {}).get(
                    "knowledge_gap_report", {}
                ),
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        operations_path = output_root / workflow["save_operations_timeline_path"]
        operations_path.parent.mkdir(parents=True, exist_ok=True)
        operations_path.write_text(
            json.dumps(self.context.state.get("operations", {}), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        long_horizon_path = output_root / workflow["save_long_horizon_path"]
        long_horizon_path.parent.mkdir(parents=True, exist_ok=True)
        long_horizon_path.write_text(
            json.dumps(self.context.state.get("long_horizon", {}), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        for workflow_key, state_key in [
            ("save_negotiation_path", "negotiation"),
            ("save_mission_design_contract_path", "mission_design_contract"),
            ("save_task_open_item_closure_path", "task_open_item_closure"),
            ("save_product_evidence_path", "product_evidence"),
            ("save_evidence_parameter_promotion_path", "evidence_parameter_promotion"),
            ("save_product_interface_budget_path", "product_interface_budget"),
            ("save_product_assembly_integration_path", "product_assembly_integration"),
            ("save_product_geometry_allocation_path", "product_geometry_allocation"),
            ("save_product_installed_interface_path", "product_installed_interface"),
            ("save_cross_domain_routing_path", "cross_domain_routing"),
            ("save_electrical_interface_integrity_path", "electrical_interface_integrity"),
            ("save_coupling_path", "cross_domain_coupling"),
            ("save_observation_path", "observation_performance"),
            ("save_payload_interfaces_path", "payload_interfaces"),
            ("save_payload_modes_path", "payload_modes"),
            ("save_platform_resizing_path", "platform_resizing"),
            ("save_solar_array_architecture_path", "solar_array_architecture"),
            ("save_solar_array_deployment_path", "solar_array_deployment"),
            ("save_propulsion_architecture_path", "propulsion_architecture"),
            ("save_propulsion_geometry_path", "propulsion_geometry"),
            ("save_telecom_antenna_path", "telecom_antenna"),
            ("save_ground_segment_evidence_path", "ground_segment_evidence"),
            ("save_telecom_antenna_deployment_path", "telecom_antenna_deployment"),
            ("save_engineering_simulation_path", "engineering_simulation"),
            ("save_transient_thermal_path", "thermal"),
            ("save_attitude_payload_dynamics_path", "attitude_payload_dynamics"),
            ("save_attitude_solar_power_path", "attitude_solar_power"),
            ("save_physics_path", "physics"),
            ("save_system_robustness_path", "system_robustness"),
            ("save_robustness_recovery_path", "robustness_recovery"),
            ("save_convergence_assessment_path", "convergence_assessment"),
        ]:
            state_path = output_root / workflow[workflow_key]
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text(
                json.dumps(self.context.state.get(state_key, {}), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

        report_path = output_root / workflow["save_report_path"]
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report, encoding="utf-8")

        if self.context.state.get("requirements_traceability"):
            traceability_path = output_root / workflow["save_requirements_traceability_path"]
            traceability_path.parent.mkdir(parents=True, exist_ok=True)
            traceability_path.write_text(
                json.dumps(
                    self.context.state["requirements_traceability"],
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

    @staticmethod
    def _summarize_output(output: Any) -> dict[str, Any]:
        if isinstance(output, dict):
            return {
                "type": "dict",
                "keys": sorted(output.keys()),
                "status": output.get("status"),
            }
        if isinstance(output, str):
            return {"type": "str", "length": len(output)}
        return {"type": type(output).__name__}


def run_mission_design(
    mission_profile: str | Path | dict[str, Any] = DEFAULT_PROFILE,
    incremental: bool = False,
) -> str:
    return WorkflowRunner(mission_profile).run(incremental=incremental)


def run_lunar_cubesat_design() -> str:
    return run_mission_design("lunar_orbiter")

