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
from spacecraft_design.workflow.capability_routing import MissionCapabilityRouter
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
from spacecraft_design.agents.agent_context import (
    CONFIG_DIR,
    AgentContext,
    MissionDesignInput,
    TraceabilityBuilder,
    WorkflowAgent,
    load_yaml,
    load_registered_config,
    merge_nested_config,
)
from spacecraft_design.agents.workflow_agents import (
    AdcsAgent,
    AttitudePayloadDynamicsAgent,
    AttitudeSolarPowerAgent,
    CapabilityResourceArbitrationAgent,
    CapabilityRouterAgent,
    CrossDomainCouplingAgent,
    CrossDomainRoutingAgent,
    DesignLoopAgent,
    ElectricalInterfaceIntegrityAgent,
    EngineeringSimulationAgent,
    EvidenceParameterPromotionAgent,
    GroundSegmentEvidenceAgent,
    MassAgent,
    MissionAgent,
    MissionDesignContractAgent,
    NegotiationCoordinatorAgent,
    ObservationPerformanceAgent,
    OperationalPlatformResizingAgent,
    OperationsAgent,
    OrbitPropulsionAgent,
    PayloadInterfaceAgent,
    PayloadModeMatrixAgent,
    PhysicsConstraintAgent,
    PowerAgent,
    ProductAssemblyIntegrationAgent,
    ProductEvidenceAgent,
    ProductGeometryAllocationAgent,
    ProductInstalledInterfaceAgent,
    ProductInterfaceBudgetAgent,
    PropulsionArchitectureAgent,
    PropulsionGeometryAgent,
    SolarArrayArchitectureAgent,
    SolarArrayDeploymentAgent,
    StructureCadAgent,
    SystemRobustnessAgent,
    TaskOpenItemClosureAgent,
    TelecomAgent,
    TelecomAntennaAgent,
    TelecomAntennaDeploymentAgent,
    ThermalAgent,
)
from spacecraft_design.agents.release_agents import (
    DocumentAgent,
    VerificationAgent,
    WorkflowConvergenceAgent,
)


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


class LongHorizonPlanningAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        result = LongHorizonPlanner().run(context.mission_config)
        result["ephemeris_source"] = EphemerisSourceResolver().resolve(
            context.mission_config["long_horizon"]
        )
        return {"agent": "LongHorizonPlanningAgent", **result}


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


class WorkflowPublicationBlocked(RuntimeError):
    def __init__(self, message: str, blocked_state_path: Path) -> None:
        super().__init__(message)
        self.blocked_state_path = blocked_state_path


class WorkflowRunner:
    def __init__(self, mission_profile: str | Path | dict[str, Any] = DEFAULT_PROFILE) -> None:
        mission_config = (
            mission_profile
            if isinstance(mission_profile, dict)
            else load_mission_profile(mission_profile)
        )
        capability_route = MissionCapabilityRouter().resolve(mission_config)
        workflow_config = load_registered_config("workflow.main")
        capability_route["execution_plan"] = self._build_execution_plan(
            workflow_config,
            capability_route,
        )
        self.context = AgentContext(
            agent_config=load_registered_config("agents.catalog"),
            mission_config=mission_config,
            constraints=load_registered_config("gates.constraints"),
            verification_rules=load_registered_config(
                "validation.verification_rules"
            ),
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
            incremental_config=load_registered_config(
                "workflow.incremental_execution"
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
            message = (
                "Final multi-agent verification failed; design publication blocked: "
                + "; ".join(verification.get("findings", []))
            )
            blocked_state_path = self._save_blocked_state(message)
            raise WorkflowPublicationBlocked(message, blocked_state_path)
        self._save_outputs(report)
        self._clear_blocked_state()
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

    def _save_blocked_state(self, reason: str) -> Path:
        output_root = (
            PROJECT_ROOT / self.context.mission_config["scenario"]["output_root"]
        )
        state_path = output_root / "outputs" / "state" / "blocked_design_state.json"
        trace_path = output_root / "outputs" / "state" / "blocked_workflow_trace.json"
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(
            json.dumps(
                {
                    "status": "blocked",
                    "publication_authority": "denied",
                    "reason": reason,
                    "state": self.context.state,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        trace_path.write_text(
            json.dumps(self.context.trace, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return state_path

    def _clear_blocked_state(self) -> None:
        output_root = (
            PROJECT_ROOT / self.context.mission_config["scenario"]["output_root"]
        )
        for name in ("blocked_design_state.json", "blocked_workflow_trace.json"):
            path = output_root / "outputs" / "state" / name
            if path.is_file():
                path.unlink()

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
