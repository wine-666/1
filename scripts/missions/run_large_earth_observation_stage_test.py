import json
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.agents.multi_agent import WorkflowRunner  # noqa: E402


TASK_ROOT = ROOT / "tasks" / "large_earth_observation_stage_test"


def component_review() -> dict:
    return {
        "maturity": "web_evidence_screened_concept_selection",
        "policy": (
            "Web results are P4 context. They support architecture sizing but "
            "do not constitute procurement or qualification approval."
        ),
        "selected_evidence": [
            {
                "domain": "platform_scale",
                "candidate": "HiSea-1 mass-class reference",
                "value": "185 kg Earth-observation spacecraft",
                "url": "https://en.xmu.edu.cn/info/1086/20212.htm",
                "use": "mass-class context only; SAR design is not copied",
            },
            {
                "domain": "reaction_wheel",
                "candidate": "LeoStar-class reaction wheel",
                "value": "0.14 N m torque; 5.4 N m s momentum",
                "url": (
                    "http://digitalcommons.usu.edu/smallsat/1998/all1998/4"
                ),
                "use": "ADCS capacity sizing reference",
            },
            {
                "domain": "star_tracker",
                "candidate": "Advanced Stellar Compass class",
                "value": "0.9 kg; 5.5 W; <1.4 arcsec relative error",
                "url": (
                    "http://www.sciencedirect.com/science/article/"
                    "pii/S0094576597000519"
                ),
                "use": "dual-head tracker architecture reference",
            },
            {
                "domain": "solar_array",
                "candidate": "Airbus Sparkwing/constellation array class",
                "value": "up to 200 W/m2; constellation arrays up to 7 kW",
                "url": (
                    "https://www.airbus.com/en/products-services/space/"
                    "equipment/power/solar-array-products"
                ),
                "use": "array area sizing reference",
            },
            {
                "domain": "primary_structure",
                "candidate": "7075-T6 plus CFRP/aluminum honeycomb bus",
                "value": "7075 E=71.7 GPa, density=2810 kg/m3",
                "url": "https://www.hexcel.com/Products/Honeycomb/HexWeb-Honeycomb",
                "use": (
                    "mixed-material equivalent; panel layup remains open"
                ),
            },
        ],
        "open_candidates": [
            "High-resolution optical payload product and optical bench layup",
            "GR740-class integrated onboard computer assembly",
            "5 N-class green monopropellant propulsion product",
            "Qualified battery module and deployment mechanism",
        ],
    }


