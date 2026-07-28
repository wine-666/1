import math
from typing import Any

from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator
from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator
from spacecraft_design.engineering.orbit_environment import AnalyticalOrbitEnvironment, BODY_DEFAULTS
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator


class AttitudePayloadDynamicsEvaluator:
    def evaluate(self, mission_config: dict[str, Any]) -> dict[str, Any]:
        simulator = MissionTimelineSimulator()
        operations = mission_config["operations"]
        environment = simulator._resolve_environment(mission_config)
        schedule = simulator._resolve_schedule(operations, environment)
        timeline = schedule["timeline"]
        adcs = mission_config["budgets"]["adcs"]
        geometry = CrossDomainCouplingEvaluator().synchronize(mission_config)[
            "geometry_dynamics"
        ]
        observation = ObservationPerformanceEvaluator().synchronize(mission_config)
        inertia = max(float(value) for value in geometry["principal_inertia_kg_m2"])
        wheel_torque_nm = float(adcs.get("reaction_wheel_torque_nm", 0.008))
        wheel_momentum_nms = float(adcs.get("reaction_wheel_momentum_nms", 0.08))
        maximum_rate_rad_s = math.radians(float(adcs["max_slew_rate_deg_s"]))
        settling_time_s = float(adcs.get("settling_time_s", 10.0))
        minimum_imaging_time_s = float(adcs.get("minimum_stable_imaging_time_s", 60.0))
        transitions = []
        imaging_segments = []
        peak_required_momentum = 0.0
        peak_required_torque = 0.0
        previous_vector = self._target_vector(mission_config, timeline[-1]["mode"], 0.0)

        for segment in timeline:
            start_s = float(segment["start_min"]) * 60.0
            duration_s = float(segment["duration_min"]) * 60.0
            target_vector = self._target_vector(
                mission_config, segment["mode"], start_s
            )
            angle_rad = self._angle(previous_vector, target_vector)
            maneuver = self._minimum_time_slew(
                angle_rad,
                inertia,
                wheel_torque_nm,
                maximum_rate_rad_s,
            )
            maneuver_end_s = maneuver["slew_time_s"] + settling_time_s
            peak_required_momentum = max(
                peak_required_momentum, maneuver["required_momentum_nms"]
            )
            peak_required_torque = max(
                peak_required_torque, maneuver["required_torque_nm"]
            )
            transition = {
                "from_mode": transitions[-1]["to_mode"] if transitions else timeline[-1]["mode"],
                "to_mode": segment["mode"],
                "start_min": int(segment["start_min"]),
                "rotation_angle_deg": round(math.degrees(angle_rad), 6),
                "slew_time_s": round(maneuver["slew_time_s"], 6),
                "settling_time_s": settling_time_s,
                "ready_time_s": round(maneuver_end_s, 6),
                "available_time_s": duration_s,
                "required_peak_rate_deg_s": round(
                    math.degrees(maneuver["peak_rate_rad_s"]), 6
                ),
                "required_momentum_nms": round(
                    maneuver["required_momentum_nms"], 9
                ),
                "status": "pass" if maneuver_end_s < duration_s else "fail",
            }
            transitions.append(transition)
            mode_metadata = operations.get("payload_mode_matrix", {}).get(
                "resolved_modes", {}
            ).get(segment["mode"], {})
            stability_gate = mode_metadata.get("stability_gate")
            if segment["mode"] == "payload_imaging" or stability_gate:
                stable_time_s = max(0.0, duration_s - maneuver_end_s)
                communications_mission = (
                    stability_gate == "communications_pointing"
                    or (
                        not stability_gate
                        and mission_config.get("scenario", {}).get("family")
                        == "leo_communications"
                    )
                )
                performance_model = mode_metadata.get("performance_model")
                payload_performance = observation.get(
                    "payload_results", {}
                ).get(performance_model, observation)
                jitter_smear_m = float(
                    payload_performance.get("jitter_smear_m", 0.0)
                )
                pointing_error_deg = float(
                    mission_config["budgets"]["adcs"][
                        "antenna_pointing_estimate_deg"
                    ]
                )
                pointing_limit_deg = float(
                    mission_config["budgets"]["adcs"][
                        "antenna_pointing_requirement_deg"
                    ]
                )
                performance_passed = (
                    pointing_error_deg <= pointing_limit_deg
                    if communications_mission
                    else jitter_smear_m
                    <= 0.5
                    * float(payload_performance["target_ground_resolution_m"])
                )
                imaging_segments.append(
                    {
                        "start_min": int(segment["start_min"]),
                        "scheduled_duration_s": duration_s,
                        "stable_imaging_time_s": round(stable_time_s, 6),
                        "stable_fraction": round(stable_time_s / duration_s, 6),
                        "dynamic_jitter_smear_m": round(jitter_smear_m, 9),
                        "communications_pointing_error_deg": pointing_error_deg,
                        "communications_pointing_limit_deg": pointing_limit_deg,
                        "performance_model": performance_model,
                        "achieved_resolution_m": payload_performance[
                            "achieved_ground_resolution_m"
                        ],
                        "target_resolution_m": payload_performance[
                            "target_ground_resolution_m"
                        ],
                        "status": "pass"
                        if stable_time_s >= minimum_imaging_time_s
                        and performance_passed
                        else "fail",
                    }
                )
            previous_vector = target_vector

        failed_transitions = [item for item in transitions if item["status"] == "fail"]
        failed_imaging = [item for item in imaging_segments if item["status"] == "fail"]
        momentum_margin = wheel_momentum_nms - peak_required_momentum
        torque_margin = wheel_torque_nm - peak_required_torque
        status = (
            "pass"
            if not failed_transitions
            and not failed_imaging
            and momentum_margin >= 0.0
            and torque_margin >= 0.0
            else "fail"
        )
        return {
            "agent": "AttitudePayloadDynamicsAgent",
            "model": "rigid_body_bang_bang_slew_with_stable_imaging_gate",
            "maturity": "engineering_estimate",
            "status": status,
            "principal_axis_inertia_kg_m2": round(inertia, 9),
            "reaction_wheel_torque_nm": wheel_torque_nm,
            "reaction_wheel_momentum_nms": wheel_momentum_nms,
            "peak_required_torque_nm": round(peak_required_torque, 9),
            "peak_required_momentum_nms": round(peak_required_momentum, 9),
            "torque_margin_nm": round(torque_margin, 9),
            "momentum_margin_nms": round(momentum_margin, 9),
            "transition_count": len(transitions),
            "failed_transition_count": len(failed_transitions),
            "imaging_segment_count": len(imaging_segments),
            "failed_imaging_segment_count": len(failed_imaging),
            "total_stable_imaging_time_s": round(
                sum(item["stable_imaging_time_s"] for item in imaging_segments), 6
            ),
            "stable_imaging_fraction_by_start_min": {
                str(item["start_min"]): item["stable_fraction"]
                for item in imaging_segments
            },
            "transitions": transitions,
            "imaging_segments": imaging_segments,
        }

    @staticmethod
    def _minimum_time_slew(
        angle_rad: float,
        inertia_kg_m2: float,
        torque_nm: float,
        maximum_rate_rad_s: float,
    ) -> dict[str, float]:
        if angle_rad <= 1e-12:
            return {
                "slew_time_s": 0.0,
                "peak_rate_rad_s": 0.0,
                "required_momentum_nms": 0.0,
                "required_torque_nm": 0.0,
            }
        angular_acceleration = torque_nm / inertia_kg_m2
        triangular_limit = maximum_rate_rad_s**2 / angular_acceleration
        if angle_rad <= triangular_limit:
            peak_rate = math.sqrt(angle_rad * angular_acceleration)
            slew_time = 2.0 * peak_rate / angular_acceleration
        else:
            peak_rate = maximum_rate_rad_s
            slew_time = (
                2.0 * maximum_rate_rad_s / angular_acceleration
                + (angle_rad - triangular_limit) / maximum_rate_rad_s
            )
        return {
            "slew_time_s": slew_time,
            "peak_rate_rad_s": peak_rate,
            "required_momentum_nms": inertia_kg_m2 * peak_rate,
            "required_torque_nm": torque_nm,
        }

    @staticmethod
    def _target_vector(
        mission_config: dict[str, Any], mode: str, elapsed_s: float
    ) -> tuple[float, float, float]:
        environment = mission_config["operations"]["environment"]
        orbit = environment["orbit"]
        body = BODY_DEFAULTS[mission_config["scenario"]["central_body"]]
        radius_km = float(body["radius_km"]) + float(orbit["altitude_km"])
        period_s = 2.0 * math.pi * math.sqrt(
            radius_km**3 / float(body["mu_km3_s2"])
        )
        position = AnalyticalOrbitEnvironment._position_eci(
            radius_km, orbit, elapsed_s / 60.0, period_s / 60.0
        )
        mode_metadata = mission_config["operations"].get(
            "payload_mode_matrix", {}
        ).get("resolved_modes", {}).get(mode, {})
        attitude_target = mode_metadata.get("attitude_target")
        if mode in {"safe", "sun_acquisition"}:
            return AttitudePayloadDynamicsEvaluator._unit(
                tuple(float(value) for value in environment["sun_direction_eci"])
            )
        if mode == "payload_imaging" or attitude_target == "payload_target":
            targets = environment.get("surface_targets", [])
            target = next(
                (item for item in targets if "imaging" in item["id"]), None
            )
            if target is not None:
                return AttitudePayloadDynamicsEvaluator._surface_line_of_sight(
                    position, target, body, elapsed_s
                )
            return AttitudePayloadDynamicsEvaluator._unit(tuple(-value for value in position))
        if attitude_target == "earth_service_region":
            targets = environment.get("surface_targets", [])
            target = next(
                (item for item in targets if "service" in item["id"]), None
            )
            if target is not None:
                return AttitudePayloadDynamicsEvaluator._surface_line_of_sight(
                    position, target, body, elapsed_s
                )
            return AttitudePayloadDynamicsEvaluator._unit(
                tuple(-value for value in position)
            )
        if mode == "high_gain_downlink":
            observers = environment.get("external_observers", [])
            if observers:
                observer = observers[0]["position_eci_km"]
                return AttitudePayloadDynamicsEvaluator._unit(
                    tuple(float(observer[index]) - position[index] for index in range(3))
                )
            targets = environment.get("surface_targets", [])
            target = next(
                (item for item in targets if "station" in item["id"]), None
            )
            if target is not None:
                return AttitudePayloadDynamicsEvaluator._surface_line_of_sight(
                    position, target, body, elapsed_s
                )
            return AttitudePayloadDynamicsEvaluator._unit(tuple(-value for value in position))
        future = AnalyticalOrbitEnvironment._position_eci(
            radius_km, orbit, elapsed_s / 60.0 + 1.0 / 60.0, period_s / 60.0
        )
        return AttitudePayloadDynamicsEvaluator._unit(
            tuple(future[index] - position[index] for index in range(3))
        )

    @staticmethod
    def _angle(
        first: tuple[float, float, float], second: tuple[float, float, float]
    ) -> float:
        cosine = max(-1.0, min(1.0, sum(a * b for a, b in zip(first, second))))
        return math.acos(cosine)

    @staticmethod
    def _surface_line_of_sight(
        position: tuple[float, float, float],
        target: dict[str, Any],
        body: dict[str, float],
        elapsed_s: float,
    ) -> tuple[float, float, float]:
        latitude = math.radians(float(target["latitude_deg"]))
        longitude = math.radians(float(target["longitude_deg"]))
        longitude += 2.0 * math.pi * elapsed_s / (
            float(body["rotation_period_min"]) * 60.0
        )
        radius = float(body["radius_km"])
        surface = (
            radius * math.cos(latitude) * math.cos(longitude),
            radius * math.cos(latitude) * math.sin(longitude),
            radius * math.sin(latitude),
        )
        return AttitudePayloadDynamicsEvaluator._unit(
            tuple(surface[index] - position[index] for index in range(3))
        )

    @staticmethod
    def _unit(vector: tuple[float, float, float]) -> tuple[float, float, float]:
        norm = math.sqrt(sum(value * value for value in vector))
        return tuple(value / norm for value in vector)
