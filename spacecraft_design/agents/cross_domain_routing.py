import copy
import math
from typing import Any

from spacecraft_design.integration.product_interface_budget import set_nested


class CrossDomainRoutingEvaluator:
    COPPER_RESISTIVITY_OHM_M = 1.724e-8
    COPPER_DENSITY_KG_M3 = 8960.0

    def allocate(
        self,
        mission_config: dict[str, Any],
        promotion: dict[str, Any],
        installed_interfaces: dict[str, Any],
    ) -> dict[str, Any]:
        contract = mission_config.get("product_evidence")
        if not contract:
            return self._result(
                mission_config,
                status="not_applicable",
                gate="not_applicable",
                reason="mission_declares_no_product_evidence_contract",
            )
        routed_items = [
            item for item in contract.get("items", []) if item.get("routing_integration")
        ]
        if not routed_items:
            return self._result(
                mission_config,
                status="not_applicable",
                gate="not_applicable",
                reason="product_contract_declares_no_routing_integration",
            )
        interfaces = {
            item["evidence_id"]: item
            for item in installed_interfaces.get("interfaces", [])
            if item.get("status") == "pass"
        }
        if not interfaces:
            return self._result(
                mission_config,
                status="hold",
                gate="pass_with_gaps",
                reason="no_verified_product_installed_interfaces",
            )
        approved = {
            (patch["evidence_id"], patch["attribute"]): patch
            for patch in promotion.get("approved_patches", [])
        }
        electrical_routes = []
        data_routes = []
        propellant_routes = []
        thermal_contacts = []
        findings = []
        for item in routed_items:
            evidence_id = item["evidence_id"]
            interface = interfaces.get(evidence_id)
            if interface is None:
                findings.append(
                    {"type": "missing_installed_interface", "evidence_id": evidence_id}
                )
                continue
            rule = item["routing_integration"]
            if rule.get("electrical"):
                result = self._electrical_route(
                    evidence_id, rule["electrical"], approved, interface
                )
                self._collect(result, electrical_routes, findings)
            if rule.get("data"):
                result = self._data_route(
                    evidence_id, rule["data"], approved, interface
                )
                self._collect(result, data_routes, findings)
            if rule.get("propellant"):
                result = self._propellant_route(
                    evidence_id, rule["propellant"], approved, interface
                )
                self._collect(result, propellant_routes, findings)
            if rule.get("thermal"):
                result = self._thermal_contact(
                    evidence_id, rule["thermal"], approved, interface
                )
                self._collect(result, thermal_contacts, findings)
        if findings:
            return {
                **self._result(
                    mission_config,
                    status="rejected",
                    gate="blocked",
                    reason="cross_domain_routing_transaction_failed",
                ),
                "electrical_routes": electrical_routes,
                "data_routes": data_routes,
                "propellant_routes": propellant_routes,
                "thermal_contacts": thermal_contacts,
                "findings": findings,
                "transaction_status": "rolled_back",
            }
        candidate = copy.deepcopy(mission_config)
        payload = {
            "electrical_routes": electrical_routes,
            "data_routes": data_routes,
            "propellant_routes": propellant_routes,
            "thermal_contacts": thermal_contacts,
        }
        set_nested(candidate, "cross_domain_routing", payload)
        conductance: dict[str, float] = {}
        for contact in thermal_contacts:
            edge = f"{contact['source_node']}_{contact['sink_node']}"
            conductance[edge] = conductance.get(edge, 0.0) + float(
                contact["contact_conductance_w_k"]
            )
        set_nested(
            candidate,
            "budgets.thermal.product_contact_conductance_w_k",
            {key: round(value, 9) for key, value in conductance.items()},
        )
        return {
            **self._result(
                candidate,
                status="applied",
                gate="pass",
                reason="electrical_fluid_and_thermal_routes_closed",
            ),
            **payload,
            "findings": [],
            "transaction_status": "committed_pending_cad_and_thermal_verification",
        }

    def _electrical_route(
        self,
        evidence_id: str,
        rule: dict[str, Any],
        approved: dict[tuple[str, str], dict[str, Any]],
        interface: dict[str, Any],
    ) -> dict[str, Any]:
        try:
            power = self._positive_patch(approved, evidence_id, rule["power_attribute"])
            voltage = self._positive_patch(
                approved, evidence_id, rule["voltage_attribute"]
            )
            route_length_m = self._positive(rule, "route_length_mm") / 1000.0
            selected_area_mm2 = self._positive(rule, "conductor_area_mm2")
            current_density = self._positive(rule, "allowable_current_density_a_mm2")
            maximum_drop_percent = self._positive(rule, "maximum_voltage_drop_percent")
            minimum_bend_radius = self._positive(rule, "minimum_bend_radius_mm")
            routed_bend_radius = self._positive(rule, "routed_bend_radius_mm")
            topology = self._route_topology(rule, "electrical_harness")
            self._require_assumption_sources(rule)
            current_a = power / voltage
            required_area_mm2 = current_a / current_density
            resistance = (
                2.0
                * float(
                    rule.get(
                        "conductor_resistivity_ohm_m",
                        self.COPPER_RESISTIVITY_OHM_M,
                    )
                )
                * route_length_m
                / (selected_area_mm2 * 1.0e-6)
            )
            voltage_drop = current_a * resistance
            voltage_drop_percent = 100.0 * voltage_drop / voltage
            conductor_mass = (
                2.0
                * float(
                    rule.get(
                        "conductor_density_kg_m3",
                        self.COPPER_DENSITY_KG_M3,
                    )
                )
                * selected_area_mm2
                * 1.0e-6
                * route_length_m
            )
            bundle_diameter_mm = max(
                4.0, 2.0 * math.sqrt(2.0 * selected_area_mm2 / math.pi) * 1.8
            )
            preliminary_clamp_count = max(
                2,
                math.ceil(route_length_m * 1000.0 / topology["maximum_support_spacing_mm"])
                + 1,
            )
            passed = (
                selected_area_mm2 + 1.0e-12 >= required_area_mm2
                and voltage_drop_percent <= maximum_drop_percent + 1.0e-12
                and routed_bend_radius + 1.0e-12 >= minimum_bend_radius
            )
            route = {
                "network": "electrical_harness",
                "evidence_id": evidence_id,
                "target_component": interface["target_component"],
                **topology,
                "route_length_mm": round(route_length_m * 1000.0, 6),
                "current_a": round(current_a, 9),
                "voltage_v": round(voltage, 9),
                "required_conductor_area_mm2": round(required_area_mm2, 9),
                "selected_conductor_area_mm2": selected_area_mm2,
                "resistance_ohm": round(resistance, 9),
                "resistance_model": "round_trip_supply_and_return",
                "voltage_drop_v": round(voltage_drop, 9),
                "voltage_drop_percent": round(voltage_drop_percent, 9),
                "maximum_voltage_drop_percent": maximum_drop_percent,
                "minimum_bend_radius_mm": minimum_bend_radius,
                "routed_bend_radius_mm": routed_bend_radius,
                "conductor_mass_kg": round(conductor_mass, 9),
                "bundle_diameter_mm": round(bundle_diameter_mm, 6),
                "preliminary_clamp_count": preliminary_clamp_count,
                "source_ids": self._source_ids(
                    approved,
                    evidence_id,
                    [rule["power_attribute"], rule["voltage_attribute"]],
                    rule,
                ),
                "status": "pass" if passed else "fail",
            }
            if not passed:
                route["finding"] = "electrical_ampacity_voltage_drop_or_bend_gate_failed"
            return route
        except (KeyError, TypeError, ValueError) as exc:
            return self._invalid("electrical_harness", evidence_id, str(exc))

    def _propellant_route(
        self,
        evidence_id: str,
        rule: dict[str, Any],
        approved: dict[tuple[str, str], dict[str, Any]],
        interface: dict[str, Any],
    ) -> dict[str, Any]:
        try:
            mass_flow = self._positive_patch(
                approved, evidence_id, rule["mass_flow_attribute"]
            )
            inlet_pressure_pa = (
                self._positive_patch(approved, evidence_id, rule["feed_pressure_attribute"])
                * 1.0e6
            )
            minimum_pressure_pa = (
                self._positive_patch(
                    approved, evidence_id, rule["minimum_feed_pressure_attribute"]
                )
                * 1.0e6
            )
            density = self._positive_patch(
                approved, evidence_id, rule["fluid_density_attribute"]
            )
            viscosity = self._positive_patch(
                approved, evidence_id, rule["dynamic_viscosity_attribute"]
            )
            inner_diameter_m = (
                self._positive_patch(
                    approved, evidence_id, rule["line_inner_diameter_attribute"]
                )
                / 1000.0
            )
            outer_diameter_m = (
                self._positive_patch(
                    approved, evidence_id, rule["line_outer_diameter_attribute"]
                )
                / 1000.0
            )
            route_length_m = self._positive(rule, "route_length_mm") / 1000.0
            minor_loss_coefficient = self._nonnegative(rule, "minor_loss_coefficient")
            minimum_bend_radius = self._positive(rule, "minimum_bend_radius_mm")
            routed_bend_radius = self._positive(rule, "routed_bend_radius_mm")
            tube_density = self._positive(rule, "tube_material_density_kg_m3")
            topology = self._route_topology(rule, "propellant_feed")
            self._require_assumption_sources(rule)
            if outer_diameter_m <= inner_diameter_m:
                raise ValueError("line outer diameter must exceed inner diameter")
            flow_area_m2 = math.pi * inner_diameter_m**2 / 4.0
            velocity_m_s = mass_flow / (density * flow_area_m2)
            reynolds = density * velocity_m_s * inner_diameter_m / viscosity
            friction_factor = 64.0 / reynolds if reynolds < 2300.0 else 0.3164 / reynolds**0.25
            dynamic_pressure_pa = density * velocity_m_s**2 / 2.0
            pressure_loss_pa = (
                friction_factor * route_length_m / inner_diameter_m
                + minor_loss_coefficient
            ) * dynamic_pressure_pa
            outlet_pressure_pa = inlet_pressure_pa - pressure_loss_pa
            pressure_margin_pa = outlet_pressure_pa - minimum_pressure_pa
            tube_area_m2 = math.pi * (outer_diameter_m**2 - inner_diameter_m**2) / 4.0
            tube_mass_kg = tube_density * tube_area_m2 * route_length_m
            preliminary_clamp_count = max(
                2,
                math.ceil(route_length_m * 1000.0 / topology["maximum_support_spacing_mm"])
                + 1,
            )
            passed = pressure_margin_pa >= 0.0 and routed_bend_radius >= minimum_bend_radius
            route = {
                "network": "propellant_feed",
                "evidence_id": evidence_id,
                "target_component": interface["target_component"],
                **topology,
                "route_length_mm": round(route_length_m * 1000.0, 6),
                "mass_flow_kg_s": mass_flow,
                "reynolds_number": round(reynolds, 6),
                "friction_factor": round(friction_factor, 9),
                "pressure_loss_pa": round(pressure_loss_pa, 6),
                "outlet_pressure_pa": round(outlet_pressure_pa, 6),
                "minimum_feed_pressure_pa": round(minimum_pressure_pa, 6),
                "pressure_margin_pa": round(pressure_margin_pa, 6),
                "minimum_bend_radius_mm": minimum_bend_radius,
                "routed_bend_radius_mm": routed_bend_radius,
                "tube_mass_kg": round(tube_mass_kg, 9),
                "line_inner_diameter_mm": round(inner_diameter_m * 1000.0, 6),
                "line_outer_diameter_mm": round(outer_diameter_m * 1000.0, 6),
                "preliminary_clamp_count": preliminary_clamp_count,
                "source_ids": self._source_ids(
                    approved,
                    evidence_id,
                    [
                        rule["mass_flow_attribute"],
                        rule["feed_pressure_attribute"],
                        rule["minimum_feed_pressure_attribute"],
                        rule["fluid_density_attribute"],
                        rule["dynamic_viscosity_attribute"],
                        rule["line_inner_diameter_attribute"],
                        rule["line_outer_diameter_attribute"],
                    ],
                    rule,
                ),
                "status": "pass" if passed else "fail",
            }
            if not passed:
                route["finding"] = "propellant_pressure_or_bend_gate_failed"
            return route
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
            return self._invalid("propellant_feed", evidence_id, str(exc))

    def _data_route(
        self,
        evidence_id: str,
        rule: dict[str, Any],
        approved: dict[tuple[str, str], dict[str, Any]],
        interface: dict[str, Any],
    ) -> dict[str, Any]:
        try:
            required_rate = self._positive_patch(
                approved, evidence_id, rule["required_data_rate_attribute"]
            )
            lane_rate = self._positive_patch(
                approved, evidence_id, rule["connector_lane_rate_attribute"]
            )
            lane_count = rule.get("lane_count")
            if not isinstance(lane_count, int) or lane_count <= 0:
                raise ValueError("data route lane count must be positive")
            protocol_efficiency = self._positive(rule, "protocol_efficiency")
            if protocol_efficiency > 1.0:
                raise ValueError("data route protocol efficiency must not exceed one")
            route_length_mm = self._positive(rule, "route_length_mm")
            cable_mass_per_m = self._positive(rule, "cable_mass_per_m_kg")
            cable_diameter_mm = self._positive(rule, "cable_diameter_mm")
            minimum_bend_radius = self._positive(rule, "minimum_bend_radius_mm")
            routed_bend_radius = self._positive(rule, "routed_bend_radius_mm")
            topology = self._route_topology(rule, "data_harness")
            self._require_assumption_sources(rule)
            effective_capacity = lane_count * lane_rate * protocol_efficiency
            capacity_margin = effective_capacity - required_rate
            cable_mass = cable_mass_per_m * route_length_mm / 1000.0
            preliminary_clamp_count = max(
                2,
                math.ceil(route_length_mm / topology["maximum_support_spacing_mm"])
                + 1,
            )
            passed = capacity_margin >= 0.0 and routed_bend_radius >= minimum_bend_radius
            route = {
                "network": "data_harness",
                "evidence_id": evidence_id,
                "target_component": interface["target_component"],
                **topology,
                "route_length_mm": route_length_mm,
                "required_data_rate_mbps": required_rate,
                "connector_lane_rate_mbps": lane_rate,
                "lane_count": lane_count,
                "protocol_efficiency": protocol_efficiency,
                "effective_capacity_mbps": round(effective_capacity, 6),
                "capacity_margin_mbps": round(capacity_margin, 6),
                "cable_mass_kg": round(cable_mass, 9),
                "cable_diameter_mm": cable_diameter_mm,
                "minimum_bend_radius_mm": minimum_bend_radius,
                "routed_bend_radius_mm": routed_bend_radius,
                "preliminary_clamp_count": preliminary_clamp_count,
                "source_ids": self._source_ids(
                    approved,
                    evidence_id,
                    [
                        rule["required_data_rate_attribute"],
                        rule["connector_lane_rate_attribute"],
                    ],
                    rule,
                ),
                "status": "pass" if passed else "fail",
            }
            if not passed:
                route["finding"] = "data_capacity_or_bend_gate_failed"
            return route
        except (KeyError, TypeError, ValueError) as exc:
            return self._invalid("data_harness", evidence_id, str(exc))

    def _thermal_contact(
        self,
        evidence_id: str,
        rule: dict[str, Any],
        approved: dict[tuple[str, str], dict[str, Any]],
        interface: dict[str, Any],
    ) -> dict[str, Any]:
        try:
            coefficient = self._positive_patch(
                approved,
                evidence_id,
                rule["contact_conductance_attribute"],
            )
            self._require_assumption_sources(rule)
            source_node = str(rule["source_node"])
            sink_node = str(rule["sink_node"])
            if source_node == sink_node:
                raise ValueError("thermal contact nodes must differ")
            area_mm2 = float(interface["aggregate_thermal_contact_area_mm2"])
            conductance = coefficient * area_mm2 * 1.0e-6
            resistance = 1.0 / conductance
            maximum_resistance = self._positive(rule, "maximum_contact_resistance_k_w")
            passed = resistance <= maximum_resistance
            contact = {
                "network": "thermal_contact",
                "evidence_id": evidence_id,
                "target_component": interface["target_component"],
                "source_node": source_node,
                "sink_node": sink_node,
                "contact_area_mm2": area_mm2,
                "contact_conductance_w_m2_k": coefficient,
                "contact_conductance_w_k": round(conductance, 9),
                "contact_resistance_k_w": round(resistance, 9),
                "maximum_contact_resistance_k_w": maximum_resistance,
                "source_ids": self._source_ids(
                    approved,
                    evidence_id,
                    [rule["contact_conductance_attribute"]],
                    rule,
                ),
                "status": "pass" if passed else "fail",
            }
            if not passed:
                contact["finding"] = "thermal_contact_resistance_gate_failed"
            return contact
        except (KeyError, TypeError, ValueError) as exc:
            return self._invalid("thermal_contact", evidence_id, str(exc))

    @staticmethod
    def _collect(
        result: dict[str, Any],
        accepted: list[dict[str, Any]],
        findings: list[dict[str, Any]],
    ) -> None:
        accepted.append(result)
        if result["status"] != "pass":
            findings.append(
                {
                    "type": result.get("finding", "routing_gate_failed"),
                    "network": result["network"],
                    "evidence_id": result["evidence_id"],
                }
            )

    @staticmethod
    def _positive_patch(
        approved: dict[tuple[str, str], dict[str, Any]],
        evidence_id: str,
        attribute: str,
    ) -> float:
        patch = approved.get((evidence_id, attribute))
        if patch is None:
            raise ValueError(f"missing approved attribute: {attribute}")
        value = patch.get("value")
        if not isinstance(value, (int, float)) or not math.isfinite(float(value)) or value <= 0:
            raise ValueError(f"invalid positive attribute: {attribute}")
        return float(value)

    @staticmethod
    def _positive(rule: dict[str, Any], key: str) -> float:
        value = rule.get(key)
        if not isinstance(value, (int, float)) or not math.isfinite(float(value)) or value <= 0:
            raise ValueError(f"invalid positive routing value: {key}")
        return float(value)

    @staticmethod
    def _nonnegative(rule: dict[str, Any], key: str) -> float:
        value = rule.get(key)
        if not isinstance(value, (int, float)) or not math.isfinite(float(value)) or value < 0:
            raise ValueError(f"invalid nonnegative routing value: {key}")
        return float(value)

    @staticmethod
    def _require_assumption_sources(rule: dict[str, Any]) -> None:
        sources = rule.get("assumption_source_ids")
        if not isinstance(sources, list) or not sources or not all(
            isinstance(source, str) and source.strip() for source in sources
        ):
            raise ValueError("routing assumptions require explicit source identifiers")

    @classmethod
    def _route_topology(
        cls, rule: dict[str, Any], network: str
    ) -> dict[str, Any]:
        topology = rule.get("topology")
        if not isinstance(topology, dict):
            raise ValueError("route topology is required")
        source = topology.get("source_component")
        target = topology.get("target_component")
        strategy = topology.get("routing_strategy")
        route_id = topology.get("route_id")
        if not isinstance(source, str) or not source.strip():
            raise ValueError("route source component is required")
        if not isinstance(target, str) or not target.strip() or target == source:
            raise ValueError("route target component must differ from source")
        if strategy not in {"orthogonal_service_tray", "orthogonal_direct"}:
            raise ValueError("unsupported routing strategy")
        if not isinstance(route_id, str) or not route_id.strip():
            raise ValueError("route identifier is required")
        maximum_spacing = cls._positive(topology, "maximum_support_spacing_mm")
        connector_count = topology.get("connector_count", 2)
        if not isinstance(connector_count, int) or connector_count != 2:
            raise ValueError("point-to-point route connector count must equal two")
        connector_envelope = topology.get("connector_envelope_mm")
        if (
            not isinstance(connector_envelope, list)
            or len(connector_envelope) != 3
            or any(
                not isinstance(value, (int, float))
                or not math.isfinite(float(value))
                or value <= 0.0
                for value in connector_envelope
            )
        ):
            raise ValueError("connector envelope must contain three positive dimensions")
        emc_payload = {
            "emc_class": "not_applicable",
            "tray_lane_offset_mm": 0.0,
            "minimum_separation_by_class_mm": {},
        }
        if network in {"electrical_harness", "data_harness"}:
            emc_class = topology.get("emc_class")
            lane_offset = topology.get("tray_lane_offset_mm")
            separations = topology.get("minimum_separation_by_class_mm")
            if not isinstance(emc_class, str) or not emc_class.strip():
                raise ValueError("electrical and data routes require an EMC class")
            if not isinstance(lane_offset, (int, float)) or not math.isfinite(
                float(lane_offset)
            ):
                raise ValueError("route tray lane offset must be finite")
            if not isinstance(separations, dict) or any(
                not isinstance(key, str)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
                or value < 0.0
                for key, value in separations.items()
            ):
                raise ValueError("EMC separation map must contain nonnegative distances")
            emc_payload = {
                "emc_class": emc_class,
                "tray_lane_offset_mm": float(lane_offset),
                "minimum_separation_by_class_mm": {
                    key: float(value) for key, value in separations.items()
                },
            }
        return {
            "route_id": route_id,
            "source_component": source,
            "endpoint_component": target,
            "routing_strategy": strategy,
            "maximum_support_spacing_mm": maximum_spacing,
            "connector_count": connector_count,
            "connector_envelope_mm": [float(value) for value in connector_envelope],
            **emc_payload,
        }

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
    def _invalid(network: str, evidence_id: str, finding: str) -> dict[str, Any]:
        return {
            "network": network,
            "evidence_id": evidence_id,
            "status": "fail",
            "finding": finding,
        }

    @staticmethod
    def _result(
        selected_config: dict[str, Any],
        *,
        status: str,
        gate: str,
        reason: str,
    ) -> dict[str, Any]:
        return {
            "agent": "CrossDomainRoutingAgent",
            "status": status,
            "release_gate_status": gate,
            "reason": reason,
            "transaction_status": "noop",
            "electrical_routes": [],
            "data_routes": [],
            "propellant_routes": [],
            "thermal_contacts": [],
            "findings": [],
            "selected_config": copy.deepcopy(selected_config),
            "policy": (
                "Approved product attributes and explicitly sourced routing assumptions "
                "must close ampacity, voltage drop, data capacity, EMC allocation, feed "
                "pressure, bend radius, connectors, and thermal-contact resistance in "
                "one atomic transaction."
            ),
        }
