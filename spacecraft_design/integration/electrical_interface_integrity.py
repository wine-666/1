import copy
import math
import re
from typing import Any

from spacecraft_design.integration.product_interface_budget import set_nested


class ElectricalInterfaceIntegrityEvaluator:
    def evaluate(
        self,
        mission_config: dict[str, Any],
        promotion: dict[str, Any],
        routing: dict[str, Any],
    ) -> dict[str, Any]:
        contract = mission_config.get("product_evidence")
        if not contract:
            return self._result(
                mission_config,
                status="not_applicable",
                gate="not_applicable",
                reason="mission_declares_no_product_evidence_contract",
            )
        items = [
            item
            for item in contract.get("items", [])
            if item.get("electrical_interface_integrity")
        ]
        if not items:
            return self._result(
                mission_config,
                status="not_applicable",
                gate="not_applicable",
                reason="product_contract_declares_no_electrical_integrity_rules",
            )
        if routing.get("status") != "applied":
            return self._result(
                mission_config,
                status="hold",
                gate="pass_with_gaps",
                reason="cross_domain_routes_not_committed",
            )
        approved = {
            (patch["evidence_id"], patch["attribute"]): patch
            for patch in promotion.get("approved_patches", [])
        }
        power_routes = {item["route_id"]: item for item in routing.get("electrical_routes", [])}
        data_routes = {item["route_id"]: item for item in routing.get("data_routes", [])}
        power_interfaces = []
        data_interfaces = []
        findings = []
        for item in items:
            evidence_id = item["evidence_id"]
            rules = item["electrical_interface_integrity"]
            for rule in rules.get("power_routes", []):
                result = self._power_interface(
                    evidence_id, rule, approved, power_routes.get(rule.get("route_id"))
                )
                self._collect(result, power_interfaces, findings)
            for rule in rules.get("data_routes", []):
                result = self._data_interface(
                    evidence_id, rule, approved, data_routes.get(rule.get("route_id"))
                )
                self._collect(result, data_interfaces, findings)
        if findings:
            return {
                **self._result(
                    mission_config,
                    status="rejected",
                    gate="blocked",
                    reason="electrical_interface_integrity_transaction_failed",
                ),
                "power_interfaces": power_interfaces,
                "data_interfaces": data_interfaces,
                "findings": findings,
                "transaction_status": "rolled_back",
            }
        total_connector_loss_w = sum(
            float(item["connector_loss_w"]) for item in power_interfaces
        )
        total_wire_loss_w = sum(float(item["wire_loss_w"]) for item in power_interfaces)
        total_loss_w = total_connector_loss_w + total_wire_loss_w
        original_bus_power_w = float(mission_config["budgets"]["power"]["bus_power_w"])
        candidate = copy.deepcopy(mission_config)
        payload = {
            "power_interfaces": power_interfaces,
            "data_interfaces": data_interfaces,
            "connector_loss_w": round(total_connector_loss_w, 9),
            "wire_loss_w": round(total_wire_loss_w, 9),
            "electrical_distribution_loss_w": round(total_loss_w, 9),
            "original_bus_power_w": original_bus_power_w,
            "adjusted_bus_power_w": round(original_bus_power_w + total_loss_w, 9),
        }
        set_nested(candidate, "electrical_interface_integrity", payload)
        set_nested(
            candidate,
            "budgets.power.bus_power_w",
            payload["adjusted_bus_power_w"],
        )
        return {
            **self._result(
                candidate,
                status="applied",
                gate="pass",
                reason="connector_ampacity_return_path_and_signal_integrity_closed",
            ),
            **payload,
            "findings": [],
            "transaction_status": "committed_pending_thermal_energy_and_cad_verification",
        }

    def _power_interface(
        self,
        evidence_id: str,
        rule: dict[str, Any],
        approved: dict[tuple[str, str], dict[str, Any]],
        route: dict[str, Any] | None,
    ) -> dict[str, Any]:
        try:
            if route is None:
                raise ValueError("power route is missing")
            available_pins = self._positive_integer_patch(
                approved, evidence_id, rule["connector_pin_count_attribute"]
            )
            maximum_current_per_pin = self._positive_patch(
                approved, evidence_id, rule["maximum_current_per_pin_attribute"]
            )
            contact_resistance_ohm = (
                self._positive_patch(
                    approved, evidence_id, rule["contact_resistance_mohm_attribute"]
                )
                / 1000.0
            )
            reference_temperature_c = self._finite_patch(
                approved, evidence_id, rule["current_rating_reference_temperature_c_attribute"]
            )
            derating_percent_per_c = self._positive_patch(
                approved, evidence_id, rule["current_derating_percent_per_c_attribute"]
            )
            contact_resistance_temperature_coefficient = self._positive_patch(
                approved,
                evidence_id,
                rule["contact_resistance_temperature_coefficient_per_c_attribute"],
            )
            conductor_resistance_temperature_coefficient = self._positive_patch(
                approved,
                evidence_id,
                rule["conductor_resistance_temperature_coefficient_per_c_attribute"],
            )
            bonding_resistance_mohm = self._positive_patch(
                approved, evidence_id, rule["bonding_resistance_mohm_attribute"]
            )
            operating_temperature_c = self._finite(
                rule, "connector_operating_temperature_c"
            )
            conductor_reference_temperature_c = self._finite(
                rule, "conductor_resistance_reference_temperature_c"
            )
            minimum_net_conductor_area_mm2 = self._positive(
                rule, "minimum_net_conductor_area_mm2"
            )
            maximum_bonding_resistance_mohm = self._positive(
                rule, "maximum_bonding_resistance_mohm"
            )
            supply_pins = self._positive_integer(rule, "allocated_supply_pins")
            return_pins = self._positive_integer(rule, "allocated_return_pins")
            spare_pins = self._nonnegative_integer(rule, "allocated_spare_pins")
            maximum_drop_percent = self._positive(
                rule, "maximum_connector_voltage_drop_percent"
            )
            minimum_return_ratio = self._positive(rule, "minimum_return_pin_ratio")
            grounding_topology = rule.get("grounding_topology")
            required_grounding_topology = rule.get("required_grounding_topology")
            if grounding_topology not in {"dedicated_return", "chassis_return", "hybrid"}:
                raise ValueError("unsupported power grounding topology")
            self._require_sources(rule)
            pin_map, netlist = self._pin_map_and_netlist(
                rule,
                available_pins,
                {
                    "supply": supply_pins,
                    "return": return_pins,
                    "spare": spare_pins,
                },
                route["route_id"],
            )
            current_a = float(route["current_a"])
            route_voltage_v = float(route["voltage_v"])
            temperature_rise_c = max(
                0.0, operating_temperature_c - reference_temperature_c
            )
            derating_factor = 1.0 - temperature_rise_c * derating_percent_per_c / 100.0
            derated_current_per_pin = maximum_current_per_pin * max(0.0, derating_factor)
            current_capacity_a = min(supply_pins, return_pins) * derated_current_per_pin
            contact_temperature_factor = 1.0 + temperature_rise_c * (
                contact_resistance_temperature_coefficient
            )
            hot_contact_resistance_ohm = (
                contact_resistance_ohm * contact_temperature_factor
            )
            circuit_resistance = int(route["connector_count"]) * hot_contact_resistance_ohm * (
                1.0 / supply_pins + 1.0 / return_pins
            )
            voltage_drop_v = current_a * circuit_resistance
            voltage_drop_percent = 100.0 * voltage_drop_v / route_voltage_v
            connector_loss_w = current_a**2 * circuit_resistance
            conductor_temperature_rise_c = max(
                0.0, operating_temperature_c - conductor_reference_temperature_c
            )
            conductor_temperature_factor = 1.0 + conductor_temperature_rise_c * (
                conductor_resistance_temperature_coefficient
            )
            reference_wire_loop_resistance = self._positive_route(
                route, "resistance_ohm"
            )
            hot_wire_loop_resistance = (
                reference_wire_loop_resistance * conductor_temperature_factor
            )
            wire_loss_w = current_a**2 * hot_wire_loop_resistance
            selected_conductor_area_mm2 = self._positive_route(
                route, "selected_conductor_area_mm2"
            )
            current_by_role = {
                "supply": current_a / supply_pins,
                "return": current_a / return_pins,
                "spare": 0.0,
            }
            count_by_role = {
                "supply": supply_pins,
                "return": return_pins,
                "spare": spare_pins,
            }
            for net in netlist:
                role = net["role"]
                role_count = count_by_role[role]
                if role in {"supply", "return"}:
                    conductor_area_mm2 = selected_conductor_area_mm2 / role_count
                    reference_resistance_ohm = (
                        reference_wire_loop_resistance * role_count / 2.0
                    )
                else:
                    conductor_area_mm2 = minimum_net_conductor_area_mm2
                    reference_resistance_ohm = (
                        reference_wire_loop_resistance
                        * selected_conductor_area_mm2
                        / (2.0 * conductor_area_mm2)
                    )
                hot_resistance_ohm = (
                    reference_resistance_ohm * conductor_temperature_factor
                )
                net_current_a = current_by_role[role]
                net.update(
                    {
                        "current_a": round(net_current_a, 9),
                        "conductor_area_mm2": round(conductor_area_mm2, 9),
                        "reference_resistance_ohm": round(
                            reference_resistance_ohm, 12
                        ),
                        "hot_resistance_ohm": round(hot_resistance_ohm, 12),
                        "wire_loss_w": round(
                            net_current_a**2 * hot_resistance_ohm, 9
                        ),
                    }
                )
            return_ratio = return_pins / supply_pins
            pins_used = supply_pins + return_pins + spare_pins
            passed = (
                pins_used <= available_pins
                and current_capacity_a + 1.0e-12 >= current_a
                and voltage_drop_percent <= maximum_drop_percent + 1.0e-12
                and return_ratio + 1.0e-12 >= minimum_return_ratio
                and grounding_topology == required_grounding_topology
                and all(
                    net["conductor_area_mm2"] + 1.0e-12
                    >= minimum_net_conductor_area_mm2
                    for net in netlist
                )
                and bonding_resistance_mohm
                <= maximum_bonding_resistance_mohm + 1.0e-12
            )
            result = {
                "interface": "power_connector",
                "evidence_id": evidence_id,
                "route_id": route["route_id"],
                "available_pin_count": available_pins,
                "used_pin_count": pins_used,
                "allocated_supply_pins": supply_pins,
                "allocated_return_pins": return_pins,
                "allocated_spare_pins": spare_pins,
                "pin_map": pin_map,
                "netlist": netlist,
                "current_a": round(current_a, 9),
                "rated_current_per_pin_a": round(maximum_current_per_pin, 9),
                "derated_current_per_pin_a": round(derated_current_per_pin, 9),
                "current_rating_reference_temperature_c": reference_temperature_c,
                "connector_operating_temperature_c": operating_temperature_c,
                "current_derating_percent_per_c": derating_percent_per_c,
                "current_derating_factor": round(max(0.0, derating_factor), 9),
                "current_capacity_a": round(current_capacity_a, 9),
                "contact_resistance_mohm": round(contact_resistance_ohm * 1000.0, 9),
                "hot_contact_resistance_mohm": round(
                    hot_contact_resistance_ohm * 1000.0, 9
                ),
                "contact_resistance_temperature_coefficient_per_c": (
                    contact_resistance_temperature_coefficient
                ),
                "connector_circuit_resistance_ohm": round(circuit_resistance, 12),
                "connector_voltage_drop_v": round(voltage_drop_v, 9),
                "connector_voltage_drop_percent": round(voltage_drop_percent, 9),
                "maximum_connector_voltage_drop_percent": maximum_drop_percent,
                "connector_loss_w": round(connector_loss_w, 9),
                "reference_wire_loop_resistance_ohm": round(
                    reference_wire_loop_resistance, 12
                ),
                "hot_wire_loop_resistance_ohm": round(
                    hot_wire_loop_resistance, 12
                ),
                "conductor_resistance_reference_temperature_c": (
                    conductor_reference_temperature_c
                ),
                "conductor_resistance_temperature_coefficient_per_c": (
                    conductor_resistance_temperature_coefficient
                ),
                "minimum_net_conductor_area_mm2": minimum_net_conductor_area_mm2,
                "wire_loss_w": round(wire_loss_w, 9),
                "return_pin_ratio": round(return_ratio, 6),
                "minimum_return_pin_ratio": minimum_return_ratio,
                "grounding_topology": grounding_topology,
                "required_grounding_topology": required_grounding_topology,
                "bonding_resistance_mohm": bonding_resistance_mohm,
                "maximum_bonding_resistance_mohm": maximum_bonding_resistance_mohm,
                "source_ids": self._source_ids(
                    approved,
                    evidence_id,
                    [
                        rule["connector_pin_count_attribute"],
                        rule["maximum_current_per_pin_attribute"],
                        rule["contact_resistance_mohm_attribute"],
                        rule["current_rating_reference_temperature_c_attribute"],
                        rule["current_derating_percent_per_c_attribute"],
                        rule[
                            "contact_resistance_temperature_coefficient_per_c_attribute"
                        ],
                        rule[
                            "conductor_resistance_temperature_coefficient_per_c_attribute"
                        ],
                        rule["bonding_resistance_mohm_attribute"],
                    ],
                    rule,
                ),
                "status": "pass" if passed else "fail",
            }
            if not passed:
                result["finding"] = "connector_pin_ampacity_drop_or_return_path_gate_failed"
            return result
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
            return self._invalid("power_connector", evidence_id, rule.get("route_id"), str(exc))

    def _data_interface(
        self,
        evidence_id: str,
        rule: dict[str, Any],
        approved: dict[tuple[str, str], dict[str, Any]],
        route: dict[str, Any] | None,
    ) -> dict[str, Any]:
        try:
            if route is None:
                raise ValueError("data route is missing")
            available_pins = self._positive_integer_patch(
                approved, evidence_id, rule["connector_pin_count_attribute"]
            )
            measured_impedance = self._positive_patch(
                approved, evidence_id, rule["differential_impedance_attribute"]
            )
            shielding_effectiveness = self._positive_patch(
                approved, evidence_id, rule["shielding_effectiveness_attribute"]
            )
            bonding_resistance_mohm = self._positive_patch(
                approved, evidence_id, rule["bonding_resistance_mohm_attribute"]
            )
            signal_pins = self._positive_integer(rule, "allocated_signal_pins")
            return_pins = self._positive_integer(rule, "allocated_return_pins")
            shield_pins = self._positive_integer(rule, "allocated_shield_pins")
            target_impedance = self._positive(rule, "target_differential_impedance_ohm")
            tolerance = self._positive(rule, "impedance_tolerance_percent")
            minimum_shielding = self._positive(rule, "minimum_shielding_effectiveness_db")
            minimum_return_ratio = self._positive(rule, "minimum_return_pin_ratio")
            maximum_bonding_resistance_mohm = self._positive(
                rule, "maximum_bonding_resistance_mohm"
            )
            termination = rule.get("shield_termination")
            required_termination = rule.get("required_shield_termination")
            grounding_topology = rule.get("grounding_topology")
            required_grounding_topology = rule.get("required_grounding_topology")
            shield_bonding_topology = rule.get("shield_bonding_topology")
            required_shield_bonding_topology = rule.get(
                "required_shield_bonding_topology"
            )
            if termination not in {"both_ends", "single_point"}:
                raise ValueError("unsupported shield termination")
            if grounding_topology not in {
                "dedicated_signal_return",
                "chassis_signal_return",
            }:
                raise ValueError("unsupported data grounding topology")
            if shield_bonding_topology not in {
                "connector_shell_to_chassis",
                "isolated_shield",
            }:
                raise ValueError("unsupported shield bonding topology")
            self._require_sources(rule)
            required_signal_pins = 2 * int(route["lane_count"])
            pin_map, netlist = self._pin_map_and_netlist(
                rule,
                available_pins,
                {
                    "signal": signal_pins,
                    "return": return_pins,
                    "shield": shield_pins,
                },
                route["route_id"],
            )
            pins_used = signal_pins + return_pins + shield_pins
            impedance_error_percent = (
                100.0 * abs(measured_impedance - target_impedance) / target_impedance
            )
            return_ratio = return_pins / signal_pins
            passed = (
                pins_used <= available_pins
                and signal_pins >= required_signal_pins
                and return_ratio + 1.0e-12 >= minimum_return_ratio
                and impedance_error_percent <= tolerance + 1.0e-12
                and shielding_effectiveness + 1.0e-12 >= minimum_shielding
                and termination == required_termination
                and grounding_topology == required_grounding_topology
                and shield_bonding_topology == required_shield_bonding_topology
                and bonding_resistance_mohm
                <= maximum_bonding_resistance_mohm + 1.0e-12
            )
            result = {
                "interface": "data_connector",
                "evidence_id": evidence_id,
                "route_id": route["route_id"],
                "available_pin_count": available_pins,
                "used_pin_count": pins_used,
                "allocated_signal_pins": signal_pins,
                "required_signal_pins": required_signal_pins,
                "allocated_return_pins": return_pins,
                "allocated_shield_pins": shield_pins,
                "pin_map": pin_map,
                "netlist": netlist,
                "return_pin_ratio": round(return_ratio, 6),
                "minimum_return_pin_ratio": minimum_return_ratio,
                "measured_differential_impedance_ohm": measured_impedance,
                "target_differential_impedance_ohm": target_impedance,
                "impedance_error_percent": round(impedance_error_percent, 9),
                "impedance_tolerance_percent": tolerance,
                "shielding_effectiveness_db": shielding_effectiveness,
                "minimum_shielding_effectiveness_db": minimum_shielding,
                "shield_termination": termination,
                "required_shield_termination": required_termination,
                "grounding_topology": grounding_topology,
                "required_grounding_topology": required_grounding_topology,
                "shield_bonding_topology": shield_bonding_topology,
                "required_shield_bonding_topology": required_shield_bonding_topology,
                "bonding_resistance_mohm": bonding_resistance_mohm,
                "maximum_bonding_resistance_mohm": maximum_bonding_resistance_mohm,
                "source_ids": self._source_ids(
                    approved,
                    evidence_id,
                    [
                        rule["connector_pin_count_attribute"],
                        rule["differential_impedance_attribute"],
                        rule["shielding_effectiveness_attribute"],
                        rule["bonding_resistance_mohm_attribute"],
                    ],
                    rule,
                ),
                "status": "pass" if passed else "fail",
            }
            if not passed:
                result["finding"] = "data_pin_return_impedance_or_shield_gate_failed"
            return result
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
            return self._invalid("data_connector", evidence_id, rule.get("route_id"), str(exc))

    @staticmethod
    def _collect(result: dict[str, Any], accepted: list[dict[str, Any]], findings: list[dict[str, Any]]) -> None:
        accepted.append(result)
        if result["status"] != "pass":
            findings.append(
                {
                    "type": result.get("finding", "electrical_integrity_gate_failed"),
                    "interface": result["interface"],
                    "evidence_id": result["evidence_id"],
                    "route_id": result.get("route_id"),
                }
            )

    @staticmethod
    def _positive_patch(approved: dict[tuple[str, str], dict[str, Any]], evidence_id: str, attribute: str) -> float:
        patch = approved.get((evidence_id, attribute))
        if patch is None:
            raise ValueError(f"missing approved attribute: {attribute}")
        value = patch.get("value")
        if not isinstance(value, (int, float)) or not math.isfinite(float(value)) or value <= 0:
            raise ValueError(f"invalid positive attribute: {attribute}")
        return float(value)

    @staticmethod
    def _finite_patch(
        approved: dict[tuple[str, str], dict[str, Any]],
        evidence_id: str,
        attribute: str,
    ) -> float:
        patch = approved.get((evidence_id, attribute))
        if patch is None:
            raise ValueError(f"missing approved attribute: {attribute}")
        value = patch.get("value")
        if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            raise ValueError(f"invalid finite attribute: {attribute}")
        return float(value)

    @classmethod
    def _positive_integer_patch(cls, approved: dict[tuple[str, str], dict[str, Any]], evidence_id: str, attribute: str) -> int:
        value = cls._positive_patch(approved, evidence_id, attribute)
        if not value.is_integer():
            raise ValueError(f"attribute must be an integer: {attribute}")
        return int(value)

    @staticmethod
    def _positive(payload: dict[str, Any], key: str) -> float:
        value = payload.get(key)
        if not isinstance(value, (int, float)) or not math.isfinite(float(value)) or value <= 0:
            raise ValueError(f"invalid positive value: {key}")
        return float(value)

    @staticmethod
    def _finite(payload: dict[str, Any], key: str) -> float:
        value = payload.get(key)
        if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            raise ValueError(f"invalid finite value: {key}")
        return float(value)

    @staticmethod
    def _positive_route(route: dict[str, Any], key: str) -> float:
        value = route.get(key)
        if (
            not isinstance(value, (int, float))
            or not math.isfinite(float(value))
            or value <= 0
        ):
            raise ValueError(f"invalid positive route value: {key}")
        return float(value)

    @staticmethod
    def _pin_map_and_netlist(
        rule: dict[str, Any],
        available_pin_count: int,
        groups: dict[str, int],
        route_id: str,
    ) -> tuple[dict[str, dict[str, list[str]]], list[dict[str, Any]]]:
        pin_map = rule.get("pin_map")
        if not isinstance(pin_map, dict):
            raise ValueError("explicit endpoint pin map is required")
        normalized: dict[str, dict[str, list[str]]] = {}
        for endpoint in ("source", "destination"):
            endpoint_map = pin_map.get(endpoint)
            if not isinstance(endpoint_map, dict):
                raise ValueError(f"missing {endpoint} endpoint pin map")
            normalized[endpoint] = {}
            endpoint_pins: list[str] = []
            for role, expected_count in groups.items():
                pins = endpoint_map.get(role)
                if not isinstance(pins, list) or len(pins) != expected_count:
                    raise ValueError(f"{endpoint} {role} pin count does not match allocation")
                if not all(isinstance(pin, str) for pin in pins):
                    raise ValueError(f"{endpoint} {role} pin identifiers must be strings")
                for pin in pins:
                    match = re.fullmatch(r"P([1-9][0-9]*)", pin)
                    if match is None or int(match.group(1)) > available_pin_count:
                        raise ValueError(f"invalid or unavailable connector pin: {pin}")
                normalized[endpoint][role] = list(pins)
                endpoint_pins.extend(pins)
            if len(endpoint_pins) != len(set(endpoint_pins)):
                raise ValueError(f"duplicate pin assignment at {endpoint} endpoint")
        netlist = []
        for role, count in groups.items():
            for index in range(count):
                netlist.append(
                    {
                        "net_id": f"{route_id}:{role}:{index + 1}",
                        "role": role,
                        "source_pin": normalized["source"][role][index],
                        "destination_pin": normalized["destination"][role][index],
                    }
                )
        return normalized, netlist

    @classmethod
    def _positive_integer(cls, payload: dict[str, Any], key: str) -> int:
        value = cls._positive(payload, key)
        if not value.is_integer():
            raise ValueError(f"value must be an integer: {key}")
        return int(value)

    @staticmethod
    def _nonnegative_integer(payload: dict[str, Any], key: str) -> int:
        value = payload.get(key)
        if not isinstance(value, int) or value < 0:
            raise ValueError(f"invalid nonnegative integer: {key}")
        return value

    @staticmethod
    def _require_sources(rule: dict[str, Any]) -> None:
        sources = rule.get("assumption_source_ids")
        if not isinstance(sources, list) or not sources or not all(
            isinstance(source, str) and source.strip() for source in sources
        ):
            raise ValueError("electrical integrity assumptions require source identifiers")

    @staticmethod
    def _source_ids(
        approved: dict[tuple[str, str], dict[str, Any]],
        evidence_id: str,
        attributes: list[str],
        rule: dict[str, Any],
    ) -> list[str]:
        return list(
            dict.fromkeys(
                [approved[(evidence_id, attribute)]["source_id"] for attribute in attributes]
                + list(rule["assumption_source_ids"])
            )
        )

    @staticmethod
    def _invalid(interface: str, evidence_id: str, route_id: Any, finding: str) -> dict[str, Any]:
        return {
            "interface": interface,
            "evidence_id": evidence_id,
            "route_id": route_id,
            "status": "fail",
            "finding": finding,
        }

    @staticmethod
    def _result(
        selected_config: dict[str, Any], *, status: str, gate: str, reason: str
    ) -> dict[str, Any]:
        return {
            "agent": "ElectricalInterfaceIntegrityAgent",
            "status": status,
            "release_gate_status": gate,
            "reason": reason,
            "transaction_status": "noop",
            "power_interfaces": [],
            "data_interfaces": [],
            "connector_loss_w": 0.0,
            "wire_loss_w": 0.0,
            "electrical_distribution_loss_w": 0.0,
            "findings": [],
            "selected_config": copy.deepcopy(selected_config),
            "policy": (
                "Connector pins, contact resistance, current capacity, return paths, "
                "temperature-dependent wire and contact resistance, endpoint netlists, "
                "ground bonding, impedance, shielding, and distribution dissipation must "
                "close atomically."
            ),
        }
