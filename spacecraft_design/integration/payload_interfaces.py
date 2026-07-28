import math
from typing import Any


class PayloadInterfaceEvaluator:
    def synchronize(
        self,
        mission_config: dict[str, Any],
        payload_results: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        models = list(payload_results)
        if len(models) < 2:
            return {
                "agent": "PayloadInterfaceAgent",
                "domain": "payload_bus_interfaces",
                "status": "pass",
                "applicable": False,
                "reason": "single_primary_payload",
                "checks": [],
                "failed_checks": [],
                "interface_mass_kg": 0.0,
                "interface_power_loss_w": 0.0,
                "evidence_by_payload": {},
            }

        budgets = mission_config.get("budgets", {})
        config = budgets.get("payload_interfaces")
        if not isinstance(config, dict):
            raise ValueError(
                "Multiple primary payloads require budgets.payload_interfaces"
            )
        interfaces = config.get("interfaces", {})
        missing = [model for model in models if model not in interfaces]
        if missing:
            raise ValueError(
                "Missing payload interface definitions for models: "
                f"{missing}"
            )

        dimensions_mm = mission_config.get("platform", {}).get(
            "derived_bus_dimensions_mm"
        )
        if not dimensions_mm or len(dimensions_mm) != 3:
            raise ValueError(
                "Payload interface closure requires derived bus dimensions"
            )

        bus_voltage_v = self._positive(config, "bus_voltage_v")
        current_density_a_mm2 = self._positive(
            config, "harness_design_current_density_a_mm2"
        )
        conductor_density_kg_m3 = self._positive(
            config, "conductor_density_kg_m3"
        )
        route_factor = self._positive(config, "harness_route_factor")
        minimum_mount_frequency_hz = self._positive(
            config, "minimum_mount_frequency_hz"
        )
        minimum_emc_margin_db = self._positive(
            config, "minimum_emc_margin_db"
        )
        mounting_decks = int(self._positive(config, "mounting_decks"))
        available_area_fraction = self._fraction(
            config, "available_area_fraction_per_deck"
        )
        available_mounting_area_m2 = (
            float(dimensions_mm[0])
            * float(dimensions_mm[1])
            * 1.0e-6
            * mounting_decks
            * available_area_fraction
        )

        checks: list[dict[str, Any]] = []
        evidence_by_payload: dict[str, dict[str, Any]] = {}
        total_footprint_m2 = 0.0
        total_interface_mass_kg = 0.0
        total_interface_loss_w = 0.0

        for model, payload_result in payload_results.items():
            interface = interfaces[model]
            footprint_mm = interface.get("footprint_mm")
            if not isinstance(footprint_mm, list) or len(footprint_mm) != 2:
                raise ValueError(
                    f"Invalid footprint_mm for payload interface: {model}"
                )
            footprint_m2 = (
                self._positive_value(footprint_mm[0], "footprint width")
                * self._positive_value(footprint_mm[1], "footprint depth")
                * 1.0e-6
            )
            payload_mass_kg = self._positive_value(
                payload_result["required_payload_mass_kg"],
                "required payload mass",
            )
            payload_power_w = self._positive_value(
                payload_result["required_payload_power_w"],
                "required payload power",
            )
            mounting_points = int(
                self._positive(interface, "mounting_points")
            )
            stiffness_per_point_n_m = self._positive(
                interface, "mount_stiffness_n_m_per_point"
            )
            mount_frequency_hz = (
                math.sqrt(
                    mounting_points
                    * stiffness_per_point_n_m
                    / payload_mass_kg
                )
                / (2.0 * math.pi)
            )

            feed_efficiency = self._fraction(
                interface, "power_feed_efficiency"
            )
            input_power_w = payload_power_w / feed_efficiency
            interface_loss_w = input_power_w - payload_power_w
            feed_current_a = input_power_w / bus_voltage_v
            conductor_area_mm2 = feed_current_a / current_density_a_mm2
            harness_length_m = self._positive(interface, "harness_length_m")
            harness_mass_kg = (
                conductor_area_mm2
                * 1.0e-6
                * harness_length_m
                * 2.0
                * route_factor
                * conductor_density_kg_m3
            )

            required_data_rate_mbps = self._positive_value(
                payload_result["raw_data_rate_mbps"],
                "raw payload data rate",
            )
            allocated_data_rate_mbps = self._positive(
                interface, "allocated_data_capacity_mbps"
            )
            emc_margin_db = float(interface["emc_margin_db"])

            payload_checks = [
                self._check(
                    f"{model}:mount_frequency",
                    mount_frequency_hz >= minimum_mount_frequency_hz,
                    mount_frequency_hz,
                    minimum_mount_frequency_hz,
                    "Hz",
                    "minimum",
                ),
                self._check(
                    f"{model}:data_channel_capacity",
                    allocated_data_rate_mbps >= required_data_rate_mbps,
                    allocated_data_rate_mbps,
                    required_data_rate_mbps,
                    "Mbps",
                    "minimum",
                ),
                self._check(
                    f"{model}:emc_margin",
                    emc_margin_db >= minimum_emc_margin_db,
                    emc_margin_db,
                    minimum_emc_margin_db,
                    "dB",
                    "minimum",
                ),
            ]
            checks.extend(payload_checks)
            total_footprint_m2 += footprint_m2
            total_interface_mass_kg += harness_mass_kg
            total_interface_loss_w += interface_loss_w
            evidence_by_payload[model] = {
                "maturity": interface.get(
                    "maturity", config.get("maturity", "concept_assumption")
                ),
                "configuration_path": (
                    f"budgets.payload_interfaces.interfaces.{model}"
                ),
                "payload_result_path": (
                    f"observation_performance.payload_results.{model}"
                ),
                "footprint_m2": round(footprint_m2, 9),
                "mount_frequency_hz": round(mount_frequency_hz, 6),
                "feed_current_a": round(feed_current_a, 6),
                "conductor_area_mm2": round(conductor_area_mm2, 6),
                "harness_mass_kg": round(harness_mass_kg, 6),
                "power_feed_loss_w": round(interface_loss_w, 6),
                "required_data_rate_mbps": round(
                    required_data_rate_mbps, 6
                ),
                "allocated_data_capacity_mbps": round(
                    allocated_data_rate_mbps, 6
                ),
                "emc_margin_db": round(emc_margin_db, 6),
                "simultaneous_operation_allowed": bool(
                    interface.get("simultaneous_operation_allowed", False)
                ),
                "checks": payload_checks,
            }

        checks.append(
            self._check(
                "portfolio:mounting_area",
                total_footprint_m2 <= available_mounting_area_m2,
                total_footprint_m2,
                available_mounting_area_m2,
                "m2",
                "maximum",
            )
        )
        scheduling_constraints = []
        for index, group in enumerate(
            config.get("required_simultaneous_groups", []), start=1
        ):
            unknown = [model for model in group if model not in interfaces]
            if unknown:
                raise ValueError(
                    f"Unknown payloads in simultaneous group: {unknown}"
                )
            incompatible = [
                model for model in group
                if not interfaces[model].get(
                    "simultaneous_operation_allowed", False
                )
                or float(interfaces[model]["emc_margin_db"])
                < minimum_emc_margin_db
            ]
            checks.append(
                self._check(
                    f"portfolio:simultaneous_group_{index}",
                    not incompatible,
                    incompatible,
                    [],
                    "payload_models",
                    "empty",
                )
            )
            if incompatible:
                scheduling_constraints.append(
                    {
                        "payload_models": list(group),
                        "constraint": "separate_operation_required",
                        "reason": "interface_or_emc_incompatibility",
                    }
                )

        failed_checks = [
            check for check in checks if check["status"] == "fail"
        ]
        return {
            "agent": "PayloadInterfaceAgent",
            "domain": "payload_bus_interfaces",
            "status": "pass" if not failed_checks else "fail",
            "applicable": True,
            "maturity": config.get("maturity", "concept_assumption"),
            "checks": checks,
            "failed_checks": failed_checks,
            "evidence_by_payload": evidence_by_payload,
            "available_mounting_area_m2": round(
                available_mounting_area_m2, 9
            ),
            "required_mounting_area_m2": round(total_footprint_m2, 9),
            "interface_mass_kg": round(total_interface_mass_kg, 6),
            "interface_power_loss_w": round(total_interface_loss_w, 6),
            "scheduling_constraints": scheduling_constraints,
        }

    @staticmethod
    def _positive(config: dict[str, Any], key: str) -> float:
        if key not in config:
            raise ValueError(f"Missing positive interface parameter: {key}")
        return PayloadInterfaceEvaluator._positive_value(config[key], key)

    @staticmethod
    def _positive_value(value: Any, name: str) -> float:
        number = float(value)
        if number <= 0.0:
            raise ValueError(f"Interface parameter must be positive: {name}")
        return number

    @staticmethod
    def _fraction(config: dict[str, Any], key: str) -> float:
        value = float(config[key])
        if not 0.0 < value <= 1.0:
            raise ValueError(f"Interface fraction must be in (0, 1]: {key}")
        return value

    @staticmethod
    def _check(
        check_id: str,
        passed: bool,
        actual: Any,
        limit: Any,
        unit: str,
        comparison: str,
    ) -> dict[str, Any]:
        return {
            "check_id": check_id,
            "status": "pass" if passed else "fail",
            "actual": (
                round(actual, 9) if isinstance(actual, float) else actual
            ),
            "limit": round(limit, 9) if isinstance(limit, float) else limit,
            "unit": unit,
            "comparison": comparison,
        }
