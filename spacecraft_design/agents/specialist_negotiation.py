import copy
import math
from dataclasses import dataclass, field
from typing import Any

from spacecraft_design.workflow.design_space import DesignSpace, get_path
from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator
from spacecraft_design.gates.physics_constraints import PhysicsConstraintEvaluator
from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator


@dataclass
class CollaborationMessage:
    round_number: int
    sender: str
    message_type: str
    finding_id: str
    severity: str
    summary: str
    affected_interfaces: list[str] = field(default_factory=list)
    patches: list[dict[str, Any]] = field(default_factory=list)


class SharedDesignBus:
    def __init__(self, mission_config: dict[str, Any]) -> None:
        self.revision = 0
        self.mission_config = copy.deepcopy(mission_config)
        self.messages: list[dict[str, Any]] = []

    def publish(self, message: CollaborationMessage) -> None:
        self.messages.append({**message.__dict__, "design_revision": self.revision})


class SpecialistNegotiationController:
    def __init__(self, design_space_config: dict[str, Any], max_rounds: int = 4) -> None:
        self.design_space = DesignSpace(design_space_config, minimum_confidence=0.30)
        self.max_rounds = max_rounds

    def run(self, mission_config: dict[str, Any]) -> dict[str, Any]:
        bus = SharedDesignBus(mission_config)
        coupling_evaluator = CrossDomainCouplingEvaluator()
        bus.mission_config = coupling_evaluator.synchronize(
            bus.mission_config
        )["selected_config"]
        rounds = []
        for round_number in range(1, self.max_rounds + 1):
            messages = self._specialist_messages(bus.mission_config, round_number)
            for message in messages:
                bus.publish(message)
            proposals = [patch for message in messages for patch in message.patches]
            apply_result = self.design_space.apply_patches(
                bus.mission_config, proposals, origin="specialist_negotiation"
            )
            if apply_result["accepted"]:
                bus.revision += 1
            coupling = coupling_evaluator.synchronize(bus.mission_config)
            bus.mission_config = coupling["selected_config"]
            physics = PhysicsConstraintEvaluator().evaluate(bus.mission_config)
            physics_message = CollaborationMessage(
                round_number=round_number,
                sender="PhysicsConstraintAgent",
                message_type="veto" if physics["status"] == "fail" else "approval",
                finding_id="physical_law_gate",
                severity="critical",
                summary=(
                    "Physical constraints rejected the coupled design revision."
                    if physics["status"] == "fail"
                    else "Coupled mass, energy, data, thermal and dynamics checks pass."
                ),
                affected_interfaces=["system_physics", *coupling["interfaces_updated"]],
            )
            bus.publish(physics_message)
            round_record = {
                "round": round_number,
                "design_revision_before": bus.revision - bool(apply_result["accepted"]),
                "messages": [message.__dict__ for message in messages] + [physics_message.__dict__],
                "accepted_patches": apply_result["accepted"],
                "rejected_patches": apply_result["rejected"],
                "physics": physics,
                "cross_domain_coupling": {
                    key: value for key, value in coupling.items()
                    if key != "selected_config"
                },
            }
            rounds.append(round_record)
            unresolved = [
                message for message in messages if message.message_type == "finding"
                and message.severity in {"high", "critical"}
            ]
            if physics["status"] == "pass" and not unresolved:
                round_record["stop_reason"] = "consensus_reached"
                break
            if not apply_result["accepted"]:
                round_record["stop_reason"] = "no_accepted_specialist_patch"
                break
        final_messages = self._specialist_messages(bus.mission_config, len(rounds) + 1)
        final_coupling = coupling_evaluator.synchronize(bus.mission_config)
        bus.mission_config = final_coupling["selected_config"]
        final_physics = PhysicsConstraintEvaluator().evaluate(bus.mission_config)
        unresolved = [
            message for message in final_messages
            if message.message_type == "finding" and message.severity in {"high", "critical"}
        ]
        return {
            "agent": "NegotiationCoordinatorAgent",
            "status": "consensus" if not unresolved and final_physics["status"] == "pass" else "review",
            "selected_config": bus.mission_config,
            "design_revision": bus.revision,
            "rounds": rounds,
            "message_bus": bus.messages,
            "final_specialist_messages": [message.__dict__ for message in final_messages],
            "physics": final_physics,
            "cross_domain_coupling": {
                key: value for key, value in final_coupling.items()
                if key != "selected_config"
            },
            "unresolved_findings": [message.__dict__ for message in unresolved],
        }

    def _specialist_messages(
        self, config: dict[str, Any], round_number: int
    ) -> list[CollaborationMessage]:
        return [
            *self._payload_messages(config, round_number),
            *self._mass_messages(config, round_number),
            *self._power_messages(config, round_number),
            *self._telecom_messages(config, round_number),
            *self._propulsion_messages(config, round_number),
            *self._thermal_messages(config, round_number),
            *self._adcs_messages(config, round_number),
            *self._operations_messages(config, round_number),
        ]

    def _payload_messages(self, config: dict[str, Any], round_number: int) -> list[CollaborationMessage]:
        result = ObservationPerformanceEvaluator().synchronize(config)
        if result["status"] == "pass":
            return [self._approval(round_number, "PayloadPerformanceAgent", "observation_performance", f"Ground resolution {result['achieved_ground_resolution_m']:.3f} m and swath {result['swath_width_km']:.3f} km", ["payload_to_orbit_geometry", "payload_to_adcs_image_quality", "payload_to_cdh_data"])]
        payload = config["budgets"]["payload"]
        failed = {item["check_id"] for item in result["failed_checks"]}
        patches = []
        if "sampling_resolution" in failed:
            patches.append(self._patch("budgets.payload.focal_length_mm", min(1200.0, float(payload["focal_length_mm"]) * 1.15), "observation_performance"))
        if "diffraction_resolution" in failed:
            patches.append(self._patch("budgets.payload.aperture_mm", min(250.0, float(payload["aperture_mm"]) * 1.15), "observation_performance"))
        if "motion_smear" in failed:
            patches.append(self._patch("budgets.payload.exposure_time_ms", max(0.02, float(payload["exposure_time_ms"]) * 0.75), "observation_performance"))
        if "jitter_smear" in failed:
            patches.append(self._patch("budgets.payload.jitter_estimate_urad", max(0.5, float(payload["jitter_estimate_urad"]) * 0.75), "observation_performance"))
        if "radiometric_snr" in failed:
            patches.append(self._patch("budgets.payload.tdi_stages", min(128, int(payload["tdi_stages"]) + 8), "observation_performance"))
        if "detector_saturation" in failed:
            patches.append(self._patch("budgets.payload.tdi_stages", max(1, int(payload["tdi_stages"]) - 4), "observation_performance"))
        if "system_mtf_nyquist" in failed:
            patches.extend([
                self._patch("budgets.payload.aperture_mm", min(250.0, float(payload["aperture_mm"]) * 1.10), "observation_performance"),
                self._patch("budgets.payload.jitter_estimate_urad", max(0.5, float(payload["jitter_estimate_urad"]) * 0.80), "observation_performance"),
            ])
        return [self._finding(round_number, "PayloadPerformanceAgent", "observation_performance", "high", f"Achieved resolution {result['achieved_ground_resolution_m']:.3f} m exceeds target {result['target_ground_resolution_m']:.3f} m", ["payload_to_orbit_geometry", "payload_to_adcs_image_quality", "payload_to_cdh_data"], patches)]

    def _mass_messages(self, config: dict[str, Any], round_number: int) -> list[CollaborationMessage]:
        mass = config["budgets"]["mass"]
        if mass.get("system_limit_kg") is None:
            total = sum(float(value) for value in mass["subsystems_kg"].values())
            return [
                self._approval(
                    round_number,
                    "MassAgent",
                    "mass_optimization",
                    f"No hard mass gate; current objective value {total:.3f} kg",
                    ["all_subsystems_to_structure"],
                )
            ]
        margin = float(mass["system_limit_kg"]) - sum(float(value) for value in mass["subsystems_kg"].values())
        if margin >= 0:
            return [self._approval(round_number, "MassAgent", "mass_budget", f"Mass margin {margin:.3f} kg", ["all_subsystems_to_structure"])]
        patches = [
            self._patch(f"budgets.mass.subsystems_kg.{key}", value * 0.95, "mass_budget")
            for key, value in mass["subsystems_kg"].items()
        ]
        return [self._finding(round_number, "MassAgent", "mass_budget", "high", f"Mass exceeds limit by {-margin:.3f} kg", ["all_subsystems_to_structure"], patches)]

    def _power_messages(self, config: dict[str, Any], round_number: int) -> list[CollaborationMessage]:
        timeline = MissionTimelineSimulator().simulate(config)
        if timeline["battery_soc_margin_percent"] >= 0 and timeline["unmet_load_wh"] <= 0:
            return [self._approval(round_number, "PowerAgent", "energy_closure", f"SOC margin {timeline['battery_soc_margin_percent']:.3f}%", ["power_to_all_electrical"])]
        power = config["budgets"]["power"]
        patches = [
            self._patch("budgets.power.solar_array_power_w", float(power["solar_array_power_w"]) + 12.0, "energy_closure"),
            self._patch("budgets.power.battery_capacity_wh", float(power["battery_capacity_wh"]) + 15.0, "energy_closure"),
        ]
        return [self._finding(round_number, "PowerAgent", "energy_closure", "high", "Time-domain energy closure failed", ["power_to_all_electrical", "power_to_thermal"], patches)]

    def _telecom_messages(self, config: dict[str, Any], round_number: int) -> list[CollaborationMessage]:
        telecom = config["budgets"]["telecom"]
        margin = self._link_margin(telecom)
        required = float(telecom["required_margin_db"])
        if margin >= required:
            return [self._approval(round_number, "TelecomAgent", "link_margin", f"Link margin {margin:.3f} dB", ["telecom_to_power_electrical", "adcs_to_telecom_pointing"])]
        patches = [
            self._patch("budgets.telecom.transmit_power_w", min(30.0, float(telecom["transmit_power_w"]) * 1.25), "link_margin"),
            self._patch("budgets.telecom.tx_antenna_gain_dbi", min(30.0, float(telecom["tx_antenna_gain_dbi"]) + 1.0), "link_margin"),
        ]
        return [self._finding(round_number, "TelecomAgent", "link_margin", "high", f"Link margin {margin:.3f} dB below {required:.3f} dB", ["telecom_to_power_electrical", "adcs_to_telecom_pointing"], patches)]

    def _propulsion_messages(self, config: dict[str, Any], round_number: int) -> list[CollaborationMessage]:
        propulsion = config["budgets"]["propulsion"]
        required = float(config["scenario"].get("required_delta_v_m_s", 0.0))
        available = float(propulsion["specific_impulse_s"]) * 9.80665 * math.log(
            (float(propulsion["dry_mass_kg"]) + float(propulsion["propellant_mass_kg"]))
            / float(propulsion["dry_mass_kg"])
        )
        if available >= required:
            return [self._approval(round_number, "OrbitPropulsionAgent", "delta_v_margin", f"Delta-v margin {available-required:.3f} m/s", ["propulsion_to_structure_mounting", "propulsion_to_adcs_disturbance"])]
        patch = self._patch("budgets.propulsion.propellant_mass_kg", min(4.0, float(propulsion["propellant_mass_kg"]) + 0.15), "delta_v_margin")
        return [self._finding(round_number, "OrbitPropulsionAgent", "delta_v_margin", "high", f"Available delta-v {available:.3f} m/s below {required:.3f} m/s", ["propulsion_to_structure_mounting", "propulsion_to_adcs_disturbance", "mass_budget"], [patch])]

    def _thermal_messages(self, config: dict[str, Any], round_number: int) -> list[CollaborationMessage]:
        thermal = config["budgets"]["thermal"]
        sigma = 5.670374419e-8
        emissivity = float(thermal["emissivity"])
        radiator_area_m2 = float(thermal["radiating_area_m2"])
        denominator = emissivity * sigma * radiator_area_m2
        hot_internal_power = float(thermal["hot_case_internal_power_w"]) + float(
            thermal.get("telecom_waste_heat_w", 0.0)
        )
        absorbed_solar_w = (
            float(thermal["absorptivity"])
            * float(thermal["sun_flux_w_m2"])
            * float(thermal["projected_sun_area_m2"])
        )
        hot = ((absorbed_solar_w + hot_internal_power) / denominator) ** 0.25 - 273.15
        cold = ((float(thermal["cold_case_internal_power_w"]) + float(thermal["heater_peak_power_w"])) / denominator) ** 0.25 - 273.15
        patches = []
        if hot > float(thermal["max_operating_temp_c"]):
            maximum_temperature_k = (
                float(thermal["max_operating_temp_c"]) + 273.15
            )
            required_area_m2 = (
                (absorbed_solar_w + hot_internal_power)
                / (emissivity * sigma * maximum_temperature_k**4)
                * 1.02
            )
            radiator_area_m2 = max(radiator_area_m2, required_area_m2)
            patches.append(self._patch("budgets.thermal.radiating_area_m2", radiator_area_m2, "thermal_balance"))
        if cold < float(thermal["min_operating_temp_c"]):
            minimum_temperature_k = (
                float(thermal["min_operating_temp_c"]) + 273.15
            )
            required_heater_power_w = max(
                0.0,
                emissivity
                * sigma
                * radiator_area_m2
                * minimum_temperature_k**4
                - float(thermal["cold_case_internal_power_w"]),
            ) * 1.02
            patches.append(self._patch("budgets.thermal.heater_peak_power_w", required_heater_power_w, "thermal_balance"))
        if not patches:
            return [self._approval(round_number, "ThermalAgent", "thermal_balance", f"Hot/cold temperatures {hot:.3f}/{cold:.3f} degC", ["thermal_to_all_environment", "power_to_thermal"])]
        return [self._finding(round_number, "ThermalAgent", "thermal_balance", "high", f"Thermal limits violated at {hot:.3f}/{cold:.3f} degC", ["thermal_to_all_environment", "power_to_thermal"], patches)]

    def _adcs_messages(self, config: dict[str, Any], round_number: int) -> list[CollaborationMessage]:
        adcs = config["budgets"]["adcs"]
        patches = []
        for estimate_key, requirement_key in [("payload_pointing_estimate_deg", "payload_pointing_requirement_deg"), ("antenna_pointing_estimate_deg", "antenna_pointing_requirement_deg")]:
            if float(adcs[estimate_key]) > float(adcs[requirement_key]):
                patches.append(self._patch(f"budgets.adcs.{estimate_key}", max(0.02, float(adcs[estimate_key]) * 0.85), "adcs_margin"))
        if float(adcs["max_slew_rate_deg_s"]) < float(adcs["required_slew_rate_deg_s"]):
            patches.append(self._patch("budgets.adcs.max_slew_rate_deg_s", min(3.0, float(adcs["max_slew_rate_deg_s"]) + 0.15), "adcs_margin"))
        if not patches:
            return [self._approval(round_number, "AdcsAgent", "adcs_margin", "Pointing and slew margins pass", ["adcs_to_payload_pointing", "adcs_to_telecom_pointing"])]
        return [self._finding(round_number, "AdcsAgent", "adcs_margin", "high", "Pointing or slew margin failed", ["adcs_to_payload_pointing", "adcs_to_telecom_pointing"], patches)]

    def _operations_messages(self, config: dict[str, Any], round_number: int) -> list[CollaborationMessage]:
        timeline = MissionTimelineSimulator().simulate(config)
        patches = []
        if timeline["overflow_gb"] > 0:
            patches.append(self._patch("operations.assumptions.storage_capacity_gb", min(256.0, float(config["operations"]["assumptions"]["storage_capacity_gb"]) + 16.0), "operations_closure"))
        if timeline["data_backlog_growth_gb"] > 0:
            patches.append(self._patch("operations.assumptions.downlink_effective_rate_mbps", min(20.0, float(config["operations"]["assumptions"]["downlink_effective_rate_mbps"]) + 1.0), "operations_closure"))
        if not patches and timeline["unscheduled_opportunities"] == 0:
            return [self._approval(round_number, "OperationsAgent", "operations_closure", "Schedule, storage and downlink close", ["payload_to_cdh_data", "telecom_to_cdh_data", "power_to_all_electrical"])]
        severity = "high" if timeline["unscheduled_opportunities"] > 0 else "medium"
        return [self._finding(round_number, "OperationsAgent", "operations_closure", severity, "Schedule or data closure failed", ["payload_to_cdh_data", "telecom_to_cdh_data", "power_to_all_electrical"], patches)]

    @staticmethod
    def _link_margin(telecom: dict[str, Any]) -> float:
        tx_dbw = 10.0 * math.log10(float(telecom["transmit_power_w"]))
        loss = 92.45 + 20.0 * math.log10(float(telecom["distance_km"])) + 20.0 * math.log10(float(telecom["frequency_ghz"]))
        received = tx_dbw + float(telecom["tx_antenna_gain_dbi"]) + float(telecom["rx_antenna_gain_dbi"]) - loss
        return received - (-160.0)

    @staticmethod
    def _patch(path: str, value: float, finding_id: str) -> dict[str, Any]:
        return {"path": path, "value": round(float(value), 6), "rationale": f"Specialist response to {finding_id}", "confidence": 0.80}

    @staticmethod
    def _approval(round_number: int, sender: str, finding_id: str, summary: str, interfaces: list[str]) -> CollaborationMessage:
        return CollaborationMessage(round_number, sender, "approval", finding_id, "info", summary, interfaces)

    @staticmethod
    def _finding(round_number: int, sender: str, finding_id: str, severity: str, summary: str, interfaces: list[str], patches: list[dict[str, Any]]) -> CollaborationMessage:
        return CollaborationMessage(round_number, sender, "finding", finding_id, severity, summary, interfaces, patches)
