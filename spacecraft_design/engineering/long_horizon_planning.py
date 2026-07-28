import copy
import json
from typing import Any

from spacecraft_design.engineering.orbit_environment import AnalyticalOrbitEnvironment, BODY_DEFAULTS
from spacecraft_design.engineering.schedule_optimization import ConstraintScheduleOptimizer
from spacecraft_design.engineering.timeline_simulation import LOAD_KEYS


class LongHorizonPlanner:
    _environment_cache: dict[str, dict[str, Any]] = {}

    def run(
        self,
        mission_config: dict[str, Any],
        enable_optimization: bool | None = None,
    ) -> dict[str, Any]:
        config = mission_config["long_horizon"]
        duration_min = int(float(config["duration_days"]) * 1440)
        nominal_environment = self._generate_environment(
            mission_config, duration_min
        )
        environment, robustness = self._apply_window_uncertainty(
            nominal_environment,
            config.get("robustness", {}),
        )
        optimizer_config = config.get("optimizer", {})
        optimizer_enabled = (
            optimizer_config.get("enabled", True)
            if enable_optimization is None
            else enable_optimization
        )
        if optimizer_enabled:
            optimization = ConstraintScheduleOptimizer().optimize(
                mission_config,
                environment,
                duration_min,
            )
            if optimization["status"] == "optimal":
                result = self._build_optimized_result(
                    mission_config,
                    environment,
                    duration_min,
                    optimization,
                )
                result["robustness"] = robustness
                result["planning_epoch_min"] = int(
                    config.get("planning_epoch_min", 0)
                )
                return result
            fallback = self._run_greedy(
                mission_config,
                environment,
                duration_min,
            )
            fallback["optimization"] = optimization
            fallback["optimization"]["fallback_used"] = True
            fallback["robustness"] = robustness
            fallback["planning_epoch_min"] = int(
                config.get("planning_epoch_min", 0)
            )
            return fallback
        result = self._run_greedy(mission_config, environment, duration_min)
        result["optimization"] = {
            "status": "disabled",
            "fallback_used": True,
        }
        result["robustness"] = robustness
        result["planning_epoch_min"] = int(config.get("planning_epoch_min", 0))
        return result

    def replan(
        self,
        mission_config: dict[str, Any],
        *,
        elapsed_min: int,
        completed_request_ids: list[str] | None = None,
        current_battery_soc_percent: float | None = None,
        current_storage_gb: float | None = None,
    ) -> dict[str, Any]:
        replanned = copy.deepcopy(mission_config)
        config = replanned["long_horizon"]
        original_duration_min = int(float(config["duration_days"]) * 1440)
        if elapsed_min < 0 or elapsed_min >= original_duration_min:
            raise ValueError("elapsed_min must remain inside the planning horizon")
        completed = set(completed_request_ids or [])
        remaining_requests = []
        expired_optional = []
        for request in config.get("mission_requests", []):
            if request["id"] in completed:
                continue
            earliest_absolute = int(float(request.get("earliest_hour", 0.0)) * 60)
            deadline_absolute = int(
                float(request.get("deadline_hour", original_duration_min / 60.0))
                * 60
            )
            deadline_remaining = deadline_absolute - elapsed_min
            if deadline_remaining <= 0 and not request.get("mandatory", False):
                expired_optional.append(request["id"])
                continue
            adjusted = copy.deepcopy(request)
            adjusted["earliest_hour"] = max(
                0, earliest_absolute - elapsed_min
            ) / 60.0
            adjusted["deadline_hour"] = max(0, deadline_remaining) / 60.0
            remaining_requests.append(adjusted)
        config["mission_requests"] = remaining_requests
        config["duration_days"] = (original_duration_min - elapsed_min) / 1440.0
        config["planning_epoch_min"] = int(elapsed_min)
        assumptions = replanned["operations"]["assumptions"]
        if current_battery_soc_percent is not None:
            assumptions["initial_battery_soc_percent"] = float(
                current_battery_soc_percent
            )
        if current_storage_gb is not None:
            assumptions["initial_storage_gb"] = float(current_storage_gb)
        result = self.run(replanned)
        for decision in result["request_decisions"]:
            if decision.get("status") == "scheduled":
                decision["absolute_start_min"] = (
                    elapsed_min + int(decision["start_min"])
                )
        result["absolute_downlink_windows"] = [
            [elapsed_min + start, elapsed_min + end]
            for start, end in result["downlink_windows"]
        ]
        result["rolling_replan"] = {
            "status": "pass"
            if result["mandatory_completion_ratio"] == 1.0
            and result.get("optimization", {}).get("post_solve_status") == "pass"
            else "fail",
            "replan_epoch_min": int(elapsed_min),
            "completed_request_ids": sorted(completed),
            "remaining_request_ids": [
                request["id"] for request in remaining_requests
            ],
            "expired_optional_request_ids": expired_optional,
            "initial_battery_soc_percent": assumptions[
                "initial_battery_soc_percent"
            ],
            "initial_storage_gb": assumptions["initial_storage_gb"],
        }
        return result

    def _build_optimized_result(
        self,
        mission_config: dict[str, Any],
        environment: dict[str, Any],
        duration_min: int,
        optimization: dict[str, Any],
    ) -> dict[str, Any]:
        config = mission_config["long_horizon"]
        slots = ["sun_acquisition"] * duration_min
        selected_requests = {
            candidate["request_index"]: candidate
            for candidate in optimization["selected_candidates"]
            if candidate["kind"] == "request"
        }
        decisions = []
        for request_index, request in enumerate(config["mission_requests"]):
            selected = selected_requests.get(request_index)
            if selected is None:
                decisions.append({**copy.deepcopy(request), "status": "unscheduled"})
                continue
            for minute in range(selected["start_min"], selected["end_min"]):
                slots[minute] = request["mode"]
            decisions.append(
                {
                    **copy.deepcopy(request),
                    "status": "scheduled",
                    "start_min": selected["start_min"],
                    "optimization_evidence": {
                        "candidate_group": selected["group_id"],
                        "incremental_energy_wh": round(
                            selected["incremental_energy_wh"], 6
                        ),
                        "generated_data_gb": round(
                            selected["generated_data_gb"], 6
                        ),
                        "downlinked_data_capacity_gb": round(
                            selected["downlinked_data_gb"], 6
                        ),
                    },
                }
            )

        downlink_windows = []
        for candidate in optimization["selected_candidates"]:
            if candidate["kind"] != "automatic_downlink":
                continue
            for minute in range(candidate["start_min"], candidate["end_min"]):
                slots[minute] = candidate["mode"]
            downlink_windows.append([candidate["start_min"], candidate["end_min"]])

        resources = self._simulate_resources(
            mission_config,
            slots,
            environment["eclipse_mask"],
        )
        result = self._summarize(
            config,
            environment,
            duration_min,
            decisions,
            downlink_windows,
            resources,
        )
        result["strategy"] = "constraint_optimization"
        result["optimization"] = {
            **optimization,
            "fallback_used": False,
            "post_solve_checks": {
                "mandatory_completion": result["mandatory_completion_ratio"] == 1.0,
                "battery_soc": resources["battery_soc_margin_percent"] >= 0.0,
                "unmet_load": resources["unmet_load_wh"] == 0.0,
                "storage_overflow": resources["overflow_gb"] == 0.0,
                "data_backlog": resources["data_backlog_growth_gb"] == 0.0,
            },
        }
        result["optimization"]["post_solve_status"] = (
            "pass"
            if all(result["optimization"]["post_solve_checks"].values())
            else "fail"
        )
        return result

    def _run_greedy(
        self,
        mission_config: dict[str, Any],
        environment: dict[str, Any],
        duration_min: int,
    ) -> dict[str, Any]:
        config = mission_config["long_horizon"]
        slots = ["sun_acquisition"] * duration_min
        requests = sorted(
            copy.deepcopy(config["mission_requests"]),
            key=lambda item: (
                not bool(item.get("mandatory", False)),
                -float(item.get("priority", 0)),
                -float(item.get("value", 0)),
                float(item.get("deadline_hour", duration_min / 60)),
            ),
        )
        decisions = []
        disabled_modes = set(config.get("runtime_disabled_modes", []))
        for request in requests:
            if request["mode"] in disabled_modes:
                decisions.append({**request, "status": "unscheduled"})
                continue
            earliest = int(float(request.get("earliest_hour", 0)) * 60)
            deadline = min(
                duration_min, int(float(request.get("deadline_hour", duration_min / 60)) * 60)
            )
            duration = int(request["duration_min"])
            selected = self._select_window(
                environment["window_sets"].get(request["source_id"], []),
                slots,
                earliest,
                deadline,
                duration,
            )
            if selected is None:
                decisions.append({**request, "status": "unscheduled"})
                continue
            for minute in range(selected, selected + duration):
                slots[minute] = request["mode"]
            decisions.append({**request, "status": "scheduled", "start_min": selected})

        downlink_source = config["downlink"]["source_id"]
        downlink_duration = int(config["downlink"]["max_duration_min"])
        first_imaging_end = min(
            (
                item["start_min"] + int(item["duration_min"])
                for item in decisions
                if item["status"] == "scheduled" and item["mode"] == "payload_imaging"
            ),
            default=duration_min,
        )
        downlink_windows = []
        for start, end in (
            []
            if "high_gain_downlink" in disabled_modes
            else environment["window_sets"].get(downlink_source, [])
        ):
            start = max(start, first_imaging_end)
            duration = min(downlink_duration, end - start)
            if duration <= 0:
                continue
            if all(slots[index] == "sun_acquisition" for index in range(start, start + duration)):
                for minute in range(start, start + duration):
                    slots[minute] = "high_gain_downlink"
                downlink_windows.append([start, start + duration])

        resources = self._simulate_resources(mission_config, slots, environment["eclipse_mask"])
        result = self._summarize(
            config,
            environment,
            duration_min,
            decisions,
            downlink_windows,
            resources,
        )
        result["strategy"] = "priority_greedy_fallback"
        return result

    @staticmethod
    def _summarize(
        config: dict[str, Any],
        environment: dict[str, Any],
        duration_min: int,
        decisions: list[dict[str, Any]],
        downlink_windows: list[list[int]],
        resources: dict[str, Any],
    ) -> dict[str, Any]:
        scheduled = [item for item in decisions if item["status"] == "scheduled"]
        mandatory = [item for item in decisions if item.get("mandatory", False)]
        mandatory_completed = sum(item["status"] == "scheduled" for item in mandatory)
        possible_value = sum(float(item.get("value", 0)) for item in decisions)
        achieved_value = sum(float(item.get("value", 0)) for item in scheduled)
        return {
            "maturity": "analysis_assumption",
            "duration_days": float(config["duration_days"]),
            "duration_min": duration_min,
            "environment_model": environment["model"],
            "window_counts": {
                source: len(windows) for source, windows in environment["window_sets"].items()
            },
            "request_decisions": decisions,
            "scheduled_request_count": len(scheduled),
            "total_request_count": len(decisions),
            "mandatory_completion_ratio": round(
                mandatory_completed / len(mandatory), 4
            ) if mandatory else 1.0,
            "achieved_value": achieved_value,
            "possible_value": possible_value,
            "value_ratio": round(achieved_value / possible_value, 4) if possible_value else 1.0,
            "downlink_windows": downlink_windows,
            **resources,
        }

    def _generate_environment(
        self, mission_config: dict[str, Any], duration_min: int
    ) -> dict[str, Any]:
        scenario = mission_config["scenario"]
        environment = mission_config["operations"]["environment"]
        planning_epoch_min = int(
            mission_config["long_horizon"].get("planning_epoch_min", 0)
        )
        cache_key = json.dumps(
            {
                "central_body": scenario["central_body"],
                "environment": environment,
                "duration_min": duration_min,
                "planning_epoch_min": planning_epoch_min,
            },
            sort_keys=True,
            ensure_ascii=True,
        )
        if cache_key in self._environment_cache:
            return self._environment_cache[cache_key]
        body = {**BODY_DEFAULTS[scenario["central_body"]], **environment.get("body", {})}
        orbit = environment["orbit"]
        radius_km = float(body["radius_km"]) + float(orbit["altitude_km"])
        period_min = (
            2.0 * 3.141592653589793
            * (radius_km**3 / float(body["mu_km3_s2"])) ** 0.5
            / 60.0
        )
        positions = [
            AnalyticalOrbitEnvironment._position_eci(
                radius_km,
                orbit,
                planning_epoch_min + minute,
                period_min,
            )
            for minute in range(duration_min)
        ]
        eclipse_mask = [
            AnalyticalOrbitEnvironment._in_cylindrical_shadow(
                position,
                environment.get("sun_direction_eci", [1.0, 0.0, 0.0]),
                float(body["radius_km"]),
            )
            for position in positions
        ]
        window_sets = {}
        for target in environment.get("surface_targets", []):
            mask = [
                AnalyticalOrbitEnvironment._surface_visible(
                    position,
                    planning_epoch_min + minute,
                    target,
                    body,
                )
                for minute, position in enumerate(positions)
            ]
            window_sets[target["id"]] = AnalyticalOrbitEnvironment._mask_to_windows(mask)
        for observer in environment.get("external_observers", []):
            mask = [
                AnalyticalOrbitEnvironment._external_visible(
                    position, observer["position_eci_km"], float(body["radius_km"])
                )
                for position in positions
            ]
            window_sets[observer["id"]] = AnalyticalOrbitEnvironment._mask_to_windows(mask)
        for runtime_source in environment.get("runtime_window_sources", []):
            windows = []
            for window in runtime_source.get("windows", []):
                start = max(0, int(window[0]) - planning_epoch_min)
                end = min(duration_min, int(window[1]) - planning_epoch_min)
                if end > start:
                    windows.append([start, end])
            window_sets[runtime_source["id"]] = windows
        result = {
            "model": "continuous_analytical_circular_two_body",
            "window_sets": window_sets,
            "eclipse_mask": eclipse_mask,
        }
        self._environment_cache[cache_key] = result
        return result

    @staticmethod
    def _apply_window_uncertainty(
        environment: dict[str, Any],
        config: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        if not config.get("enabled", False):
            return environment, {
                "enabled": False,
                "status": "not_requested",
                "verification_status": "pass",
                "note": "No window uncertainty margins were supplied by the task.",
            }
        start_delay = int(config.get("window_start_delay_min", 0))
        end_advance = int(config.get("window_end_advance_min", 0))
        eclipse_margin = int(config.get("eclipse_margin_min", 0))
        if min(start_delay, end_advance, eclipse_margin) < 0:
            raise ValueError("Robustness margins must be nonnegative")
        robust = copy.deepcopy(environment)
        nominal_counts = {
            source: len(windows)
            for source, windows in environment["window_sets"].items()
        }
        robust_windows = {}
        for source, windows in environment["window_sets"].items():
            retained = []
            for start, end in windows:
                robust_start = int(start) + start_delay
                robust_end = int(end) - end_advance
                if robust_end > robust_start:
                    retained.append([robust_start, robust_end])
            robust_windows[source] = retained
        robust["window_sets"] = robust_windows
        eclipse = list(environment["eclipse_mask"])
        if eclipse_margin > 0:
            expanded = list(eclipse)
            eclipse_indices = [
                index for index, in_eclipse in enumerate(eclipse) if in_eclipse
            ]
            for index in eclipse_indices:
                for minute in range(
                    max(0, index - eclipse_margin),
                    min(len(expanded), index + eclipse_margin + 1),
                ):
                    expanded[minute] = True
            robust["eclipse_mask"] = expanded
        robust["model"] = environment["model"] + "+bounded_window_uncertainty"
        robust_counts = {
            source: len(windows) for source, windows in robust_windows.items()
        }
        return robust, {
            "enabled": True,
            "status": "applied",
            "verification_status": "pass",
            "window_start_delay_min": start_delay,
            "window_end_advance_min": end_advance,
            "eclipse_margin_min": eclipse_margin,
            "nominal_window_counts": nominal_counts,
            "robust_window_counts": robust_counts,
            "removed_window_count": sum(nominal_counts.values())
            - sum(robust_counts.values()),
            "maturity": "bounded_analysis_assumption",
        }

    @staticmethod
    def _select_window(
        windows: list[list[int]],
        slots: list[str],
        earliest: int,
        deadline: int,
        duration: int,
    ) -> int | None:
        for window_start, window_end in windows:
            start_min = max(window_start, earliest)
            end_min = min(window_end, deadline)
            for start in range(start_min, end_min - duration + 1):
                if all(slots[index] == "sun_acquisition" for index in range(start, start + duration)):
                    return start
        return None

    @staticmethod
    def _simulate_resources(
        mission_config: dict[str, Any], slots: list[str], eclipse_mask: list[bool]
    ) -> dict[str, Any]:
        assumptions = mission_config["operations"]["assumptions"]
        power = mission_config["budgets"]["power"]
        definitions = mission_config["operations"]["schedule"]["mode_definitions"]
        capacity_wh = float(power["battery_capacity_wh"])
        energy_wh = capacity_wh * float(assumptions["initial_battery_soc_percent"]) / 100.0
        minimum_wh = energy_wh
        storage_gb = float(assumptions["initial_storage_gb"])
        maximum_storage_gb = storage_gb
        generated_gb = downlinked_gb = overflow_gb = unmet_wh = 0.0
        for minute, mode in enumerate(slots):
            mode_definition = definitions[mode]
            loads = mode_definition["active_loads"]
            load_w = sum(float(power[LOAD_KEYS[item]]) for item in loads if item in LOAD_KEYS)
            load_w += float(mode_definition.get("payload_power_w", 0.0))
            generation_w = 0.0 if eclipse_mask[minute] else float(power["solar_array_power_w"]) * float(assumptions["solar_generation_efficiency"])
            net_wh = (generation_w - load_w) / 60.0
            if net_wh >= 0:
                energy_wh = min(capacity_wh, energy_wh + net_wh * float(assumptions["battery_charge_efficiency"]))
            else:
                required = -net_wh / float(assumptions["battery_discharge_efficiency"])
                delivered = min(required, energy_wh)
                energy_wh -= delivered
                unmet_wh += required - delivered
            generated_rate_mbps = mode_definition.get("generated_data_rate_mbps")
            if generated_rate_mbps is not None or mode == "payload_imaging":
                generated = float(
                    generated_rate_mbps
                    if generated_rate_mbps is not None
                    else assumptions["payload_compressed_data_rate_mbps"]
                ) * 60.0 / 8.0 / 1000.0
                storage_gb += generated
                generated_gb += generated
            elif mode == "high_gain_downlink":
                possible = float(assumptions["downlink_effective_rate_mbps"]) * float(assumptions["protocol_efficiency"]) * 60.0 / 8.0 / 1000.0
                sent = min(possible, storage_gb)
                storage_gb -= sent
                downlinked_gb += sent
            if storage_gb > float(assumptions["storage_capacity_gb"]):
                overflow_gb += storage_gb - float(assumptions["storage_capacity_gb"])
                storage_gb = float(assumptions["storage_capacity_gb"])
            minimum_wh = min(minimum_wh, energy_wh)
            maximum_storage_gb = max(maximum_storage_gb, storage_gb)
        minimum_soc = minimum_wh / capacity_wh * 100.0
        return {
            "minimum_battery_soc_percent": round(minimum_soc, 3),
            "battery_soc_margin_percent": round(minimum_soc - float(assumptions["minimum_battery_soc_percent"]), 3),
            "ending_battery_soc_percent": round(energy_wh / capacity_wh * 100.0, 3),
            "unmet_load_wh": round(unmet_wh, 6),
            "generated_data_gb": round(generated_gb, 6),
            "downlinked_data_gb": round(downlinked_gb, 6),
            "ending_storage_gb": round(storage_gb, 6),
            "maximum_storage_gb": round(maximum_storage_gb, 6),
            "storage_margin_gb": round(float(assumptions["storage_capacity_gb"]) - maximum_storage_gb, 6),
            "data_backlog_growth_gb": round(max(0.0, storage_gb - float(assumptions["initial_storage_gb"])), 6),
            "overflow_gb": round(overflow_gb, 6),
        }