def build_profile() -> dict:
    profile = load_mission_profile("leo_communications_demo")
    earth = load_mission_profile("earth_observation_leo")
    profile["scenario"].update(
        {
            "id": "large_earth_observation_stage_test",
            "family": "earth_observation",
            "central_body": "earth",
            "output_root": "tasks/large_earth_observation_stage_test",
            "maturity": "stage_concept_design",
            "proposal_mode": "deterministic",
            "mission_goal": (
                "Perform high-resolution multispectral Earth observation from "
                "sun-synchronous LEO using a hundred-kilogram-class spacecraft."
            ),
            "communication_context": "high-rate LEO ground-station downlink",
            "required_delta_v_m_s": 200.0,
            "propulsion_scope": "correction_and_maintenance",
            "component_trade_evidence": (
                "tasks/large_earth_observation_stage_test/inputs/evidence/"
                "component_trade_review.json"
            ),
            "web_search_evidence": (
                "tasks/large_earth_observation_stage_test/inputs/evidence/"
                "component_specific_web_search_evidence.json"
            ),
            "key_constraints": [
                "High-resolution imaging drives aperture, focal length, jitter, data, and power.",
                "The platform mass class is hundreds of kilograms, not a CubeSat envelope.",
                "Materials and joint knockdowns must be retained in modal screening.",
            ],
        }
    )
    profile.pop("requested_capabilities", None)
    profile["mission"].update(
        {
            "mission_name": (
                "Hundred-kilogram-class high-resolution Earth observation satellite"
            ),
            "unit_size": 12,
            "mission_lifetime_days": 1825,
            "target_orbit": "550 km sun-synchronous near-circular orbit",
            "payload": "High-resolution multispectral push-broom imager",
            "model_file_name": (
                "tasks/large_earth_observation_stage_test/outputs/cad/"
                "large_earth_observation_stage_design.step"
            ),
        }
    )
    physical = profile["platform"]["physical_assumptions"]
    physical.update(
        {
            "battery_specific_energy_wh_kg": 130.0,
            "battery_volumetric_energy_wh_l": 160.0,
            "solar_array_specific_power_w_m2": 200.0,
            "solar_array_specific_power_w_kg": 70.0,
            "power_electronics_fixed_mass_kg": 5.0,
            "power_electronics_volume_l": 4.0,
            "propellant_density_kg_l": 1.004,
            "tank_fill_fraction": 0.85,
            "propulsion_hardware_bulk_density_kg_l": 1.5,
            "subsystem_bulk_density_kg_l": {
                "payload": 0.45,
                "telecom": 0.75,
                "adcs": 0.85,
                "cdh": 0.65,
                "thermal": 0.55,
            },
            "electronics_power_density_w_l": {
                "payload": 18.0,
                "telecom": 28.0,
                "adcs": 22.0,
                "cdh": 20.0,
                "thermal": 15.0,
            },
            "target_internal_packing_fraction": 0.28,
            "preferred_bus_aspect_ratio": [1.2, 1.0, 1.4],
            "dimension_increment_mm": 50.0,
            "structure_areal_mass_kg_m2": 8.0,
            "structure_fixed_mass_kg": 15.0,
            "minimum_power_subsystem_mass_kg": 5.0,
            "operational_power_sizing": {
                "enabled": True,
                "average_load_margin_fraction": 0.25,
                "array_contingency_fraction": 0.10,
                "end_of_life_power_fraction": 0.80,
                "incidence_and_tracking_factor": 0.85,
                "maximum_operating_soc_percent": 90.0,
                "battery_contingency_fraction": 0.20,
                "array_power_increment_w": 50.0,
                "battery_capacity_increment_wh": 50.0,
                "minimum_array_power_w": 500.0,
                "minimum_battery_capacity_wh": 300.0,
            },
            "solar_array_topology": {
                "selection_mode": "ai",
                "maximum_panel_width_mm": 1100.0,
                "maximum_segment_length_mm": 1800.0,
                "inter_segment_hinge_gap_mm": 12.0,
                "inter_row_hinge_gap_mm": 12.0,
                "stowed_edge_margin_mm": 40.0,
                "stowed_inter_panel_gap_mm": 2.0,
                "internal_component_clearance_mm": 12.0,
                "enforce_internal_containment": True,
                "deployment_verification": {
                    "deployment_angle_deg": 90.0,
                    "deployment_time_s": 180.0,
                    "acceleration_fraction": 0.2,
                    "hinge_friction_torque_nm_per_wing": 0.15,
                    "harness_torque_nm_per_wing": 0.08,
                    "drive_torque_design_factor": 2.0,
                    "available_drive_torque_nm_per_wing": 1.2,
                    "latch_residual_rate_deg_s": 0.5,
                    "latch_stop_angle_deg": 2.0,
                    "allowable_latch_torque_nm_per_wing": 20.0,
                    "root_hinge_standoff_mm": 60.0,
                    "panel_structural_depth_mm": 20.0,
                    "minimum_sweep_clearance_mm": 25.0,
                    "cable_service_loop_radius_mm": 40.0,
                    "minimum_cable_bend_radius_mm": 25.0,
                    "predicted_branch_mismatch_deg": 1.0,
                    "allowable_branch_mismatch_deg": 3.0,
                    "panel_equivalent_modulus_pa": 2.0e10,
                    "deployed_joint_stiffness_retention": 0.05,
                    "minimum_deployed_first_mode_hz": 0.5,
                },
            },
        }
    )
    profile["platform"].update(
        {
            "class": "hundred_kg_high_resolution_eo_platform",
            "sizing_mode": "mass_optimized_unconstrained_volume",
        }
    )
    profile["platform"]["material_model"] = {
        "equivalent_poisson_ratio": 0.28,
        "primary_panel_thickness_mm": 25.0,
        "load_bearing_facesheet_equivalent_thickness_mm": 2.0,
        "internal_deck_load_bearing_thickness_mm": 2.0,
        "internal_deck_structural_depth_mm": 20.0,
        "primary_panel_unsupported_width_mm": 450.0,
        "primary_panel_architecture": "aluminum_cfrp_facesheets_with_aluminum_honeycomb_core_equivalent",
        "stiffness_factors": {
            "joint_efficiency": 0.65,
            "cutout_stiffness_retention": 0.75,
            "load_path_panel_coverage": 0.70,
            "boundary_and_mount_flexibility": 0.40,
        },
        "strength_factors": {
            "joint_strength_retention": 0.60,
            "local_detail_retention": 0.60,
        },
        "component_materials": {
            "structure": "aluminum_cfrp_honeycomb_primary_structure",
            "solar_array": "cfrp_aluminum_honeycomb",
            "deployable": "titanium_6al4v_and_steel",
            "payload": "cfrp_optical_bench_aluminum_electronics",
            "power": "lithium_ion_pack_fr4_aluminum",
            "avionics": "fr4_aluminum_electronics",
            "adcs": "aluminum_steel_electronics",
            "propulsion": "titanium_6al4v_tank_and_aluminum_valves",
            "propulsion_hot_structure": "nickel_superalloy_hot_thruster_screening",
            "telecom": "rf_laminate_copper_aluminum",
        },
    }
    profile["platform"]["structural_joint_model"] = {
        "maturity": "pdr_local_joint_screening",
        "evidence_class": (
            "engineering_assumption_pending_fastener_supplier_and_joint_test"
        ),
        "fasteners_per_deck": 16,
        "bolt_nominal_diameter_mm": 5.0,
        "bolt_tensile_stress_area_mm2": 14.2,
        "hole_diameter_mm": 5.5,
        "washer_outer_diameter_mm": 12.0,
        "bracket_thickness_mm": 4.0,
        "fastener_edge_distance_mm": 10.0,
        "potted_insert_diameter_mm": 45.0,
        "preload_per_fastener_n": 8000.0,
        "preload_retention_factor": 0.75,
        "interface_friction_coefficient": 0.20,
    }

    profile["budgets"]["payload"] = {
        "target_ground_resolution_m": 1.0,
        "focal_length_mm": 3025.0,
        "aperture_mm": 450.0,
        "pixel_pitch_um": 5.5,
        "cross_track_pixels": 8192,
        "spectral_bands": 6,
        "bits_per_pixel": 14,
        "compression_ratio": 12.0,
        "exposure_time_ms": 0.05,
        "tdi_stages": 256,
        "jitter_estimate_urad": 0.5,
        "reference_wavelength_nm": 650.0,
        "spectral_bandwidth_um": 0.05,
        "reference_radiance_w_m2_sr_um": 40.0,
        "optical_throughput": 0.45,
        "quantum_efficiency": 0.65,
        "read_noise_e": 12.0,
        "dark_current_e_s": 100.0,
        "full_well_e": 100000.0,
        "minimum_snr": 100.0,
        "maximum_well_fill_fraction": 0.85,
        "minimum_mtf_nyquist": 0.10,
        "base_payload_mass_kg": 60.0,
        "optical_areal_density_kg_m2": 80.0,
        "minimum_payload_mass_kg": 70.0,
        "base_payload_power_w": 300.0,
        "processing_power_w_per_raw_mbps": 0.02,
        "minimum_payload_power_w": 400.0,
        "platform_hot_case_internal_power_w": 180.0,
    }
    profile["budgets"]["mass"] = {
        "objective": "minimize_wet_mass",
        "reference_mass_kg": 250.0,
        "system_limit_kg": None,
        "subsystems_kg": {
            "payload": 70.0,
            "structure": 35.0,
            "power": 30.0,
            "adcs": 20.0,
            "telecom": 18.0,
            "propulsion": 25.0,
            "cdh": 12.0,
            "thermal": 15.0,
        },
    }
    profile["budgets"]["power"] = {
        "payload_power_w": 400.0,
        "bus_power_w": 80.0,
        "telecom_power_w": 220.0,
        "adcs_power_w": 80.0,
        "thermal_power_w": 60.0,
        "propulsion_power_w": 80.0,
        "solar_array_power_w": 3200.0,
        "eclipse_duration_min": 36.0,
        "battery_capacity_wh": 3000.0,
        "solar_array_tracking_limit_deg": 90.0,
        "solar_array_tracking_rate_deg_s": 1.0,
        "maximum_tracking_saturation_fraction": 0.5,
    }
    profile["budgets"]["telecom"] = {
        "transmit_power_w": 40.0,
        "power_amplifier_efficiency": 0.45,
        "electronics_power_w": 80.0,
        "tx_antenna_gain_dbi": 35.0,
        "rx_antenna_gain_dbi": 45.0,
        "frequency_ghz": 26.0,
        "distance_km": 2500.0,
        "required_margin_db": 3.0,
        "downlink_information_rate_mbps": 1200.0,
        "receiver_system_noise_temperature_k": 500.0,
        "required_eb_n0_db": 8.0,
        "atmospheric_loss_db": 3.0,
        "polarization_loss_db": 0.5,
        "implementation_loss_db": 2.0,
        "weather_availability_margin_db": 6.0,
        "other_path_loss_db": 0.0,
        "antenna_architecture": "parabolic_reflector",
        "antenna_aperture_efficiency": 0.60,
        "antenna_diameter_margin_fraction": 0.05,
        "antenna_diameter_increment_mm": 10.0,
        "antenna_focal_ratio": 0.40,
        "maximum_antenna_pointing_error_deg": 0.20,
        "antenna_pointing_safety_factor": 2.0,
        "reflector_areal_density_kg_m2": 6.0,
        "feed_and_gimbal_mass_kg": 3.0,
        "maximum_stowed_antenna_protrusion_mm": 180.0,
        "stowed_reflector_stack_depth_mm": 150.0,
        "gimbal_stack_depth_mm": 30.0,
        "reflector_material": "cfrp_aluminum_honeycomb_rf_reflector",
        "feed_material": "aluminum_copper_ka_band_feed",
        "antenna_mounting_face": "negative_y",
        "antenna_deployment_mode": "deployable_dual_axis_reflector",
        "ground_station_architecture": "dual_site_medium_gateway_network",
        "ground_station_count": 2,
        "ground_terminal_aperture_m": 0.80,
        "ground_terminal_aperture_efficiency": 0.65,
        "ground_terminal_gain_consistency_tolerance_db": 0.50,
        "ground_station_candidate_site_ids": [
            "candidate_gateway_site_east",
            "candidate_gateway_site_west",
        ],
        "ground_link_availability_target": 0.99,
        "ground_rain_model": "ITU-R_P.618_screening_pending_site_coordinates",
        "ground_segment_evidence_maturity": "pdr_assumption_pending_site_and_terminal_selection",
        "ground_segment_source_ids": [
            "ITU-R-P.618-PROPAGATION-SCREENING",
            "CLASSICAL-PARABOLIC-APERTURE-GAIN",
            "MISSION-STAGE-GROUND-SEGMENT-ASSUMPTIONS",
        ],
        "antenna_deployment_verification": {
            "moving_mass_fraction": 0.80,
            "hinge_axis_offset_m": 0.40,
            "deployment_angle_deg": 90.0,
            "deployment_time_s": 120.0,
            "acceleration_fraction": 0.20,
            "hinge_friction_torque_nm": 0.25,
            "harness_torque_nm": 0.10,
            "drive_torque_design_factor": 2.0,
            "available_drive_torque_nm": 1.5,
            "hold_down_launch_load_factor_g": 15.0,
            "hold_down_design_factor": 1.5,
            "allowable_hold_down_moment_nm": 500.0,
            "latch_residual_rate_deg_s": 1.0,
            "latch_stop_angle_deg": 2.0,
            "allowable_latch_torque_nm": 10.0,
            "cable_service_loop_radius_mm": 45.0,
            "minimum_cable_bend_radius_mm": 30.0,
            "feed_support_synchronization_error_deg": 0.5,
            "allowable_feed_support_synchronization_error_deg": 1.5,
            "minimum_sweep_clearance_mm": 25.0,
            "deployed_rotational_stiffness_nm_rad": 250.0,
            "minimum_deployed_first_mode_hz": 1.0,
            "pointing_disturbance_torque_nm": 0.02,
            "pointing_dynamic_amplification_factor": 1.5,
            "antenna_structural_jitter_allocation_deg": 0.05,
            "source_ids": [
                "MISSION-STAGE-REFLECTOR-DEPLOYMENT-PDR-ASSUMPTIONS",
                "CLASSICAL-RIGID-BODY-ROTATIONAL-DYNAMICS",
            ],
        },
        "antenna_assumption_source_ids": [
            "CLASSICAL-PARABOLIC-APERTURE-GAIN",
            "BENCHMARK-KA-BAND-REFLECTOR-MATERIAL",
            "MISSION-STAGE-KA-LINK-ASSUMPTIONS",
        ],
    }
    profile["budgets"]["propulsion"] = {
        "dry_mass_kg": 220.0,
        "propellant_mass_kg": 15.0,
        "auto_size_propellant": True,
        "propellant_design_factor": 1.10,
        "align_thrust_axis_to_center_of_mass": True,
        "tank_thruster_hardware_mass_kg": 20.0,
        "specific_impulse_s": 220.0,
        "thrust_n": 5.0,
        "thrust_sizing_mode": "mission_timed_architecture_trade",
        "thrust_design_factor": 1.5,
        "propellant_model": "hydrazine_classical_screening",
        "scheduled_event_delta_v_m_s": 0.5,
        "maneuver_window_s": 300.0,
        "minimum_propellant_reserve_kg": 2.0,
        "operation_power_w": 80.0,
    }
    profile["budgets"]["thermal"].update(
        {
            "absorptivity": 0.55,
            "emissivity": 0.86,
            "projected_sun_area_m2": 1.2,
            "radiating_area_m2": 3.0,
            "hot_case_internal_power_w": 580.0,
            "cold_case_internal_power_w": 120.0,
            "heater_peak_power_w": 500.0,
        }
    )
    profile["budgets"]["adcs"].update(
        {
            "payload_pointing_requirement_deg": 0.02,
            "payload_pointing_estimate_deg": 0.01,
            "antenna_pointing_requirement_deg": 0.3,
            "antenna_pointing_estimate_deg": 0.1,
            "required_slew_rate_deg_s": 0.2,
            "max_slew_rate_deg_s": 0.8,
            "reaction_wheel_torque_nm": 0.14,
            "reaction_wheel_momentum_nms": 5.4,
            "settling_time_s": 30.0,
            "minimum_stable_imaging_time_s": 120.0,
        }
    )
    profile["system_robustness"] = {
        "maturity": "pdr_deterministic_robustness_screening",
        "evidence_class": (
            "engineering_uncertainty_assumptions_pending_supplier_and_test_data"
        ),
        "source_ids": [],
        "uncertainty": {
            "mass_growth_fraction": 0.10,
            "average_load_growth_fraction": 0.10,
            "solar_generation_loss_fraction": 0.10,
            "battery_capacity_loss_fraction": 0.20,
            "eclipse_energy_growth_fraction": 0.15,
            "telecom_link_degradation_db": 1.0,
            "available_delta_v_loss_fraction": 0.05,
            "required_delta_v_growth_fraction": 0.05,
            "thermal_model_error_c": 3.0,
            "pointing_error_growth_fraction": 0.25,
            "slew_capability_loss_fraction": 0.10,
            "slew_requirement_growth_fraction": 0.10,
            "battery_soc_margin_loss_percent": 5.0,
            "storage_capacity_loss_fraction": 0.10,
            "generated_data_growth_fraction": 0.15,
        },
        "recovery": {
            "enabled": True,
            "maturity": "pdr_bounded_automatic_recovery",
            "evidence_class": (
                "engineering_recovery_policy_pending_supplier_and_test_validation"
            ),
            "target_robust_margin": {"telecom_link_margin": 1.0},
            "allowed_automatic_actions": [
                "antenna_aperture_reserve",
                "solar_array_power_reserve",
                "battery_capacity_reserve",
            ],
            "action_preference": [
                "antenna_aperture_reserve",
                "solar_array_power_reserve",
                "battery_capacity_reserve",
                "transmit_power_growth",
            ],
            "maximum_transmit_power_growth_fraction": 0.50,
            "maximum_solar_array_power_growth_fraction": 0.50,
            "maximum_battery_capacity_growth_fraction": 0.50,
        },
    }

    profile["operations"] = earth["operations"]
    profile["operations"]["assumptions"].update(
        {
            "maturity": "stage_design_assumption",
            "storage_capacity_gb": 4096.0,
            "payload_compressed_data_rate_mbps": 400.0,
            "downlink_effective_rate_mbps": 1200.0,
            "initial_battery_soc_percent": 85.0,
            "minimum_battery_soc_percent": 25.0,
            "solar_generation_efficiency": 0.75,
        }
    )
    profile["operations"]["schedule"]["mode_definitions"][
        "orbit_correction"
    ]["active_loads"] = ["bus", "thermal", "adcs", "propulsion"]
    profile["operations"]["schedule"]["opportunity_sources"] = [
        {
            "mode": "payload_imaging",
            "duration_min": 8,
            "priority": 100,
            "source_id": "imaging_target",
        },
        {
            "mode": "high_gain_downlink",
            "duration_min": 6,
            "priority": 90,
            "source_id": "ground_station",
            "after_mode": "payload_imaging",
        },
    ]
    profile["long_horizon"] = earth["long_horizon"]
    profile["long_horizon"]["downlink"]["max_duration_min"] = 12
    profile["requirements"] = {
        "request_id": "large_earth_observation_stage_test",
        "source_text": (
            "Hundred-kilogram-class Earth observation satellite with a "
            "Starlink-like platform mass scale."
        ),
        "compiler": "stage_test_profile_builder_v1",
        "status": "draft_with_gaps",
        "gaps": component_review()["open_candidates"],
        "conflicts": [],
        "requirements": [
            {
                "requirement_id": "REQ-MIS-001",
                "category": "mission",
                "statement": "Perform high-resolution Earth observation from LEO.",
                "value": "earth_observation",
                "unit": None,
                "source": "user",
                "status": "parsed",
                "mapped_paths": ["scenario.family"],
                "verification_rules": ["observation_resolution_gate"],
            },
            {
                "requirement_id": "REQ-SYS-001",
                "category": "platform",
                "statement": "Use a hundred-kilogram-class unconstrained-volume platform.",
                "value": "hundred_kg_class",
                "unit": None,
                "source": "user",
                "status": "parsed",
                "mapped_paths": ["platform.class", "budgets.mass.objective"],
                "verification_rules": [
                    "physics_conservation_gate",
                    "cad_geometry_gate",
                ],
            },
            {
                "requirement_id": "REQ-ORB-001",
                "category": "orbit",
                "statement": "Operate in the declared 550 km-class LEO and preserve analytical-to-numerical orbit consistency.",
                "value": 550.0,
                "unit": "km",
                "source": "user_and_stage_baseline",
                "status": "parsed",
                "mapped_paths": [
                    "operations.environment.orbit.altitude_km",
                    "mission.target_orbit",
                ],
                "verification_rules": [
                    "operations_orbit_period_consistency",
                    "engineering_simulation_gate",
                ],
            },
            {
                "requirement_id": "REQ-PLD-001",
                "category": "payload_performance",
                "statement": "Close optical resolution, image stability, payload interfaces, and schedulable payload modes.",
                "value": True,
                "unit": None,
                "source": "user",
                "status": "parsed",
                "mapped_paths": [
                    "budgets.payload.target_ground_resolution_m",
                    "budgets.payload.jitter_estimate_urad",
                ],
                "verification_rules": [
                    "observation_resolution_gate",
                    "payload_interface_closure_gate",
                    "payload_mode_matrix_gate",
                    "adcs_payload_pointing_margin",
                ],
            },
            {
                "requirement_id": "REQ-PWR-001",
                "category": "power",
                "statement": "Close time-resolved solar generation, eclipse storage, and minimum battery state of charge.",
                "value": True,
                "unit": None,
                "source": "derived_engineering",
                "status": "parsed",
                "mapped_paths": [
                    "budgets.power.solar_array_power_w",
                    "budgets.power.battery_capacity_wh",
                    "operations.assumptions.minimum_battery_soc_percent",
                ],
                "verification_rules": [
                    "power_generation_margin_non_negative",
                    "battery_margin_non_negative",
                    "operations_battery_soc_margin",
                    "attitude_solar_power_gate",
                ],
            },
            {
                "requirement_id": "REQ-DAT-001",
                "category": "data_and_communications",
                "statement": "Close payload data generation, storage, directional downlink, and long-horizon mandatory requests.",
                "value": True,
                "unit": None,
                "source": "user_and_derived_engineering",
                "status": "parsed",
                "mapped_paths": [
                    "operations.assumptions.storage_capacity_gb",
                    "budgets.telecom.frequency_ghz",
                    "long_horizon.duration_days",
                ],
                "verification_rules": [
                    "telecom_link_margin",
                    "operations_storage_margin",
                    "operations_data_backlog",
                    "long_horizon_mandatory_completion",
                ],
            },
            {
                "requirement_id": "REQ-ADCS-001",
                "category": "attitude_control",
                "statement": "Meet payload pointing, antenna pointing, slew, settling, and stable-imaging requirements.",
                "value": True,
                "unit": None,
                "source": "derived_engineering",
                "status": "parsed",
                "mapped_paths": [
                    "budgets.adcs.payload_pointing_requirement_deg",
                    "budgets.adcs.antenna_pointing_requirement_deg",
                    "budgets.adcs.required_slew_rate_deg_s",
                ],
                "verification_rules": [
                    "attitude_payload_dynamics_gate",
                    "adcs_payload_pointing_margin",
                    "adcs_antenna_pointing_margin",
                    "adcs_slew_rate_margin",
                ],
            },
            {
                "requirement_id": "REQ-PROP-001",
                "category": "propulsion",
                "statement": "Close lifetime delta-v, timed maneuver, redundant architecture, physical flowpath, and final-mass single-failure thrust.",
                "value": True,
                "unit": None,
                "source": "user_and_derived_engineering",
                "status": "parsed",
                "mapped_paths": [
                    "scenario.required_delta_v_m_s",
                    "budgets.propulsion.scheduled_event_delta_v_m_s",
                    "budgets.propulsion.maneuver_window_s",
                    "budgets.propulsion.thrust_design_factor",
                ],
                "verification_rules": [
                    "propulsion_delta_v_margin",
                    "propulsion_transient_gate",
                    "propulsion_architecture_gate",
                    "propulsion_geometry_gate",
                ],
            },
            {
                "requirement_id": "REQ-THM-001",
                "category": "thermal",
                "statement": "Keep all thermal nodes within operating limits with closed heater energy accounting.",
                "value": True,
                "unit": None,
                "source": "derived_engineering",
                "status": "parsed",
                "mapped_paths": [
                    "budgets.thermal.min_operating_temp_c",
                    "budgets.thermal.max_operating_temp_c",
                    "budgets.thermal.heater_peak_power_w",
                ],
                "verification_rules": [
                    "transient_thermal_gate",
                    "thermal_hot_case_below_limit",
                    "thermal_cold_case_above_limit",
                    "physics_conservation_gate",
                ],
            },
            {
                "requirement_id": "REQ-STR-001",
                "category": "structure_and_cad",
                "statement": "Close physical sizing, internal containment, deployed and stowed geometry, material differentiation, and structural screening.",
                "value": True,
                "unit": None,
                "source": "derived_engineering",
                "status": "parsed",
                "mapped_paths": [
                    "platform.sizing_mode",
                    "platform.physical_assumptions.solar_array_topology.internal_component_clearance_mm",
                    "platform.material_model",
                    "platform.structural_joint_model",
                ],
                "verification_rules": [
                    "operational_platform_resizing_gate",
                    "engineering_simulation_gate",
                    "cad_geometry_gate",
                    "cad_internal_layout_gate",
                    "cad_stowed_configuration_gate",
                ],
            },
            {
                "requirement_id": "REQ-OPS-001",
                "category": "operations",
                "statement": "Schedule all required imaging and downlink opportunities without unmet load, storage overflow, or unresolved backlog.",
                "value": True,
                "unit": None,
                "source": "derived_engineering",
                "status": "parsed",
                "mapped_paths": [
                    "operations.schedule.strategy",
                    "operations.schedule.opportunity_sources",
                    "long_horizon.mission_requests",
                ],
                "verification_rules": [
                    "operations_all_opportunities_scheduled",
                    "operations_unmet_load",
                    "operations_storage_overflow",
                    "long_horizon_optimization_post_solve",
                ],
            },
        ],
    }
    profile["design_contract"] = {
        "soft_objectives": [
            {
                "objective_id": "OBJ-MASS-001",
                "domain": "mass",
                "objective": "minimize_wet_mass_after_physical_closure",
                "priority": 100,
                "mapped_path": "budgets.mass.objective",
            },
            {
                "objective_id": "OBJ-SOLAR-001",
                "domain": "solar_array",
                "objective": "minimize_deployed_span_and_joint_complexity_after_area_closure",
                "priority": 80,
                "mapped_path": "platform.physical_assumptions.solar_array_topology.selection_mode",
            },
            {
                "objective_id": "OBJ-PROP-001",
                "domain": "propulsion",
                "objective": "minimize_installed_thrust_and_hardware_after_timed_maneuver_and_single_failure_closure",
                "priority": 80,
                "mapped_path": "budgets.propulsion.thrust_sizing_mode",
            },
        ],
        "assumptions": [
            {
                "assumption_id": "ASM-LAUNCH-001",
                "domain": "mission",
                "statement": "The launch vehicle performs primary orbit insertion.",
                "source_path": "scenario.propulsion_assumption",
            },
            {
                "assumption_id": "ASM-PROP-001",
                "domain": "propulsion",
                "statement": "Classical hydrazine properties are screening values, not procurement specifications.",
                "source_path": "budgets.propulsion.propellant_model",
            },
            {
                "assumption_id": "ASM-CAD-001",
                "domain": "structure",
                "statement": "Current CAD is an interface-aware envelope model rather than a manufacturing assembly.",
                "source_path": "scenario.maturity",
            },
        ],
        "open_items": [
            {
                "open_item_id": "OPEN-PROP-001",
                "domain": "propulsion",
                "statement": "Allocate electric-propulsion power before a Starlink-like Hall or hybrid architecture can be selected.",
                "closure_evidence": "power-coupled electric propulsion architecture trade",
            },
            {
                "open_item_id": "OPEN-SOLAR-001",
                "domain": "solar_array",
                "statement": "Verify deployment sweep, drive torque, latch shock, cable routing, and flexible dynamics.",
                "closure_evidence": "deployment multibody and flexible-structure simulation",
            },
            {
                "open_item_id": "OPEN-CAD-001",
                "domain": "structure",
                "statement": "Replace subsystem envelopes with fasteners, contacts, routing, tolerances, and maintainable assembly interfaces.",
                "closure_evidence": "E3/CDR-supporting assembly CAD and FEM",
            },
        ],
        "open_item_closure": [
            {
                "open_item_id": "OPEN-PROP-001",
                "method": "state_conditions",
                "target_maturity": "pdr_support",
                "rationale": "The selected formal baseline is a physics-gated chemical monopropellant architecture; electric-propulsion power allocation is not applicable unless a Hall or hybrid option is selected in a future trade.",
                "conditions": [
                    {
                                "path": "propulsion_architecture.status",
                        "allowed": ["pass"],
                    },
                    {
                                "path": "propulsion_architecture.selected_architecture.architecture_family",
                        "allowed": ["chemical_monopropellant_cluster"],
                    },
                    {
                                "path": "propulsion_architecture.selected_architecture.lifetime_delta_v_channel",
                        "allowed": ["chemical_monopropellant"],
                    },
                ],
            },
            {
                "open_item_id": "OPEN-SOLAR-001",
                "method": "state_conditions",
                "target_maturity": "pdr_support",
                "rationale": "The analytical deployment model closes sweep clearance, drive torque, latch energy, cable bend, branch synchronization, and deployed flexible-mode screening; supplier correlation and deployment testing remain CDR work.",
                "conditions": [
                    {
                        "path": "solar_array_deployment.status",
                        "allowed": ["pass"],
                    },
                    {
                        "path": "solar_array_deployment.maturity",
                        "allowed": ["pdr_analytical_deployment_screening"],
                    },
                ],
            },
            {
                "open_item_id": "OPEN-REQ-001",
                "method": "product_evidence",
                "target_maturity": "pdr_support",
                "minimum_maturity": "candidate_discovered",
                "required_domains": ["optical_payload"],
                "rationale": "The declared PDR product-knowledge target is met; detailed optical-bench layup remains an evidence-promotion and CDR task.",
            },
            {
                "open_item_id": "OPEN-REQ-002",
                "method": "product_evidence",
                "target_maturity": "pdr_support",
                "minimum_maturity": "candidate_discovered",
                "required_domains": ["onboard_computer"],
                "rationale": "Official GR740-class source evidence satisfies the declared PDR candidate target without promoting procurement values.",
            },
            {
                "open_item_id": "OPEN-REQ-003",
                "method": "state_conditions",
                "target_maturity": "pdr_support",
                "rationale": "The 5 N product search is not applicable to the selected 4 x 0.5 N architecture; any future 5 N selection reopens this item.",
                "conditions": [
                    {
                                "path": "propulsion_architecture.status",
                        "allowed": ["pass"],
                    },
                    {
                                "path": "propulsion_architecture.selected_architecture.unit_thrust_n",
                        "allowed": [0.5],
                    },
                ],
            },
            {
                "open_item_id": "OPEN-REQ-004",
                "method": "product_evidence",
                "target_maturity": "pdr_support",
                "minimum_maturity": "candidate_discovered",
                "required_domains": [
                    "battery_module",
                    "solar_array_deployment_mechanism",
                ],
                "rationale": "Both battery and deployment-mechanism candidate evidence meet the declared PDR knowledge target; qualification and deployment dynamics remain separate downstream gates.",
            },
        ],
    }
    profile["simulation_overrides"] = {
        "backends": {
            "structure": {
                "fem": {
                    "timeout_seconds": 300,
                    "assembly_mesh_min_mm": 30.0,
                    "assembly_mesh_max_mm": 100.0,
                    "equivalent_mesh_size_mm": 50.0,
                }
            }
        }
    }
    profile["product_evidence"] = {
        "release_target": "pdr_support",
        "required_maturity": "candidate_discovered",
        "parameter_promotion_allowed_priorities": ["P0", "P1", "P2", "P3"],
        "budget_reconciliation_allowed_target_prefixes": [
            "budgets.mass.subsystems_kg.",
            "budgets.power.",
        ],
        "web_evidence_file": (
            "tasks/large_earth_observation_stage_test/inputs/evidence/"
            "component_specific_web_search_evidence.json"
        ),
        "items": [
            {
                "evidence_id": "EVID-PLD-001",
                "domain": "optical_payload",
                "gap_statement": "High-resolution optical payload product and optical bench layup",
                "search_id": "optical_payload",
                "target_maturity": "candidate_discovered",
                "relevance_tokens": [
                    "satlantis",
                    "isim",
                    "simera sense",
                    "hyperscape",
                    "naomi",
                ],
                "official_domains": [
                    "satlantis.com",
                    "simerasense.com",
                    "sodern.com",
                ],
                "method_sources": ["spacecraft_systems_engineering_9781441976710"],
                "required_attributes": [
                    "aperture_mm",
                    "mass_kg",
                    "power_w",
                    "envelope_mm",
                    "mounting_interface",
                    "mounting_footprint_mm",
                    "service_keepout_mm",
                    "thermal_contact_area_mm2",
                    "operating_temperature_c",
                    "first_mode_hz",
                ],
                "design_bindings": {
                    "aperture_mm": {"path": "product_interfaces.optical_payload.aperture_mm", "unit": "mm"},
                    "mass_kg": {"path": "product_interfaces.optical_payload.mass_kg", "unit": "kg"},
                    "power_w": {"path": "product_interfaces.optical_payload.power_w", "unit": "W"},
                    "envelope_mm": {"path": "product_interfaces.optical_payload.envelope_mm", "unit": "mm"},
                    "mounting_interface": {"path": "product_interfaces.optical_payload.mounting_interface", "unit": "text"},
                    "mounting_footprint_mm": {"path": "product_interfaces.optical_payload.mounting_footprint_mm", "unit": "mm"},
                    "service_keepout_mm": {"path": "product_interfaces.optical_payload.service_keepout_mm", "unit": "mm"},
                    "thermal_contact_area_mm2": {"path": "product_interfaces.optical_payload.thermal_contact_area_mm2", "unit": "mm2"},
                    "operating_temperature_c": {"path": "product_interfaces.optical_payload.operating_temperature_c", "unit": "degC_range"},
                    "first_mode_hz": {"path": "product_interfaces.optical_payload.first_mode_hz", "unit": "Hz"},
                },
                "budget_reconciliation": [
                    {"assembly_attribute": "installed_mass_kg", "target_path": "budgets.mass.subsystems_kg.payload", "mode": "minimum", "factor": 1.15},
                    {"assembly_attribute": "active_power_w", "target_path": "budgets.power.payload_power_w", "mode": "minimum", "factor": 1.10},
                ],
                "assembly_integration": {
                    "quantity": {"mode": "fixed", "value": 1},
                    "active_quantity": {"mode": "installed"},
                    "aggregates": {
                        "installed_mass_kg": {"attribute": "mass_kg", "quantity": "installed"},
                        "active_power_w": {"attribute": "power_w", "quantity": "active"},
                    },
                },
                "geometry_integration": {
                    "mode": "single",
                    "envelope_attribute": "envelope_mm",
                    "target_component": "payload_camera",
                    "volume_domain": "payload",
                    "volume_allowance_factor": 1.05,
                },
                "installed_interface_integration": {
                    "mounting_footprint_attribute": "mounting_footprint_mm",
                    "service_keepout_attribute": "service_keepout_mm",
                    "thermal_contact_area_attribute": "thermal_contact_area_mm2",
                },
            },
            {
                "evidence_id": "EVID-CDH-001",
                "domain": "onboard_computer",
                "gap_statement": "GR740-class integrated onboard computer assembly",
                "search_id": "onboard_computer",
                "target_maturity": "candidate_discovered",
                "relevance_tokens": ["gr740", "gaisler"],
                "official_domains": ["gaisler.com", "frontgrade.com"],
                "method_sources": ["onboard_computers_software_operations_2012"],
                "required_attributes": [
                    "assembly_mass_kg",
                    "power_w",
                    "envelope_mm",
                    "data_interfaces",
                    "radiation_rating",
                    "operating_temperature_c",
                ],
                "design_bindings": {
                    "assembly_mass_kg": {"path": "product_interfaces.onboard_computer.assembly_mass_kg", "unit": "kg"},
                    "power_w": {"path": "product_interfaces.onboard_computer.power_w", "unit": "W"},
                    "envelope_mm": {"path": "product_interfaces.onboard_computer.envelope_mm", "unit": "mm"},
                    "data_interfaces": {"path": "product_interfaces.onboard_computer.data_interfaces", "unit": "list"},
                    "radiation_rating": {"path": "product_interfaces.onboard_computer.radiation_rating", "unit": "text"},
                    "operating_temperature_c": {"path": "product_interfaces.onboard_computer.operating_temperature_c", "unit": "degC_range"},
                },
                "budget_reconciliation": [
                    {"assembly_attribute": "installed_mass_kg", "target_path": "budgets.mass.subsystems_kg.cdh", "mode": "minimum", "factor": 1.15},
                    {"assembly_attribute": "active_power_w", "target_path": "budgets.power.bus_power_w", "mode": "minimum", "factor": 1.15},
                ],
            },
            {
                "evidence_id": "EVID-PROP-001",
                "domain": "green_monopropellant_thruster",
                "gap_statement": "5 N-class green monopropellant propulsion product",
                "search_id": "green_monopropellant_thruster",
                "target_maturity": "candidate_discovered",
                "relevance_tokens": ["ecaps", "hpgp", "lmp-103s"],
                "official_domains": ["bradford-space.com"],
                "method_sources": ["ecss_propulsion_general_requirements_2008"],
                "required_attributes": [
                    "nominal_thrust_n",
                    "specific_impulse_s",
                    "mass_flow_kg_s",
                    "feed_pressure_mpa",
                    "thruster_mass_kg",
                    "envelope_mm",
                    "thermal_interface",
                    "mounting_footprint_mm",
                    "service_keepout_mm",
                    "thermal_contact_area_mm2",
                ],
                "design_bindings": {
                    "nominal_thrust_n": {"path": "product_interfaces.green_monopropellant_thruster.nominal_thrust_n", "unit": "N"},
                    "specific_impulse_s": {"path": "product_interfaces.green_monopropellant_thruster.specific_impulse_s", "unit": "s"},
                    "mass_flow_kg_s": {"path": "product_interfaces.green_monopropellant_thruster.mass_flow_kg_s", "unit": "kg/s"},
                    "feed_pressure_mpa": {"path": "product_interfaces.green_monopropellant_thruster.feed_pressure_mpa", "unit": "MPa"},
                    "thruster_mass_kg": {"path": "product_interfaces.green_monopropellant_thruster.thruster_mass_kg", "unit": "kg"},
                    "envelope_mm": {"path": "product_interfaces.green_monopropellant_thruster.envelope_mm", "unit": "mm"},
                    "thermal_interface": {"path": "product_interfaces.green_monopropellant_thruster.thermal_interface", "unit": "text"},
                    "mounting_footprint_mm": {"path": "product_interfaces.green_monopropellant_thruster.mounting_footprint_mm", "unit": "mm"},
                    "service_keepout_mm": {"path": "product_interfaces.green_monopropellant_thruster.service_keepout_mm", "unit": "mm"},
                    "thermal_contact_area_mm2": {"path": "product_interfaces.green_monopropellant_thruster.thermal_contact_area_mm2", "unit": "mm2"},
                },
                "assembly_integration": {
                    "quantity": {"mode": "path", "path": "budgets.propulsion.thruster_count"},
                    "active_quantity": {"mode": "installed"},
                    "compatibility_checks": [
                        {"attribute": "nominal_thrust_n", "state_path": "budgets.propulsion.unit_thrust_n", "tolerance": 1.0e-6},
                    ],
                    "aggregates": {
                        "installed_thruster_mass_kg": {"attribute": "thruster_mass_kg", "quantity": "installed"},
                        "installed_total_thrust_n": {"attribute": "nominal_thrust_n", "quantity": "installed"},
                    },
                },
                "geometry_integration": {
                    "mode": "distributed_units",
                    "envelope_attribute": "envelope_mm",
                    "target_component": "main_thruster_hardware_body",
                    "volume_domain": "propulsion",
                    "volume_allowance_factor": 1.10,
                },
                "installed_interface_integration": {
                    "mounting_footprint_attribute": "mounting_footprint_mm",
                    "service_keepout_attribute": "service_keepout_mm",
                    "thermal_contact_area_attribute": "thermal_contact_area_mm2",
                    "containment_axes": [0, 1],
                },
                "budget_reconciliation": [
                    {"assembly_attribute": "installed_thruster_mass_kg", "target_path": "budgets.propulsion.tank_thruster_hardware_mass_kg", "mode": "minimum", "factor": 1.20},
                ],
            },
            {
                "evidence_id": "EVID-PWR-001",
                "domain": "battery_module",
                "gap_statement": "Qualified spacecraft battery module",
                "search_id": "battery_module",
                "target_maturity": "candidate_discovered",
                "relevance_tokens": ["enersys", "space battery", "satellite battery"],
                "official_domains": ["enersys.com", "saft.com"],
                "method_sources": ["nasa_lithium_ion_battery_space_guidelines_2009"],
                "required_attributes": [
                    "usable_energy_wh",
                    "nominal_voltage_v",
                    "mass_kg",
                    "envelope_mm",
                    "continuous_power_w",
                    "cycle_life",
                    "operating_temperature_c",
                    "mounting_footprint_mm",
                    "service_keepout_mm",
                    "thermal_contact_area_mm2",
                ],
                "design_bindings": {
                    "usable_energy_wh": {"path": "product_interfaces.battery_module.usable_energy_wh", "unit": "Wh"},
                    "nominal_voltage_v": {"path": "product_interfaces.battery_module.nominal_voltage_v", "unit": "V"},
                    "mass_kg": {"path": "product_interfaces.battery_module.mass_kg", "unit": "kg"},
                    "envelope_mm": {"path": "product_interfaces.battery_module.envelope_mm", "unit": "mm"},
                    "continuous_power_w": {"path": "product_interfaces.battery_module.continuous_power_w", "unit": "W"},
                    "cycle_life": {"path": "product_interfaces.battery_module.cycle_life", "unit": "cycles"},
                    "operating_temperature_c": {"path": "product_interfaces.battery_module.operating_temperature_c", "unit": "degC_range"},
                    "mounting_footprint_mm": {"path": "product_interfaces.battery_module.mounting_footprint_mm", "unit": "mm"},
                    "service_keepout_mm": {"path": "product_interfaces.battery_module.service_keepout_mm", "unit": "mm"},
                    "thermal_contact_area_mm2": {"path": "product_interfaces.battery_module.thermal_contact_area_mm2", "unit": "mm2"},
                },
                "budget_reconciliation": [
                    {"assembly_attribute": "installed_mass_kg", "target_path": "budgets.mass.subsystems_kg.power", "mode": "minimum", "factor": 1.10},
                ],
                "assembly_integration": {
                    "quantity": {"mode": "ceil_ratio", "numerator_path": "budgets.power.battery_capacity_wh", "denominator_attribute": "usable_energy_wh", "spare_units": 1},
                    "active_quantity": {"mode": "installed"},
                    "aggregates": {
                        "installed_mass_kg": {"attribute": "mass_kg", "quantity": "installed"},
                        "installed_usable_energy_wh": {"attribute": "usable_energy_wh", "quantity": "installed"},
                    },
                },
                "geometry_integration": {
                    "mode": "packed_grid",
                    "packing_objective": "minimum_height",
                    "envelope_attribute": "envelope_mm",
                    "target_component": "battery_pack",
                    "volume_domain": "power",
                    "volume_allowance_factor": 1.10,
                },
                "installed_interface_integration": {
                    "mounting_footprint_attribute": "mounting_footprint_mm",
                    "service_keepout_attribute": "service_keepout_mm",
                    "thermal_contact_area_attribute": "thermal_contact_area_mm2",
                },
            },
            {
                "evidence_id": "EVID-MECH-001",
                "domain": "solar_array_deployment_mechanism",
                "gap_statement": "Qualified solar-array deployment mechanism",
                "search_id": "solar_array_deployment_mechanism",
                "target_maturity": "candidate_discovered",
                "relevance_tokens": [
                    "solar array deployment",
                    "hold down release",
                    "deployment mechanism",
                ],
                "official_domains": ["moog.com"],
                "method_sources": ["nasa_systems_engineering_handbook_rev2"],
                "required_attributes": [
                    "hinge_torque_nm",
                    "hold_down_load_n",
                    "release_shock",
                    "mass_kg",
                    "envelope_mm",
                    "qualified_cycles",
                    "operating_temperature_c",
                ],
                "design_bindings": {
                    "hinge_torque_nm": {"path": "product_interfaces.solar_array_deployment_mechanism.hinge_torque_nm", "unit": "N*m"},
                    "hold_down_load_n": {"path": "product_interfaces.solar_array_deployment_mechanism.hold_down_load_n", "unit": "N"},
                    "release_shock": {"path": "product_interfaces.solar_array_deployment_mechanism.release_shock", "unit": "text"},
                    "mass_kg": {"path": "product_interfaces.solar_array_deployment_mechanism.mass_kg", "unit": "kg"},
                    "envelope_mm": {"path": "product_interfaces.solar_array_deployment_mechanism.envelope_mm", "unit": "mm"},
                    "qualified_cycles": {"path": "product_interfaces.solar_array_deployment_mechanism.qualified_cycles", "unit": "cycles"},
                    "operating_temperature_c": {"path": "product_interfaces.solar_array_deployment_mechanism.operating_temperature_c", "unit": "degC_range"},
                },
            },
        ],
    }
    return profile


def main() -> int:
    profile = build_profile()
    input_dir = TASK_ROOT / "inputs"
    evidence_dir = input_dir / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    profile_path = input_dir / "large_earth_observation_stage_profile.yaml"
    profile_path.write_text(
        yaml.safe_dump(profile, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    review_path = evidence_dir / "component_trade_review.json"
    review_path.write_text(
        json.dumps(component_review(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    report = WorkflowRunner(profile).run()
    result = {
        "status": "completed",
        "profile_path": str(profile_path),
        "component_review_path": str(review_path),
        "workflow_report_path": str(
            TASK_ROOT / "docs" / "latest_multi_agent_report.md"
        ),
        "state_path": str(
            TASK_ROOT / "outputs" / "state" / "design_state.json"
        ),
        "cad_path": str(
            TASK_ROOT
            / "outputs"
            / "cad"
            / "large_earth_observation_stage_design.step"
        ),
        "report_length": len(report),
    }
    result_path = TASK_ROOT / "outputs" / "stage_test_result.json"
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
