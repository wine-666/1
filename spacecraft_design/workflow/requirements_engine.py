import copy
import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass, field
from typing import Any

from spacecraft_design.missions.mission_profiles import load_mission_profile
from spacecraft_design.missions.mission_routing import MissionCapabilityRouter
from spacecraft_design.engineering.celestial_environment import get_celestial_body


@dataclass
class Requirement:
    requirement_id: str
    category: str
    statement: str
    value: Any
    unit: str | None
    source: str = "user"
    status: str = "parsed"
    mapped_paths: list[str] = field(default_factory=list)
    verification_rules: list[str] = field(default_factory=list)


class MissionRequirementCompiler:
    def compile(self, text: str) -> dict[str, Any]:
        normalized = " ".join(text.strip().split())
        if not normalized:
            raise ValueError("Mission requirement text cannot be empty")
        family = self._mission_family(normalized)
        requested_capabilities = self._requested_capabilities(
            normalized,
            family,
        )
        family_definition = MissionCapabilityRouter().definition(family)
        base_profile = family_definition["base_profile"]
        if (
            family == "earth_observation"
            and "multibeam_communications" in requested_capabilities
        ):
            profile = copy.deepcopy(
                load_mission_profile("leo_communications_demo")
            )
            observation_profile = load_mission_profile(base_profile)
            optical_payload = copy.deepcopy(
                observation_profile["budgets"]["payload"]
            )
            communications_payload = copy.deepcopy(
                profile["budgets"]["payload"]
            )
            profile["budgets"]["payload"] = optical_payload
            profile["budgets"]["payloads"] = {
                "optical_imaging": copy.deepcopy(optical_payload),
                "scalable_multibeam_communications": (
                    communications_payload
                ),
            }
            profile["budgets"]["payload_portfolio"] = {
                "primary_model": "optical_imaging",
                "platform_hot_case_internal_power_w": 42.0,
                "allowable_radiator_heat_flux_w_m2": 250.0,
                "solar_array_design_factor": 1.25,
            }
            profile["budgets"]["payload_interfaces"] = {
                "maturity": "compiled_concept_assumption",
                "bus_voltage_v": 28.0,
                "harness_design_current_density_a_mm2": 3.0,
                "conductor_density_kg_m3": 8960.0,
                "harness_route_factor": 1.5,
                "mounting_decks": 2,
                "available_area_fraction_per_deck": 0.70,
                "minimum_mount_frequency_hz": 80.0,
                "minimum_emc_margin_db": 6.0,
                "required_simultaneous_groups": [],
                "interfaces": {
                    "optical_imaging": {
                        "maturity": "compiled_concept_assumption",
                        "footprint_mm": [180.0, 180.0],
                        "mounting_points": 6,
                        "mount_stiffness_n_m_per_point": 1.0e6,
                        "harness_length_m": 0.8,
                        "power_feed_efficiency": 0.97,
                        "allocated_data_capacity_mbps": 1000.0,
                        "emc_margin_db": 12.0,
                        "simultaneous_operation_allowed": True,
                    },
                    "scalable_multibeam_communications": {
                        "maturity": "compiled_concept_assumption",
                        "footprint_mm": [240.0, 240.0],
                        "mounting_points": 8,
                        "mount_stiffness_n_m_per_point": 1.0e6,
                        "harness_length_m": 1.1,
                        "power_feed_efficiency": 0.96,
                        "allocated_data_capacity_mbps": 5000.0,
                        "emc_margin_db": 10.0,
                        "simultaneous_operation_allowed": True,
                    },
                },
            }
            profile["operations"]["payload_mode_matrix"] = {
                "maturity": "compiled_concept_assumption",
                "modes": {
                    "optical_imaging": {
                        "mode": "payload_optical_imaging",
                        "attitude_target": "payload_target",
                        "active_loads": ["bus", "thermal", "adcs"],
                        "stability_gate": "optical_imaging",
                    },
                    "scalable_multibeam_communications": {
                        "mode": "payload_multibeam_communications",
                        "attitude_target": "earth_service_region",
                        "active_loads": [
                            "bus",
                            "thermal",
                            "adcs",
                            "telecom",
                        ],
                        "stability_gate": "communications_pointing",
                    },
                },
                "simultaneous_groups": [],
            }
            schedule_definitions = profile["operations"]["schedule"][
                "mode_definitions"
            ]
            schedule_definitions["payload_optical_imaging"] = {
                "active_loads": ["bus", "thermal", "adcs", "payload"],
                "payload_models": ["optical_imaging"],
                "attitude_target": "payload_target",
                "maturity": "preclosure_compiler_placeholder",
            }
            schedule_definitions["payload_multibeam_communications"] = {
                "active_loads": [
                    "bus",
                    "thermal",
                    "adcs",
                    "payload",
                    "telecom",
                ],
                "payload_models": [
                    "scalable_multibeam_communications"
                ],
                "attitude_target": "earth_service_region",
                "maturity": "preclosure_compiler_placeholder",
            }
            communication_targets = profile["operations"]["environment"][
                "surface_targets"
            ]
            observation_targets = observation_profile["operations"][
                "environment"
            ]["surface_targets"]
            profile["operations"]["environment"]["surface_targets"] = [
                *copy.deepcopy(observation_targets),
                *[
                    copy.deepcopy(target)
                    for target in communication_targets
                    if target["id"]
                    not in {item["id"] for item in observation_targets}
                ],
            ]
            profile["operations"]["schedule"]["opportunity_sources"] = [
                {
                    "mode": "payload_optical_imaging",
                    "duration_min": 6,
                    "priority": 100,
                    "source_id": "imaging_target",
                },
                {
                    "mode": "payload_multibeam_communications",
                    "duration_min": 3,
                    "priority": 95,
                    "source_id": "telemetry_service_region",
                },
                {
                    "mode": "high_gain_downlink",
                    "duration_min": 3,
                    "priority": 90,
                    "source_id": "user_gateway",
                    "after_mode": "payload_optical_imaging",
                },
            ]
        else:
            profile = copy.deepcopy(load_mission_profile(base_profile))
        request_id = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]
        profile["scenario"]["id"] = f"generated_{request_id}"
        profile["scenario"]["family"] = family
        profile["scenario"]["central_body"] = family_definition[
            "allowed_central_bodies"
        ][0]
        profile["scenario"]["output_root"] = f"tasks/generated/{request_id}"
        profile["scenario"]["maturity"] = "compiled_concept_assumption"
        profile["scenario"]["mission_goal"] = normalized
        if requested_capabilities:
            profile["scenario"]["requested_capabilities"] = (
                requested_capabilities
            )
        profile["mission"]["mission_name"] = self._mission_name(normalized, family)
        profile["mission"]["model_file_name"] = (
            f"tasks/generated/{request_id}/outputs/cad/generated_spacecraft.step"
        )

        requirements = [
            Requirement(
                "REQ-MIS-001",
                "mission",
                f"任务类型为 {family}",
                family,
                None,
                mapped_paths=["scenario.family", "scenario.central_body"],
            )
        ]
        if requested_capabilities:
            requirements.append(
                Requirement(
                    "REQ-MIS-004",
                    "capability",
                    "Additional mission capabilities are required",
                    requested_capabilities,
                    None,
                    mapped_paths=["scenario.requested_capabilities"],
                    verification_rules=[
                        "capability_resource_arbitration_gate"
                    ],
                )
            )
        if profile["budgets"].get("payload_interfaces"):
            requirements.append(
                Requirement(
                    "REQ-IFC-001",
                    "payload_interface",
                    (
                        "All primary payloads shall close mounting, power feed, "
                        "data channel, EMC, and required simultaneous-operation "
                        "interfaces"
                    ),
                    True,
                    None,
                    mapped_paths=["budgets.payload_interfaces"],
                    verification_rules=["payload_interface_closure_gate"],
                )
            )
            requirements.append(
                Requirement(
                    "REQ-OPS-001",
                    "payload_operations",
                    (
                        "Each primary payload shall have an independently "
                        "scheduled mode with coupled attitude, power, heat, "
                        "and data accounting"
                    ),
                    True,
                    None,
                    mapped_paths=["operations.payload_mode_matrix"],
                    verification_rules=["payload_mode_matrix_gate"],
                )
            )
        gaps = []
        conflicts = []

        unit_size = self._number(normalized, r"(\d+(?:\.\d+)?)\s*[uU](?:立方星)?")
        if unit_size is not None:
            unit_size = int(unit_size)
            baseline_unit_size = int(profile["mission"]["unit_size"])
            profile["mission"]["unit_size"] = unit_size
            requirements.append(
                Requirement(
                    "REQ-SYS-001", "platform", f"平台规格为 {unit_size}U", unit_size, "U",
                    mapped_paths=["mission.unit_size"],
                    verification_rules=["mass_margin_non_negative"],
                )
            )
            if unit_size < 1:
                conflicts.append("CubeSat unit size must be positive")
            elif unit_size != baseline_unit_size:
                gaps.append("平台规格已修改，但分系统质量、功率和CAD内部布局尚未按U数自动缩放")
        else:
            if family == "leo_communications":
                gaps.append(
                    "未设置固定U数；平台尺度由通信容量、功率、热控和物理包络反推"
                )
            else:
                gaps.append("平台规格未给出；当前任务保留基线平台并等待性能驱动尺寸模型")

        lifetime_days = self._duration_days(normalized)
        if lifetime_days is not None:
            profile["mission"]["mission_lifetime_days"] = lifetime_days
            requirements.append(
                Requirement(
                    "REQ-MIS-002", "lifetime", f"任务寿命不少于 {lifetime_days} 天",
                    lifetime_days, "day", mapped_paths=["mission.mission_lifetime_days"]
                )
            )
        else:
            gaps.append("任务寿命未给出，沿用场景基线")

        altitude_km = self._number(normalized, r"(\d+(?:\.\d+)?)\s*km")
        if altitude_km is not None:
            profile["operations"]["environment"]["orbit"]["altitude_km"] = altitude_km
            body = get_celestial_body(profile["scenario"]["central_body"])
            radius_km = float(body["radius_km"])
            gravitational_parameter = float(body["mu_km3_s2"])
            minimum_altitude_km = float(
                body["minimum_concept_orbit_altitude_km"]
            )
            computed_period_min = (
                2.0
                * math.pi
                * math.sqrt((radius_km + altitude_km) ** 3 / gravitational_parameter)
                / 60.0
            )
            profile["operations"]["assumptions"]["orbit_period_min"] = max(
                1, round(computed_period_min)
            )
            if altitude_km < minimum_altitude_km:
                conflicts.append(
                    f"Orbit altitude {altitude_km:g} km is below the supported "
                    f"concept-design minimum {minimum_altitude_km:g} km for "
                    f"{profile['scenario']['central_body']}."
                )
            orbit_label = "月球" if family == "lunar_observation" else "地球"
            profile["mission"]["target_orbit"] = f"{altitude_km:g} km {orbit_label}近圆轨道"
            requirements.append(
                Requirement(
                    "REQ-ORB-001", "orbit", f"轨道高度为 {altitude_km:g} km",
                    altitude_km, "km",
                    mapped_paths=["operations.environment.orbit.altitude_km", "mission.target_orbit"],
                    verification_rules=["operations_orbit_period_consistency"],
                )
            )
        else:
            gaps.append("轨道高度未给出，沿用场景基线")

        if re.search(r"太阳同步|sun[- ]?synchronous|\bSSO\b", normalized, re.I):
            profile["mission"]["target_orbit"] = profile["mission"]["target_orbit"].replace("近圆轨道", "太阳同步近圆轨道")
            requirements.append(
                Requirement(
                    "REQ-ORB-002", "orbit", "采用太阳同步轨道", True, None,
                    status="assumption_pending_high_fidelity_verification",
                    mapped_paths=["mission.target_orbit"],
                )
            )

        payload = self._payload(normalized)
        profile["mission"]["payload"] = payload
        requirements.append(
            Requirement(
                "REQ-PLD-001", "payload", f"载荷类型为 {payload}", payload, None,
                mapped_paths=["mission.payload"],
                verification_rules=["adcs_payload_pointing_margin"],
            )
        )

        resolution_m = self._number(
            normalized,
            r"(?:(?:分辨率|resolution)(?:不低于|优于|达到|为|[:：])?\s*(\d+(?:\.\d+)?)\s*(?:m|米)|(\d+(?:\.\d+)?)\s*(?:m|米)\s*(?:分辨率|resolution))",
        )
        if resolution_m is not None:
            profile["budgets"]["payload"]["target_ground_resolution_m"] = resolution_m
            requirements.append(
                Requirement(
                    "REQ-PLD-002", "performance", f"地面分辨率目标为 {resolution_m:g} m",
                    resolution_m, "m",
                    mapped_paths=["budgets.payload.target_ground_resolution_m"],
                    verification_rules=["observation_resolution_gate"],
                )
            )

        revisit_days = self._number(
            normalized,
            r"(?:(?:重访|revisit)(?:周期|time)?(?:不超过|优于|为|[:：])?\s*(\d+(?:\.\d+)?)\s*(?:天|day)|(\d+(?:\.\d+)?)\s*(?:天|day)\s*(?:重访|revisit))",
        )
        if revisit_days is not None:
            requirements.append(
                Requirement(
                    "REQ-MIS-003", "coverage", f"重访周期不超过 {revisit_days:g} 天",
                    revisit_days, "day", status="knowledge_gap_unmodeled"
                )
            )
            gaps.append("重访指标尚未进入多轨覆盖优化和星座规模设计")

        mass_limit = self._number(
            normalized, r"(?:质量|mass)(?:不超过|小于|limit|[:：])?\s*(\d+(?:\.\d+)?)\s*kg"
        )
        if mass_limit is not None:
            profile["budgets"]["mass"]["system_limit_kg"] = mass_limit
            requirements.append(
                Requirement(
                    "REQ-SYS-002", "mass", f"整星质量不超过 {mass_limit:g} kg",
                    mass_limit, "kg", mapped_paths=["budgets.mass.system_limit_kg"],
                    verification_rules=["mass_margin_non_negative"],
                )
            )

        if family == "lunar_observation" and "太阳同步" in normalized:
            conflicts.append("月球任务与地球太阳同步轨道要求冲突")

        profile["requirements"] = {
            "request_id": request_id,
            "source_text": normalized,
            "compiler": "deterministic_v1",
            "requirements": [asdict(item) for item in requirements],
            "gaps": list(dict.fromkeys(gaps)),
            "conflicts": conflicts,
            "status": "blocked" if conflicts else "draft_with_gaps" if gaps else "ready",
        }
        return {"profile": profile, **profile["requirements"]}

    @staticmethod
    def _mission_family(text: str) -> str:
        lunar = re.search(r"月球|绕月|月表|lunar|moon", text, re.I)
        earth = re.search(r"地球观测|遥感|灾害监测|Earth observation|remote sensing", text, re.I)
        communications = re.search(
            r"星链|宽带通信|通信卫星|通信星座|broadband communications?|"
            r"communications? satellite|Starlink|telemetry relay",
            text,
            re.I,
        )
        if lunar and earth:
            raise ValueError("Mission text contains conflicting Earth and lunar mission families")
        if lunar:
            return "lunar_observation"
        if earth:
            return "earth_observation"
        if communications:
            return "leo_communications"
        return "earth_observation"

    @staticmethod
    def _requested_capabilities(text: str, family: str) -> list[str]:
        requested = []
        if re.search(
            r"communications? relay|telemetry relay|relay service|"
            r"通信中继|遥测中继|数据中继",
            text,
            re.I,
        ):
            requested.append("communications_relay")
        if family == "earth_observation" and re.search(
            r"broadband communications?|multibeam communications?|"
            r"宽带通信|多波束通信",
            text,
            re.I,
        ):
            requested.append("multibeam_communications")
        return requested

    @staticmethod
    def _number(text: str, pattern: str) -> float | None:
        match = re.search(pattern, text, re.I)
        if not match:
            return None
        return float(next(group for group in match.groups() if group is not None))

    @staticmethod
    def _duration_days(text: str) -> int | None:
        match = re.search(
            r"(?:\u4efb\u52a1\u5bff\u547d|\u8bbe\u8ba1\u5bff\u547d|\u5bff\u547d|mission\s+lifetime|lifetime)"
            r"\s*(?:(?:\u4e0d\u5c11\u4e8e|\u4e0d\u4f4e\u4e8e|\u4e3a|of|[:\uff1a])\s*)?"
            r"(\d+(?:\.\d+)?)\s*(\u5929|\u65e5|days?|years?|\u5e74)",
            text,
            re.I,
        )
        if not match:
            return None
        value = float(match.group(1))
        return int(
            round(
                value * 365
                if match.group(2).lower() in {"\u5e74", "year", "years"}
                else value
            )
        )

    @staticmethod
    def _payload(text: str) -> str:
        if re.search(
            r"星链|宽带通信|通信卫星|broadband communications?|"
            r"communications? satellite|Starlink",
            text,
            re.I,
        ):
            return "多波束宽带通信与遥测中继载荷"
        if re.search(r"高光谱|hyperspectral", text, re.I):
            return "小型高光谱成像载荷"
        if re.search(r"红外|infrared", text, re.I):
            return "小型红外成像载荷"
        if re.search(r"多光谱|multispectral", text, re.I):
            return "小型多光谱成像载荷"
        if re.search(r"雷达|SAR|synthetic aperture", text, re.I):
            return "合成孔径雷达载荷（当前详细模型缺失）"
        return "任务载荷类型待进一步确认"

    @staticmethod
    def _mission_name(text: str, family: str) -> str:
        prefix = {
            "lunar_observation": "月球观测",
            "earth_observation": "地球观测",
            "leo_communications": "近地轨道宽带通信",
        }[family]
        return f"用户需求驱动的{prefix}卫星"


def serialize_compilation(compilation: dict[str, Any]) -> str:
    return json.dumps(compilation, ensure_ascii=False, indent=2)
