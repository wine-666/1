import math
from typing import Any

from spacecraft_design.engineering.attitude_payload_dynamics import AttitudePayloadDynamicsEvaluator
from spacecraft_design.engineering.orbit_environment import AnalyticalOrbitEnvironment, BODY_DEFAULTS
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator


class AttitudeSolarPowerEvaluator:
    def evaluate(
        self,
        mission_config: dict[str, Any],
        attitude_result: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        simulator = MissionTimelineSimulator()
        operations = mission_config["operations"]
        assumptions = operations["assumptions"]
        power = mission_config["budgets"]["power"]
        environment = simulator._resolve_environment(mission_config)
        schedule = simulator._resolve_schedule(operations, environment)
        timeline = schedule["timeline"]
        attitude_result = attitude_result or AttitudePayloadDynamicsEvaluator().evaluate(
            mission_config
        )
        transition_by_start = {
            int(item["start_min"]): item for item in attitude_result["transitions"]
        }
        step_min = int(assumptions["time_step_min"])
        duration_min = int(float(assumptions["simulation_duration_hours"]) * 60)
        orbit_period_min = int(assumptions["orbit_period_min"])
        rated_power_w = float(power["solar_array_power_w"])
        efficiency = float(assumptions["solar_generation_efficiency"])
        tracking_limit_deg = float(power.get("solar_array_tracking_limit_deg", 90.0))
        tracking_rate_deg_s = float(
            power.get("solar_array_tracking_rate_deg_s", 2.0)
        )
        maximum_saturation_fraction = float(
            power.get("maximum_tracking_saturation_fraction", 0.5)
        )
        gimbal_angle_deg = 0.0
        profile_w = []
        incidence_factors = []
        sunlit_factors = []
        saturated_steps = 0
        trace = []

        for elapsed_min in range(0, duration_min, step_min):
            orbit_min = elapsed_min % orbit_period_min
            mode_config = simulator._mode_at(timeline, orbit_min)
            in_eclipse = simulator._in_eclipse(
                orbit_min, assumptions, environment
            )
            body_frame = self._body_frame(
                mission_config, mode_config["mode"], elapsed_min * 60.0
            )
            sun = self._unit(
                tuple(
                    float(value)
                    for value in operations["environment"]["sun_direction_eci"]
                )
            )
            sun_x = self._dot(sun, body_frame["x"])
            sun_z = self._dot(sun, body_frame["z"])
            ideal_angle_deg = math.degrees(math.atan2(sun_z, sun_x))
            ideal_angle_deg = self._equivalent_panel_angle(ideal_angle_deg)
            commanded_angle_deg = max(
                -tracking_limit_deg, min(tracking_limit_deg, ideal_angle_deg)
            )
            if abs(commanded_angle_deg - ideal_angle_deg) > 1e-9:
                saturated_steps += 1
            maximum_change_deg = tracking_rate_deg_s * step_min * 60.0
            angle_change_deg = max(
                -maximum_change_deg,
                min(maximum_change_deg, commanded_angle_deg - gimbal_angle_deg),
            )
            gimbal_angle_deg += angle_change_deg
            angle_rad = math.radians(gimbal_angle_deg)
            panel_normal = tuple(
                math.cos(angle_rad) * body_frame["x"][index]
                + math.sin(angle_rad) * body_frame["z"][index]
                for index in range(3)
            )
            incidence_factor = max(0.0, abs(self._dot(panel_normal, sun)))
            transition = transition_by_start.get(int(mode_config["start_min"]))
            if orbit_min == int(mode_config["start_min"]) and transition:
                maneuver_fraction = min(
                    1.0,
                    float(transition["ready_time_s"]) / (step_min * 60.0),
                )
                incidence_factor *= 1.0 - 0.65 * maneuver_fraction
            generation_w = (
                0.0
                if in_eclipse
                else rated_power_w * efficiency * incidence_factor
            )
            profile_w.append(generation_w)
            incidence_factors.append(incidence_factor)
            if not in_eclipse:
                sunlit_factors.append(incidence_factor)
            if elapsed_min % orbit_period_min == 0 or orbit_min == int(
                mode_config["start_min"]
            ):
                trace.append(
                    {
                        "elapsed_min": elapsed_min,
                        "mode": mode_config["mode"],
                        "in_eclipse": in_eclipse,
                        "gimbal_angle_deg": round(gimbal_angle_deg, 6),
                        "incidence_factor": round(incidence_factor, 6),
                        "generation_w": round(generation_w, 6),
                    }
                )

        step_hours = step_min / 60.0
        generated_energy_wh = sum(profile_w) * step_hours
        saturation_fraction = saturated_steps / max(1, len(profile_w))
        average_sunlit_factor = sum(sunlit_factors) / max(1, len(sunlit_factors))
        finite = all(math.isfinite(value) and value >= 0.0 for value in profile_w)
        status = (
            "pass"
            if finite
            and generated_energy_wh > 0.0
            and saturation_fraction <= maximum_saturation_fraction
            else "fail"
        )
        return {
            "agent": "AttitudeSolarPowerAgent",
            "model": "one_axis_array_incidence_with_attitude_transition_derating",
            "maturity": "engineering_estimate",
            "status": status,
            "rated_solar_array_power_w": rated_power_w,
            "solar_generation_efficiency": efficiency,
            "tracking_limit_deg": tracking_limit_deg,
            "tracking_rate_deg_s": tracking_rate_deg_s,
            "generated_energy_wh": round(generated_energy_wh, 9),
            "average_generation_w": round(
                generated_energy_wh / float(assumptions["simulation_duration_hours"]),
                9,
            ),
            "average_sunlit_incidence_factor": round(average_sunlit_factor, 9),
            "minimum_sunlit_incidence_factor": round(
                min(sunlit_factors, default=0.0), 9
            ),
            "tracking_saturation_fraction": round(saturation_fraction, 9),
            "maximum_tracking_saturation_fraction": maximum_saturation_fraction,
            "generation_profile_w": profile_w,
            "trace": trace,
        }

    @staticmethod
    def _body_frame(
        mission_config: dict[str, Any], mode: str, elapsed_s: float
    ) -> dict[str, tuple[float, float, float]]:
        environment = mission_config["operations"]["environment"]
        orbit = environment["orbit"]
        body = BODY_DEFAULTS[mission_config["scenario"]["central_body"]]
        radius_km = float(body["radius_km"]) + float(orbit["altitude_km"])
        period_min = (
            2.0
            * math.pi
            * math.sqrt(radius_km**3 / float(body["mu_km3_s2"]))
            / 60.0
        )
        minute = elapsed_s / 60.0
        position = AnalyticalOrbitEnvironment._position_eci(
            radius_km, orbit, minute, period_min
        )
        future = AnalyticalOrbitEnvironment._position_eci(
            radius_km, orbit, minute + 1.0 / 60.0, period_min
        )
        velocity = tuple(future[index] - position[index] for index in range(3))
        orbit_normal = AttitudeSolarPowerEvaluator._unit(
            AttitudeSolarPowerEvaluator._cross(position, velocity)
        )
        body_z = AttitudePayloadDynamicsEvaluator._target_vector(
            mission_config, mode, elapsed_s
        )
        body_y_raw = AttitudeSolarPowerEvaluator._cross(body_z, orbit_normal)
        if math.sqrt(sum(value * value for value in body_y_raw)) < 1e-9:
            body_y_raw = AttitudeSolarPowerEvaluator._cross(body_z, (0.0, 0.0, 1.0))
        body_y = AttitudeSolarPowerEvaluator._unit(body_y_raw)
        body_x = AttitudeSolarPowerEvaluator._unit(
            AttitudeSolarPowerEvaluator._cross(body_y, body_z)
        )
        return {"x": body_x, "y": body_y, "z": body_z}

    @staticmethod
    def _equivalent_panel_angle(angle_deg: float) -> float:
        while angle_deg > 90.0:
            angle_deg -= 180.0
        while angle_deg < -90.0:
            angle_deg += 180.0
        return angle_deg

    @staticmethod
    def _cross(
        first: tuple[float, float, float], second: tuple[float, float, float]
    ) -> tuple[float, float, float]:
        return (
            first[1] * second[2] - first[2] * second[1],
            first[2] * second[0] - first[0] * second[2],
            first[0] * second[1] - first[1] * second[0],
        )

    @staticmethod
    def _dot(
        first: tuple[float, float, float], second: tuple[float, float, float]
    ) -> float:
        return sum(a * b for a, b in zip(first, second))

    @staticmethod
    def _unit(vector: tuple[float, float, float]) -> tuple[float, float, float]:
        norm = math.sqrt(sum(value * value for value in vector))
        return tuple(value / norm for value in vector)
