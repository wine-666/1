import copy
import json
import math
from typing import Any

from openai import OpenAI

from spacecraft_design.integration.settings import get_model_settings


class SolarArrayArchitectureEvaluator:
    def optimize(self, mission_config: dict[str, Any]) -> dict[str, Any]:
        synchronized = copy.deepcopy(mission_config)
        physical = synchronized.get("physical_sizing", {})
        topology = (
            synchronized.get("platform", {})
            .get("physical_assumptions", {})
            .get("solar_array_topology", {})
        )
        area_m2 = float(
            physical.get("solar_array", {}).get("required_active_area_m2", 0.0)
        )
        bus_dimensions = physical.get("bus_dimensions_mm", [500.0, 500.0, 700.0])
        _, bus_depth_mm, bus_height_mm = (float(value) for value in bus_dimensions)
        edge_margin_mm = min(
            float(topology.get("stowed_edge_margin_mm", 40.0)),
            0.05 * min(bus_depth_mm, bus_height_mm),
        )
        maximum_stowed_length_mm = max(180.0, bus_height_mm - 2.0 * edge_margin_mm)
        maximum_panel_width_mm = min(
            float(topology.get("maximum_panel_width_mm", 500.0)),
            max(180.0, 0.90 * bus_depth_mm),
        )
        maximum_segment_length_mm = min(
            float(topology.get("maximum_segment_length_mm", maximum_stowed_length_mm)),
            maximum_stowed_length_mm,
        )
        gap_mm = float(topology.get("inter_segment_hinge_gap_mm", 12.0))
        row_gap_mm = float(topology.get("inter_row_hinge_gap_mm", gap_mm))
        if area_m2 <= 0.0:
            fallback_span_mm = 1.15 * bus_height_mm
            fallback_columns = max(
                1, math.ceil(fallback_span_mm / maximum_segment_length_mm)
            )
            fallback = {
                "candidate_id": "legacy_geometry_fallback",
                "status": "not_applicable",
                "layout": f"1x{fallback_columns}",
                "chordwise_rows": 1,
                "spanwise_columns": fallback_columns,
                "panels_per_wing": fallback_columns,
                "deployment_mechanism": "serial_accordion",
                "panel_width_mm": round(maximum_panel_width_mm, 6),
                "segment_length_mm": round(
                    fallback_span_mm / fallback_columns, 6
                ),
                "deployed_span_per_wing_mm": round(
                    fallback_span_mm + (fallback_columns - 1) * gap_mm, 6
                ),
                "deployed_chord_per_wing_mm": round(maximum_panel_width_mm, 6),
                "required_active_area_m2": 0.0,
                "moving_joint_count_per_wing": fallback_columns,
                "engineering_score": None,
                "checks": [],
                "failed_checks": [],
            }
            return {
                "agent": "SolarArrayArchitectureAgent",
                "status": "pass",
                "applicable": False,
                "selection_mode": "not_applicable",
                "selection_authority": "not_applicable_area_not_sized",
                "selected_topology": fallback,
                "deterministic_recommendation": None,
                "model_selection": {
                    "status": "not_applicable",
                    "reason": "required_active_area_not_sized",
                },
                "candidates": [],
                "selected_config": synchronized,
                "failed_checks": [],
            }
        candidates = [
            self._evaluate_candidate(
                candidate_id="serial_1x4",
                rows=1,
                columns=4,
                mechanism="serial_accordion",
                area_m2=area_m2,
                panel_width_mm=maximum_panel_width_mm,
                maximum_segment_length_mm=maximum_segment_length_mm,
                segment_gap_mm=gap_mm,
                row_gap_mm=row_gap_mm,
            ),
            self._evaluate_candidate(
                candidate_id="branched_2x2",
                rows=2,
                columns=2,
                mechanism="branched_accordion",
                area_m2=area_m2,
                panel_width_mm=maximum_panel_width_mm,
                maximum_segment_length_mm=maximum_segment_length_mm,
                segment_gap_mm=gap_mm,
                row_gap_mm=row_gap_mm,
            ),
            self._evaluate_candidate(
                candidate_id="branched_2x3",
                rows=2,
                columns=3,
                mechanism="branched_accordion",
                area_m2=area_m2,
                panel_width_mm=maximum_panel_width_mm,
                maximum_segment_length_mm=maximum_segment_length_mm,
                segment_gap_mm=gap_mm,
                row_gap_mm=row_gap_mm,
            ),
        ]
        feasible = [candidate for candidate in candidates if candidate["status"] == "pass"]
        if not feasible:
            return {
                "agent": "SolarArrayArchitectureAgent",
                "status": "fail",
                "selected_config": synchronized,
                "candidates": candidates,
                "failed_checks": ["no_feasible_solar_array_topology"],
            }

        deterministic = min(feasible, key=lambda item: item["engineering_score"])
        selection_mode = str(topology.get("selection_mode", "deterministic"))
        model_selection = self._model_selection(synchronized, feasible, selection_mode)
        selected = deterministic
        if model_selection["status"] == "pass":
            selected = next(
                candidate
                for candidate in feasible
                if candidate["candidate_id"] == model_selection["candidate_id"]
            )

        topology["resolved_topology"] = copy.deepcopy(selected)
        return {
            "agent": "SolarArrayArchitectureAgent",
            "status": "pass",
            "applicable": area_m2 > 0.0,
            "selection_mode": selection_mode,
            "topology_policy": "no_preferred_layout_select_best_feasible_trade",
            "selection_authority": (
                "model_ranked_with_deterministic_physics_gates"
                if model_selection["status"] == "pass"
                else "deterministic_fallback"
            ),
            "selected_topology": selected,
            "deterministic_recommendation": deterministic["candidate_id"],
            "model_selection": model_selection,
            "candidates": candidates,
            "selected_config": synchronized,
            "failed_checks": [],
        }

    @staticmethod
    def _evaluate_candidate(
        *,
        candidate_id: str,
        rows: int,
        columns: int,
        mechanism: str,
        area_m2: float,
        panel_width_mm: float,
        maximum_segment_length_mm: float,
        segment_gap_mm: float,
        row_gap_mm: float,
    ) -> dict[str, Any]:
        active_span_per_row_mm = (
            area_m2 * 1.0e6 / (2.0 * rows * panel_width_mm)
            if area_m2 > 0.0
            else 0.0
        )
        segment_length_mm = active_span_per_row_mm / columns if columns else math.inf
        deployed_span_mm = active_span_per_row_mm + (columns - 1) * segment_gap_mm
        deployed_chord_mm = rows * panel_width_mm + (rows - 1) * row_gap_mm
        panel_count = rows * columns
        moving_joint_count = rows * max(0, columns - 1) + rows + (1 if rows > 1 else 0)
        branch_synchronization_risk = 0.18 if rows > 1 else 0.0
        checks = [
            {
                "check_id": "active_area_closure",
                "status": "pass" if area_m2 > 0.0 else "fail",
                "actual": area_m2,
                "limit": 0.0,
                "unit": "m2",
                "criterion": "minimum_exclusive",
            },
            {
                "check_id": "stowed_segment_length_fit",
                "status": "pass" if segment_length_mm <= maximum_segment_length_mm else "fail",
                "actual": round(segment_length_mm, 6),
                "limit": round(maximum_segment_length_mm, 6),
                "unit": "mm",
                "criterion": "maximum",
            },
            {
                "check_id": "positive_panel_dimensions",
                "status": "pass" if segment_length_mm > 20.0 and panel_width_mm > 20.0 else "fail",
                "actual": [round(segment_length_mm, 6), round(panel_width_mm, 6)],
                "limit": [20.0, 20.0],
                "unit": "mm",
                "criterion": "minimum",
            },
        ]
        failed = [check for check in checks if check["status"] == "fail"]
        span_penalty = deployed_span_mm / max(maximum_segment_length_mm, 1.0)
        chord_penalty = deployed_chord_mm / max(panel_width_mm, 1.0)
        joint_penalty = moving_joint_count / 8.0
        panel_penalty = panel_count / 8.0
        score = (
            0.50 * span_penalty
            + 0.12 * chord_penalty
            + 0.18 * joint_penalty
            + 0.08 * panel_penalty
            + 0.12 * branch_synchronization_risk
        )
        return {
            "candidate_id": candidate_id,
            "status": "pass" if not failed else "fail",
            "layout": f"{rows}x{columns}",
            "chordwise_rows": rows,
            "spanwise_columns": columns,
            "panels_per_wing": panel_count,
            "deployment_mechanism": mechanism,
            "panel_width_mm": round(panel_width_mm, 6),
            "segment_length_mm": round(segment_length_mm, 6),
            "deployed_span_per_wing_mm": round(deployed_span_mm, 6),
            "deployed_chord_per_wing_mm": round(deployed_chord_mm, 6),
            "required_active_area_m2": round(area_m2, 9),
            "moving_joint_count_per_wing": moving_joint_count,
            "branch_synchronization_risk": branch_synchronization_risk,
            "relative_root_bending_proxy": round(span_penalty, 6),
            "engineering_score": round(score, 9),
            "checks": checks,
            "failed_checks": failed,
        }

    @staticmethod
    def _model_selection(
        mission_config: dict[str, Any],
        feasible: list[dict[str, Any]],
        selection_mode: str,
    ) -> dict[str, Any]:
        if selection_mode != "ai":
            return {"status": "not_requested", "reason": "selection_mode_not_ai"}
        settings = get_model_settings()
        if not settings.chat_api_key:
            return {"status": "unavailable", "reason": "missing_model_api_key"}
        try:
            client_args: dict[str, Any] = {"api_key": settings.chat_api_key}
            if settings.chat_base_url:
                client_args["base_url"] = settings.chat_base_url
            client = OpenAI(**client_args)
            response = client.chat.completions.create(
                model=settings.chat_model,
                temperature=0,
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a spacecraft solar-array architecture trade agent. "
                            "Select exactly one feasible candidate. Deterministic physics gates are binding. "
                            "Balance deployed stiffness, root bending, deployment reliability, stowed geometry, "
                            "electrical segmentation, shading, and mechanism complexity. Return JSON with "
                            "candidate_id and rationale only. The engineering_score is a minimization objective: "
                            "lower is better, but it is an advisory aggregate rather than a mandatory selector. "
                            "Choose any physically feasible topology when mission-specific reliability, dynamics, "
                            "thermal, electrical, or deployment considerations justify the trade."
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "mission": mission_config.get("mission", {}),
                                "scenario": mission_config.get("scenario", {}),
                                "candidates": feasible,
                            },
                            ensure_ascii=False,
                        ),
                    },
                ],
            )
            payload = json.loads(response.choices[0].message.content or "{}")
            candidate_id = payload.get("candidate_id")
            allowed = {candidate["candidate_id"] for candidate in feasible}
            if candidate_id not in allowed:
                return {
                    "status": "rejected",
                    "reason": "model_selected_unknown_or_infeasible_candidate",
                    "candidate_id": candidate_id,
                }
            return {
                "status": "pass",
                "candidate_id": candidate_id,
                "rationale": str(payload.get("rationale", "")),
                "model": settings.chat_model,
            }
        except Exception as exc:
            return {
                "status": "unavailable",
                "reason": "model_request_failed",
                "error": str(exc),
            }


