import copy
from typing import Any

from spacecraft_design.engineering.communications_capacity import CommunicationsCapacityEvaluator
from spacecraft_design.workflow.capability_routing import MissionCapabilityRouter
from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator
from spacecraft_design.integration.payload_interfaces import PayloadInterfaceEvaluator
from spacecraft_design.engineering.payload_modes import PayloadModeMatrixEvaluator
from spacecraft_design.engineering.physical_sizing import MassVolumeSizingEvaluator


class PayloadPortfolioEvaluator:
    def synchronize(
        self,
        mission_config: dict[str, Any],
        capability_route: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        route = capability_route or MissionCapabilityRouter().resolve(
            mission_config
        )
        models = list(route["performance_models"])
        if len(models) < 2:
            raise ValueError("Payload portfolio requires multiple performance models")

        synchronized = copy.deepcopy(mission_config)
        budgets = synchronized["budgets"]
        namespaces = budgets["payloads"]
        portfolio_config = budgets.get("payload_portfolio", {})
        primary_model = portfolio_config.get("primary_model", models[0])
        if primary_model not in models:
            raise ValueError(
                f"Payload portfolio primary model is not active: {primary_model}"
            )

        payload_results: dict[str, dict[str, Any]] = {}
        payload_mass_kg = 0.0
        payload_power_w = 0.0
        payload_heat_w = 0.0
        generated_data_rate_mbps = 0.0
        raw_data_rate_mbps = 0.0
        maximum_downlink_rate_mbps = float(
            synchronized["operations"]["assumptions"][
                "downlink_effective_rate_mbps"
            ]
        )
        shared_telecom = copy.deepcopy(budgets["telecom"])
        telecom_mass_kg = float(budgets["mass"]["subsystems_kg"]["telecom"])

        for model in models:
            payload_config = copy.deepcopy(namespaces[model])
            if model == primary_model:
                payload_config = copy.deepcopy(budgets["payload"])
            candidate = copy.deepcopy(synchronized)
            candidate["budgets"]["payload"] = payload_config
            if model == "optical_imaging":
                result = ObservationPerformanceEvaluator()._optical_performance(
                    candidate
                )
            elif model == "scalable_multibeam_communications":
                result = CommunicationsCapacityEvaluator().synchronize(candidate)
            else:
                raise ValueError(f"Unsupported payload portfolio model: {model}")

            selected = result["selected_config"]
            payload_mass_kg += float(result["required_payload_mass_kg"])
            payload_power_w += float(result["required_payload_power_w"])
            payload_heat_w += float(
                selected["budgets"]["thermal"]["payload_dissipation_w"]
            )
            generated_data_rate_mbps += float(
                result["compressed_data_rate_mbps"]
            )
            raw_data_rate_mbps += float(result["raw_data_rate_mbps"])
            maximum_downlink_rate_mbps = max(
                maximum_downlink_rate_mbps,
                float(
                    selected["operations"]["assumptions"][
                        "downlink_effective_rate_mbps"
                    ]
                ),
            )
            if model == "scalable_multibeam_communications":
                shared_telecom = copy.deepcopy(selected["budgets"]["telecom"])
                telecom_mass_kg = max(
                    telecom_mass_kg,
                    float(result["required_telecom_mass_kg"]),
                )
            payload_results[model] = {
                key: value for key, value in result.items()
                if key != "selected_config"
            }
            payload_results[model]["required_payload_heat_w"] = round(
                float(
                    selected["budgets"]["thermal"][
                        "payload_dissipation_w"
                    ]
                ),
                6,
            )

        budgets["mass"]["subsystems_kg"]["payload"] = round(
            payload_mass_kg, 6
        )
        budgets["power"]["payload_power_w"] = round(payload_power_w, 6)
        budgets["thermal"]["payload_dissipation_w"] = round(
            payload_heat_w, 6
        )
        if not synchronized.get("platform", {}).get(
            "derived_bus_dimensions_mm"
        ):
            synchronized, _ = MassVolumeSizingEvaluator().synchronize(
                synchronized
            )
            budgets = synchronized["budgets"]

        interface_closure = PayloadInterfaceEvaluator().synchronize(
            synchronized,
            payload_results,
        )
        payload_mass_kg += float(interface_closure["interface_mass_kg"])
        payload_power_w += float(interface_closure["interface_power_loss_w"])
        payload_heat_w += float(interface_closure["interface_power_loss_w"])
        mode_matrix_result = PayloadModeMatrixEvaluator().synchronize(
            synchronized,
            {
                "payload_results": payload_results,
                "interface_closure": interface_closure,
            },
        )
        synchronized = mode_matrix_result["selected_config"]
        budgets = synchronized["budgets"]
        mode_matrix_closure = {
            key: value for key, value in mode_matrix_result.items()
            if key != "selected_config"
        }

        budgets["telecom"] = shared_telecom
        budgets["mass"]["subsystems_kg"]["payload"] = round(
            payload_mass_kg, 6
        )
        budgets["mass"]["subsystems_kg"]["telecom"] = round(
            telecom_mass_kg, 6
        )
        budgets["power"]["payload_power_w"] = round(payload_power_w, 6)
        budgets["thermal"]["payload_dissipation_w"] = round(
            payload_heat_w, 6
        )
        platform_hot_case_internal_power_w = float(
            portfolio_config.get(
                "platform_hot_case_internal_power_w",
                budgets["payload"].get(
                    "platform_hot_case_internal_power_w", 0.0
                ),
            )
        )
        budgets["thermal"]["hot_case_internal_power_w"] = round(
            platform_hot_case_internal_power_w + payload_heat_w,
            6,
        )
        allowable_heat_flux_w_m2 = float(
            portfolio_config.get("allowable_radiator_heat_flux_w_m2", 250.0)
        )
        budgets["thermal"]["radiating_area_m2"] = round(
            max(
                float(budgets["thermal"]["radiating_area_m2"]),
                payload_heat_w / allowable_heat_flux_w_m2,
            ),
            6,
        )

        telecom_bus_power_w = (
            float(shared_telecom["transmit_power_w"])
            / float(shared_telecom["power_amplifier_efficiency"])
            + float(shared_telecom["electronics_power_w"])
        )
        power = budgets["power"]
        static_power_w = (
            payload_power_w
            + float(power["bus_power_w"])
            + telecom_bus_power_w
            + float(power["adcs_power_w"])
            + float(power["thermal_power_w"])
            + float(power.get("propulsion_power_w", 0.0))
        )
        solar_array_design_factor = float(
            portfolio_config.get("solar_array_design_factor", 1.25)
        )
        power["solar_array_power_w"] = round(
            max(
                float(power["solar_array_power_w"]),
                static_power_w * solar_array_design_factor,
            ),
            6,
        )

        assumptions = synchronized["operations"]["assumptions"]
        assumptions["payload_compressed_data_rate_mbps"] = round(
            generated_data_rate_mbps, 6
        )
        assumptions["downlink_effective_rate_mbps"] = round(
            maximum_downlink_rate_mbps, 6
        )

        all_checks = [
            *interface_closure["checks"],
            *mode_matrix_closure["checks"],
        ]
        failed_checks = [
            *interface_closure["failed_checks"],
            *mode_matrix_closure["failed_checks"],
        ]
        for model, result in payload_results.items():
            for check in result.get("checks", []):
                item = {**check, "payload_model": model}
                item["check_id"] = f"{model}:{check['check_id']}"
                all_checks.append(item)
                if item["status"] == "fail":
                    failed_checks.append(item)

        primary = payload_results[primary_model]
        combined = {
            key: value for key, value in primary.items()
            if key not in {
                "agent",
                "domain",
                "status",
                "checks",
                "failed_checks",
                "required_payload_mass_kg",
                "required_payload_power_w",
                "required_payload_heat_w",
                "compressed_data_rate_mbps",
                "raw_data_rate_mbps",
            }
        }
        return {
            "agent": "PayloadPortfolioAgent",
            "domain": "multi_payload_portfolio",
            "status": "pass" if not failed_checks else "fail",
            "selected_config": synchronized,
            "performance_models": models,
            "primary_model": primary_model,
            "payload_results": payload_results,
            "interface_closure": interface_closure,
            "mode_matrix_closure": mode_matrix_closure,
            "checks": all_checks,
            "failed_checks": failed_checks,
            "required_payload_mass_kg": round(payload_mass_kg, 6),
            "required_payload_power_w": round(payload_power_w, 6),
            "required_payload_heat_w": round(payload_heat_w, 6),
            "compressed_data_rate_mbps": round(
                generated_data_rate_mbps, 6
            ),
            "raw_data_rate_mbps": round(raw_data_rate_mbps, 6),
            **combined,
        }
