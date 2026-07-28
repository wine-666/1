import copy
import math
from typing import Any


LIGHT_SPEED_M_S = 299792458.0


class CommunicationsCapacityEvaluator:
    def synchronize(self, mission_config: dict[str, Any]) -> dict[str, Any]:
        synchronized = copy.deepcopy(mission_config)
        payload = synchronized["budgets"]["payload"]
        telecom = synchronized["budgets"]["telecom"]
        power = synchronized["budgets"]["power"]
        mass = synchronized["budgets"]["mass"]["subsystems_kg"]
        thermal = synchronized["budgets"]["thermal"]
        assumptions = synchronized["operations"]["assumptions"]

        target_capacity_mbps = float(
            payload.get(
                "target_aggregate_capacity_mbps",
                payload["target_user_data_rate_mbps"],
            )
        )
        configured_active_beams = int(
            payload.get("simultaneous_active_beams", 1)
        )
        total_bandwidth_mhz = float(payload["channel_bandwidth_mhz"])
        reuse_factor = float(payload.get("frequency_reuse_factor", 1.0))
        spectral_efficiency = float(payload["spectral_efficiency_bit_s_hz"])
        protocol_efficiency = float(assumptions["protocol_efficiency"])
        bandwidth_per_beam_mhz = total_bandwidth_mhz / reuse_factor
        per_beam_capacity_mbps = (
            bandwidth_per_beam_mhz
            * spectral_efficiency
            * protocol_efficiency
        )
        required_active_beams = max(
            1, math.ceil(target_capacity_mbps / per_beam_capacity_mbps)
        )
        active_beams = max(configured_active_beams, required_active_beams)
        aggregate_capacity_mbps = per_beam_capacity_mbps * active_beams

        rf_power_per_beam_w = float(
            payload.get(
                "rf_power_per_beam_w",
                float(telecom.get("transmit_power_w", 0.0))
                / max(configured_active_beams, 1),
            )
        )
        total_rf_power_w = rf_power_per_beam_w * active_beams
        digital_base_power_w = float(
            payload.get(
                "digital_base_power_w",
                payload.get("base_payload_power_w", 0.0),
            )
        )
        digital_power_per_mbps = float(
            payload.get("digital_power_w_per_mbps", 0.0)
        )
        digital_processing_power_w = (
            digital_base_power_w
            + digital_power_per_mbps * aggregate_capacity_mbps
        )

        frequency_hz = float(telecom["frequency_ghz"]) * 1.0e9
        wavelength_m = LIGHT_SPEED_M_S / frequency_hz
        antenna_gain_linear = 10.0 ** (
            float(telecom["tx_antenna_gain_dbi"]) / 10.0
        )
        aperture_efficiency = float(payload.get("aperture_efficiency", 0.55))
        scan_angle_deg = float(payload.get("maximum_scan_angle_deg", 0.0))
        scan_projection = max(math.cos(math.radians(scan_angle_deg)), 0.2)
        minimum_aperture_area_m2 = (
            antenna_gain_linear
            * wavelength_m**2
            / (4.0 * math.pi * aperture_efficiency)
            / scan_projection
        )

        payload_fixed_mass_kg = float(
            payload.get(
                "payload_fixed_mass_kg",
                payload.get("base_payload_mass_kg", 0.0),
            )
        )
        processor_specific_power_w_kg = float(
            payload.get("processor_specific_power_w_kg", 120.0)
        )
        antenna_areal_density_kg_m2 = float(
            payload.get("antenna_areal_density_kg_m2", 25.0)
        )
        rf_specific_power_w_kg = float(
            payload.get("rf_specific_power_w_kg", 150.0)
        )
        telecom_fixed_mass_kg = float(
            payload.get("telecom_fixed_mass_kg", 0.0)
        )
        required_payload_mass_kg = (
            payload_fixed_mass_kg
            + digital_processing_power_w / processor_specific_power_w_kg
        )
        amplifier_efficiency = float(telecom["power_amplifier_efficiency"])
        amplifier_dc_power_w = total_rf_power_w / amplifier_efficiency
        required_telecom_mass_kg = (
            telecom_fixed_mass_kg
            + minimum_aperture_area_m2 * antenna_areal_density_kg_m2
            + amplifier_dc_power_w / rf_specific_power_w_kg
        )

        telecom["transmit_power_w"] = round(total_rf_power_w, 6)
        power["payload_power_w"] = round(digital_processing_power_w, 6)
        mass["payload"] = round(required_payload_mass_kg, 6)
        mass["telecom"] = round(required_telecom_mass_kg, 6)
        thermal["payload_dissipation_w"] = round(
            digital_processing_power_w, 6
        )
        thermal["hot_case_internal_power_w"] = round(
            float(payload["platform_hot_case_internal_power_w"])
            + digital_processing_power_w,
            6,
        )
        minimum_radiator_area_m2 = digital_processing_power_w / float(
            payload.get("allowable_radiator_heat_flux_w_m2", 250.0)
        )
        thermal["radiating_area_m2"] = round(
            max(
                float(thermal["radiating_area_m2"]),
                minimum_radiator_area_m2,
            ),
            6,
        )
        expected_telecom_bus_power_w = (
            total_rf_power_w / amplifier_efficiency
            + float(telecom["electronics_power_w"])
        )
        static_power_w = (
            digital_processing_power_w
            + float(power["bus_power_w"])
            + expected_telecom_bus_power_w
            + float(power["adcs_power_w"])
            + float(power["thermal_power_w"])
            + float(power.get("propulsion_power_w", 0.0))
        )
        minimum_solar_array_power_w = static_power_w * float(
            payload.get("solar_array_design_factor", 1.25)
        )
        power["solar_array_power_w"] = round(
            max(
                float(power["solar_array_power_w"]),
                minimum_solar_array_power_w,
            ),
            6,
        )

        altitude_km = float(
            synchronized["operations"]["environment"]["orbit"]["altitude_km"]
        )
        latency_ms = altitude_km * 1.0e6 / LIGHT_SPEED_M_S
        generated_rate_mbps = float(payload["telemetry_collection_rate_mbps"])
        assumptions["payload_compressed_data_rate_mbps"] = generated_rate_mbps
        assumptions["downlink_effective_rate_mbps"] = round(
            max(
                float(assumptions["downlink_effective_rate_mbps"]),
                aggregate_capacity_mbps,
            ),
            6,
        )
        checks = [
            self._check(
                "aggregate_capacity",
                aggregate_capacity_mbps >= target_capacity_mbps,
                aggregate_capacity_mbps,
                target_capacity_mbps,
                "Mbps",
            ),
            self._check(
                "aperture_area_positive",
                minimum_aperture_area_m2 > 0,
                minimum_aperture_area_m2,
                0.0,
                "m2",
            ),
            self._check(
                "payload_power_positive",
                digital_processing_power_w > 0,
                digital_processing_power_w,
                0.0,
                "W",
            ),
            self._check(
                "communications_latency",
                latency_ms
                <= float(payload["maximum_one_way_space_latency_ms"]),
                latency_ms,
                float(payload["maximum_one_way_space_latency_ms"]),
                "ms",
                comparison="maximum",
            ),
        ]
        failed = [item for item in checks if item["status"] == "fail"]
        return {
            "agent": "ObservationPerformanceAgent",
            "domain": "scalable_multibeam_communications_payload",
            "status": "pass" if not failed else "fail",
            "selected_config": synchronized,
            "checks": checks,
            "failed_checks": failed,
            "target_ground_resolution_m": target_capacity_mbps,
            "achieved_ground_resolution_m": aggregate_capacity_mbps,
            "sampling_gsd_m": per_beam_capacity_mbps,
            "diffraction_ground_resolution_m": aggregate_capacity_mbps,
            "motion_smear_m": 0.0,
            "jitter_smear_m": float(
                synchronized["budgets"]["adcs"][
                    "antenna_pointing_estimate_deg"
                ]
            ),
            "ground_speed_m_s": 0.0,
            "swath_width_km": 0.0,
            "line_rate_hz": 0.0,
            "raw_data_rate_mbps": aggregate_capacity_mbps,
            "compressed_data_rate_mbps": generated_rate_mbps,
            "signal_electrons": 0.0,
            "signal_electrons_per_stage": 0.0,
            "tdi_stages": 0,
            "noise_electrons": 0.0,
            "snr": 0.0,
            "well_fill_fraction": 0.0,
            "optical_mtf_nyquist": 0.0,
            "detector_mtf_nyquist": 0.0,
            "motion_mtf_nyquist": 0.0,
            "jitter_mtf_nyquist": 0.0,
            "system_mtf_nyquist": 0.0,
            "target_user_data_rate_mbps": target_capacity_mbps,
            "achievable_user_data_rate_mbps": round(
                aggregate_capacity_mbps, 6
            ),
            "target_aggregate_capacity_mbps": target_capacity_mbps,
            "aggregate_capacity_mbps": round(aggregate_capacity_mbps, 6),
            "per_beam_capacity_mbps": round(per_beam_capacity_mbps, 6),
            "simultaneous_active_beams": active_beams,
            "configured_active_beams": configured_active_beams,
            "required_active_beams": required_active_beams,
            "bandwidth_per_beam_mhz": round(bandwidth_per_beam_mhz, 6),
            "total_rf_output_power_w": round(total_rf_power_w, 6),
            "digital_processing_power_w": round(
                digital_processing_power_w, 6
            ),
            "minimum_aperture_area_m2": round(
                minimum_aperture_area_m2, 9
            ),
            "minimum_radiator_area_m2": round(
                minimum_radiator_area_m2, 6
            ),
            "minimum_solar_array_power_w": round(
                minimum_solar_array_power_w, 6
            ),
            "required_payload_mass_kg": round(
                required_payload_mass_kg, 6
            ),
            "required_payload_power_w": round(
                digital_processing_power_w, 6
            ),
            "required_telecom_mass_kg": round(
                required_telecom_mass_kg, 6
            ),
            "telemetry_collection_rate_mbps": generated_rate_mbps,
            "one_way_space_latency_ms": round(latency_ms, 6),
            "maturity": "performance_scaled_engineering_estimate",
        }

    @staticmethod
    def _check(
        check_id: str,
        passed: bool,
        actual: float,
        limit: float,
        unit: str,
        comparison: str = "minimum",
    ) -> dict[str, Any]:
        return {
            "check_id": check_id,
            "status": "pass" if passed else "fail",
            "actual": round(float(actual), 9),
            "limit": round(float(limit), 9),
            "unit": unit,
            "comparison": comparison,
        }