class SolarArrayDeploymentEvaluator:
    def evaluate(
        self,
        mission_config: dict[str, Any],
        architecture: dict[str, Any],
        platform_resizing: dict[str, Any],
    ) -> dict[str, Any]:
        selected = architecture.get("selected_topology", {})
        if not architecture.get("applicable", False):
            return {
                "agent": "SolarArrayDeploymentAgent",
                "status": "not_applicable",
                "maturity": "not_applicable",
                "checks": [],
                "failed_checks": [],
            }

        topology = (
            mission_config.get("platform", {})
            .get("physical_assumptions", {})
            .get("solar_array_topology", {})
        )
        config = topology.get("deployment_verification", {})
        solar_sizing = (
            platform_resizing.get("physical_sizing", {}).get("solar_array", {})
        )
        wing_mass_kg = float(solar_sizing.get("minimum_mass_kg", 0.0)) / 2.0
        span_m = float(selected.get("deployed_span_per_wing_mm", 0.0)) / 1000.0
        chord_m = float(selected.get("deployed_chord_per_wing_mm", 0.0)) / 1000.0
        deployment_angle_rad = math.radians(
            float(config.get("deployment_angle_deg", 90.0))
        )
        deployment_time_s = float(config.get("deployment_time_s", 180.0))
        acceleration_fraction = float(config.get("acceleration_fraction", 0.2))
        acceleration_time_s = deployment_time_s * acceleration_fraction
        angular_acceleration_rad_s2 = deployment_angle_rad / max(
            acceleration_time_s * (deployment_time_s - acceleration_time_s),
            1.0e-12,
        )
        wing_inertia_kg_m2 = wing_mass_kg * span_m**2 / 3.0
        inertial_torque_nm = wing_inertia_kg_m2 * angular_acceleration_rad_s2
        friction_torque_nm = float(
            config.get("hinge_friction_torque_nm_per_wing", 0.15)
        )
        harness_torque_nm = float(config.get("harness_torque_nm_per_wing", 0.08))
        synchronization_factor = 1.0 + float(
            selected.get("branch_synchronization_risk", 0.0)
        )
        drive_design_factor = float(config.get("drive_torque_design_factor", 2.0))
        required_drive_torque_nm = (
            inertial_torque_nm + friction_torque_nm + harness_torque_nm
        ) * synchronization_factor * drive_design_factor
        available_drive_torque_nm = float(
            config.get("available_drive_torque_nm_per_wing", 1.2)
        )

        residual_rate_rad_s = math.radians(
            float(config.get("latch_residual_rate_deg_s", 0.5))
        )
        latch_stop_angle_rad = math.radians(
            float(config.get("latch_stop_angle_deg", 2.0))
        )
        latch_energy_j = 0.5 * wing_inertia_kg_m2 * residual_rate_rad_s**2
        latch_torque_nm = latch_energy_j / max(latch_stop_angle_rad, 1.0e-12)
        allowable_latch_torque_nm = float(
            config.get("allowable_latch_torque_nm_per_wing", 20.0)
        )

        root_standoff_mm = float(config.get("root_hinge_standoff_mm", 60.0))
        panel_depth_mm = float(config.get("panel_structural_depth_mm", 20.0))
        sweep_clearance_mm = root_standoff_mm - panel_depth_mm / 2.0
        minimum_sweep_clearance_mm = float(
            config.get("minimum_sweep_clearance_mm", 25.0)
        )
        cable_radius_mm = float(config.get("cable_service_loop_radius_mm", 40.0))
        minimum_cable_radius_mm = float(
            config.get("minimum_cable_bend_radius_mm", 25.0)
        )
        branch_mismatch_deg = float(config.get("predicted_branch_mismatch_deg", 1.0))
        allowable_mismatch_deg = float(
            config.get("allowable_branch_mismatch_deg", 3.0)
        )

        equivalent_modulus_pa = float(
            config.get("panel_equivalent_modulus_pa", 20.0e9)
        )
        stiffness_retention = float(
            config.get("deployed_joint_stiffness_retention", 0.05)
        )
        area_moment_m4 = chord_m * (panel_depth_mm / 1000.0) ** 3 / 12.0
        bending_stiffness_nm2 = (
            equivalent_modulus_pa * area_moment_m4 * stiffness_retention
        )
        linear_density_kg_m = wing_mass_kg / max(span_m, 1.0e-12)
        first_mode_hz = (
            1.875104**2
            / (2.0 * math.pi)
            * math.sqrt(
                bending_stiffness_nm2
                / max(linear_density_kg_m * span_m**4, 1.0e-12)
            )
        )
        minimum_first_mode_hz = float(
            config.get("minimum_deployed_first_mode_hz", 0.5)
        )

        checks = [
            self._check("deployment_sweep_clearance", sweep_clearance_mm >= minimum_sweep_clearance_mm, sweep_clearance_mm, minimum_sweep_clearance_mm, "mm", "minimum"),
            self._check("drive_torque_margin", available_drive_torque_nm >= required_drive_torque_nm, available_drive_torque_nm, required_drive_torque_nm, "N*m", "minimum"),
            self._check("latch_shock_torque", latch_torque_nm <= allowable_latch_torque_nm, latch_torque_nm, allowable_latch_torque_nm, "N*m", "maximum"),
            self._check("cable_bend_radius", cable_radius_mm >= minimum_cable_radius_mm, cable_radius_mm, minimum_cable_radius_mm, "mm", "minimum"),
            self._check("branch_synchronization", branch_mismatch_deg <= allowable_mismatch_deg, branch_mismatch_deg, allowable_mismatch_deg, "deg", "maximum"),
            self._check("deployed_flexible_first_mode", first_mode_hz >= minimum_first_mode_hz, first_mode_hz, minimum_first_mode_hz, "Hz", "minimum"),
        ]
        failed_checks = [check for check in checks if check["status"] == "fail"]
        return {
            "agent": "SolarArrayDeploymentAgent",
            "status": "pass" if not failed_checks else "fail",
            "maturity": "pdr_analytical_deployment_screening",
            "model": "trapezoidal_drive_latch_energy_cable_and_cantilever_flexible_screening",
            "topology": selected.get("candidate_id"),
            "wing_mass_kg": round(wing_mass_kg, 9),
            "wing_inertia_kg_m2": round(wing_inertia_kg_m2, 9),
            "deployment_time_s": deployment_time_s,
            "angular_acceleration_rad_s2": round(angular_acceleration_rad_s2, 12),
            "required_drive_torque_nm": round(required_drive_torque_nm, 9),
            "available_drive_torque_nm": available_drive_torque_nm,
            "drive_torque_margin_nm": round(available_drive_torque_nm - required_drive_torque_nm, 9),
            "latch_energy_j": round(latch_energy_j, 9),
            "predicted_latch_torque_nm": round(latch_torque_nm, 9),
            "sweep_clearance_mm": round(sweep_clearance_mm, 9),
            "cable_service_loop_radius_mm": cable_radius_mm,
            "predicted_branch_mismatch_deg": branch_mismatch_deg,
            "deployed_first_mode_hz": round(first_mode_hz, 9),
            "effective_bending_stiffness_nm2": round(bending_stiffness_nm2, 9),
            "checks": checks,
            "failed_checks": failed_checks,
            "evidence_maturity": "engineering_assumptions_pending_mechanism_supplier_data_multibody_correlation_and_deployment_test",
            "limitations": [
                "The sweep model verifies root stand-off clearance and topology geometry, not full harness and appendage CAD collision.",
                "Drive friction, harness torque, synchronization error, latch residual rate, and joint stiffness are explicit PDR assumptions.",
                "CDR requires supplier torque-speed data, nonlinear multibody deployment, flexible-body correlation, shock testing, and cable life evidence.",
            ],
        }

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
            "actual": round(actual, 9),
            "limit": round(limit, 9),
            "unit": unit,
            "criterion": criterion,
        }
