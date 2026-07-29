import copy
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

import yaml

from spacecraft_design.workflow.design_loop import DesignLoopController
from spacecraft_design.workflow.trade_decisions import apply_design_loop_decision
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
    load_yaml,
    load_registered_config,
    merge_nested_config,
)
from spacecraft_design.integration.tools import (
    calculate_link_budget,
    calculate_mass_budget,
    calculate_power_budget,
    evaluate_adcs_pointing,
    estimate_delta_v,
)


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
        loop_config = load_registered_config("workflow.design_loop")
        proposal_mode = context.mission_config.get("scenario", {}).get(
            "proposal_mode"
        )
        if proposal_mode:
            loop_config["proposal"]["mode"] = proposal_mode
        controller = DesignLoopController(
            loop_config=loop_config,
            design_space_config=load_registered_config("workflow.design_space"),
            architecture_space_config=load_registered_config(
                "workflow.architecture_space"
            ),
            interface_config=load_registered_config("integration.interfaces"),
            constraints=context.constraints,
            verification_rules=context.verification_rules,
            knowledge_config=load_registered_config("gates.knowledge_reasoning"),
            constraint_cards_path=CONSTRAINT_CARDS_FILE,
        )
        result = apply_design_loop_decision(
            controller.run(context.mission_config),
            context.mission_config,
        )
        context.mission_config = result["selected_config"]
        context.design_input = MissionDesignInput.from_config(context.mission_config)
        return result


class NegotiationCoordinatorAgent:
    def run(self, context: AgentContext) -> dict[str, Any]:
        controller = SpecialistNegotiationController(
            load_registered_config("workflow.design_space")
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
        simulation_config = load_registered_config("integration.simulation")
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
