from __future__ import annotations

import copy
import math
from typing import Any

from spacecraft_design.engineering.physical_sizing import MassVolumeSizingEvaluator
from spacecraft_design.engineering.timeline_simulation import LOAD_KEYS, MissionTimelineSimulator


class OperationalPlatformResizingEvaluator:
    def synchronize(self, mission_config: dict[str, Any]) -> dict[str, Any]:
        synchronized = copy.deepcopy(mission_config)
        assumptions = synchronized.get("platform", {}).get(
            "physical_assumptions", {}
        )
        config = assumptions.get("operational_power_sizing", {})
        if not config.get("enabled", False):
            return {
                "agent": "OperationalPlatformResizingAgent",
                "status": "pass",
                "applicable": False,
                "selected_config": synchronized,
                "reason": "operational_power_sizing_not_enabled",
            }

        initial_power = copy.deepcopy(synchronized["budgets"]["power"])
        baseline = MissionTimelineSimulator().simulate(synchronized)
        load_profile, eclipse_profile = self._profiles(synchronized, baseline)
        operations = synchronized["operations"]["assumptions"]
        load_margin = 1.0 + float(config.get("average_load_margin_fraction", 0.25))
        generation_efficiency = (
            float(operations["solar_generation_efficiency"])
            * float(config.get("end_of_life_power_fraction", 1.0))
            * float(config.get("incidence_and_tracking_factor", 1.0))
        )
        charge_efficiency = float(operations["battery_charge_efficiency"])
        discharge_efficiency = float(operations["battery_discharge_efficiency"])
        required_array_power = self._required_array_power(
            load_profile,
            eclipse_profile,
            generation_efficiency,
            charge_efficiency,
            discharge_efficiency,
            load_margin,
        )
        required_array_power *= 1.0 + float(
            config.get("array_contingency_fraction", 0.10)
        )
        array_increment = float(config.get("array_power_increment_w", 50.0))
        required_array_power = max(
            float(config.get("minimum_array_power_w", 0.0)),
            math.ceil(required_array_power / array_increment) * array_increment,
        )

        battery_swing = self._required_battery_swing_wh(
            load_profile,
            eclipse_profile,
            required_array_power,
            generation_efficiency,
            charge_efficiency,
            discharge_efficiency,
            load_margin,
        )
        minimum_soc = float(operations["minimum_battery_soc_percent"]) / 100.0
        maximum_soc = float(config.get("maximum_operating_soc_percent", 90.0)) / 100.0
        usable_fraction = maximum_soc - minimum_soc
        if usable_fraction <= 0.0:
            raise ValueError("Operational battery SOC range must be positive")
        required_battery_capacity = (
            battery_swing
            / usable_fraction
            * (1.0 + float(config.get("battery_contingency_fraction", 0.20)))
        )
        battery_increment = float(config.get("battery_capacity_increment_wh", 50.0))
        required_battery_capacity = max(
            float(config.get("minimum_battery_capacity_wh", 0.0)),
            math.ceil(required_battery_capacity / battery_increment)
            * battery_increment,
        )

        synchronized["budgets"]["power"]["solar_array_power_w"] = round(
            required_array_power, 6
        )
        synchronized["budgets"]["power"]["battery_capacity_wh"] = round(
            required_battery_capacity, 6
        )
        synchronized["budgets"]["mass"]["subsystems_kg"]["power"] = float(
            assumptions.get(
                "minimum_power_subsystem_mass_kg",
                assumptions["power_electronics_fixed_mass_kg"],
            )
        )
        synchronized["budgets"]["mass"]["subsystems_kg"]["structure"] = float(
            assumptions["structure_fixed_mass_kg"]
        )
        synchronized, physical_sizing = MassVolumeSizingEvaluator().synchronize(
            synchronized
        )
        verification = MissionTimelineSimulator().simulate(synchronized)
        checks = [
            self._check(
                "time_domain_power_replay",
                verification["unmet_load_wh"] == 0.0,
                verification["unmet_load_wh"],
                0.0,
                "Wh",
                "maximum",
            ),
            self._check(
                "battery_soc_replay",
                verification["minimum_battery_soc_percent"]
                >= float(operations["minimum_battery_soc_percent"]),
                verification["minimum_battery_soc_percent"],
                float(operations["minimum_battery_soc_percent"]),
                "percent",
                "minimum",
            ),
            self._check(
                "solar_array_requirement_positive",
                required_array_power > 0.0,
                required_array_power,
                0.0,
                "W",
                "minimum",
            ),
        ]
        failed = [item for item in checks if item["status"] == "fail"]
        return {
            "agent": "OperationalPlatformResizingAgent",
            "status": "pass" if not failed else "fail",
            "applicable": True,
            "selected_config": synchronized,
            "method": "time_domain_load_and_eclipse_energy_closure",
            "seed_power": {
                "solar_array_power_w": float(initial_power["solar_array_power_w"]),
                "battery_capacity_wh": float(initial_power["battery_capacity_wh"]),
            },
            "sized_power": {
                "solar_array_power_w": round(required_array_power, 6),
                "battery_capacity_wh": round(required_battery_capacity, 6),
                "battery_energy_swing_wh": round(battery_swing, 6),
                "generation_efficiency": round(generation_efficiency, 6),
                "load_margin_factor": round(load_margin, 6),
            },
            "seed_comparison": {
                "solar_array_power_change_w": round(
                    required_array_power
                    - float(initial_power["solar_array_power_w"]),
                    6,
                ),
                "battery_capacity_change_wh": round(
                    required_battery_capacity
                    - float(initial_power["battery_capacity_wh"]),
                    6,
                ),
                "seed_is_not_a_hard_limit": True,
            },
            "baseline_timeline": {
                "load_energy_wh": baseline["energy_accounting"]["load_energy_wh"],
                "curtailed_generation_wh": baseline["curtailed_generation_wh"],
            },
            "verification_timeline": {
                "minimum_battery_soc_percent": verification[
                    "minimum_battery_soc_percent"
                ],
                "ending_battery_soc_percent": verification[
                    "ending_battery_soc_percent"
                ],
                "unmet_load_wh": verification["unmet_load_wh"],
                "curtailed_generation_wh": verification[
                    "curtailed_generation_wh"
                ],
            },
            "physical_sizing": physical_sizing,
            "checks": checks,
            "failed_checks": failed,
        }

    @staticmethod
    def _profiles(
        mission_config: dict[str, Any], timeline_result: dict[str, Any]
    ) -> tuple[list[float], list[bool]]:
        assumptions = mission_config["operations"]["assumptions"]
        power = mission_config["budgets"]["power"]
        duration_min = int(float(assumptions["simulation_duration_hours"]) * 60)
        orbit_period = int(assumptions["orbit_period_min"])
        timeline = timeline_result["resolved_timeline"]
        eclipse_mask = timeline_result["environment"].get("eclipse_mask", [])
        loads = []
        eclipses = []
        for elapsed_min in range(duration_min):
            orbit_min = elapsed_min % orbit_period
            mode_config = MissionTimelineSimulator._mode_at(timeline, orbit_min)
            load_w = sum(
                float(power[LOAD_KEYS[load]])
                for load in mode_config.get("active_loads", [])
                if load in LOAD_KEYS
            ) + float(mode_config.get("payload_power_w", 0.0))
            loads.append(load_w)
            eclipses.append(
                bool(eclipse_mask[orbit_min])
                if orbit_min < len(eclipse_mask)
                else MissionTimelineSimulator._in_eclipse(
                    orbit_min, assumptions, None
                )
            )
        return loads, eclipses

    @staticmethod
    def _required_array_power(
        loads: list[float],
        eclipses: list[bool],
        generation_efficiency: float,
        charge_efficiency: float,
        discharge_efficiency: float,
        load_margin: float,
    ) -> float:
        low = 0.0
        high = max(loads) * 10.0
        for _ in range(60):
            middle = 0.5 * (low + high)
            balance = sum(
                (
                    (middle * generation_efficiency - load * load_margin)
                    * charge_efficiency
                    if not eclipse
                    and middle * generation_efficiency >= load * load_margin
                    else -(
                        load * load_margin
                        - (0.0 if eclipse else middle * generation_efficiency)
                    )
                    / discharge_efficiency
                )
                / 60.0
                for load, eclipse in zip(loads, eclipses)
            )
            if balance >= 0.0:
                high = middle
            else:
                low = middle
        return high

    @staticmethod
    def _required_battery_swing_wh(
        loads: list[float],
        eclipses: list[bool],
        array_power_w: float,
        generation_efficiency: float,
        charge_efficiency: float,
        discharge_efficiency: float,
        load_margin: float,
    ) -> float:
        cumulative = 0.0
        peak = 0.0
        maximum_drawdown = 0.0
        for load, eclipse in zip(loads, eclipses):
            generation = 0.0 if eclipse else array_power_w * generation_efficiency
            net = generation - load * load_margin
            cumulative += (
                net * charge_efficiency
                if net >= 0.0
                else net / discharge_efficiency
            ) / 60.0
            peak = max(peak, cumulative)
            maximum_drawdown = max(maximum_drawdown, peak - cumulative)
        return maximum_drawdown

    @staticmethod
    def _check(
        check_id: str,
        passed: bool,
        actual: float,
        limit: float,
        unit: str,
        criterion: str,
    ) -> dict[str, Any]:
        return {
            "check_id": check_id,
            "status": "pass" if passed else "fail",
            "actual": round(float(actual), 6),
            "limit": round(float(limit), 6),
            "unit": unit,
            "criterion": criterion,
        }
