import copy
import math
from typing import Any
from spacecraft_design.engineering.communications_capacity import CommunicationsCapacityEvaluator
from spacecraft_design.engineering.celestial_environment import get_celestial_body
from spacecraft_design.workflow.capability_routing import MissionCapabilityRouter

PLANCK_CONSTANT_J_S = 6.62607015e-34
LIGHT_SPEED_M_S = 299792458.0


class ObservationPerformanceEvaluator:
    def synchronize(self, mission_config: dict[str, Any]) -> dict[str, Any]:
        route = MissionCapabilityRouter().resolve(mission_config)
        if len(route["performance_models"]) > 1:
            from spacecraft_design.engineering.payload_portfolio import PayloadPortfolioEvaluator

            return PayloadPortfolioEvaluator().synchronize(
                mission_config,
                capability_route=route,
            )
        if route["performance_model"] == "scalable_multibeam_communications":
            return self._communications_performance(mission_config)
        if route["performance_model"] != "optical_imaging":
            raise ValueError(
                f"Unsupported payload performance model: "
                f"{route['performance_model']}"
            )
        return self._optical_performance(mission_config)

    def _optical_performance(
        self, mission_config: dict[str, Any]
    ) -> dict[str, Any]:
        synchronized = copy.deepcopy(mission_config)
        payload = synchronized["budgets"]["payload"]
        orbit = synchronized["operations"]["environment"]["orbit"]
        body = get_celestial_body(
            synchronized["scenario"]["central_body"]
        )

        altitude_m = float(orbit["altitude_km"]) * 1000.0
        focal_length_m = float(payload["focal_length_mm"]) / 1000.0
        pixel_pitch_m = float(payload["pixel_pitch_um"]) * 1e-6
        aperture_m = float(payload["aperture_mm"]) / 1000.0
        wavelength_m = float(payload["reference_wavelength_nm"]) * 1e-9
        target_resolution_m = float(payload["target_ground_resolution_m"])
        sampling_gsd_m = altitude_m * pixel_pitch_m / focal_length_m
        diffraction_ground_m = 1.22 * wavelength_m * altitude_m / aperture_m

        orbital_radius_km = body["radius_km"] + float(orbit["altitude_km"])
        ground_speed_m_s = math.sqrt(body["mu_km3_s2"] / orbital_radius_km) * 1000.0
        exposure_s = float(payload["exposure_time_ms"]) / 1000.0
        motion_smear_m = ground_speed_m_s * exposure_s
        jitter_smear_m = altitude_m * float(payload["jitter_estimate_urad"]) * 1e-6
        achieved_resolution_m = max(
            sampling_gsd_m, diffraction_ground_m, motion_smear_m, jitter_smear_m
        )

        detector_pixels = int(payload["cross_track_pixels"])
        swath_width_km = sampling_gsd_m * detector_pixels / 1000.0
        line_rate_hz = ground_speed_m_s / max(sampling_gsd_m, 1e-12)
        raw_data_rate_mbps = (
            line_rate_hz
            * detector_pixels
            * int(payload["spectral_bands"])
            * int(payload["bits_per_pixel"])
            / 1e6
        )
        compressed_data_rate_mbps = raw_data_rate_mbps / float(
            payload["compression_ratio"]
        )
        photon_energy_j = (
            PLANCK_CONSTANT_J_S * LIGHT_SPEED_M_S / wavelength_m
        )
        aperture_area_m2 = math.pi * (aperture_m / 2.0) ** 2
        pixel_solid_angle_sr = (pixel_pitch_m / focal_length_m) ** 2
        tdi_stages = int(payload["tdi_stages"])
        signal_electrons_per_stage = (
            float(payload["reference_radiance_w_m2_sr_um"])
            * aperture_area_m2
            * pixel_solid_angle_sr
            * float(payload["spectral_bandwidth_um"])
            * exposure_s
            * float(payload["optical_throughput"])
            * float(payload["quantum_efficiency"])
            / photon_energy_j
        )
        signal_electrons = signal_electrons_per_stage * tdi_stages
        dark_electrons = float(payload["dark_current_e_s"]) * exposure_s * tdi_stages
        read_noise_e = float(payload["read_noise_e"])
        noise_electrons = math.sqrt(
            signal_electrons + dark_electrons + read_noise_e**2
        )
        snr = signal_electrons / max(noise_electrons, 1e-12)
        full_well_e = float(payload["full_well_e"])
        well_fill_fraction = signal_electrons / full_well_e

        normalized_nyquist = (
            wavelength_m * (focal_length_m / aperture_m) / (2.0 * pixel_pitch_m)
        )
        optical_mtf = self._circular_aperture_mtf(normalized_nyquist)
        detector_mtf = 2.0 / math.pi
        motion_smear_pixels = motion_smear_m / max(sampling_gsd_m, 1e-12)
        jitter_smear_pixels = jitter_smear_m / max(sampling_gsd_m, 1e-12)
        motion_mtf = abs(self._sinc(motion_smear_pixels / 2.0))
        jitter_mtf = math.exp(-0.5 * math.pi**2 * jitter_smear_pixels**2)
        system_mtf_nyquist = optical_mtf * detector_mtf * motion_mtf * jitter_mtf

        performance_payload_mass_kg = float(payload["base_payload_mass_kg"]) + float(
            payload["optical_areal_density_kg_m2"]
        ) * aperture_area_m2
        product_budget_minima = synchronized.get("product_budget_minima", {})
        required_payload_mass_kg = max(
            performance_payload_mass_kg,
            float(payload.get("minimum_payload_mass_kg", 0.0)),
            float(
                product_budget_minima.get(
                    "budgets.mass.subsystems_kg.payload", 0.0
                )
            ),
        )
        performance_payload_power_w = float(payload["base_payload_power_w"]) + float(
            payload["processing_power_w_per_raw_mbps"]
        ) * raw_data_rate_mbps
        required_payload_power_w = max(
            performance_payload_power_w,
            float(payload.get("minimum_payload_power_w", 0.0)),
            float(
                product_budget_minima.get("budgets.power.payload_power_w", 0.0)
            ),
        )
        synchronized["budgets"]["mass"]["subsystems_kg"]["payload"] = round(
            required_payload_mass_kg, 6
        )
        synchronized["budgets"]["power"]["payload_power_w"] = round(
            required_payload_power_w, 6
        )
        synchronized["budgets"]["thermal"]["payload_dissipation_w"] = round(
            required_payload_power_w, 6
        )
        synchronized["budgets"]["thermal"]["hot_case_internal_power_w"] = round(
            float(payload["platform_hot_case_internal_power_w"])
            + required_payload_power_w,
            6,
        )
        synchronized["operations"]["assumptions"][
            "payload_compressed_data_rate_mbps"
        ] = round(compressed_data_rate_mbps, 6)

        checks = [
            self._check("sampling_resolution", sampling_gsd_m <= target_resolution_m, sampling_gsd_m, target_resolution_m, "m"),
            self._check("diffraction_resolution", diffraction_ground_m <= target_resolution_m, diffraction_ground_m, target_resolution_m, "m"),
            self._check("motion_smear", motion_smear_m <= target_resolution_m * 0.5, motion_smear_m, target_resolution_m * 0.5, "m"),
            self._check("jitter_smear", jitter_smear_m <= target_resolution_m * 0.5, jitter_smear_m, target_resolution_m * 0.5, "m"),
            self._check("positive_swath", swath_width_km > 0, swath_width_km, 0, "km"),
            self._check("positive_data_rate", compressed_data_rate_mbps > 0, compressed_data_rate_mbps, 0, "Mbps"),
            self._check("radiometric_snr", snr >= float(payload["minimum_snr"]), snr, float(payload["minimum_snr"]), "ratio", comparison="minimum"),
            self._check("detector_saturation", well_fill_fraction <= float(payload["maximum_well_fill_fraction"]), well_fill_fraction, float(payload["maximum_well_fill_fraction"]), "ratio"),
            self._check("system_mtf_nyquist", system_mtf_nyquist >= float(payload["minimum_mtf_nyquist"]), system_mtf_nyquist, float(payload["minimum_mtf_nyquist"]), "ratio", comparison="minimum"),
            self._check("quantization_capacity", 2 ** int(payload["bits_per_pixel"]) >= full_well_e / max(read_noise_e, 1e-12), 2 ** int(payload["bits_per_pixel"]), full_well_e / max(read_noise_e, 1e-12), "levels", comparison="minimum"),
        ]
        failed = [item for item in checks if item["status"] == "fail"]
        return {
            "agent": "ObservationPerformanceAgent",
            "domain": "optical_imaging_payload",
            "status": "pass" if not failed else "fail",
            "selected_config": synchronized,
            "checks": checks,
            "failed_checks": failed,
            "target_ground_resolution_m": round(target_resolution_m, 6),
            "sampling_gsd_m": round(sampling_gsd_m, 6),
            "diffraction_ground_resolution_m": round(diffraction_ground_m, 6),
            "motion_smear_m": round(motion_smear_m, 6),
            "jitter_smear_m": round(jitter_smear_m, 6),
            "achieved_ground_resolution_m": round(achieved_resolution_m, 6),
            "ground_speed_m_s": round(ground_speed_m_s, 6),
            "swath_width_km": round(swath_width_km, 6),
            "line_rate_hz": round(line_rate_hz, 6),
            "raw_data_rate_mbps": round(raw_data_rate_mbps, 6),
            "compressed_data_rate_mbps": round(compressed_data_rate_mbps, 6),
            "signal_electrons": round(signal_electrons, 6),
            "signal_electrons_per_stage": round(signal_electrons_per_stage, 6),
            "tdi_stages": tdi_stages,
            "noise_electrons": round(noise_electrons, 6),
            "snr": round(snr, 6),
            "well_fill_fraction": round(well_fill_fraction, 6),
            "optical_mtf_nyquist": round(optical_mtf, 6),
            "detector_mtf_nyquist": round(detector_mtf, 6),
            "motion_mtf_nyquist": round(motion_mtf, 6),
            "jitter_mtf_nyquist": round(jitter_mtf, 6),
            "system_mtf_nyquist": round(system_mtf_nyquist, 6),
            "required_payload_mass_kg": round(required_payload_mass_kg, 6),
            "required_payload_power_w": round(required_payload_power_w, 6),
            "performance_payload_mass_kg": round(
                performance_payload_mass_kg, 6
            ),
            "performance_payload_power_w": round(
                performance_payload_power_w, 6
            ),
            "evidence_mass_floor_active": (
                required_payload_mass_kg > performance_payload_mass_kg
            ),
            "evidence_power_floor_active": (
                required_payload_power_w > performance_payload_power_w
            ),
        }

    def _communications_performance(
        self, mission_config: dict[str, Any]
    ) -> dict[str, Any]:
        return CommunicationsCapacityEvaluator().synchronize(mission_config)

    @staticmethod
    def _check(check_id: str, passed: bool, actual: float, limit: float, unit: str, comparison: str = "maximum") -> dict[str, Any]:
        return {
            "check_id": check_id,
            "status": "pass" if passed and math.isfinite(actual) else "fail",
            "actual": round(actual, 9),
            "limit": round(limit, 9),
            "unit": unit,
            "comparison": comparison,
        }

    @staticmethod
    def _sinc(value: float) -> float:
        if abs(value) < 1e-12:
            return 1.0
        return math.sin(math.pi * value) / (math.pi * value)

    @staticmethod
    def _circular_aperture_mtf(normalized_frequency: float) -> float:
        if normalized_frequency >= 1.0:
            return 0.0
        if normalized_frequency <= 0.0:
            return 1.0
        return 2.0 / math.pi * (
            math.acos(normalized_frequency)
            - normalized_frequency * math.sqrt(1.0 - normalized_frequency**2)
        )
