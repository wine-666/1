import copy
import math
from typing import Any

from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator
from spacecraft_design.engineering.transient_thermal import MultiNodeThermalEvaluator
from spacecraft_design.engineering.attitude_payload_dynamics import AttitudePayloadDynamicsEvaluator
from spacecraft_design.engineering.solar_power_coupling import AttitudeSolarPowerEvaluator
from spacecraft_design.engineering.propulsion_transient import PropulsionTransientEvaluator
from spacecraft_design.engineering.propulsion_nozzle import PropulsionNozzleEvaluator
from spacecraft_design.engineering.telecom_antenna import TelecomAntennaGeometryEvaluator, TelecomLinkBudgetEvaluator
from spacecraft_design.engineering.physical_sizing import MassVolumeSizingEvaluator


class SystemRobustnessEvaluator:
    def evaluate(
        self,
        mission_config: dict[str, Any],
        state: dict[str, Any],
        config: dict[str, Any],
    ) -> dict[str, Any]:
        if not config.get("enabled", True):
            return {"status": "disabled", "checks": [], "failed_checks": []}
        assumptions = {
            **config,
            **mission_config.get("system_robustness", {}),
        }
        uncertainty = {
            **config.get("uncertainty", {}),
            **mission_config.get("system_robustness", {}).get(
                "uncertainty", {}
            ),
        }
        checks = []

        mass = state["mass"]
        worst_mass_kg = float(mass["total_mass_kg"]) * (
            1.0 + float(uncertainty["mass_growth_fraction"])
        )
        if mass.get("mass_limit_active"):
            checks.append(
                self._margin_check(
                    "mass_growth_margin",
                    "mass",
                    float(mass["total_mass_kg"]),
                    worst_mass_kg,
                    float(mass["system_limit_kg"]),
                    float(mass["system_limit_kg"]) - worst_mass_kg,
                    "kg",
                    comparison="maximum",
                )
            )
        else:
            checks.append(
                self._not_applicable(
                    "mass_growth_margin",
                    "mass",
                    float(mass["total_mass_kg"]),
                    worst_mass_kg,
                    "kg",
                    "No user-specified hard mass limit is active.",
                )
            )

        power = state["power"]
        worst_generation_w = float(power["effective_average_generation_w"]) * (
            1.0 - float(uncertainty["solar_generation_loss_fraction"])
        )
        worst_average_load_w = float(power["average_load_w"]) * (
            1.0 + float(uncertainty["average_load_growth_fraction"])
        )
        checks.append(
            self._margin_check(
                "power_generation_margin",
                "power",
                float(power["generation_margin_w"]),
                worst_generation_w - worst_average_load_w,
                0.0,
                worst_generation_w - worst_average_load_w,
                "W",
            )
        )
        worst_battery_capacity_wh = float(power["battery_capacity_wh"]) * (
            1.0 - float(uncertainty["battery_capacity_loss_fraction"])
        )
        worst_eclipse_energy_wh = float(power["eclipse_energy_wh"]) * (
            1.0 + float(uncertainty["eclipse_energy_growth_fraction"])
        )
        checks.append(
            self._margin_check(
                "battery_energy_margin",
                "power",
                float(power["battery_margin_wh"]),
                worst_battery_capacity_wh - worst_eclipse_energy_wh,
                0.0,
                worst_battery_capacity_wh - worst_eclipse_energy_wh,
                "Wh",
            )
        )

        telecom = state["telecom"]
        robust_link_margin_db = float(telecom["link_margin_db"]) - float(
            uncertainty["telecom_link_degradation_db"]
        )
        required_link_margin_db = float(telecom["required_margin_db"])
        checks.append(
            self._margin_check(
                "telecom_link_margin",
                "telecom",
                float(telecom["link_margin_db"]),
                robust_link_margin_db,
                required_link_margin_db,
                robust_link_margin_db - required_link_margin_db,
                "dB",
            )
        )

        propulsion = state["propulsion"]
        worst_available_delta_v = float(propulsion["available_delta_v_m_s"]) * (
            1.0 - float(uncertainty["available_delta_v_loss_fraction"])
        )
        worst_required_delta_v = float(propulsion["required_delta_v_m_s"]) * (
            1.0 + float(uncertainty["required_delta_v_growth_fraction"])
        )
        checks.append(
            self._margin_check(
                "propulsion_delta_v_margin",
                "propulsion",
                float(propulsion["delta_v_margin_m_s"]),
                worst_available_delta_v - worst_required_delta_v,
                0.0,
                worst_available_delta_v - worst_required_delta_v,
                "m/s",
            )
        )

        thermal = state["thermal"]
        thermal_budget = mission_config["budgets"]["thermal"]
        temperature_error_c = float(uncertainty["thermal_model_error_c"])
        robust_hot_temp_c = float(thermal["hot_case_temp_c"]) + temperature_error_c
        robust_cold_temp_c = float(thermal["cold_case_temp_c"]) - temperature_error_c
        maximum_temp_c = float(thermal_budget["max_operating_temp_c"])
        minimum_temp_c = float(thermal_budget["min_operating_temp_c"])
        checks.append(
            self._margin_check(
                "thermal_hot_margin",
                "thermal",
                float(thermal["hot_margin_c"]),
                robust_hot_temp_c,
                maximum_temp_c,
                maximum_temp_c - robust_hot_temp_c,
                "degC",
                comparison="maximum",
            )
        )
        checks.append(
            self._margin_check(
                "thermal_cold_margin",
                "thermal",
                float(thermal["cold_margin_c"]),
                robust_cold_temp_c,
                minimum_temp_c,
                robust_cold_temp_c - minimum_temp_c,
                "degC",
                comparison="minimum",
            )
        )

        adcs = state["adcs"]
        adcs_assumptions = adcs["assumptions"]
        pointing_growth = 1.0 + float(
            uncertainty["pointing_error_growth_fraction"]
        )
        for pointing_id, requirement_key, estimate_key in (
            (
                "payload_pointing_margin",
                "payload_pointing_requirement_deg",
                "payload_pointing_estimate_deg",
            ),
            (
                "antenna_pointing_margin",
                "antenna_pointing_requirement_deg",
                "antenna_pointing_estimate_deg",
            ),
        ):
            requirement = float(adcs_assumptions[requirement_key])
            robust_estimate = float(adcs_assumptions[estimate_key]) * pointing_growth
            checks.append(
                self._margin_check(
                    pointing_id,
                    "adcs",
                    requirement - float(adcs_assumptions[estimate_key]),
                    robust_estimate,
                    requirement,
                    requirement - robust_estimate,
                    "deg",
                    comparison="maximum",
                )
            )
        robust_slew_capability = float(adcs_assumptions["max_slew_rate_deg_s"]) * (
            1.0 - float(uncertainty["slew_capability_loss_fraction"])
        )
        robust_slew_requirement = float(
            adcs_assumptions["required_slew_rate_deg_s"]
        ) * (1.0 + float(uncertainty["slew_requirement_growth_fraction"]))
        checks.append(
            self._margin_check(
                "slew_rate_margin",
                "adcs",
                float(adcs["slew_rate_margin_deg_s"]),
                robust_slew_capability - robust_slew_requirement,
                0.0,
                robust_slew_capability - robust_slew_requirement,
                "deg/s",
            )
        )

        operations = state["operations"]
        robust_soc_margin_percent = float(
            operations["battery_soc_margin_percent"]
        ) - float(uncertainty["battery_soc_margin_loss_percent"])
        checks.append(
            self._margin_check(
                "operations_battery_soc_margin",
                "operations",
                float(operations["battery_soc_margin_percent"]),
                robust_soc_margin_percent,
                0.0,
                robust_soc_margin_percent,
                "percent",
            )
        )
        robust_storage_capacity_gb = float(operations["storage_capacity_gb"]) * (
            1.0 - float(uncertainty["storage_capacity_loss_fraction"])
        )
        robust_peak_storage_gb = float(operations["maximum_storage_gb"]) * (
            1.0 + float(uncertainty["generated_data_growth_fraction"])
        )
        checks.append(
            self._margin_check(
                "operations_storage_margin",
                "operations",
                float(operations["storage_margin_gb"]),
                robust_storage_capacity_gb - robust_peak_storage_gb,
                0.0,
                robust_storage_capacity_gb - robust_peak_storage_gb,
                "GB",
            )
        )

        failed = [item for item in checks if item["status"] == "fail"]
        applicable = [item for item in checks if item["applicable"]]
        governing = min(
            applicable,
            key=lambda item: item["normalized_margin"],
        )
        source_ids = list(assumptions.get("source_ids", []))
        return {
            "agent": "SystemRobustnessAgent",
            "status": "pass" if not failed else "fail",
            "model": "deterministic_cross_domain_worst_case_envelope",
            "maturity": assumptions.get(
                "maturity", "pdr_deterministic_robustness_screening"
            ),
            "evidence_class": assumptions.get("evidence_class"),
            "evidence_gate_status": "pass" if source_ids else "pass_with_gaps",
            "source_ids": source_ids,
            "uncertainty": uncertainty,
            "checks": checks,
            "failed_checks": failed,
            "governing_check_id": governing["check_id"],
            "governing_domain": governing["domain"],
            "governing_robust_margin": governing["robust_margin"],
            "governing_normalized_margin": governing["normalized_margin"],
            "limitations": (
                "Deterministic bounded worst-case screening; covariance, parameter "
                "correlation, probability distributions, Monte Carlo confidence, "
                "supplier tolerance evidence, and test-derived uncertainty remain open."
            ),
        }

    @staticmethod
    def _margin_check(
        check_id: str,
        domain: str,
        nominal: float,
        worst_case: float,
        limit: float,
        robust_margin: float,
        unit: str,
        comparison: str = "minimum",
    ) -> dict[str, Any]:
        passed = worst_case >= limit if comparison == "minimum" else worst_case <= limit
        normalized_margin = robust_margin / max(
            abs(float(worst_case)), abs(float(limit)), 1.0e-12
        )
        return {
            "check_id": check_id,
            "domain": domain,
            "status": "pass" if passed else "fail",
            "applicable": True,
            "nominal": round(float(nominal), 9),
            "worst_case": round(float(worst_case), 9),
            "limit": round(float(limit), 9),
            "robust_margin": round(float(robust_margin), 9),
            "normalized_margin": round(float(normalized_margin), 9),
            "unit": unit,
            "comparison": comparison,
        }

    @staticmethod
    def _not_applicable(
        check_id: str,
        domain: str,
        nominal: float,
        worst_case: float,
        unit: str,
        reason: str,
    ) -> dict[str, Any]:
        return {
            "check_id": check_id,
            "domain": domain,
            "status": "not_applicable",
            "applicable": False,
            "nominal": round(float(nominal), 9),
            "worst_case": round(float(worst_case), 9),
            "limit": None,
            "robust_margin": None,
            "normalized_margin": None,
            "unit": unit,
            "reason": reason,
        }


