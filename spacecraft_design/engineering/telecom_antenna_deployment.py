import math
from typing import Any


LIGHT_SPEED_M_S = 299792458.0
STANDARD_GRAVITY_M_S2 = 9.80665


class GroundSegmentEvidenceEvaluator:
    def evaluate(self, mission_config: dict[str, Any]) -> dict[str, Any]:
        telecom = mission_config.get("budgets", {}).get("telecom", {})
        if telecom.get("antenna_architecture") in {None, "none", "not_applicable"}:
            return self._not_applicable("no_ground_link_antenna_contract")
        if "frequency_ghz" not in telecom or (
            "rx_antenna_gain_dbi" not in telecom
            and "receiver_g_over_t_db_k" not in telecom
        ):
            return self._not_applicable("ground_segment_link_contract_incomplete")

        architecture = telecom.get("ground_station_architecture")
        station_count = telecom.get("ground_station_count")
        aperture_m = telecom.get("ground_terminal_aperture_m")
        efficiency = telecom.get("ground_terminal_aperture_efficiency")
        site_ids = telecom.get("ground_station_candidate_site_ids")
        availability_target = telecom.get("ground_link_availability_target")
        rain_model = telecom.get("ground_rain_model")
        maturity = telecom.get("ground_segment_evidence_maturity")
        source_ids = telecom.get("ground_segment_source_ids")

        required_fields = {
            "ground_station_architecture": architecture,
            "ground_station_count": station_count,
            "ground_terminal_aperture_m": aperture_m,
            "ground_terminal_aperture_efficiency": efficiency,
            "ground_station_candidate_site_ids": site_ids,
            "ground_link_availability_target": availability_target,
            "ground_rain_model": rain_model,
            "ground_segment_evidence_maturity": maturity,
            "ground_segment_source_ids": source_ids,
        }
        missing_fields = [
            key for key, value in required_fields.items()
            if value is None or value == "" or value == []
        ]
        if missing_fields:
            return {
                "agent": "GroundSegmentEvidenceAgent",
                "status": "fail",
                "release_gate_status": "blocked",
                "cdr_release_status": "blocked",
                "reason": "ground_segment_evidence_contract_incomplete",
                "missing_fields": missing_fields,
                "checks": [],
                "failed_checks": [],
            }

        try:
            frequency_ghz = self._positive(telecom, "frequency_ghz")
            station_count_value = int(station_count)
            aperture_value = self._positive(telecom, "ground_terminal_aperture_m")
            efficiency_value = self._fraction(
                telecom, "ground_terminal_aperture_efficiency"
            )
            availability_value = self._fraction(
                telecom, "ground_link_availability_target"
            )
            if not isinstance(site_ids, list) or not all(
                isinstance(site_id, str) and site_id.strip() for site_id in site_ids
            ):
                raise ValueError("invalid candidate site identifiers")
            if not isinstance(source_ids, list) or not all(
                isinstance(source_id, str) and source_id.strip()
                for source_id in source_ids
            ):
                raise ValueError("invalid ground-segment source identifiers")
            wavelength_m = LIGHT_SPEED_M_S / (frequency_ghz * 1.0e9)
            physical_gain_dbi = 10.0 * math.log10(
                efficiency_value * (math.pi * aperture_value / wavelength_m) ** 2
            )
            declared_gain = telecom.get("rx_antenna_gain_dbi")
            gain_tolerance_db = float(
                telecom.get("ground_terminal_gain_consistency_tolerance_db", 0.5)
            )
            checks = [
                self._check(
                    "ground_station_count",
                    station_count_value >= 1,
                    station_count_value,
                    1,
                    "count",
                    "minimum",
                ),
                self._check(
                    "candidate_site_coverage",
                    len(site_ids) >= station_count_value,
                    len(site_ids),
                    station_count_value,
                    "count",
                    "minimum",
                ),
                self._check(
                    "ground_link_availability_target",
                    availability_value >= 0.90,
                    availability_value,
                    0.90,
                    "fraction",
                    "minimum",
                ),
            ]
            if declared_gain is not None:
                declared_gain_value = float(declared_gain)
                checks.append(
                    self._check(
                        "terminal_aperture_gain_consistency",
                        physical_gain_dbi + gain_tolerance_db >= declared_gain_value,
                        physical_gain_dbi,
                        declared_gain_value - gain_tolerance_db,
                        "dBi",
                        "minimum",
                    )
                )
            failed_checks = [check for check in checks if check["status"] == "fail"]
            cdr_verified = maturity in {
                "cdr_verified_site_terminal_and_availability_evidence",
                "qualification_correlated_ground_segment_evidence",
            }
            return {
                "agent": "GroundSegmentEvidenceAgent",
                "status": "pass" if not failed_checks else "fail",
                "release_gate_status": "pass" if not failed_checks else "blocked",
                "cdr_release_status": "pass" if cdr_verified and not failed_checks else "blocked",
                "reason": (
                    "pdr_ground_segment_contract_closed"
                    if not failed_checks
                    else "ground_segment_physical_consistency_failed"
                ),
                "architecture": architecture,
                "station_count": station_count_value,
                "candidate_site_ids": list(site_ids),
                "availability_target": availability_value,
                "rain_model": rain_model,
                "evidence_maturity": maturity,
                "terminal_aperture_m": aperture_value,
                "terminal_aperture_efficiency": efficiency_value,
                "physical_terminal_gain_dbi": round(physical_gain_dbi, 9),
                "declared_receiver_gain_dbi": declared_gain,
                "source_ids": list(source_ids),
                "checks": checks,
                "failed_checks": failed_checks,
                "cdr_blockers": [] if cdr_verified else [
                    "site_specific_rain_statistics",
                    "selected_terminal_verified_gain_or_g_over_t",
                    "network_availability_analysis",
                ],
            }
        except (TypeError, ValueError, ZeroDivisionError) as exc:
            return {
                "agent": "GroundSegmentEvidenceAgent",
                "status": "fail",
                "release_gate_status": "blocked",
                "cdr_release_status": "blocked",
                "reason": "invalid_ground_segment_evidence_contract",
                "error": str(exc),
                "checks": [],
                "failed_checks": [],
            }

    @staticmethod
    def _not_applicable(reason: str) -> dict[str, Any]:
        return {
            "agent": "GroundSegmentEvidenceAgent",
            "status": "not_applicable",
            "release_gate_status": "not_applicable",
            "cdr_release_status": "not_applicable",
            "reason": reason,
            "checks": [],
            "failed_checks": [],
        }

    @staticmethod
    def _positive(payload: dict[str, Any], key: str) -> float:
        value = payload.get(key)
        if not isinstance(value, (int, float)) or not math.isfinite(float(value)) or value <= 0:
            raise ValueError(f"invalid positive ground-segment value: {key}")
        return float(value)

    @staticmethod
    def _fraction(payload: dict[str, Any], key: str) -> float:
        value = GroundSegmentEvidenceEvaluator._positive(payload, key)
        if value > 1.0:
            raise ValueError(f"invalid fractional ground-segment value: {key}")
        return value

    @staticmethod
    def _check(
        check_id: str,
        passed: bool,
        actual: float,
        limit: float,
        unit: str,
        criterion: str,
    ) -> dict[str, Any]:
        return {
            "check_id": check_id,
            "status": "pass" if passed else "fail",
            "actual": round(float(actual), 9),
            "limit": round(float(limit), 9),
            "unit": unit,
            "criterion": criterion,
        }


