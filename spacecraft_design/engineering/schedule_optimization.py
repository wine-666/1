from __future__ import annotations

from typing import Any

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

from spacecraft_design.engineering.timeline_simulation import LOAD_KEYS


class ConstraintScheduleOptimizer:
    def optimize(
        self,
        mission_config: dict[str, Any],
        environment: dict[str, Any],
        duration_min: int,
    ) -> dict[str, Any]:
        config = mission_config["long_horizon"]
        optimizer = config.get("optimizer", {})
        candidates = self._build_candidates(
            mission_config,
            environment,
            duration_min,
            int(optimizer.get("max_candidates_per_request", 300)),
        )
        request_count = len(config.get("mission_requests", []))
        missing_mandatory = [
            request["id"]
            for request_index, request in enumerate(config.get("mission_requests", []))
            if request.get("mandatory", False)
            and not any(
                candidate.get("request_index") == request_index
                for candidate in candidates
            )
        ]
        if missing_mandatory:
            return {
                "status": "infeasible",
                "solver": "scipy.optimize.milp",
                "solver_status": "mandatory_request_without_candidate",
                "missing_mandatory_requests": missing_mandatory,
                "candidate_count": len(candidates),
                "selected_candidates": [],
            }

        downlink_indices = [
            index
            for index, candidate in enumerate(candidates)
            if candidate["downlink_capacity_gb"] > 0.0
        ]
        downlink_variable = {
            candidate_index: len(candidates) + offset
            for offset, candidate_index in enumerate(downlink_indices)
        }
        variable_count = len(candidates) + len(downlink_indices)
        objective = np.zeros(variable_count)
        for index, candidate in enumerate(candidates):
            if candidate["kind"] == "automatic_downlink":
                objective[index] = 0.000001
            else:
                objective[index] = -(
                    float(candidate.get("value", 0.0))
                    + 0.001 * float(candidate.get("priority", 0.0))
                )
        for variable_index in downlink_variable.values():
            objective[variable_index] = -0.01

        lower_bounds = np.zeros(variable_count)
        upper_bounds = np.ones(variable_count)
        integrality = np.zeros(variable_count)
        integrality[: len(candidates)] = 1
        for candidate_index, variable_index in downlink_variable.items():
            upper_bounds[variable_index] = candidates[candidate_index][
                "downlink_capacity_gb"
            ]

        rows: list[int] = []
        columns: list[int] = []
        values: list[float] = []
        constraint_lower: list[float] = []
        constraint_upper: list[float] = []

        def add_constraint(
            coefficients: dict[int, float],
            lower: float,
            upper: float,
        ) -> None:
            row = len(constraint_lower)
            for column, value in coefficients.items():
                if abs(value) > 1.0e-12:
                    rows.append(row)
                    columns.append(column)
                    values.append(value)
            constraint_lower.append(lower)
            constraint_upper.append(upper)

        requests = config.get("mission_requests", [])
        for request_index, request in enumerate(requests):
            indices = [
                index
                for index, candidate in enumerate(candidates)
                if candidate.get("request_index") == request_index
            ]
            if not indices:
                continue
            add_constraint(
                {index: 1.0 for index in indices},
                1.0 if request.get("mandatory", False) else 0.0,
                1.0,
            )

        automatic_groups = sorted(
            {
                candidate["group_id"]
                for candidate in candidates
                if candidate["kind"] == "automatic_downlink"
            }
        )
        for group_id in automatic_groups:
            indices = [
                index
                for index, candidate in enumerate(candidates)
                if candidate["group_id"] == group_id
            ]
            add_constraint({index: 1.0 for index in indices}, 0.0, 1.0)

        transition_min = int(optimizer.get("minimum_transition_min", 1))
        conflict_count = 0
        for left in range(len(candidates)):
            for right in range(left + 1, len(candidates)):
                if self._conflict(candidates[left], candidates[right], transition_min):
                    add_constraint({left: 1.0, right: 1.0}, 0.0, 1.0)
                    conflict_count += 1

        available_energy_wh = self._available_incremental_energy_wh(
            mission_config,
            environment["eclipse_mask"],
        )
        add_constraint(
            {
                index: candidate["incremental_energy_wh"]
                for index, candidate in enumerate(candidates)
            },
            0.0,
            available_energy_wh,
        )

        for candidate_index, variable_index in downlink_variable.items():
            capacity = candidates[candidate_index]["downlink_capacity_gb"]
            add_constraint(
                {variable_index: 1.0, candidate_index: -capacity},
                -np.inf,
                0.0,
            )

        assumptions = mission_config["operations"]["assumptions"]
        initial_storage = float(assumptions["initial_storage_gb"])
        storage_capacity = float(assumptions["storage_capacity_gb"])
        event_times = sorted({candidate["end_min"] for candidate in candidates})
        for event_time in event_times:
            coefficients: dict[int, float] = {}
            for index, candidate in enumerate(candidates):
                if candidate["end_min"] <= event_time:
                    generated = candidate["generated_data_gb"]
                    if generated:
                        coefficients[index] = coefficients.get(index, 0.0) + generated
                    if index in downlink_variable:
                        variable_index = downlink_variable[index]
                        coefficients[variable_index] = coefficients.get(variable_index, 0.0) - 1.0
            add_constraint(
                coefficients,
                -initial_storage,
                storage_capacity - initial_storage,
            )

        final_storage_coefficients: dict[int, float] = {}
        for index, candidate in enumerate(candidates):
            if candidate["generated_data_gb"]:
                final_storage_coefficients[index] = candidate["generated_data_gb"]
            if index in downlink_variable:
                final_storage_coefficients[downlink_variable[index]] = -1.0
        add_constraint(
            final_storage_coefficients,
            -initial_storage,
            float(optimizer.get("maximum_final_backlog_gb", 0.0)),
        )

        thermal_limits = optimizer.get("thermal_mode_limits_min", {})
        for mode, limit in thermal_limits.items():
            add_constraint(
                {
                    index: float(candidate["duration_min"])
                    for index, candidate in enumerate(candidates)
                    if candidate["mode"] == mode
                },
                0.0,
                float(limit),
            )

        matrix = coo_matrix(
            (values, (rows, columns)),
            shape=(len(constraint_lower), variable_count),
        ).tocsr()
        result = milp(
            c=objective,
            integrality=integrality,
            bounds=Bounds(lower_bounds, upper_bounds),
            constraints=LinearConstraint(
                matrix,
                np.asarray(constraint_lower),
                np.asarray(constraint_upper),
            ),
            options={"time_limit": float(optimizer.get("time_limit_seconds", 20.0))},
        )
        if not result.success or result.x is None:
            return {
                "status": "infeasible" if result.status == 2 else "solver_failed",
                "solver": "scipy.optimize.milp",
                "solver_status": int(result.status),
                "solver_message": str(result.message),
                "candidate_count": len(candidates),
                "selected_candidates": [],
            }

        selected = []
        for index, candidate in enumerate(candidates):
            if result.x[index] < 0.5:
                continue
            selected_candidate = dict(candidate)
            selected_candidate["downlinked_data_gb"] = (
                round(float(result.x[downlink_variable[index]]), 9)
                if index in downlink_variable
                else 0.0
            )
            selected.append(selected_candidate)
        selected.sort(key=lambda item: (item["start_min"], item["mode"], item["group_id"]))
        return {
            "status": "optimal",
            "solver": "scipy.optimize.milp",
            "solver_status": int(result.status),
            "solver_message": str(result.message),
            "objective_value": round(float(-result.fun), 6),
            "candidate_count": len(candidates),
            "binary_variable_count": len(candidates),
            "continuous_variable_count": len(downlink_indices),
            "constraint_count": len(constraint_lower),
            "conflict_constraint_count": conflict_count,
            "available_incremental_energy_wh": round(available_energy_wh, 6),
            "thermal_constraints_active": bool(thermal_limits),
            "selected_candidates": selected,
            "request_count": request_count,
        }

    def _build_candidates(
        self,
        mission_config: dict[str, Any],
        environment: dict[str, Any],
        duration_min: int,
        max_candidates_per_request: int,
    ) -> list[dict[str, Any]]:
        config = mission_config["long_horizon"]
        disabled_modes = set(config.get("runtime_disabled_modes", []))
        candidates: list[dict[str, Any]] = []
        for request_index, request in enumerate(config.get("mission_requests", [])):
            if request["mode"] in disabled_modes:
                continue
            earliest = int(float(request.get("earliest_hour", 0.0)) * 60.0)
            deadline = min(
                duration_min,
                int(float(request.get("deadline_hour", duration_min / 60.0)) * 60.0),
            )
            duration = int(request["duration_min"])
            starts = []
            for window_start, window_end in environment["window_sets"].get(
                request["source_id"], []
            ):
                start_min = max(int(window_start), earliest)
                end_min = min(int(window_end), deadline)
                starts.extend(range(start_min, end_min - duration + 1))
            starts = self._sample_starts(starts, max_candidates_per_request)
            for start in starts:
                candidates.append(
                    self._candidate(
                        mission_config,
                        kind="request",
                        group_id=f"request:{request['id']}",
                        mode=request["mode"],
                        start=start,
                        duration=duration,
                        request_index=request_index,
                        request_id=request["id"],
                        mandatory=bool(request.get("mandatory", False)),
                        priority=float(request.get("priority", 0.0)),
                        value=float(request.get("value", 0.0)),
                    )
                )

        downlink = config.get("downlink", {})
        source_id = downlink.get("source_id")
        max_duration = int(downlink.get("max_duration_min", 0))
        if source_id and max_duration > 0 and "high_gain_downlink" not in disabled_modes:
            for window_index, (window_start, window_end) in enumerate(
                environment["window_sets"].get(source_id, [])
            ):
                duration = min(max_duration, int(window_end) - int(window_start))
                if duration <= 0:
                    continue
                last_start = int(window_end) - duration
                starts = sorted(
                    {
                        int(window_start),
                        (int(window_start) + last_start) // 2,
                        last_start,
                    }
                )
                for start in starts:
                    candidates.append(
                        self._candidate(
                            mission_config,
                            kind="automatic_downlink",
                            group_id=f"automatic_downlink:{window_index}",
                            mode="high_gain_downlink",
                            start=start,
                            duration=duration,
                            request_index=None,
                            request_id=None,
                            mandatory=False,
                            priority=0.0,
                            value=0.0,
                        )
                    )
        return candidates

    def _candidate(
        self,
        mission_config: dict[str, Any],
        *,
        kind: str,
        group_id: str,
        mode: str,
        start: int,
        duration: int,
        request_index: int | None,
        request_id: str | None,
        mandatory: bool,
        priority: float,
        value: float,
    ) -> dict[str, Any]:
        assumptions = mission_config["operations"]["assumptions"]
        definitions = mission_config["operations"]["schedule"]["mode_definitions"]
        default_mode = mission_config["operations"]["schedule"].get(
            "default_mode", "sun_acquisition"
        )
        mode_definition = definitions[mode]
        default_load = self._mode_load_w(mission_config, default_mode)
        mode_load = self._mode_load_w(mission_config, mode)
        incremental_energy = max(0.0, mode_load - default_load) * duration / 60.0
        data_rate = mode_definition.get("generated_data_rate_mbps")
        if data_rate is None and mode == "payload_imaging":
            data_rate = assumptions["payload_compressed_data_rate_mbps"]
        generated_data = (
            float(data_rate) * duration * 60.0 / 8.0 / 1000.0
            if data_rate is not None
            else 0.0
        )
        downlink_rate = (
            float(assumptions["downlink_effective_rate_mbps"])
            * float(assumptions["protocol_efficiency"])
            if mode == "high_gain_downlink"
            else 0.0
        )
        return {
            "kind": kind,
            "group_id": group_id,
            "request_index": request_index,
            "request_id": request_id,
            "mode": mode,
            "attitude_target": mode_definition.get("attitude_target", mode),
            "start_min": int(start),
            "end_min": int(start + duration),
            "duration_min": int(duration),
            "mandatory": mandatory,
            "priority": priority,
            "value": value,
            "incremental_energy_wh": incremental_energy,
            "generated_data_gb": generated_data,
            "downlink_capacity_gb": downlink_rate * duration * 60.0 / 8.0 / 1000.0,
        }

    @staticmethod
    def _sample_starts(starts: list[int], maximum: int) -> list[int]:
        ordered = sorted(set(starts))
        if len(ordered) <= maximum:
            return ordered
        positions = np.linspace(0, len(ordered) - 1, maximum, dtype=int)
        return [ordered[index] for index in sorted(set(positions.tolist()))]

    @staticmethod
    def _conflict(
        left: dict[str, Any],
        right: dict[str, Any],
        transition_min: int,
    ) -> bool:
        if left["start_min"] < right["end_min"] and right["start_min"] < left["end_min"]:
            return True
        if transition_min <= 0 or left["attitude_target"] == right["attitude_target"]:
            return False
        if left["end_min"] <= right["start_min"]:
            return right["start_min"] - left["end_min"] < transition_min
        return left["start_min"] - right["end_min"] < transition_min

    @staticmethod
    def _mode_load_w(mission_config: dict[str, Any], mode: str) -> float:
        power = mission_config["budgets"]["power"]
        definition = mission_config["operations"]["schedule"]["mode_definitions"][mode]
        return sum(
            float(power[LOAD_KEYS[load]])
            for load in definition.get("active_loads", [])
            if load in LOAD_KEYS
        ) + float(definition.get("payload_power_w", 0.0))

    def _available_incremental_energy_wh(
        self,
        mission_config: dict[str, Any],
        eclipse_mask: list[bool],
    ) -> float:
        assumptions = mission_config["operations"]["assumptions"]
        power = mission_config["budgets"]["power"]
        default_mode = mission_config["operations"]["schedule"].get(
            "default_mode", "sun_acquisition"
        )
        default_load = self._mode_load_w(mission_config, default_mode)
        capacity = float(power["battery_capacity_wh"])
        minimum = capacity * float(assumptions["minimum_battery_soc_percent"]) / 100.0
        initial = capacity * float(assumptions["initial_battery_soc_percent"]) / 100.0
        usable_initial = max(0.0, initial - minimum)
        recoverable_surplus = 0.0
        generation = (
            float(power["solar_array_power_w"])
            * float(assumptions["solar_generation_efficiency"])
        )
        charge_efficiency = float(assumptions["battery_charge_efficiency"])
        for in_eclipse in eclipse_mask:
            net_w = (0.0 if in_eclipse else generation) - default_load
            if net_w > 0.0:
                recoverable_surplus += net_w * charge_efficiency / 60.0
        return usable_initial + recoverable_surplus
