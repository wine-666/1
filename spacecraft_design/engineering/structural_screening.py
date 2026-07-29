import importlib.util
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any

import numpy as np
from scipy.integrate import solve_ivp

from spacecraft_design.engineering.celestial_environment import get_celestial_body
from spacecraft_design.integration.settings import PROJECT_ROOT
from spacecraft_design.engineering.physical_sizing import bus_dimensions_mm
from spacecraft_design.engineering.material_model import MaterialModelEvaluator
from spacecraft_design.integration.external_tool_fingerprints import ExternalToolFingerprinter
from spacecraft_design.engineering.simulation_backends import NumericalOrbitEvaluator


STANDARD_GRAVITY_M_S2 = 9.80665


class EquivalentStructureEvaluator:
    def evaluate(
        self, mission_config: dict[str, Any], config: dict[str, Any]
    ) -> dict[str, Any]:
        total_mass_kg = sum(
            float(value)
            for value in mission_config["budgets"]["mass"]["subsystems_kg"].values()
        )
        width_mm, depth_mm, height_mm = bus_dimensions_mm(mission_config)
        width_m = width_mm / 1000.0
        depth_m = depth_mm / 1000.0
        length_m = height_mm / 1000.0
        wall_m = float(config["wall_thickness_mm"]) / 1000.0
        inner_width_m = width_m - 2.0 * wall_m
        inner_depth_m = depth_m - 2.0 * wall_m
        area_m2 = width_m * depth_m - inner_width_m * inner_depth_m
        inertia_x_m4 = (
            width_m * depth_m**3 - inner_width_m * inner_depth_m**3
        ) / 12.0
        inertia_y_m4 = (
            depth_m * width_m**3 - inner_depth_m * inner_width_m**3
        ) / 12.0
        second_moment_m4 = min(inertia_x_m4, inertia_y_m4)
        solid_inertia_x_m4 = width_m * depth_m**3 / 12.0
        solid_inertia_y_m4 = depth_m * width_m**3 / 12.0
        solid_second_moment_m4 = min(
            solid_inertia_x_m4, solid_inertia_y_m4
        )
        section_modulus_m3 = min(
            inertia_x_m4 / (depth_m / 2.0),
            inertia_y_m4 / (width_m / 2.0),
        )
        material_result = MaterialModelEvaluator().evaluate(
            mission_config,
            float(config["elastic_modulus_gpa"]),
            float(config["yield_strength_mpa"]),
        )
        stiffness_knockdown = float(material_result["stiffness_retention"])
        equivalent_modulus_gpa = float(
            material_result["equivalent_elastic_modulus_gpa"]
        )
        solid_equivalent_modulus_gpa = (
            equivalent_modulus_gpa
            * second_moment_m4
            / solid_second_moment_m4
        )
        equivalent_allowable_mpa = float(
            material_result["equivalent_allowable_stress_mpa"]
        )
        elastic_modulus_pa = equivalent_modulus_gpa * 1.0e9
        yield_strength_mpa = float(
            material_result["equivalent_yield_strength_mpa"]
        )
        ultimate_strength_mpa = float(
            material_result["equivalent_ultimate_strength_mpa"]
        )
        compressive_allowable_mpa = float(
            material_result["equivalent_compressive_allowable_mpa"]
        )
        shear_allowable_mpa = float(
            material_result["equivalent_shear_allowable_mpa"]
        )
        poisson_ratio = float(material_result["poisson_ratio"])
        axial_force_n = (
            total_mass_kg
            * float(config["launch_axial_load_g"])
            * STANDARD_GRAVITY_M_S2
        )
        lateral_force_n = (
            total_mass_kg
            * float(config["launch_lateral_load_g"])
            * STANDARD_GRAVITY_M_S2
        )
        axial_stress_pa = axial_force_n / area_m2
        bending_moment_nm = lateral_force_n * length_m / 2.0
        section_modulus_x_m3 = inertia_x_m4 / (depth_m / 2.0)
        section_modulus_y_m3 = inertia_y_m4 / (width_m / 2.0)
        shear_stress_pa = 1.5 * lateral_force_n / area_m2
        load_cases = []
        for case_id, bending_inertia_m4, section_modulus_axis_m3 in (
            ("axial_plus_lateral_x", inertia_y_m4, section_modulus_y_m3),
            ("axial_plus_lateral_y", inertia_x_m4, section_modulus_x_m3),
        ):
            bending_stress_pa = bending_moment_nm / section_modulus_axis_m3
            maximum_compressive_stress_pa = axial_stress_pa + bending_stress_pa
            von_mises_stress_pa = math.sqrt(
                maximum_compressive_stress_pa**2 + 3.0 * shear_stress_pa**2
            )
            tip_displacement_m = (
                lateral_force_n
                * length_m**3
                / (3.0 * elastic_modulus_pa * bending_inertia_m4)
            )
            load_cases.append(
                {
                    "case_id": case_id,
                    "axial_load_g": float(config["launch_axial_load_g"]),
                    "lateral_load_g": float(config["launch_lateral_load_g"]),
                    "axial_force_n": round(axial_force_n, 6),
                    "lateral_force_n": round(lateral_force_n, 6),
                    "bending_moment_nm": round(bending_moment_nm, 6),
                    "axial_stress_mpa": round(axial_stress_pa / 1.0e6, 9),
                    "bending_stress_mpa": round(bending_stress_pa / 1.0e6, 9),
                    "shear_stress_mpa": round(shear_stress_pa / 1.0e6, 9),
                    "maximum_compressive_stress_mpa": round(
                        maximum_compressive_stress_pa / 1.0e6, 9
                    ),
                    "von_mises_stress_mpa": round(
                        von_mises_stress_pa / 1.0e6, 9
                    ),
                    "tip_displacement_mm": round(tip_displacement_m * 1000.0, 9),
                }
            )
        governing_case = max(
            load_cases, key=lambda item: item["von_mises_stress_mpa"]
        )
        combined_stress_mpa = float(governing_case["maximum_compressive_stress_mpa"])
        maximum_von_mises_stress_mpa = float(
            governing_case["von_mises_stress_mpa"]
        )
        maximum_shear_stress_mpa = max(
            float(item["shear_stress_mpa"]) for item in load_cases
        )
        maximum_displacement_mm = max(
            float(item["tip_displacement_mm"]) for item in load_cases
        )
        yield_safety_factor = yield_strength_mpa / maximum_von_mises_stress_mpa
        ultimate_safety_factor = (
            ultimate_strength_mpa / maximum_von_mises_stress_mpa
        )
        shear_safety_factor = shear_allowable_mpa / maximum_shear_stress_mpa
        material_model = mission_config.get("platform", {}).get(
            "material_model", {}
        )
        local_panel_elastic_modulus_gpa = float(
            material_result["base_elastic_modulus_gpa"]
        ) * float(material_model.get("local_panel_stiffness_retention", 1.0))
        local_panel_elastic_modulus_pa = local_panel_elastic_modulus_gpa * 1.0e9
        primary_panel_thickness_m = float(
            material_model.get(
                "primary_panel_thickness_mm", config["wall_thickness_mm"]
            )
        ) / 1000.0
        unsupported_panel_width_m = float(
            material_model.get(
                "primary_panel_unsupported_width_mm",
                0.5 * min(width_mm, depth_mm),
            )
        ) / 1000.0
        local_buckling_critical_stress_mpa = (
            float(config["panel_buckling_coefficient"])
            * math.pi**2
            * local_panel_elastic_modulus_pa
            / (12.0 * (1.0 - poisson_ratio**2))
            * (primary_panel_thickness_m / unsupported_panel_width_m) ** 2
            * float(config["panel_buckling_knockdown"])
            / 1.0e6
        )
        local_buckling_allowable_mpa = min(
            local_buckling_critical_stress_mpa,
            compressive_allowable_mpa,
        )
        local_buckling_safety_factor = (
            local_buckling_allowable_mpa / combined_stress_mpa
        )
        effective_length_m = float(config["effective_length_factor"]) * length_m
        global_buckling_load_n = (
            math.pi**2
            * elastic_modulus_pa
            * second_moment_m4
            / effective_length_m**2
        )
        global_buckling_safety_factor = global_buckling_load_n / axial_force_n
        first_mode_x_hz = (
            1.875104068711961**2
            / (2.0 * math.pi)
            * math.sqrt(
                elastic_modulus_pa
                * inertia_y_m4
                / (total_mass_kg * length_m**3)
            )
        )
        first_mode_y_hz = (
            1.875104068711961**2
            / (2.0 * math.pi)
            * math.sqrt(
                elastic_modulus_pa
                * inertia_x_m4
                / (total_mass_kg * length_m**3)
            )
        )
        first_mode_hz = min(first_mode_x_hz, first_mode_y_hz)
        tip_mass_modal_coefficient = math.sqrt(3.0)
        uniform_beam_modal_coefficient = 1.875104068711961**2
        cross_section_aspect_ratio = min(width_m, depth_m) / max(width_m, depth_m)
        lumped_mass_modal_ratio = (
            tip_mass_modal_coefficient / uniform_beam_modal_coefficient
            + (1.0 - cross_section_aspect_ratio)
            * (
                1.0
                - tip_mass_modal_coefficient / uniform_beam_modal_coefficient
            )
        )
        conservative_lumped_mass_first_mode_hz = (
            first_mode_hz * lumped_mass_modal_ratio
        )
        minimum_yield_safety_factor = float(config["minimum_yield_safety_factor"])
        minimum_ultimate_safety_factor = float(
            config["minimum_ultimate_safety_factor"]
        )
        minimum_buckling_safety_factor = float(
            config["minimum_buckling_safety_factor"]
        )
        checks = [
            NumericalOrbitEvaluator._check(
                "yield_safety_factor",
                yield_safety_factor >= minimum_yield_safety_factor,
                yield_safety_factor,
                minimum_yield_safety_factor,
                "ratio",
            ),
            NumericalOrbitEvaluator._check(
                "ultimate_safety_factor",
                ultimate_safety_factor >= minimum_ultimate_safety_factor,
                ultimate_safety_factor,
                minimum_ultimate_safety_factor,
                "ratio",
            ),
            NumericalOrbitEvaluator._check(
                "shear_safety_factor",
                shear_safety_factor >= minimum_yield_safety_factor,
                shear_safety_factor,
                minimum_yield_safety_factor,
                "ratio",
            ),
            NumericalOrbitEvaluator._check(
                "local_panel_buckling_safety_factor",
                local_buckling_safety_factor >= minimum_buckling_safety_factor,
                local_buckling_safety_factor,
                minimum_buckling_safety_factor,
                "ratio",
            ),
            NumericalOrbitEvaluator._check(
                "global_column_buckling_safety_factor",
                global_buckling_safety_factor >= minimum_buckling_safety_factor,
                global_buckling_safety_factor,
                minimum_buckling_safety_factor,
                "ratio",
            ),
            NumericalOrbitEvaluator._check(
                "static_tip_displacement",
                maximum_displacement_mm
                <= float(config["maximum_static_displacement_mm"]),
                maximum_displacement_mm,
                float(config["maximum_static_displacement_mm"]),
                "mm",
            ),
            NumericalOrbitEvaluator._check(
                "first_structural_mode",
                first_mode_hz >= float(config["minimum_first_mode_hz"]),
                first_mode_hz,
                float(config["minimum_first_mode_hz"]),
                "Hz",
            ),
        ]
        failed = [item for item in checks if item["status"] == "fail"]
        return {
            "backend": "equivalent_beam",
            "model": "multi_axis_strength_modal_and_buckling_equivalent_launch_screening",
            "maturity": "pdr_structural_analysis_screening",
            "status": "pass" if not failed else "fail",
            "material": config["material"],
            "material_model": material_result["mode"],
            "material_library_path": material_result.get("library_path"),
            "primary_material": material_result["primary_material"],
            "base_elastic_modulus_gpa": material_result[
                "base_elastic_modulus_gpa"
            ],
            "stiffness_knockdown": stiffness_knockdown,
            "stiffness_factors": material_result["stiffness_factors"],
            "strength_retention": material_result["strength_retention"],
            "strength_factors": material_result["strength_factors"],
            "equivalent_elastic_modulus_gpa": round(
                equivalent_modulus_gpa, 6
            ),
            "local_panel_elastic_modulus_gpa": round(
                local_panel_elastic_modulus_gpa, 6
            ),
            "solid_equivalent_elastic_modulus_gpa": round(
                solid_equivalent_modulus_gpa, 9
            ),
            "solid_homogenization_basis": (
                "Equivalent solid modulus preserves the conservative thin-wall "
                "bending stiffness E*I; it is not a bulk material property."
            ),
            "equivalent_allowable_mpa": equivalent_allowable_mpa,
            "equivalent_yield_strength_mpa": yield_strength_mpa,
            "equivalent_ultimate_strength_mpa": ultimate_strength_mpa,
            "equivalent_compressive_allowable_mpa": compressive_allowable_mpa,
            "equivalent_shear_allowable_mpa": shear_allowable_mpa,
            "poisson_ratio": poisson_ratio,
            "component_material_properties": material_result[
                "component_material_properties"
            ],
            "minimum_material_confidence": material_result.get(
                "minimum_material_confidence"
            ),
            "spacecraft_length_m": round(length_m, 6),
            "bus_dimensions_mm": [width_mm, depth_mm, height_mm],
            "form_factor_note": (
                "The bus envelope is an explicit user-specified form-factor "
                "constraint."
                if mission_config.get("physical_sizing", {}).get("mode")
                == "legacy_form_factor"
                else (
                    "Geometry is supplied by physical packaging closure; no "
                    "deployer volume cap is applied in mass-optimized smallsat "
                    "mode."
                )
            ),
            "total_mass_kg": round(total_mass_kg, 6),
            "load_cases": load_cases,
            "governing_load_case": governing_case["case_id"],
            "combined_launch_stress_mpa": round(combined_stress_mpa, 6),
            "maximum_von_mises_stress_mpa": round(
                maximum_von_mises_stress_mpa, 6
            ),
            "maximum_shear_stress_mpa": round(maximum_shear_stress_mpa, 6),
            "maximum_static_displacement_mm": round(maximum_displacement_mm, 6),
            "yield_safety_factor": round(yield_safety_factor, 6),
            "ultimate_safety_factor": round(ultimate_safety_factor, 6),
            "shear_safety_factor": round(shear_safety_factor, 6),
            "primary_panel_thickness_mm": round(
                primary_panel_thickness_m * 1000.0, 6
            ),
            "unsupported_panel_width_mm": round(
                unsupported_panel_width_m * 1000.0, 6
            ),
            "local_buckling_critical_stress_mpa": round(
                local_buckling_critical_stress_mpa, 6
            ),
            "local_buckling_allowable_mpa": round(
                local_buckling_allowable_mpa, 6
            ),
            "local_buckling_safety_factor": round(
                local_buckling_safety_factor, 6
            ),
            "global_buckling_load_n": round(global_buckling_load_n, 6),
            "global_buckling_safety_factor": round(
                global_buckling_safety_factor, 6
            ),
            "first_mode_x_hz": round(first_mode_x_hz, 6),
            "first_mode_y_hz": round(first_mode_y_hz, 6),
            "first_mode_hz": round(first_mode_hz, 6),
            "conservative_lumped_mass_first_mode_hz": round(
                conservative_lumped_mass_first_mode_hz, 6
            ),
            "checks": checks,
            "failed_checks": failed,
            "evidence": {
                "material_properties": (
                    "Traceable mixed-material screening with primary material "
                    f"{material_result['primary_material']}"
                ),
                "load_basis": "Independent axial-plus-lateral X and Y quasi-static launch load cases with yield, ultimate, shear, local-panel buckling, global-column buckling, displacement, and orthogonal modal gates.",
                "limitations": "Equivalent load-path screening; detailed joints, cutout stress concentrations, fasteners, contact, random vibration, acoustic response, and measured sandwich allowables remain excluded.",
            },
        }