class TelecomAntennaDeploymentEvaluator:
    def evaluate(
        self,
        mission_config: dict[str, Any],
        antenna: dict[str, Any],
        structure: dict[str, Any],
        attitude_dynamics: dict[str, Any],
    ) -> dict[str, Any]:
        if antenna.get("release_gate_status") == "not_applicable":
            return self._not_applicable("no_high_gain_antenna")
        if antenna.get("deployment_mode") != "deployable_dual_axis_reflector":
            return self._not_applicable("antenna_architecture_is_not_deployable")

        telecom = mission_config.get("budgets", {}).get("telecom", {})
        config = telecom.get("antenna_deployment_verification", {})
        try:
            diameter_m = self._positive_state(antenna, "selected_diameter_mm") / 1000.0
            moving_mass_kg = self._positive_state(antenna, "estimated_mass_kg") * float(
                config.get("moving_mass_fraction", 0.80)
            )
            hinge_offset_m = float(
                config.get("hinge_axis_offset_m", diameter_m / 2.0 + 0.08)
            )
            inertia_kg_m2 = moving_mass_kg * (
                diameter_m**2 / 16.0 + hinge_offset_m**2
            )
            deployment_angle_rad = math.radians(
                float(config.get("deployment_angle_deg", 90.0))
            )
            deployment_time_s = float(config.get("deployment_time_s", 120.0))
            acceleration_fraction = float(config.get("acceleration_fraction", 0.20))
            acceleration_time_s = deployment_time_s * acceleration_fraction
            angular_acceleration_rad_s2 = deployment_angle_rad / max(
                acceleration_time_s * (deployment_time_s - acceleration_time_s),
                1.0e-12,
            )
            inertial_torque_nm = inertia_kg_m2 * angular_acceleration_rad_s2
            friction_torque_nm = float(config.get("hinge_friction_torque_nm", 0.25))
            harness_torque_nm = float(config.get("harness_torque_nm", 0.10))
            drive_factor = float(config.get("drive_torque_design_factor", 2.0))
            required_drive_torque_nm = (
                inertial_torque_nm + friction_torque_nm + harness_torque_nm
            ) * drive_factor
            available_drive_torque_nm = float(
                config.get("available_drive_torque_nm", 1.5)
            )

            launch_load_factor_g = float(config.get("hold_down_launch_load_factor_g", 15.0))
            hold_down_factor = float(config.get("hold_down_design_factor", 1.5))
            required_hold_down_moment_nm = (
                moving_mass_kg
                * STANDARD_GRAVITY_M_S2
                * launch_load_factor_g
                * hinge_offset_m
                * hold_down_factor
            )
            allowable_hold_down_moment_nm = float(
                config.get("allowable_hold_down_moment_nm", 80.0)
            )

            residual_rate_rad_s = math.radians(
                float(config.get("latch_residual_rate_deg_s", 1.0))
            )
            stop_angle_rad = math.radians(float(config.get("latch_stop_angle_deg", 2.0)))
            latch_energy_j = 0.5 * inertia_kg_m2 * residual_rate_rad_s**2
            latch_torque_nm = latch_energy_j / max(stop_angle_rad, 1.0e-12)
            allowable_latch_torque_nm = float(
                config.get("allowable_latch_torque_nm", 10.0)
            )

            cable_radius_mm = float(config.get("cable_service_loop_radius_mm", 45.0))
            minimum_cable_radius_mm = float(config.get("minimum_cable_bend_radius_mm", 30.0))
            synchronization_error_deg = float(
                config.get("feed_support_synchronization_error_deg", 0.5)
            )
            allowable_synchronization_error_deg = float(
                config.get("allowable_feed_support_synchronization_error_deg", 1.5)
            )
            sweep_clearance_mm = self._cad_sweep_clearance_mm(structure, config)
            minimum_sweep_clearance_mm = float(
                config.get("minimum_sweep_clearance_mm", 25.0)
            )

            rotational_stiffness_nm_rad = float(
                config.get("deployed_rotational_stiffness_nm_rad", 250.0)
            )
            first_mode_hz = math.sqrt(
                rotational_stiffness_nm_rad / max(inertia_kg_m2, 1.0e-12)
            ) / (2.0 * math.pi)
            minimum_first_mode_hz = float(
                config.get("minimum_deployed_first_mode_hz", 1.0)
            )
            disturbance_torque_nm = float(
                config.get("pointing_disturbance_torque_nm", 0.02)
            )
            dynamic_amplification = float(
                config.get("pointing_dynamic_amplification_factor", 1.5)
            )
            structural_pointing_deflection_deg = math.degrees(
                disturbance_torque_nm / max(rotational_stiffness_nm_rad, 1.0e-12)
            )
            line_of_sight_jitter_deg = (
                structural_pointing_deflection_deg * dynamic_amplification
            )
            pointing_allocation_deg = float(
                config.get(
                    "antenna_structural_jitter_allocation_deg",
                    float(telecom.get("maximum_antenna_pointing_error_deg", 0.2)) * 0.25,
                )
            )

            checks = [
                self._check("reflector_sweep_clearance", sweep_clearance_mm >= minimum_sweep_clearance_mm, sweep_clearance_mm, minimum_sweep_clearance_mm, "mm", "minimum"),
                self._check("drive_torque_margin", available_drive_torque_nm >= required_drive_torque_nm, available_drive_torque_nm, required_drive_torque_nm, "N*m", "minimum"),
                self._check("hold_down_release_load", allowable_hold_down_moment_nm >= required_hold_down_moment_nm, allowable_hold_down_moment_nm, required_hold_down_moment_nm, "N*m", "minimum"),
                self._check("latch_shock_torque", latch_torque_nm <= allowable_latch_torque_nm, latch_torque_nm, allowable_latch_torque_nm, "N*m", "maximum"),
                self._check("cable_service_loop_bend_radius", cable_radius_mm >= minimum_cable_radius_mm, cable_radius_mm, minimum_cable_radius_mm, "mm", "minimum"),
                self._check("feed_support_synchronization", synchronization_error_deg <= allowable_synchronization_error_deg, synchronization_error_deg, allowable_synchronization_error_deg, "deg", "maximum"),
                self._check("deployed_reflector_first_mode", first_mode_hz >= minimum_first_mode_hz, first_mode_hz, minimum_first_mode_hz, "Hz", "minimum"),
                self._check("gimbal_structural_pointing_deflection", structural_pointing_deflection_deg <= pointing_allocation_deg, structural_pointing_deflection_deg, pointing_allocation_deg, "deg", "maximum"),
                self._check("antenna_line_of_sight_jitter", line_of_sight_jitter_deg <= pointing_allocation_deg, line_of_sight_jitter_deg, pointing_allocation_deg, "deg", "maximum"),
            ]
            failed_checks = [check for check in checks if check["status"] == "fail"]
            source_ids = config.get("source_ids", antenna.get("source_ids", []))
            return {
                "agent": "TelecomAntennaDeploymentAgent",
                "status": "pass" if not failed_checks else "fail",
                "release_gate_status": "pass" if not failed_checks else "blocked",
                "maturity": "pdr_analytical_deployment_screening",
                "model": "rigid_reflector_drive_hold_down_latch_and_rotational_flexible_screening",
                "moving_mass_kg": round(moving_mass_kg, 9),
                "hinge_axis_offset_m": round(hinge_offset_m, 9),
                "moving_inertia_kg_m2": round(inertia_kg_m2, 9),
                "required_drive_torque_nm": round(required_drive_torque_nm, 9),
                "available_drive_torque_nm": round(available_drive_torque_nm, 9),
                "drive_torque_margin_nm": round(available_drive_torque_nm - required_drive_torque_nm, 9),
                "required_hold_down_moment_nm": round(required_hold_down_moment_nm, 9),
                "hold_down_moment_margin_nm": round(allowable_hold_down_moment_nm - required_hold_down_moment_nm, 9),
                "latch_energy_j": round(latch_energy_j, 9),
                "predicted_latch_torque_nm": round(latch_torque_nm, 9),
                "sweep_clearance_mm": round(sweep_clearance_mm, 9),
                "cable_service_loop_radius_mm": round(cable_radius_mm, 9),
                "deployed_first_mode_hz": round(first_mode_hz, 9),
                "structural_pointing_deflection_deg": round(structural_pointing_deflection_deg, 9),
                "line_of_sight_jitter_deg": round(line_of_sight_jitter_deg, 9),
                "antenna_structural_jitter_allocation_deg": round(pointing_allocation_deg, 9),
                "attitude_dynamics_status": attitude_dynamics.get("status"),
                "source_ids": list(source_ids) if isinstance(source_ids, list) else [],
                "checks": checks,
                "failed_checks": failed_checks,
                "evidence_maturity": "engineering_assumptions_pending_supplier_mechanism_data_multibody_analysis_and_deployment_test",
                "limitations": [
                    "The CAD sweep check uses verified static keep-outs and does not replace continuous collision analysis.",
                    "Drive friction, harness torque, release shock, joint stiffness, and disturbance torque remain explicit PDR assumptions.",
                    "CDR requires supplier torque-speed curves, hold-down qualification loads, nonlinear flexible multibody correlation, and deployment testing.",
                ],
            }
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
            return {
                "agent": "TelecomAntennaDeploymentAgent",
                "status": "fail",
                "release_gate_status": "blocked",
                "reason": "invalid_antenna_deployment_contract",
                "error": str(exc),
                "checks": [],
                "failed_checks": [],
            }

    @staticmethod
    def _cad_sweep_clearance_mm(
        structure: dict[str, Any], config: dict[str, Any]
    ) -> float:
        values = []
        geometry = structure.get("telecom_antenna_geometry", {})
        for check in geometry.get("cad_checks", []):
            if check.get("check_id") in {
                "telecom_antenna_patch_clearance",
                "telecom_antenna_payload_and_solar_root_clearance",
            } and check.get("status") == "pass":
                values.append(float(check["actual"]))
        if values:
            return min(values)
        return float(config.get("predicted_sweep_clearance_mm", 0.0))

    @staticmethod
    def _positive_state(payload: dict[str, Any], key: str) -> float:
        value = payload.get(key)
        if not isinstance(value, (int, float)) or not math.isfinite(float(value)) or value <= 0:
            raise ValueError(f"invalid positive antenna deployment value: {key}")
        return float(value)

    @staticmethod
    def _check(
        check_id: str,
        passed: bool,
        actual: float,
        limit: float,
        unit: str,
        criterion: str,
    ) -> dict[str, Any]:
        return {
            "check_id": check_id,
            "status": "pass" if passed else "fail",
            "actual": round(float(actual), 9),
            "limit": round(float(limit), 9),
            "unit": unit,
            "criterion": criterion,
        }

    @staticmethod
    def _not_applicable(reason: str) -> dict[str, Any]:
        return {
            "agent": "TelecomAntennaDeploymentAgent",
            "status": "not_applicable",
            "release_gate_status": "not_applicable",
            "reason": reason,
            "checks": [],
            "failed_checks": [],
        }
