import copy
import math
from pathlib import Path
from typing import Any

from spacecraft_design.workflow.architecture_space import ArchitectureSpace
from spacecraft_design.workflow.design_space import DesignSpace
from spacecraft_design.gates.knowledge_engine import EvidenceResolver, UncertaintyEngine, build_knowledge_gap_report
from spacecraft_design.workflow.proposal_engine import ProposalProvider, build_proposal_provider
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator
from spacecraft_design.engineering.long_horizon_planning import LongHorizonPlanner
from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator
from spacecraft_design.engineering.physical_sizing import MassVolumeSizingEvaluator

SIGMA = 5.670374419e-8


def get_nested(data: dict[str, Any], dotted_key: str) -> Any:
    current: Any = data
    for part in dotted_key.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def evaluate_design(
    mission_config: dict[str, Any],
    constraints: dict[str, Any],
    verification_rules: dict[str, Any],
) -> dict[str, Any]:
    observation = ObservationPerformanceEvaluator().synchronize(mission_config)
    mission_config = observation["selected_config"]
    budgets = mission_config["budgets"]
    mass = budgets["mass"]
    total_mass = sum(mass["subsystems_kg"].values())
    mass_limit = mass.get("system_limit_kg")
    mass_state = {
        "total_mass_kg": round(total_mass, 3),
        "margin_kg": (
            round(float(mass_limit) - total_mass, 3)
            if mass_limit is not None
            else None
        ),
        "mass_limit_active": mass_limit is not None,
    }

    power = budgets["power"]
    average_load = sum(
        power[key]
        for key in [
            "payload_power_w",
            "bus_power_w",
            "telecom_power_w",
            "adcs_power_w",
            "thermal_power_w",
        ]
    )
    eclipse_energy = average_load * power["eclipse_duration_min"] / 60.0
    power_state = {
        "average_load_w": round(average_load, 3),
        "generation_margin_w": round(power["solar_array_power_w"] - average_load, 3),
        "battery_margin_wh": round(power["battery_capacity_wh"] - eclipse_energy, 3),
    }

    thermal = budgets["thermal"]
    denominator = thermal["emissivity"] * SIGMA * thermal["radiating_area_m2"]
    absorbed_solar = (
        thermal["absorptivity"]
        * thermal["sun_flux_w_m2"]
        * thermal["projected_sun_area_m2"]
    )
    hot_temp = (
        (absorbed_solar + thermal["hot_case_internal_power_w"]) / denominator
    ) ** 0.25 - 273.15
    cold_temp = (
        (thermal["cold_case_internal_power_w"] + thermal["heater_peak_power_w"])
        / denominator
    ) ** 0.25 - 273.15
    thermal_state = {
        "hot_case_temp_c": round(hot_temp, 3),
        "cold_case_temp_c": round(cold_temp, 3),
    }

    adcs = budgets["adcs"]
    adcs_state = {
        "payload_pointing_margin_deg": round(
            adcs["payload_pointing_requirement_deg"]
            - adcs["payload_pointing_estimate_deg"],
            3,
        ),
        "antenna_pointing_margin_deg": round(
            adcs["antenna_pointing_requirement_deg"]
            - adcs["antenna_pointing_estimate_deg"],
            3,
        ),
        "slew_rate_margin_deg_s": round(
            adcs["max_slew_rate_deg_s"] - adcs["required_slew_rate_deg_s"],
            3,
        ),
    }
    operations_state = MissionTimelineSimulator().simulate(mission_config)
    operations_state.pop("trace", None)
    long_horizon_state = (
        LongHorizonPlanner().run(mission_config, enable_optimization=False)
        if mission_config.get("long_horizon")
        else {
            "mandatory_completion_ratio": 1.0,
            "battery_soc_margin_percent": operations_state["battery_soc_margin_percent"],
            "unmet_load_wh": operations_state["unmet_load_wh"],
            "overflow_gb": operations_state["overflow_gb"],
            "data_backlog_growth_gb": operations_state["data_backlog_growth_gb"],
        }
    )

    state = {
        "mass": mass_state,
        "power": power_state,
        "thermal": thermal_state,
        "adcs": adcs_state,
        "operations": operations_state,
        "long_horizon": long_horizon_state,
        "observation_performance": {
            key: value for key, value in observation.items()
            if key != "selected_config"
        },
        "propulsion": {
            "scope": mission_config.get("scenario", {}).get(
                "propulsion_scope", "correction_and_maintenance"
            )
        },
        "structure": {
            "components": constraints["constraints"]["cad"]["required_step_components"]
        },
    }
    rule_results = [
        evaluate_rule(rule, state)
        for rule in verification_rules["rules"]
        if rule.get("stage", "design") == "design"
    ]
    return {
        "state": state,
        "rule_results": rule_results,
        "failed_rules": [
            result for result in rule_results if result["status"] == "fail"
        ],
    }


