import copy
import math
from typing import Any

from spacecraft_design.workflow.trade_decisions import resolve_feasible_candidate


STANDARD_GRAVITY_M_S2 = 9.80665


class PropulsionArchitectureEvaluator:
    CHEMICAL_UNIT_THRUST_OPTIONS_N = (0.5, 1.0, 5.0, 22.0)
    SYMMETRIC_CLUSTER_COUNTS = (4, 6, 8)

    def optimize(self, mission_config: dict[str, Any]) -> dict[str, Any]:
        synchronized = copy.deepcopy(mission_config)
        propulsion = synchronized.get("budgets", {}).get("propulsion", {})
        scenario = synchronized.get("scenario", {})
        specific_impulse_s = float(propulsion.get("specific_impulse_s", 0.0))
        event_delta_v_m_s = float(propulsion.get("scheduled_event_delta_v_m_s", 0.0))
        maneuver_window_s = float(propulsion.get("maneuver_window_s", 0.0))
        if specific_impulse_s <= 0.0 or event_delta_v_m_s <= 0.0 or maneuver_window_s <= 0.0:
            return {
                "agent": "PropulsionArchitectureAgent",
                "status": "not_applicable",
                "reason": "positive_specific_impulse_event_delta_v_and_window_required",
                "selected_config": synchronized,
                "candidates": [],
                "failed_checks": [],
            }

        wet_mass_kg = self._sizing_wet_mass_kg(synchronized)
        exhaust_velocity_m_s = specific_impulse_s * STANDARD_GRAVITY_M_S2
        event_propellant_kg = wet_mass_kg * (
            1.0 - math.exp(-event_delta_v_m_s / exhaust_velocity_m_s)
        )
        event_impulse_n_s = event_propellant_kg * exhaust_velocity_m_s
        minimum_operational_thrust_n = event_impulse_n_s / maneuver_window_s
        thrust_design_factor = float(propulsion.get("thrust_design_factor", 1.5))
        required_single_failure_thrust_n = minimum_operational_thrust_n * thrust_design_factor

        chemical_candidates = self._chemical_candidates(
            required_single_failure_thrust_n,
            minimum_operational_thrust_n,
        )
        electric_candidate = self._electric_candidate(
            propulsion,
            wet_mass_kg,
            event_impulse_n_s,
            maneuver_window_s,
        )
        hybrid_candidate = self._hybrid_candidate(chemical_candidates[0], electric_candidate)
        candidates = [*chemical_candidates, electric_candidate, hybrid_candidate]
        feasible = [candidate for candidate in candidates if candidate["status"] == "pass"]
        if not feasible:
            return {
                "agent": "PropulsionArchitectureAgent",
                "status": "fail",
                "model": "mission_timed_redundant_propulsion_architecture_trade",
                "selected_config": synchronized,
                "candidates": candidates,
                "failed_checks": ["feasible_propulsion_architecture"],
            }

        selected = min(feasible, key=lambda candidate: float(candidate["score"]))
        selected, trade_decision = resolve_feasible_candidate(
            mission_config=synchronized,
            decision_id="propulsion_architecture",
            candidates=candidates,
            default_candidate=selected,
        )
        propulsion["input_thrust_n"] = propulsion.get("thrust_n")
        propulsion["thrust_sizing_mode"] = "mission_timed_architecture_trade"
        propulsion["architecture_id"] = selected["candidate_id"]
        propulsion["thruster_count"] = int(selected["thruster_count"])
        propulsion["unit_thrust_n"] = float(selected["unit_thrust_n"])
        propulsion["thrust_n"] = float(selected["installed_total_thrust_n"])
        propulsion["single_failure_available_thrust_n"] = float(
            selected["single_failure_available_thrust_n"]
        )
        propulsion["minimum_operational_thrust_n"] = round(minimum_operational_thrust_n, 9)
        propulsion["required_single_failure_thrust_n"] = round(
            required_single_failure_thrust_n, 9
        )
        propulsion["thrust_design_factor"] = thrust_design_factor
        assumptions = synchronized.setdefault("platform", {}).setdefault(
            "physical_assumptions", {}
        )
        result = {
            "agent": "PropulsionArchitectureAgent",
            "status": "pass",
            "model": "mission_timed_redundant_propulsion_architecture_trade",
            "maturity": "physics_gated_preliminary_architecture",
            "scope": scenario.get("propulsion_scope", "correction_and_maintenance"),
            "sizing_wet_mass_kg": round(wet_mass_kg, 9),
            "scheduled_event_delta_v_m_s": event_delta_v_m_s,
            "maneuver_window_s": maneuver_window_s,
            "event_impulse_n_s": round(event_impulse_n_s, 9),
            "minimum_operational_thrust_n": round(minimum_operational_thrust_n, 9),
            "thrust_design_factor": thrust_design_factor,
            "required_single_failure_thrust_n": round(required_single_failure_thrust_n, 9),
            "selection_authority": (
                "user_with_deterministic_physics_and_redundancy_gates"
                if trade_decision["selection_authority"] == "user"
                else "deterministic_physics_and_redundancy_gates"
            ),
            "selected_architecture": copy.deepcopy(selected),
            "candidates": candidates,
            "trade_decision": trade_decision,
            "checks": [
                self._check(
                    "nominal_event_window",
                    selected["installed_total_thrust_n"] >= minimum_operational_thrust_n,
                    selected["installed_total_thrust_n"],
                    minimum_operational_thrust_n,
                ),
                self._check(
                    "single_thruster_failure_event_window",
                    selected["single_failure_available_thrust_n"]
                    >= required_single_failure_thrust_n,
                    selected["single_failure_available_thrust_n"],
                    required_single_failure_thrust_n,
                ),
            ],
            "failed_checks": [],
            "limitations": [
                "Discrete thrust classes are preliminary architecture options, not procurement selections.",
                "Electric and hybrid candidates require an explicit electric-propulsion power allocation before selection.",
                "Plume impingement, minimum impulse bit, thrust-vector error, thermal soakback, and qualified lifetime remain downstream verification items.",
            ],
        }
        assumptions["propulsion_architecture"] = copy.deepcopy(result)
        result["selected_config"] = synchronized
        return result

    def _chemical_candidates(
        self,
        required_single_failure_thrust_n: float,
        minimum_operational_thrust_n: float,
    ) -> list[dict[str, Any]]:
        candidates = []
        for unit_thrust_n in self.CHEMICAL_UNIT_THRUST_OPTIONS_N:
            selected_count = None
            for count in self.SYMMETRIC_CLUSTER_COUNTS:
                if (count - 1) * unit_thrust_n >= required_single_failure_thrust_n:
                    selected_count = count
                    break
            if selected_count is None:
                continue
            installed_total = selected_count * unit_thrust_n
            failure_total = (selected_count - 1) * unit_thrust_n
            oversizing = installed_total / max(minimum_operational_thrust_n, 1.0e-12)
            candidates.append(
                {
                    "candidate_id": f"chemical_monopropellant_{selected_count}x{unit_thrust_n:g}N",
                    "architecture_family": "chemical_monopropellant_cluster",
                    "status": "pass",
                    "thruster_count": selected_count,
                    "unit_thrust_n": unit_thrust_n,
                    "installed_total_thrust_n": installed_total,
                    "single_failure_available_thrust_n": failure_total,
                    "fast_response_capable": True,
                    "lifetime_delta_v_channel": "chemical_monopropellant",
                    "score": round(2.0 * selected_count + oversizing, 9),
                    "rejection_reasons": [],
                }
            )
        return sorted(candidates, key=lambda candidate: float(candidate["score"]))

    @staticmethod
    def _electric_candidate(
        propulsion: dict[str, Any],
        wet_mass_kg: float,
        event_impulse_n_s: float,
        maneuver_window_s: float,
    ) -> dict[str, Any]:
        power_w = float(propulsion.get("electric_propulsion_power_w", 0.0))
        specific_impulse_s = float(propulsion.get("electric_specific_impulse_s", 1500.0))
        efficiency = float(propulsion.get("electric_propulsion_efficiency", 0.55))
        exhaust_velocity_m_s = specific_impulse_s * STANDARD_GRAVITY_M_S2
        thrust_n = 2.0 * efficiency * power_w / exhaust_velocity_m_s if power_w > 0.0 else 0.0
        burn_duration_s = event_impulse_n_s / thrust_n if thrust_n > 0.0 else None
        rejection_reasons = []
        if power_w <= 0.0:
            rejection_reasons.append("electric_propulsion_power_not_allocated")
        if burn_duration_s is None or burn_duration_s > maneuver_window_s:
            rejection_reasons.append("scheduled_fast_maneuver_window_not_met")
        return {
            "candidate_id": "hall_electric_primary",
            "architecture_family": "hall_electric",
            "status": "pass" if not rejection_reasons else "fail",
            "thruster_count": 1,
            "unit_thrust_n": round(thrust_n, 9),
            "installed_total_thrust_n": round(thrust_n, 9),
            "single_failure_available_thrust_n": 0.0,
            "electric_propulsion_power_w": power_w,
            "specific_impulse_s": specific_impulse_s,
            "efficiency": efficiency,
            "estimated_event_burn_duration_s": (
                round(burn_duration_s, 6) if burn_duration_s is not None else None
            ),
            "sizing_wet_mass_kg": round(wet_mass_kg, 9),
            "fast_response_capable": False,
            "lifetime_delta_v_channel": "hall_electric",
            "score": 4.0,
            "rejection_reasons": rejection_reasons,
        }

    @staticmethod
    def _hybrid_candidate(
        chemical_candidate: dict[str, Any],
        electric_candidate: dict[str, Any],
    ) -> dict[str, Any]:
        rejection_reasons = []
        if electric_candidate["electric_propulsion_power_w"] <= 0.0:
            rejection_reasons.append("electric_propulsion_power_not_allocated")
        return {
            "candidate_id": "hybrid_chemical_fast_hall_efficient",
            "architecture_family": "hybrid_chemical_electric",
            "status": "pass" if not rejection_reasons else "fail",
            "thruster_count": chemical_candidate["thruster_count"],
            "unit_thrust_n": chemical_candidate["unit_thrust_n"],
            "installed_total_thrust_n": chemical_candidate["installed_total_thrust_n"],
            "single_failure_available_thrust_n": chemical_candidate[
                "single_failure_available_thrust_n"
            ],
            "electric_propulsion_power_w": electric_candidate[
                "electric_propulsion_power_w"
            ],
            "fast_response_capable": True,
            "lifetime_delta_v_channel": "hall_electric",
            "score": round(float(chemical_candidate["score"]) + 3.0, 9),
            "rejection_reasons": rejection_reasons,
        }

    @staticmethod
    def _sizing_wet_mass_kg(mission_config: dict[str, Any]) -> float:
        budgets = mission_config["budgets"]
        propulsion = budgets["propulsion"]
        declared = float(propulsion.get("dry_mass_kg", 0.0)) + float(
            propulsion.get("propellant_mass_kg", 0.0)
        )
        subsystem_mass = sum(
            float(value)
            for value in budgets.get("mass", {}).get("subsystems_kg", {}).values()
        ) + float(propulsion.get("propellant_mass_kg", 0.0))
        wet_mass_kg = max(declared, subsystem_mass)
        if wet_mass_kg <= 0.0:
            raise ValueError("A positive spacecraft wet-mass estimate is required.")
        return wet_mass_kg

    @staticmethod
    def _check(
        check_id: str,
        passed: bool,
        actual: float,
        limit: float,
    ) -> dict[str, Any]:
        return {
            "check_id": check_id,
            "status": "pass" if passed else "fail",
            "actual": round(float(actual), 9),
            "limit": round(float(limit), 9),
            "unit": "N",
            "criterion": "minimum",
        }
