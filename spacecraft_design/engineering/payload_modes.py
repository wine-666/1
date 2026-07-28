import copy
from typing import Any


class PayloadModeMatrixEvaluator:
    def synchronize(
        self,
        mission_config: dict[str, Any],
        performance: dict[str, Any],
    ) -> dict[str, Any]:
        payload_results = performance.get("payload_results", {})
        if len(payload_results) < 2:
            return {
                "agent": "PayloadModeMatrixAgent",
                "domain": "payload_operations_matrix",
                "status": "pass",
                "applicable": False,
                "reason": "single_primary_payload",
                "selected_config": copy.deepcopy(mission_config),
                "resolved_modes": {},
                "checks": [],
                "failed_checks": [],
            }

        synchronized = copy.deepcopy(mission_config)
        operations = synchronized["operations"]
        matrix = operations.get("payload_mode_matrix")
        if not isinstance(matrix, dict):
            raise ValueError(
                "Multiple primary payloads require operations.payload_mode_matrix"
            )
        definitions = matrix.get("modes", {})
        missing = [model for model in payload_results if model not in definitions]
        if missing:
            raise ValueError(f"Missing payload operation modes: {missing}")

        interfaces = performance.get("interface_closure", {})
        interface_evidence = interfaces.get("evidence_by_payload", {})
        total_payload_power_w = sum(
            float(result["required_payload_power_w"])
            for result in payload_results.values()
        )
        interface_loss_w = float(interfaces.get("interface_power_loss_w", 0.0))
        resolved_modes: dict[str, dict[str, Any]] = {}
        checks: list[dict[str, Any]] = []
        model_mode_names: dict[str, str] = {}

        for model, result in payload_results.items():
            definition = definitions[model]
            mode_name = str(definition["mode"])
            if mode_name in resolved_modes:
                raise ValueError(f"Duplicate payload operation mode: {mode_name}")
            model_mode_names[model] = mode_name
            payload_power_w = float(result["required_payload_power_w"])
            allocated_loss_w = (
                interface_loss_w * payload_power_w / total_payload_power_w
            )
            required_heat_w = float(
                result.get("required_payload_heat_w", payload_power_w)
            ) + allocated_loss_w
            resolved = {
                "mode": mode_name,
                "payload_models": [model],
                "performance_model": model,
                "attitude_target": definition["attitude_target"],
                "active_loads": list(definition.get("active_loads", [])),
                "payload_power_w": round(payload_power_w + allocated_loss_w, 6),
                "payload_heat_w": round(required_heat_w, 6),
                "generated_data_rate_mbps": round(
                    float(result["compressed_data_rate_mbps"]), 6
                ),
                "raw_data_rate_mbps": round(
                    float(result["raw_data_rate_mbps"]), 6
                ),
                "stability_gate": definition.get("stability_gate", model),
                "maturity": definition.get(
                    "maturity", matrix.get("maturity", "concept_assumption")
                ),
            }
            resolved_modes[mode_name] = resolved
            checks.extend(
                [
                    self._check(
                        f"{model}:positive_mode_power",
                        resolved["payload_power_w"] > 0.0,
                        resolved["payload_power_w"],
                        0.0,
                        "W",
                    ),
                    self._check(
                        f"{model}:interface_evidence_available",
                        model in interface_evidence,
                        model in interface_evidence,
                        True,
                        "boolean",
                    ),
                ]
            )

        for group_index, group in enumerate(
            matrix.get("simultaneous_groups", []), start=1
        ):
            models = list(group["payload_models"])
            unknown = [model for model in models if model not in payload_results]
            if unknown:
                raise ValueError(
                    f"Unknown payloads in operation mode group: {unknown}"
                )
            targets = {definitions[model]["attitude_target"] for model in models}
            shared_target = group.get("shared_attitude_target")
            attitude_compatible = len(targets) == 1 or bool(shared_target)
            interface_compatible = all(
                interface_evidence.get(model, {}).get(
                    "simultaneous_operation_allowed", False
                )
                for model in models
            )
            checks.extend(
                [
                    self._check(
                        f"simultaneous_group_{group_index}:attitude",
                        attitude_compatible,
                        sorted(targets),
                        "one shared target",
                        "attitude_targets",
                    ),
                    self._check(
                        f"simultaneous_group_{group_index}:interfaces",
                        interface_compatible,
                        interface_compatible,
                        True,
                        "boolean",
                    ),
                ]
            )
            if attitude_compatible and interface_compatible:
                mode_name = str(group["mode"])
                resolved_modes[mode_name] = {
                    "mode": mode_name,
                    "payload_models": models,
                    "performance_model": "multi_payload_simultaneous",
                    "attitude_target": shared_target or next(iter(targets)),
                    "active_loads": list(group.get("active_loads", [])),
                    "payload_power_w": round(
                        sum(
                            resolved_modes[model_mode_names[model]][
                                "payload_power_w"
                            ]
                            for model in models
                        ),
                        6,
                    ),
                    "payload_heat_w": round(
                        sum(
                            resolved_modes[model_mode_names[model]][
                                "payload_heat_w"
                            ]
                            for model in models
                        ),
                        6,
                    ),
                    "generated_data_rate_mbps": round(
                        sum(
                            resolved_modes[model_mode_names[model]][
                                "generated_data_rate_mbps"
                            ]
                            for model in models
                        ),
                        6,
                    ),
                    "raw_data_rate_mbps": round(
                        sum(
                            resolved_modes[model_mode_names[model]][
                                "raw_data_rate_mbps"
                            ]
                            for model in models
                        ),
                        6,
                    ),
                    "stability_gate": "simultaneous_payloads",
                    "maturity": group.get(
                        "maturity", matrix.get("maturity", "concept_assumption")
                    ),
                }

        schedule = operations["schedule"]
        schedule_definitions = schedule["mode_definitions"]
        for mode_name, resolved in resolved_modes.items():
            schedule_definitions[mode_name] = copy.deepcopy(resolved)
        matrix["resolved_modes"] = copy.deepcopy(resolved_modes)

        scheduled_modes = {
            source["mode"] for source in schedule.get("opportunity_sources", [])
        }
        for model, mode_name in model_mode_names.items():
            checks.append(
                self._check(
                    f"{model}:scheduled_opportunity",
                    mode_name in scheduled_modes,
                    mode_name in scheduled_modes,
                    True,
                    "boolean",
                )
            )

        failed_checks = [check for check in checks if check["status"] == "fail"]
        peak_mode_power_w = max(
            (mode["payload_power_w"] for mode in resolved_modes.values()),
            default=0.0,
        )
        return {
            "agent": "PayloadModeMatrixAgent",
            "domain": "payload_operations_matrix",
            "status": "pass" if not failed_checks else "fail",
            "applicable": True,
            "maturity": matrix.get("maturity", "concept_assumption"),
            "selected_config": synchronized,
            "resolved_modes": resolved_modes,
            "checks": checks,
            "failed_checks": failed_checks,
            "peak_payload_mode_power_w": round(peak_mode_power_w, 6),
            "model_mode_names": model_mode_names,
        }

    @staticmethod
    def _check(
        check_id: str,
        passed: bool,
        actual: Any,
        limit: Any,
        unit: str,
    ) -> dict[str, Any]:
        return {
            "check_id": check_id,
            "status": "pass" if passed else "fail",
            "actual": actual,
            "limit": limit,
            "unit": unit,
        }