def evaluate_rule(rule: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
    actual = get_nested(state, rule["state_key"])
    expected = rule.get("value")
    operator = rule["operator"]
    if actual is None and rule.get("skip_if_missing", False):
        return {
            "rule_id": rule["id"],
            "severity": rule["severity"],
            "status": "pass",
            "applicable": False,
            "actual": None,
            "expected": expected,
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
        "severity": rule["severity"],
        "status": "pass" if passed else "fail",
        "applicable": True,
        "actual": actual,
        "expected": expected,
    }


class DesignLoopController:
    def __init__(
        self,
        loop_config: dict[str, Any],
        design_space_config: dict[str, Any],
        architecture_space_config: dict[str, Any],
        interface_config: dict[str, Any],
        constraints: dict[str, Any],
        verification_rules: dict[str, Any],
        knowledge_config: dict[str, Any],
        constraint_cards_path: Path,
        proposal_provider: ProposalProvider | None = None,
    ) -> None:
        self.config = loop_config
        self.constraints = constraints
        self.verification_rules = verification_rules
        self.proposal_fallbacks: list[dict[str, Any]] = []
        proposal_config = loop_config.get("proposal", {})
        self.design_space = DesignSpace(
            design_space_config,
            minimum_confidence=float(proposal_config.get("minimum_confidence", 0.0)),
        )
        self.evidence_report = EvidenceResolver(constraint_cards_path).resolve(
            design_space_config, knowledge_config
        )
        self.design_space.apply_effective_bounds(
            self.evidence_report["effective_bounds"]
        )
        self.knowledge_gap_report = build_knowledge_gap_report(self.evidence_report)
        self.uncertainty_engine = UncertaintyEngine(knowledge_config)
        self.knowledge_config = knowledge_config
        self.architecture_space = ArchitectureSpace(
            architecture_space_config, interface_config
        )
        self.proposal_provider = proposal_provider or self._build_provider(proposal_config)

    def _build_provider(self, proposal_config: dict[str, Any]) -> ProposalProvider:
        mode = proposal_config.get("mode", "deterministic")
        try:
            return build_proposal_provider(mode)
        except Exception as exc:
            if not proposal_config.get("fallback_to_deterministic", True):
                raise
            self.proposal_fallbacks.append(
                {"stage": "provider_initialization", "mode": mode, "error": str(exc)}
            )
            return build_proposal_provider("deterministic")

    def run(self, mission_config: dict[str, Any]) -> dict[str, Any]:
        candidates = self._build_candidates(mission_config)
        completed = [
            self._iterate_candidate(
                candidate_id,
                payload["config"],
                mission_config,
                payload["proposal"],
            )
            for candidate_id, payload in candidates.items()
        ]
        selected = min(completed, key=lambda item: item["score"])
        if not selected["converged"]:
            status = "iteration_limit"
            convergence_reason = selected["convergence_reason"]
        elif selected["robustness"]["robust"]:
            status = "robustly_converged"
            convergence_reason = "nominal_and_robustness_rules_passed"
        else:
            status = "nominally_converged_robustness_review"
            convergence_reason = "nominal_rules_passed_but_robustness_threshold_not_met"
        return {
            "agent": "DesignLoopAgent",
            "status": status,
            "candidate_count": len(completed),
            "candidates": completed,
            "selected_candidate": selected["candidate_id"],
            "selected_config": selected["final_config"],
            "selected_architecture": selected["candidate_proposal"]["architecture"],
            "selected_score": selected["score"],
            "convergence_reason": convergence_reason,
            "proposal_provider": self.proposal_provider.name,
            "proposal_fallbacks": self.proposal_fallbacks,
            "design_variables": self.design_space.describe(selected["final_config"]),
            "evidence_report": self.evidence_report,
            "knowledge_gap_report": self.knowledge_gap_report,
            "selected_robustness": selected["robustness"],
        }

    def _build_candidates(
        self, mission_config: dict[str, Any]
    ) -> dict[str, dict[str, Any]]:
        candidates = {
            "baseline": {
                "config": copy.deepcopy(mission_config),
                "proposal": {
                    "candidate_id": "baseline",
                    "rationale": "Preserve user input as the zero-change baseline.",
                    "origin": "project_config",
                    "architecture": self.architecture_space.baseline(
                        mission_config.get("scenario", {}).get("family")
                    ),
                    "architecture_validation": {"status": "accepted", "errors": []},
                    "accepted": [],
                    "rejected": [],
                },
            }
        }
        try:
            proposals = self.proposal_provider.propose_candidates(
                mission_config, self.design_space, self.architecture_space
            )
        except Exception as exc:
            self.proposal_fallbacks.append(
                {"stage": "candidate_generation", "error": str(exc)}
            )
            proposals = build_proposal_provider("deterministic").propose_candidates(
                mission_config, self.design_space, self.architecture_space
            )
        for index, proposal in enumerate(proposals, start=1):
            candidate_id = proposal.get("candidate_id") or f"proposal_{index}"
            if candidate_id in candidates:
                candidate_id = f"{candidate_id}_{index}"
            candidate = copy.deepcopy(mission_config)
            architecture = proposal.get("architecture")
            architecture_validation = self.architecture_space.validate(architecture)
            if architecture_validation["status"] != "accepted":
                self.proposal_fallbacks.append(
                    {
                        "stage": "architecture_validation",
                        "candidate_id": candidate_id,
                        "errors": architecture_validation["errors"],
                    }
                )
                continue
            validation = self.design_space.apply_patches(
                candidate,
                proposal.get("patches", []),
                origin=self.proposal_provider.name,
            )
            if not validation["accepted"]:
                continue
            candidates[candidate_id] = {
                "config": candidate,
                "proposal": {
                    "candidate_id": candidate_id,
                    "rationale": proposal.get("rationale", ""),
                    "origin": self.proposal_provider.name,
                    "architecture": architecture,
                    "architecture_validation": architecture_validation,
                    **validation,
                },
            }
        return candidates

    def _iterate_candidate(
        self,
        candidate_id: str,
        candidate: dict[str, Any],
        baseline: dict[str, Any],
        candidate_proposal: dict[str, Any],
    ) -> dict[str, Any]:
        iterations = []
        max_iterations = int(self.config["design_loop"]["max_iterations"])
        for iteration_number in range(1, max_iterations + 1):
            evaluation = evaluate_design(
                candidate, self.constraints, self.verification_rules
            )
            failed = evaluation["failed_rules"]
            record = {
                "iteration": iteration_number,
                "evaluation": evaluation,
                "adjustments": [],
                "proposal_attempt": None,
            }
            iterations.append(record)
            if not failed and self.config["design_loop"].get(
                "stop_when_all_rules_pass", True
            ):
                break
            proposal_attempt = self._proposal_adjustments(candidate, failed)
            record["proposal_attempt"] = proposal_attempt
            record["adjustments"] = proposal_attempt["accepted"]
            if not record["adjustments"]:
                record["adjustments"] = self._adjust(candidate, failed)
            if not record["adjustments"]:
                break

        final_evaluation = iterations[-1]["evaluation"]
        converged = not final_evaluation["failed_rules"]
        robustness_iterations = []
        robustness = self._evaluate_robustness(candidate)
        if converged and self.knowledge_config.get("robustness_feedback", {}).get(
            "enabled", True
        ):
            robustness, robustness_iterations = self._run_robustness_feedback(
                candidate
            )
            final_evaluation = evaluate_design(
                candidate, self.constraints, self.verification_rules
            )
            converged = not final_evaluation["failed_rules"]
        score, score_breakdown = self._score(
            final_evaluation, candidate, baseline, robustness
        )
        return {
            "candidate_id": candidate_id,
            "candidate_proposal": candidate_proposal,
            "converged": converged,
            "convergence_reason": (
                "all_verification_rules_passed"
                if converged
                else "iteration_limit_or_no_supported_adjustment"
            ),
            "iterations": iterations,
            "robustness_iterations": robustness_iterations,
            "final_config": candidate,
            "robustness": robustness,
            "evidence_coverage": self.evidence_report["coverage"],
            "knowledge_gaps": self.knowledge_gap_report,
            "score": score,
            "score_breakdown": score_breakdown,
        }

    def _evaluate_robustness(self, candidate: dict[str, Any]) -> dict[str, Any]:
        return self.uncertainty_engine.evaluate(
            candidate,
            self.design_space.describe(candidate),
            evaluator=lambda sample: evaluate_design(
                sample, self.constraints, self.verification_rules
            ),
        )

    def _run_robustness_feedback(
        self, candidate: dict[str, Any]
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        feedback_config = self.knowledge_config["robustness_feedback"]
        maximum_iterations = int(feedback_config["max_iterations"])
        records = []
        robustness = self._evaluate_robustness(candidate)
        for iteration_number in range(1, maximum_iterations + 1):
            weak_rules = self._weak_robustness_rules(candidate, robustness)
            record = {
                "iteration": iteration_number,
                "robustness_before": robustness,
                "weak_rules": weak_rules,
                "adjustments": [],
                "stop_reason": None,
            }
            records.append(record)
            if robustness["robust"]:
                record["stop_reason"] = "robustness_threshold_met"
                break
            record["adjustments"] = self._adjust_for_robustness(
                candidate, weak_rules
            )
            if not record["adjustments"]:
                record["stop_reason"] = "no_supported_robustness_adjustment"
                break
            robustness = self._evaluate_robustness(candidate)
            record["robustness_after"] = robustness
        return robustness, records

    def _weak_robustness_rules(
        self, candidate: dict[str, Any], robustness: dict[str, Any]
    ) -> list[dict[str, Any]]:
        evaluation = evaluate_design(
            candidate, self.constraints, self.verification_rules
        )
        severities = {
            item["rule_id"]: item["severity"]
            for item in evaluation["rule_results"]
        }
        robustness_config = self.knowledge_config["robustness"]
        weak = []
        for rule_id, probability in robustness["rule_pass_probabilities"].items():
            severity = severities.get(rule_id, "medium")
            threshold = float(
                robustness_config[
                    "minimum_high_severity_pass_probability"
                    if severity == "high"
                    else "minimum_pass_probability"
                ]
            )
            if probability < threshold:
                weak.append(
                    {
                        "rule_id": rule_id,
                        "severity": severity,
                        "pass_probability": probability,
                        "required_probability": threshold,
                    }
                )
        return weak

    def _adjust_for_robustness(
        self, candidate: dict[str, Any], weak_rules: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        actions = []
        for result in weak_rules:
            candidate_before = copy.deepcopy(candidate)
            action = self._apply_adjustment(
                candidate,
                result["rule_id"],
                origin="robustness_feedback",
            )
            if not action:
                continue
            nominal_evaluation = evaluate_design(
                candidate, self.constraints, self.verification_rules
            )
            if nominal_evaluation["failed_rules"]:
                candidate.clear()
                candidate.update(candidate_before)
                continue
            actions.append(action)
        return actions

    def _proposal_adjustments(
        self, candidate: dict[str, Any], failed_rules: list[dict[str, Any]]
    ) -> dict[str, Any]:
        try:
            patches = self.proposal_provider.propose_adjustments(
                candidate, failed_rules, self.design_space
            )
            return self.design_space.apply_patches(
                candidate, patches, origin=self.proposal_provider.name
            )
        except Exception as exc:
            self.proposal_fallbacks.append(
                {"stage": "adjustment_generation", "error": str(exc)}
            )
            return {"accepted": [], "rejected": [], "error": str(exc)}

    def _adjust(
        self, candidate: dict[str, Any], failed_rules: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        actions = []
        for result in failed_rules:
            action = self._apply_adjustment(
                candidate, result["rule_id"], origin="verification_feedback"
            )
            if action:
                actions.append(action)
        return actions

    def _apply_adjustment(
        self,
        candidate: dict[str, Any],
        rule_id: str,
        origin: str,
    ) -> dict[str, Any] | None:
        adjustments = self.config["adjustments"]
        bounds = self.config["bounds"]
        budgets = candidate["budgets"]
        if rule_id == "mass_margin_non_negative":
            masses = budgets["mass"]["subsystems_kg"]
            fraction = adjustments["mass_reduction_fraction"]
            patches = [
                self._build_adjustment_patch(
                    f"budgets.mass.subsystems_kg.{key}",
                    max(bounds["minimum_subsystem_mass_kg"], value * (1 - fraction)),
                    rule_id,
                )
                for key, value in masses.items()
            ]
            result = self.design_space.apply_patches(candidate, patches, origin=origin)
            if not result["accepted"]:
                return None
            return {
                "rule_id": rule_id,
                "variable": "subsystems_kg",
                "origin": origin,
                "accepted": result["accepted"],
                "rejected": result["rejected"],
            }
        if rule_id == "power_generation_margin_non_negative":
            return self._increase_design_variable(
                candidate, "budgets.power.solar_array_power_w", adjustments["solar_array_step_w"], bounds["maximum_solar_array_power_w"], rule_id, origin
            )
        if rule_id == "battery_margin_non_negative":
            return self._increase_design_variable(
                candidate, "budgets.power.battery_capacity_wh", adjustments["battery_capacity_step_wh"], bounds["maximum_battery_capacity_wh"], rule_id, origin
            )
        if rule_id in {"operations_battery_soc_margin", "operations_unmet_load"}:
            path = "budgets.power.battery_capacity_wh" if rule_id == "operations_battery_soc_margin" else "budgets.power.solar_array_power_w"
            step = adjustments["battery_capacity_step_wh"] if rule_id == "operations_battery_soc_margin" else adjustments["solar_array_step_w"]
            maximum = bounds["maximum_battery_capacity_wh"] if rule_id == "operations_battery_soc_margin" else bounds["maximum_solar_array_power_w"]
            return self._increase_design_variable(candidate, path, step, maximum, rule_id, origin)
        if rule_id in {"operations_storage_margin", "operations_storage_overflow"}:
            return self._increase_design_variable(
                candidate, "operations.assumptions.storage_capacity_gb",
                adjustments["storage_capacity_step_gb"], bounds["maximum_storage_capacity_gb"], rule_id, origin
            )
        if rule_id == "operations_data_backlog":
            return self._increase_design_variable(
                candidate, "operations.assumptions.downlink_effective_rate_mbps",
                adjustments["downlink_rate_step_mbps"], bounds["maximum_downlink_effective_rate_mbps"], rule_id, origin
            )
        if rule_id in {"long_horizon_battery_soc_margin", "long_horizon_unmet_load"}:
            path = "budgets.power.battery_capacity_wh" if rule_id == "long_horizon_battery_soc_margin" else "budgets.power.solar_array_power_w"
            step = adjustments["battery_capacity_step_wh"] if rule_id == "long_horizon_battery_soc_margin" else adjustments["solar_array_step_w"]
            maximum = bounds["maximum_battery_capacity_wh"] if rule_id == "long_horizon_battery_soc_margin" else bounds["maximum_solar_array_power_w"]
            return self._increase_design_variable(candidate, path, step, maximum, rule_id, origin)
        if rule_id == "long_horizon_storage_overflow":
            return self._increase_design_variable(
                candidate, "operations.assumptions.storage_capacity_gb",
                adjustments["storage_capacity_step_gb"], bounds["maximum_storage_capacity_gb"], rule_id, origin
            )
        if rule_id == "long_horizon_data_backlog":
            return self._increase_design_variable(
                candidate, "operations.assumptions.downlink_effective_rate_mbps",
                adjustments["downlink_rate_step_mbps"], bounds["maximum_downlink_effective_rate_mbps"], rule_id, origin
            )
        if rule_id == "thermal_hot_case_below_limit":
            return self._increase_design_variable(
                candidate, "budgets.thermal.radiating_area_m2", adjustments["radiating_area_step_m2"], bounds["maximum_radiating_area_m2"], rule_id, origin
            )
        if rule_id == "thermal_cold_case_above_limit":
            return self._increase_design_variable(
                candidate, "budgets.thermal.heater_peak_power_w", adjustments["heater_power_step_w"], bounds["maximum_heater_power_w"], rule_id, origin
            )
        if rule_id in {"adcs_payload_pointing_margin", "adcs_antenna_pointing_margin"}:
            key = "payload_pointing_estimate_deg" if "payload" in rule_id else "antenna_pointing_estimate_deg"
            path = f"budgets.adcs.{key}"
            before = get_nested(candidate, path)
            return self._set_design_variable(
                candidate,
                path,
                max(bounds["minimum_pointing_estimate_deg"], before * (1 - adjustments["pointing_improvement_fraction"])),
                rule_id,
                origin,
            )
        if rule_id == "adcs_slew_rate_margin":
            return self._increase_design_variable(
                candidate, "budgets.adcs.max_slew_rate_deg_s", adjustments["slew_rate_step_deg_s"], bounds["maximum_slew_rate_deg_s"], rule_id, origin
            )
        if rule_id == "observation_resolution_gate":
            return self._improve_observation_margin(candidate, rule_id, origin)
        return None

    def _improve_observation_margin(
        self,
        candidate: dict[str, Any],
        rule_id: str,
        origin: str,
    ) -> dict[str, Any] | None:
        payload = candidate["budgets"]["payload"]
        observation = ObservationPerformanceEvaluator().synchronize(candidate)
        if observation.get("domain") == "scalable_multibeam_communications_payload":
            return self._improve_communications_margin(
                candidate,
                observation,
                rule_id,
                origin,
            )
        failed_checks = {
            item["check_id"] for item in observation["failed_checks"]
        }
        patches = []
        sampling_margin_low = (
            float(observation["sampling_gsd_m"])
            > 0.85 * float(observation["target_ground_resolution_m"])
        )
        if "sampling_resolution" in failed_checks or sampling_margin_low:
            patches.append(
                self._build_adjustment_patch(
                    "budgets.payload.focal_length_mm",
                    min(1200.0, float(payload["focal_length_mm"]) * 1.15),
                    rule_id,
                )
            )
        if failed_checks - {"sampling_resolution"} or not failed_checks:
            patches.extend(
                [
                    self._build_adjustment_patch(
                        "budgets.payload.aperture_mm",
                        min(250.0, float(payload["aperture_mm"]) * 1.10),
                        rule_id,
                    ),
                    self._build_adjustment_patch(
                        "budgets.payload.jitter_estimate_urad",
                        max(0.5, float(payload["jitter_estimate_urad"]) * 0.85),
                        rule_id,
                    ),
                ]
            )
        if "radiometric_snr" in failed_checks:
            patches.append(
                self._build_adjustment_patch(
                    "budgets.payload.tdi_stages",
                    min(128, int(payload["tdi_stages"]) + 8),
                    rule_id,
                )
            )
        result = self.design_space.apply_patches(candidate, patches, origin=origin)
        if not result["accepted"]:
            return None
        return {
            "rule_id": rule_id,
            "variable": "observation_performance_margin",
            "origin": origin,
            "accepted": result["accepted"],
            "rejected": result["rejected"],
        }

    def _improve_communications_margin(
        self,
        candidate: dict[str, Any],
        performance: dict[str, Any],
        rule_id: str,
        origin: str,
    ) -> dict[str, Any] | None:
        failed_checks = {
            item["check_id"] for item in performance.get("failed_checks", [])
        }
        payload = candidate["budgets"]["payload"]
        patches = []
        if "payload_power_positive" in failed_checks:
            fallback_power_w = max(
                1.0,
                float(payload.get("base_payload_power_w", 0.0)),
            )
            patches.append(
                self._build_adjustment_patch(
                    "budgets.payload.digital_base_power_w",
                    fallback_power_w,
                    rule_id,
                )
            )
        if not patches:
            return None
        result = self.design_space.apply_patches(candidate, patches, origin=origin)
        if not result["accepted"]:
            return None
        return {
            "rule_id": rule_id,
            "variable": "communications_payload_performance_margin",
            "origin": origin,
            "accepted": result["accepted"],
            "rejected": result["rejected"],
        }

    def _increase_design_variable(
        self,
        candidate: dict[str, Any],
        path: str,
        step: float,
        maximum: float | None,
        rule_id: str,
        origin: str,
    ) -> dict[str, Any] | None:
        before = get_nested(candidate, path)
        value = before + step
        if maximum is not None:
            value = min(maximum, value)
        return self._set_design_variable(
            candidate, path, value, rule_id, origin
        )

    def _set_design_variable(
        self,
        candidate: dict[str, Any],
        path: str,
        value: float,
        rule_id: str,
        origin: str,
    ) -> dict[str, Any] | None:
        result = self.design_space.apply_patches(
            candidate,
            [self._build_adjustment_patch(path, value, rule_id)],
            origin=origin,
        )
        if not result["accepted"]:
            return None
        action = result["accepted"][0]
        return {"rule_id": rule_id, "variable": path, **action}

    def _build_adjustment_patch(
        self, path: str, value: float, rule_id: str
    ) -> dict[str, Any]:
        return {
            "path": path,
            "value": round(float(value), 6),
            "rationale": f"Increase design margin in response to {rule_id}.",
            "confidence": float(
                self.knowledge_config.get("robustness_feedback", {}).get(
                    "adjustment_confidence", 1.0
                )
            ),
        }

    def _score(
        self,
        evaluation: dict[str, Any],
        candidate: dict[str, Any],
        baseline: dict[str, Any],
        robustness: dict[str, Any],
    ) -> tuple[float, dict[str, float]]:
        selection = self.config["selection"]
        failure_penalty = sum(
            selection[
                "high_failure_penalty"
                if item["severity"] == "high"
                else "medium_failure_penalty"
            ]
            for item in evaluation["failed_rules"]
        )
        change = self._numeric_distance(candidate["budgets"], baseline["budgets"])
        knowledge_scoring = self.knowledge_config["scoring"]
        change_penalty = selection["change_penalty"] * change
        robustness_penalty = float(knowledge_scoring["robustness_penalty"]) * (
            1.0 - robustness["all_rules_pass_probability"]
        )
        evidence_gap_penalty = float(
            knowledge_scoring["evidence_gap_penalty"]
        ) * (1.0 - self.evidence_report["coverage"])
        bound_conflict_penalty = float(
            knowledge_scoring["dynamic_bound_conflict_penalty"]
        ) * len(self.evidence_report["conflicts"])
        breakdown = {
            "rule_failure_penalty": round(failure_penalty, 6),
            "change_penalty": round(change_penalty, 6),
            "robustness_penalty": round(robustness_penalty, 6),
            "evidence_gap_penalty": round(evidence_gap_penalty, 6),
            "dynamic_bound_conflict_penalty": round(bound_conflict_penalty, 6),
        }
        if candidate["budgets"]["mass"].get("objective") == "minimize_wet_mass":
            physical_candidate, physical = MassVolumeSizingEvaluator().synchronize(
                candidate
            )
            objective_mass_kg = float(
                physical.get(
                    "optimized_total_mass_kg",
                    sum(
                        float(value)
                        for value in physical_candidate["budgets"]["mass"][
                            "subsystems_kg"
                        ].values()
                    ),
                )
            )
            reference_mass = float(
                physical_candidate["budgets"]["mass"].get(
                    "reference_mass_kg",
                    max(objective_mass_kg, 1.0),
                )
            )
            breakdown["mass_objective_penalty"] = round(
                float(selection.get("mass_objective_weight", 0.0))
                * objective_mass_kg
                / reference_mass,
                6,
            )
        return round(sum(breakdown.values()), 6), breakdown

    def _numeric_distance(self, candidate: Any, baseline: Any) -> float:
        if isinstance(candidate, dict) and isinstance(baseline, dict):
            return sum(
                self._numeric_distance(candidate[key], baseline[key])
                for key in candidate.keys() & baseline.keys()
            )
        if isinstance(candidate, (int, float)) and isinstance(baseline, (int, float)):
            scale = max(abs(float(baseline)), 1.0)
            return math.fabs(float(candidate) - float(baseline)) / scale
        return 0.0
