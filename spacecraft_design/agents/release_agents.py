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
from spacecraft_design.agents.agent_context import AgentContext
from spacecraft_design.integration.product_interface_budget import get_nested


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