class StructuralJointEvaluator:
    def evaluate(
        self,
        mission_config: dict[str, Any],
        config: dict[str, Any],
    ) -> dict[str, Any]:
        if not config.get("enabled", False):
            return {"status": "disabled"}
        joint_config = {
            **config,
            **mission_config.get("platform", {}).get("structural_joint_model", {}),
        }
        deck_count = int(joint_config["deck_count"])
        fasteners_per_deck = int(joint_config["fasteners_per_deck"])
        width_mm, depth_mm, _ = (
            float(value) for value in bus_dimensions_mm(mission_config)
        )
        edge_distance_mm = float(joint_config["fastener_edge_distance_mm"])
        span_x_mm = width_mm - 2.0 * edge_distance_mm
        span_y_mm = depth_mm - 2.0 * edge_distance_mm
        positive_inputs = {
            "deck_count": deck_count,
            "fasteners_per_deck": fasteners_per_deck,
            "bolt_nominal_diameter_mm": float(
                joint_config["bolt_nominal_diameter_mm"]
            ),
            "bolt_tensile_stress_area_mm2": float(
                joint_config["bolt_tensile_stress_area_mm2"]
            ),
            "hole_diameter_mm": float(joint_config["hole_diameter_mm"]),
            "washer_outer_diameter_mm": float(
                joint_config["washer_outer_diameter_mm"]
            ),
            "bracket_thickness_mm": float(
                joint_config["bracket_thickness_mm"]
            ),
            "potted_insert_diameter_mm": float(
                joint_config["potted_insert_diameter_mm"]
            ),
            "preload_per_fastener_n": float(
                joint_config["preload_per_fastener_n"]
            ),
            "span_x_mm": span_x_mm,
            "span_y_mm": span_y_mm,
        }
        if (
            any(value <= 0 for value in positive_inputs.values())
            or fasteners_per_deck < 4
            or float(joint_config["preload_retention_factor"]) > 1.0
            or float(joint_config["preload_retention_factor"]) <= 0.0
            or float(joint_config["interface_friction_coefficient"]) <= 0.0
            or float(joint_config["washer_outer_diameter_mm"])
            <= float(joint_config["hole_diameter_mm"])
        ):
            return {
                "status": "fail",
                "reason": "invalid_structural_joint_configuration",
                "inputs": positive_inputs,
            }

        subsystem_masses = {
            name: float(value)
            for name, value in mission_config["budgets"]["mass"][
                "subsystems_kg"
            ].items()
        }
        deck_masses_kg = [
            subsystem_masses.get("structure", 0.0)
            * float(joint_config["deck_self_mass_fraction_of_structure"])
            for _ in range(deck_count)
        ]
        placement_order = [
            "power",
            "propulsion",
            "cdh",
            "adcs",
            "thermal",
            "telecom",
            "payload",
        ]
        for index, subsystem in enumerate(placement_order):
            deck_masses_kg[min(index, deck_count - 1)] += subsystem_masses.get(
                subsystem, 0.0
            )
        represented = set(placement_order) | {"structure"}
        deck_masses_kg[-1] += sum(
            mass
            for subsystem, mass in subsystem_masses.items()
            if subsystem not in represented
        )

        nominal_diameter_mm = float(joint_config["bolt_nominal_diameter_mm"])
        bolt_shear_area_mm2 = math.pi * nominal_diameter_mm**2 / 4.0
        bolt_tensile_area_mm2 = float(
            joint_config["bolt_tensile_stress_area_mm2"]
        )
        hole_diameter_mm = float(joint_config["hole_diameter_mm"])
        washer_diameter_mm = float(joint_config["washer_outer_diameter_mm"])
        bracket_thickness_mm = float(joint_config["bracket_thickness_mm"])
        insert_diameter_mm = float(joint_config["potted_insert_diameter_mm"])
        material_model = mission_config.get("platform", {}).get(
            "material_model", {}
        )
        core_depth_mm = float(
            material_model.get(
                "internal_deck_structural_depth_mm",
                joint_config["core_depth_mm"],
            )
        )
        load_distribution_factor = float(
            joint_config["load_distribution_factor"]
        )
        retained_preload_n = (
            float(joint_config["preload_per_fastener_n"])
            * float(joint_config["preload_retention_factor"])
        )
        friction_coefficient = float(
            joint_config["interface_friction_coefficient"]
        )
        axial_g = float(
            mission_config.get("structural_loads", {}).get(
                "axial_g", config.get("launch_axial_load_g", 12.0)
            )
        )
        lateral_g = float(
            mission_config.get("structural_loads", {}).get(
                "lateral_g", config.get("launch_lateral_load_g", 8.0)
            )
        )
        cg_offset_mm = (
            float(joint_config["supported_mass_cg_offset_fraction"])
            * min(width_mm, depth_mm)
        )
        pull_through_area_mm2 = (
            math.pi
            * (washer_diameter_mm**2 - hole_diameter_mm**2)
            / 4.0
        )
        insert_interface_area_mm2 = (
            math.pi * insert_diameter_mm * core_depth_mm
        )
        fastener_length_mm = (
            bracket_thickness_mm
            + core_depth_mm
            + float(joint_config["additional_fastener_grip_length_mm"])
        )
        fastener_volume_mm3 = bolt_shear_area_mm2 * fastener_length_mm
        washer_volume_mm3 = (
            pull_through_area_mm2 * float(joint_config["washer_thickness_mm"])
        )
        potting_volume_mm3 = (
            math.pi
            * (insert_diameter_mm**2 - hole_diameter_mm**2)
            / 4.0
            * core_depth_mm
        )
        joint_count = deck_count * fasteners_per_deck
        joint_hardware_mass_kg = joint_count * (
            fastener_volume_mm3
            * float(joint_config["fastener_material_density_kg_m3"])
            + washer_volume_mm3
            * float(joint_config["washer_material_density_kg_m3"])
            + potting_volume_mm3
            * float(joint_config["potting_material_density_kg_m3"])
        ) * 1.0e-9
        structure_budget_kg = subsystem_masses.get("structure", 0.0)

        cases = []
        checks = []
        for deck_index, supported_mass_kg in enumerate(deck_masses_kg, start=1):
            axial_force_n = supported_mass_kg * axial_g * STANDARD_GRAVITY_M_S2
            lateral_force_n = supported_mass_kg * lateral_g * STANDARD_GRAVITY_M_S2
            for direction, tension_row_span_mm in (
                ("lateral_x", span_x_mm),
                ("lateral_y", span_y_mm),
            ):
                overturning_moment_n_mm = lateral_force_n * cg_offset_mm
                tensile_group_demand_n = load_distribution_factor * (
                    axial_force_n
                    + 2.0 * overturning_moment_n_mm / tension_row_span_mm
                )
                tension_per_fastener_n = (
                    load_distribution_factor
                    * (
                        axial_force_n / fasteners_per_deck
                        + 2.0
                        * overturning_moment_n_mm
                        / (fasteners_per_deck * tension_row_span_mm)
                    )
                )
                shear_per_fastener_n = (
                    load_distribution_factor
                    * lateral_force_n
                    / fasteners_per_deck
                )
                bolt_tensile_stress_mpa = (
                    tension_per_fastener_n / bolt_tensile_area_mm2
                )
                bolt_shear_stress_mpa = (
                    shear_per_fastener_n / bolt_shear_area_mm2
                )
                bolt_von_mises_stress_mpa = math.sqrt(
                    bolt_tensile_stress_mpa**2
                    + 3.0 * bolt_shear_stress_mpa**2
                )
                bearing_stress_mpa = shear_per_fastener_n / (
                    hole_diameter_mm * bracket_thickness_mm
                )
                edge_tearout_capacity_n = (
                    2.0
                    * edge_distance_mm
                    * bracket_thickness_mm
                    * float(joint_config["bracket_shear_allowable_mpa"])
                )
                pull_through_stress_mpa = (
                    tension_per_fastener_n / pull_through_area_mm2
                )
                resultant_insert_load_n = math.hypot(
                    tension_per_fastener_n, shear_per_fastener_n
                )
                insert_core_shear_stress_mpa = (
                    resultant_insert_load_n / insert_interface_area_mm2
                )
                insert_core_tension_stress_mpa = (
                    tension_per_fastener_n / insert_interface_area_mm2
                )
                slip_capacity_n = (
                    friction_coefficient
                    * retained_preload_n
                    * fasteners_per_deck
                )
                separation_capacity_n = retained_preload_n * fasteners_per_deck
                safety_factors = {
                    "bolt_yield": float(
                        joint_config["bolt_yield_allowable_mpa"]
                    )
                    / max(bolt_von_mises_stress_mpa, 1.0e-12),
                    "bolt_ultimate": float(
                        joint_config["bolt_ultimate_allowable_mpa"]
                    )
                    / max(bolt_von_mises_stress_mpa, 1.0e-12),
                    "bracket_bearing": float(
                        joint_config["bracket_bearing_allowable_mpa"]
                    )
                    / max(bearing_stress_mpa, 1.0e-12),
                    "bracket_edge_tearout": edge_tearout_capacity_n
                    / max(shear_per_fastener_n, 1.0e-12),
                    "facesheet_pull_through": float(
                        joint_config["facesheet_pull_through_allowable_mpa"]
                    )
                    / max(pull_through_stress_mpa, 1.0e-12),
                    "potted_insert_core_shear": float(
                        joint_config["potted_insert_core_shear_allowable_mpa"]
                    )
                    / max(insert_core_shear_stress_mpa, 1.0e-12),
                    "potted_insert_core_tension": float(
                        joint_config["potted_insert_core_tension_allowable_mpa"]
                    )
                    / max(insert_core_tension_stress_mpa, 1.0e-12),
                    "friction_slip": slip_capacity_n
                    / max(load_distribution_factor * lateral_force_n, 1.0e-12),
                    "joint_separation": separation_capacity_n
                    / max(tensile_group_demand_n, 1.0e-12),
                }
                case = {
                    "case_id": f"deck_{deck_index}_{direction}",
                    "deck_index": deck_index,
                    "direction": direction,
                    "supported_mass_kg": round(supported_mass_kg, 6),
                    "axial_force_n": round(axial_force_n, 6),
                    "lateral_force_n": round(lateral_force_n, 6),
                    "overturning_moment_n_mm": round(
                        overturning_moment_n_mm, 6
                    ),
                    "tension_per_fastener_n": round(
                        tension_per_fastener_n, 6
                    ),
                    "shear_per_fastener_n": round(shear_per_fastener_n, 6),
                    "bolt_von_mises_stress_mpa": round(
                        bolt_von_mises_stress_mpa, 6
                    ),
                    "bracket_bearing_stress_mpa": round(
                        bearing_stress_mpa, 6
                    ),
                    "facesheet_pull_through_stress_mpa": round(
                        pull_through_stress_mpa, 6
                    ),
                    "potted_insert_core_shear_stress_mpa": round(
                        insert_core_shear_stress_mpa, 6
                    ),
                    "potted_insert_core_tension_stress_mpa": round(
                        insert_core_tension_stress_mpa, 6
                    ),
                    "safety_factors": {
                        key: round(value, 6)
                        for key, value in safety_factors.items()
                    },
                }
                cases.append(case)
                limits = {
                    "bolt_yield": float(
                        joint_config["minimum_yield_safety_factor"]
                    ),
                    "bolt_ultimate": float(
                        joint_config["minimum_ultimate_safety_factor"]
                    ),
                    "bracket_bearing": float(
                        joint_config["minimum_bearing_safety_factor"]
                    ),
                    "bracket_edge_tearout": float(
                        joint_config["minimum_bearing_safety_factor"]
                    ),
                    "facesheet_pull_through": float(
                        joint_config["minimum_pull_through_safety_factor"]
                    ),
                    "potted_insert_core_shear": float(
                        joint_config["minimum_core_safety_factor"]
                    ),
                    "potted_insert_core_tension": float(
                        joint_config["minimum_core_safety_factor"]
                    ),
                    "friction_slip": float(
                        joint_config["minimum_slip_safety_factor"]
                    ),
                    "joint_separation": float(
                        joint_config["minimum_separation_safety_factor"]
                    ),
                }
                checks.extend(
                    NumericalOrbitEvaluator._check(
                        f"{case['case_id']}_{check_id}",
                        safety_factors[check_id] >= limit,
                        safety_factors[check_id],
                        limit,
                        "ratio",
                    )
                    for check_id, limit in limits.items()
                )
        failed = [item for item in checks if item["status"] == "fail"]
        mass_check = NumericalOrbitEvaluator._check(
            "joint_hardware_within_structure_mass_budget",
            joint_hardware_mass_kg <= structure_budget_kg,
            joint_hardware_mass_kg,
            structure_budget_kg,
            "kg",
        )
        checks.append(mass_check)
        if mass_check["status"] == "fail":
            failed.append(mass_check)
        governing_case = min(
            cases,
            key=lambda item: min(item["safety_factors"].values()),
        )
        governing_mode, governing_safety_factor = min(
            governing_case["safety_factors"].items(),
            key=lambda item: item[1],
        )
        source_ids = list(joint_config.get("source_ids", []))
        return {
            "status": "pass" if not failed else "fail",
            "model": "deck_fastener_preload_and_potted_insert_screening",
            "maturity": joint_config.get(
                "maturity", "pdr_local_joint_screening"
            ),
            "evidence_class": joint_config.get("evidence_class"),
            "evidence_gate_status": "pass" if source_ids else "pass_with_gaps",
            "source_ids": source_ids,
            "deck_count": deck_count,
            "fasteners_per_deck": fasteners_per_deck,
            "deck_supported_masses_kg": [
                round(value, 6) for value in deck_masses_kg
            ],
            "geometry": {
                "bolt_nominal_diameter_mm": nominal_diameter_mm,
                "hole_diameter_mm": hole_diameter_mm,
                "washer_outer_diameter_mm": washer_diameter_mm,
                "bracket_thickness_mm": bracket_thickness_mm,
                "fastener_edge_distance_mm": edge_distance_mm,
                "potted_insert_diameter_mm": insert_diameter_mm,
                "core_depth_mm": core_depth_mm,
                "fastener_group_span_x_mm": round(span_x_mm, 6),
                "fastener_group_span_y_mm": round(span_y_mm, 6),
                "supported_mass_cg_offset_mm": round(cg_offset_mm, 6),
            },
            "preload": {
                "nominal_per_fastener_n": float(
                    joint_config["preload_per_fastener_n"]
                ),
                "retention_factor": float(
                    joint_config["preload_retention_factor"]
                ),
                "retained_per_fastener_n": round(retained_preload_n, 6),
                "interface_friction_coefficient": friction_coefficient,
            },
            "mass_closure": {
                "joint_count": joint_count,
                "estimated_joint_hardware_mass_kg": round(
                    joint_hardware_mass_kg, 6
                ),
                "allocated_structure_mass_kg": round(structure_budget_kg, 6),
                "status": mass_check["status"],
                "accounting_policy": (
                    "Joint hardware is allocated within the existing structure "
                    "budget and is not added a second time to spacecraft mass."
                ),
            },
            "load_basis": {
                "axial_g": axial_g,
                "lateral_g": lateral_g,
                "load_distribution_factor": load_distribution_factor,
            },
            "cases": cases,
            "governing_case_id": governing_case["case_id"],
            "governing_failure_mode": governing_mode,
            "governing_safety_factor": governing_safety_factor,
            "checks": checks,
            "failed_checks": failed,
            "limitations": (
                "Classical PDR joint screening with declared preload retention and "
                "potted-insert allowables; thread geometry, preload torque scatter, "
                "nonlinear contact, local laminate bearing/bypass interaction, "
                "fatigue, random vibration, workmanship, supplier allowables, and "
                "joint-test correlation remain unresolved."
            ),
        }