class RobustnessRecoveryEvaluator:
    def evaluate(
        self,
        mission_config: dict[str, Any],
        state: dict[str, Any],
        robustness_result: dict[str, Any],
        config: dict[str, Any],
    ) -> dict[str, Any]:
        recovery = {
            **config.get("recovery", {}),
            **mission_config.get("system_robustness", {}).get("recovery", {}),
        }
        recovery["target_robust_margin"] = {
            **config.get("recovery", {}).get("target_robust_margin", {}),
            **mission_config.get("system_robustness", {})
            .get("recovery", {})
            .get("target_robust_margin", {}),
        }
        if not recovery.get("enabled", True):
            return self._result(
                "not_required",
                mission_config,
                robustness_result,
                reason="robustness_recovery_disabled",
            )
        checks = {
            item["check_id"]: item
            for item in robustness_result.get("checks", [])
            if item.get("applicable", False)
        }
        targets = recovery.get("target_robust_margin", {})
        recovery_demands = []
        for check_id, check in checks.items():
            target = float(targets.get(check_id, 0.0))
            robust_margin = float(check["robust_margin"])
            if check["status"] == "fail" or robust_margin < target:
                recovery_demands.append(
                    {
                        "check_id": check_id,
                        "domain": check["domain"],
                        "robust_margin": robust_margin,
                        "target_robust_margin": target,
                        "deficit": round(target - robust_margin, 9),
                        "unit": check["unit"],
                    }
                )
        if not recovery_demands:
            return self._result(
                "not_required",
                mission_config,
                robustness_result,
                reason="all_robust_margins_meet_recovery_targets",
            )
        supported_checks = {
            "telecom_link_margin",
            "power_generation_margin",
            "battery_energy_margin",
        }
        unsupported = [
            item
            for item in recovery_demands
            if item["check_id"] not in supported_checks
        ]
        if unsupported:
            return self._result(
                "blocked",
                mission_config,
                robustness_result,
                reason="no_evidence_safe_automatic_action_for_one_or_more_domains",
                recovery_demands=recovery_demands,
                unresolved_demands=unsupported,
            )
        if len(recovery_demands) != 1:
            return self._result(
                "blocked",
                mission_config,
                robustness_result,
                reason="multiple_simultaneous_recovery_demands_require_negotiation",
                recovery_demands=recovery_demands,
                unresolved_demands=recovery_demands,
            )
        demand = recovery_demands[0]
        if demand["check_id"] == "telecom_link_margin":
            candidates = self._telecom_candidates(
                mission_config,
                state.get("telecom_antenna", {}),
                robustness_result,
                demand,
                recovery,
            )
        else:
            candidates = self._power_candidates(
                mission_config,
                state,
                robustness_result,
                demand,
                recovery,
            )
        feasible = [item for item in candidates if item["status"] == "pass"]
        allowed_actions = set(
            recovery.get(
                "allowed_automatic_actions", ["antenna_aperture_reserve"]
            )
        )
        applicable = [
            item for item in feasible if item["action_id"] in allowed_actions
        ]
        if not applicable:
            return self._result(
                "blocked",
                mission_config,
                robustness_result,
                reason="no_allowed_automatic_recovery_candidate_passed",
                recovery_demands=recovery_demands,
                candidates=candidates,
                unresolved_demands=recovery_demands,
            )
        preference = recovery.get(
            "action_preference",
            ["antenna_aperture_reserve", "transmit_power_growth"],
        )
        preference_rank = {
            action_id: index for index, action_id in enumerate(preference)
        }
        selected = min(
            applicable,
            key=lambda item: (
                preference_rank.get(item["action_id"], len(preference_rank)),
                item["impact_score"],
            ),
        )
        selected_config = selected["selected_config"]
        for candidate in candidates:
            candidate.pop("selected_config", None)
        return self._result(
            "proposed",
            selected_config,
            robustness_result,
            reason="bounded_robustness_recovery_candidate_selected",
            recovery_demands=recovery_demands,
            candidates=candidates,
            selected_action=selected,
            applied_patches=selected["patches"],
        )

    def _power_candidates(
        self,
        mission_config: dict[str, Any],
        state: dict[str, Any],
        robustness_result: dict[str, Any],
        demand: dict[str, Any],
        recovery: dict[str, Any],
    ) -> list[dict[str, Any]]:
        power_state = state["power"]
        uncertainty = robustness_result["uncertainty"]
        candidate_config = copy.deepcopy(mission_config)
        power = candidate_config["budgets"]["power"]
        if demand["check_id"] == "power_generation_margin":
            action_id = "solar_array_power_reserve"
            old_value = float(power["solar_array_power_w"])
            effective_generation = float(power_state["effective_average_generation_w"])
            if effective_generation <= 0.0:
                return [self._rejected_power_candidate(action_id, "nonpositive_effective_generation")]
            generation_loss = float(uncertainty["solar_generation_loss_fraction"])
            worst_load = float(power_state["average_load_w"]) * (
                1.0 + float(uncertainty["average_load_growth_fraction"])
            )
            required_effective_generation = (
                worst_load + float(demand["target_robust_margin"])
            ) / (1.0 - generation_loss)
            proposed_value = old_value * required_effective_generation / effective_generation
            maximum_growth = float(
                recovery.get("maximum_solar_array_power_growth_fraction", 0.50)
            )
            path = "budgets.power.solar_array_power_w"
            unit = "W"
            route = "solar_power"
            rationale = "Increase physical solar-array rated power while preserving load and uncertainty assumptions."
        else:
            action_id = "battery_capacity_reserve"
            old_value = float(power["battery_capacity_wh"])
            capacity_loss = float(uncertainty["battery_capacity_loss_fraction"])
            worst_eclipse_energy = float(power_state["eclipse_energy_wh"]) * (
                1.0 + float(uncertainty["eclipse_energy_growth_fraction"])
            )
            proposed_value = (
                worst_eclipse_energy + float(demand["target_robust_margin"])
            ) / (1.0 - capacity_loss)
            maximum_growth = float(
                recovery.get("maximum_battery_capacity_growth_fraction", 0.50)
            )
            path = "budgets.power.battery_capacity_wh"
            unit = "Wh"
            route = "battery"
            rationale = "Increase physical battery capacity while preserving eclipse load and uncertainty assumptions."
        proposed_value = max(old_value, proposed_value)
        growth_fraction = proposed_value / old_value - 1.0
        if growth_fraction > maximum_growth + 1.0e-12:
            return [
                {
                    **self._rejected_power_candidate(
                        action_id, f"maximum_{action_id}_growth_fraction_exceeded"
                    ),
                    "proposed_value": round(proposed_value, 9),
                    "old_value": old_value,
                    "growth_fraction": round(growth_fraction, 9),
                    "maximum_growth_fraction": maximum_growth,
                }
            ]
        power[path.rsplit(".", 1)[-1]] = round(proposed_value, 9)
        candidate_config, physical_sizing = MassVolumeSizingEvaluator().synchronize(
            candidate_config
        )
        physical_failed = physical_sizing.get("status") != "pass"
        mass_delta = float(
            candidate_config["budgets"]["mass"]["subsystems_kg"]["power"]
        ) - float(mission_config["budgets"]["mass"]["subsystems_kg"]["power"])
        return [
            {
                "action_id": action_id,
                "status": "rejected" if physical_failed else "pass",
                "patches": [
                    {
                        "path": path,
                        "old_value": old_value,
                        "value": round(proposed_value, 9),
                        "unit": unit,
                        "rationale": rationale,
                    }
                ],
                "growth_fraction": round(growth_fraction, 9),
                "maximum_growth_fraction": maximum_growth,
                "power_subsystem_mass_delta_kg": round(mass_delta, 9),
                "impact_score": round(max(0.0, mass_delta), 9),
                "recalculation_route": route,
                "physical_sizing_status": physical_sizing.get("status"),
                "rejection_reasons": (
                    ["physical_mass_volume_sizing_failed"] if physical_failed else []
                ),
                "selected_config": candidate_config,
            }
        ]

    @staticmethod
    def _rejected_power_candidate(action_id: str, reason: str) -> dict[str, Any]:
        return {
            "action_id": action_id,
            "status": "rejected",
            "patches": [],
            "impact_score": math.inf,
            "rejection_reasons": [reason],
            "selected_config": {},
        }

    def _telecom_candidates(
        self,
        mission_config: dict[str, Any],
        baseline_geometry: dict[str, Any],
        robustness_result: dict[str, Any],
        demand: dict[str, Any],
        recovery: dict[str, Any],
    ) -> list[dict[str, Any]]:
        uncertainty = robustness_result["uncertainty"]
        degradation_db = float(uncertainty["telecom_link_degradation_db"])
        target_margin_db = float(demand["target_robust_margin"])
        required_reserve_db = degradation_db + target_margin_db
        antenna_config = copy.deepcopy(mission_config)
        telecom = antenna_config["budgets"]["telecom"]
        current_reserve_db = float(
            telecom.get("antenna_robustness_gain_reserve_db", 0.0)
        )
        telecom["antenna_robustness_gain_reserve_db"] = max(
            current_reserve_db,
            required_reserve_db,
        )
        antenna_candidate = self._evaluate_telecom_candidate(
            antenna_config,
            "antenna_aperture_reserve",
            [
                {
                    "path": "budgets.telecom.antenna_robustness_gain_reserve_db",
                    "old_value": current_reserve_db,
                    "value": telecom["antenna_robustness_gain_reserve_db"],
                    "unit": "dB",
                    "rationale": "Preserve the user link requirement while adding physical aperture reserve.",
                }
            ],
            degradation_db,
            target_margin_db,
            mission_config,
            baseline_geometry,
        )

        power_config = copy.deepcopy(mission_config)
        power_telecom = power_config["budgets"]["telecom"]
        current_power_w = float(power_telecom["transmit_power_w"])
        current_link_margin_db = float(
            next(
                item["worst_case"] + degradation_db
                for item in robustness_result["checks"]
                if item["check_id"] == "telecom_link_margin"
            )
        )
        required_nominal_margin_db = (
            float(power_telecom["required_margin_db"])
            + degradation_db
            + target_margin_db
        )
        power_factor = 10.0 ** (
            max(0.0, required_nominal_margin_db - current_link_margin_db) / 10.0
        )
        maximum_growth = float(
            recovery.get("maximum_transmit_power_growth_fraction", 0.50)
        )
        proposed_power_w = current_power_w * power_factor
        power_allowed = proposed_power_w <= current_power_w * (1.0 + maximum_growth)
        power_telecom["transmit_power_w"] = proposed_power_w
        power_candidate = self._evaluate_telecom_candidate(
            power_config,
            "transmit_power_growth",
            [
                {
                    "path": "budgets.telecom.transmit_power_w",
                    "old_value": current_power_w,
                    "value": round(proposed_power_w, 9),
                    "unit": "W",
                    "rationale": "Increase RF power while preserving information rate and user margin requirement.",
                }
            ],
            degradation_db,
            target_margin_db,
            mission_config,
            baseline_geometry,
        )
        if not power_allowed:
            power_candidate["status"] = "rejected"
            power_candidate["rejection_reasons"].append(
                "maximum_transmit_power_growth_fraction_exceeded"
            )
        return [antenna_candidate, power_candidate]

    @staticmethod
    def _evaluate_telecom_candidate(
        candidate_config: dict[str, Any],
        action_id: str,
        patches: list[dict[str, Any]],
        degradation_db: float,
        target_margin_db: float,
        baseline_config: dict[str, Any],
        baseline_geometry: dict[str, Any],
    ) -> dict[str, Any]:
        geometry_result = TelecomAntennaGeometryEvaluator().evaluate(candidate_config)
        if geometry_result.get("status") != "applied":
            return {
                "action_id": action_id,
                "status": "rejected",
                "patches": patches,
                "rejection_reasons": [geometry_result.get("reason", "antenna_gate_failed")],
                "impact_score": math.inf,
                "selected_config": candidate_config,
            }
        selected_config = geometry_result["selected_config"]
        link = TelecomLinkBudgetEvaluator().evaluate(
            selected_config,
            float(geometry_result["effective_tx_gain_dbi"]),
        )
        required_margin_db = float(
            selected_config["budgets"]["telecom"]["required_margin_db"]
        )
        robust_margin_db = (
            float(link["link_margin_db"]) - degradation_db - required_margin_db
        )
        diameter_delta_mm = float(geometry_result["selected_diameter_mm"]) - float(
            baseline_geometry.get("selected_diameter_mm", geometry_result["selected_diameter_mm"])
        )
        mass_delta_kg = float(geometry_result["estimated_mass_kg"]) - float(
            baseline_geometry.get("estimated_mass_kg", geometry_result["estimated_mass_kg"])
        )
        power_delta_w = float(
            selected_config["budgets"]["telecom"]["transmit_power_w"]
        ) - float(baseline_config["budgets"]["telecom"]["transmit_power_w"])
        impact_score = max(0.0, mass_delta_kg) + max(0.0, power_delta_w) / 100.0
        passed = robust_margin_db >= target_margin_db
        return {
            "action_id": action_id,
            "status": "pass" if passed else "rejected",
            "patches": patches,
            "nominal_link_margin_db": round(float(link["link_margin_db"]), 9),
            "robust_margin_db": round(robust_margin_db, 9),
            "target_robust_margin_db": round(target_margin_db, 9),
            "selected_antenna_diameter_mm": geometry_result["selected_diameter_mm"],
            "antenna_diameter_delta_mm": round(diameter_delta_mm, 9),
            "antenna_mass_delta_kg": round(mass_delta_kg, 9),
            "transmit_power_delta_w": round(power_delta_w, 9),
            "impact_score": round(impact_score, 9),
            "rejection_reasons": [] if passed else ["target_robust_margin_not_met"],
            "selected_config": selected_config,
        }

    @staticmethod
    def _result(
        status: str,
        selected_config: dict[str, Any],
        pre_recovery: dict[str, Any],
        *,
        reason: str,
        recovery_demands: list[dict[str, Any]] | None = None,
        candidates: list[dict[str, Any]] | None = None,
        selected_action: dict[str, Any] | None = None,
        applied_patches: list[dict[str, Any]] | None = None,
        unresolved_demands: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        return {
            "agent": "RobustnessRecoveryAgent",
            "status": status,
            "reason": reason,
            "pre_recovery_status": pre_recovery.get("status"),
            "pre_recovery_governing_check_id": pre_recovery.get("governing_check_id"),
            "recovery_demands": recovery_demands or [],
            "candidates": candidates or [],
            "selected_action": selected_action,
            "applied_patches": applied_patches or [],
            "unresolved_demands": unresolved_demands or [],
            "selected_config": copy.deepcopy(selected_config),
            "policy": (
                "Only bounded physical sizing actions may be applied automatically; "
                "requirements, uncertainty assumptions, and evidence gates are immutable."
            ),
        }


class PhysicsConstraintEvaluator:
    def evaluate(
        self,
        mission_config: dict[str, Any],
        thermal_result: dict[str, Any] | None = None,
        attitude_result: dict[str, Any] | None = None,
        solar_power_result: dict[str, Any] | None = None,
        propulsion_geometry_result: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        thermal_result = thermal_result or MultiNodeThermalEvaluator().evaluate(mission_config)
        attitude_result = attitude_result or AttitudePayloadDynamicsEvaluator().evaluate(mission_config)
        solar_power_result = solar_power_result or AttitudeSolarPowerEvaluator().evaluate(
            mission_config, attitude_result
        )
        propulsion_transient = PropulsionTransientEvaluator().evaluate(
            mission_config
        )
        propulsion_geometry_result = propulsion_geometry_result or {
            key: value
            for key, value in PropulsionNozzleEvaluator().synchronize(
                mission_config
            ).items()
            if key != "selected_config"
        }
        timeline = MissionTimelineSimulator().simulate(
            mission_config,
            thermal_result["heater_load_profile_w"],
            attitude_result["stable_imaging_fraction_by_start_min"],
            solar_power_result["generation_profile_w"],
        )
        energy = timeline["energy_accounting"]
        storage_residual = (
            energy["initial_battery_energy_wh"]
            + energy["battery_charge_stored_wh"]
            - energy["battery_discharge_draw_wh"]
            - energy["ending_battery_energy_wh"]
        )
        bus_residual = (
            energy["solar_energy_wh"]
            + energy["battery_discharge_delivered_wh"]
            - energy["served_load_wh"]
            - energy["battery_charge_input_wh"]
            - energy["curtailed_bus_energy_wh"]
        )
        data_residual = (
            float(mission_config["operations"]["assumptions"]["initial_storage_gb"])
            + timeline["generated_data_gb"]
            - timeline["downlinked_data_gb"]
            - timeline["ending_storage_gb"]
            - timeline["overflow_gb"]
        )
        mass = mission_config["budgets"]["mass"]
        subsystem_mass = sum(float(value) for value in mass["subsystems_kg"].values())
        thermal = mission_config["budgets"]["thermal"]
        propulsion = mission_config["budgets"]["propulsion"]
        coupling = CrossDomainCouplingEvaluator().synchronize(mission_config)
        expected_config = coupling["selected_config"]
        expected_power = expected_config["budgets"]["power"]
        expected_mass = expected_config["budgets"]["mass"]["subsystems_kg"]
        power = mission_config["budgets"]["power"]
        geometry = coupling["geometry_dynamics"]
        observation = coupling["observation_performance"]
        physical_sizing = coupling["physical_sizing"]
        expected_payload_mass = float(observation["required_payload_mass_kg"])
        expected_payload_power = float(observation["required_payload_power_w"])
        expected_payload_heat = expected_payload_power
        dry_mass_residual = float(propulsion["dry_mass_kg"]) - (
            subsystem_mass - float(propulsion["propellant_mass_kg"])
        )
        thermal_energy = thermal_result["thermal_energy_accounting"]
        thermal_residual = float(thermal_energy["conservation_residual_j"])
        heater_energy_residual = float(timeline["additional_load_energy_wh"]) - float(
            thermal_result["heater_energy_wh"]
        )
        solar_energy_residual = float(energy["solar_energy_wh"]) - float(
            solar_power_result["generated_energy_wh"]
        )
        checks = [
            self._check("energy_storage_conservation", abs(storage_residual) <= 1e-6, storage_residual, 1e-6, "Wh"),
            self._check("energy_bus_conservation", abs(bus_residual) <= 1e-6, bus_residual, 1e-6, "Wh"),
            self._check("data_conservation", abs(data_residual) <= 1e-6, data_residual, 1e-6, "GB"),
            self._check("battery_energy_non_negative", timeline["ending_battery_soc_percent"] >= 0, timeline["ending_battery_soc_percent"], 0, "%"),
            self._check("battery_energy_bounded", timeline["ending_battery_soc_percent"] <= 100, timeline["ending_battery_soc_percent"], 100, "%"),
            self._check("mass_accounting_positive", subsystem_mass > 0 and all(float(value) > 0 for value in mass["subsystems_kg"].values()), subsystem_mass, 0, "kg"),
            self._check("physical_mass_volume_closure", physical_sizing["status"] == "pass", len(physical_sizing["failed_checks"]), 0, "count"),
            self._check("thermal_absolute_temperature", thermal["min_operating_temp_c"] > -273.15, thermal["min_operating_temp_c"], -273.15, "degC"),
            self._check("radiative_properties_bounded", 0 < thermal["emissivity"] <= 1 and 0 <= thermal["absorptivity"] <= 1, max(thermal["emissivity"], thermal["absorptivity"]), 1, "ratio"),
            self._check("rocket_equation_domain", propulsion["dry_mass_kg"] > 0 and propulsion["propellant_mass_kg"] > 0 and propulsion["specific_impulse_s"] > 0, propulsion["dry_mass_kg"] + propulsion["propellant_mass_kg"], 0, "kg"),
            self._check("propulsion_transient_status", propulsion_transient["status"] == "pass", len(propulsion_transient["failed_checks"]), 0, "count"),
            self._check("propulsion_flowpath_geometry_status", propulsion_geometry_result["status"] in {"pass", "not_applicable"}, len(propulsion_geometry_result.get("failed_checks", [])), 0, "count"),
            self._check("orbit_period_positive", timeline["environment"]["computed_orbit_period_min"] > 0, timeline["environment"]["computed_orbit_period_min"], 0, "min"),
            self._check("telecom_bus_power_coupling", abs(float(power["telecom_power_w"]) - float(expected_power["telecom_power_w"])) <= 1e-6, float(power["telecom_power_w"]) - float(expected_power["telecom_power_w"]), 1e-6, "W"),
            self._check("propulsion_power_coupling", abs(float(power.get("propulsion_power_w", 0.0)) - float(expected_power.get("propulsion_power_w", 0.0))) <= 1e-6, float(power.get("propulsion_power_w", 0.0)) - float(expected_power.get("propulsion_power_w", 0.0)), 1e-6, "W"),
            self._check("propellant_mass_coupling", abs(float(mass["subsystems_kg"]["propulsion"]) - float(expected_mass["propulsion"])) <= 1e-6, float(mass["subsystems_kg"]["propulsion"]) - float(expected_mass["propulsion"]), 1e-6, "kg"),
            self._check("spacecraft_dry_mass_consistency", abs(dry_mass_residual) <= 0.25, dry_mass_residual, 0.25, "kg"),
            self._check("center_of_mass_offset", geometry["center_of_mass_offset_mm"] <= geometry["allowable_center_of_mass_offset_mm"], geometry["center_of_mass_offset_mm"], geometry["allowable_center_of_mass_offset_mm"], "mm"),
            self._check("thrust_axis_alignment", geometry["thrust_axis_offset_mm"] <= 10.0, geometry["thrust_axis_offset_mm"], 10.0, "mm"),
            self._check("principal_inertia_positive", all(value > 0 for value in geometry["principal_inertia_kg_m2"]), min(geometry["principal_inertia_kg_m2"]), 0, "kg*m2"),
            self._check("observation_performance", observation["status"] == "pass", observation["achieved_ground_resolution_m"], observation["target_ground_resolution_m"], "m"),
            self._check("payload_data_rate_coupling", abs(float(mission_config["operations"]["assumptions"]["payload_compressed_data_rate_mbps"]) - float(observation["compressed_data_rate_mbps"])) <= 1e-6, float(mission_config["operations"]["assumptions"]["payload_compressed_data_rate_mbps"]) - float(observation["compressed_data_rate_mbps"]), 1e-6, "Mbps"),
            self._check("payload_mass_coupling", abs(float(mass["subsystems_kg"]["payload"]) - expected_payload_mass) <= 1e-6, float(mass["subsystems_kg"]["payload"]) - expected_payload_mass, 1e-6, "kg"),
            self._check("payload_power_coupling", abs(float(power["payload_power_w"]) - expected_payload_power) <= 1e-6, float(power["payload_power_w"]) - expected_payload_power, 1e-6, "W"),
            self._check("payload_heat_coupling", abs(float(thermal.get("payload_dissipation_w", 0.0)) - expected_payload_heat) <= 1e-6, float(thermal.get("payload_dissipation_w", 0.0)) - expected_payload_heat, 1e-6, "W"),
            self._check("transient_thermal_status", thermal_result["status"] == "pass", len(thermal_result["temperature_violations"]), 0, "count"),
            self._check("thermal_energy_conservation", abs(thermal_residual) <= float(thermal_energy["residual_limit_j"]), thermal_residual, float(thermal_energy["residual_limit_j"]), "J"),
            self._check("heater_power_capacity", float(thermal_result["peak_heater_power_w"]) <= float(thermal["heater_peak_power_w"]) + 1e-9, float(thermal_result["peak_heater_power_w"]), float(thermal["heater_peak_power_w"]), "W"),
            self._check("heater_power_timeline_coupling", abs(heater_energy_residual) <= 1e-6, heater_energy_residual, 1e-6, "Wh"),
            self._check("attitude_payload_dynamics_status", attitude_result["status"] == "pass", attitude_result["failed_transition_count"] + attitude_result["failed_imaging_segment_count"], 0, "count"),
            self._check("reaction_wheel_torque_capacity", attitude_result["torque_margin_nm"] >= -1e-12, attitude_result["torque_margin_nm"], 0, "N*m"),
            self._check("reaction_wheel_momentum_capacity", attitude_result["momentum_margin_nms"] >= 0, attitude_result["momentum_margin_nms"], 0, "N*m*s"),
            self._check("stable_imaging_time_positive", attitude_result["total_stable_imaging_time_s"] > 0, attitude_result["total_stable_imaging_time_s"], 0, "s"),
            self._check("attitude_solar_power_status", solar_power_result["status"] == "pass", solar_power_result["tracking_saturation_fraction"], solar_power_result["maximum_tracking_saturation_fraction"], "ratio"),
            self._check("solar_generation_timeline_coupling", abs(solar_energy_residual) <= 1e-6, solar_energy_residual, 1e-6, "Wh"),
            self._check("solar_incidence_factor_bounded", 0 <= solar_power_result["average_sunlit_incidence_factor"] <= 1, solar_power_result["average_sunlit_incidence_factor"], 1, "ratio"),
        ]
        failed = [item for item in checks if item["status"] == "fail"]
        return {
            "agent": "PhysicsConstraintAgent",
            "status": "pass" if not failed else "fail",
            "checks": checks,
            "failed_checks": failed,
            "energy_conservation_residual_wh": round(max(abs(storage_residual), abs(bus_residual)), 9),
            "data_conservation_residual_gb": round(abs(data_residual), 9),
            "dry_mass_residual_kg": round(dry_mass_residual, 9),
            "thermal_energy_conservation_residual_j": round(abs(thermal_residual), 9),
            "heater_energy_coupling_residual_wh": round(abs(heater_energy_residual), 9),
            "solar_energy_coupling_residual_wh": round(abs(solar_energy_residual), 9),
            "transient_thermal": thermal_result,
            "attitude_payload_dynamics": attitude_result,
            "attitude_solar_power": solar_power_result,
            "coupled_geometry_dynamics": geometry,
            "observation_performance": observation,
            "physical_sizing": physical_sizing,
            "propulsion_transient": propulsion_transient,
            "propulsion_geometry": propulsion_geometry_result,
            "physical_laws_enforced": [
                "mass positivity and accounting",
                "subsystem mass-power-volume density closure",
                "electrical energy conservation",
                "battery state bounds",
                "data conservation",
                "thermodynamic absolute-temperature domain",
                "radiative-property bounds",
                "rocket-equation domain",
                "propulsion mass-flow, burn-window, reserve, and event-energy closure",
                "compressible-flow throat area, thrust coefficient, expansion ratio, feed pressure, and hot-structure temperature closure",
                "positive orbital period",
                "telecom RF-to-bus power coupling",
                "propulsion operation power-to-energy coupling",
                "propellant-to-system mass coupling",
                "spacecraft dry-mass consistency",
                "center-of-mass and thrust-axis limits",
                "positive principal inertia",
                "optical sampling, diffraction, motion-smear, and jitter limits",
                "payload data-rate coupling",
                "payload aperture-to-mass coupling",
                "payload processing-to-power coupling",
                "payload electrical-to-thermal coupling",
                "multi-node transient thermal conservation",
                "critical-node temperature limits",
                "thermostatic heater-to-power timeline coupling",
                "rigid-body slew time and settling constraints",
                "reaction-wheel torque and momentum capacity",
                "stable imaging time and dynamic jitter limits",
                "attitude-dependent solar incidence and array tracking limits",
                "solar generation profile-to-power timeline coupling",
            ],
        }

    @staticmethod
    def _check(
        check_id: str,
        passed: bool,
        actual: float,
        limit: float,
        unit: str,
    ) -> dict[str, Any]:
        if not math.isfinite(float(actual)):
            passed = False
        return {
            "check_id": check_id,
            "status": "pass" if passed else "fail",
            "actual": round(float(actual), 9),
            "limit": limit,
            "unit": unit,
        }
