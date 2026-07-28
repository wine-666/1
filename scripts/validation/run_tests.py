import argparse
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

QUICK_TESTS = [
    "tests/evaluate_config.py",
    "tests/test_requirements_compiler.py",
    "tests/test_mission_capability_router.py",
    "tests/test_capability_composition.py",
    "tests/test_dual_track_baseline.py",
    "tests/test_convergence_release.py",
    "tests/test_post_freeze_change_control.py",
    "tests/test_task_capability_closure_plan.py",
    "tests/test_project_final_acceptance.py",
    "tests/test_product_evidence.py",
    "tests/test_task_open_item_closure.py",
    "tests/test_evidence_parameter_promotion.py",
    "tests/test_product_interface_budget.py",
    "tests/test_product_assembly_integration.py",
    "tests/test_product_geometry_allocation.py",
    "tests/test_product_installed_interface.py",
    "tests/test_cross_domain_routing.py",
    "tests/test_electrical_interface_integrity.py",
    "tests/test_verified_product_integration_benchmark.py",
    "tests/test_payload_portfolio.py",
    "tests/test_payload_interfaces.py",
    "tests/test_payload_mode_matrix.py",
    "tests/test_celestial_environment.py",
    "tests/test_unbounded_design_space.py",
    "tests/test_physics_constraints.py",
    "tests/test_robustness_recovery_transaction.py",
    "tests/test_specialist_negotiation.py",
    "tests/test_cross_domain_coupling.py",
    "tests/test_physical_sizing.py",
    "tests/test_platform_resizing.py",
    "tests/test_communications_capacity.py",
    "tests/test_material_model.py",
    "tests/test_propulsion_transient.py",
    "tests/test_propulsion_architecture.py",
    "tests/test_propulsion_nozzle.py",
    "tests/test_observation_performance.py",
    "tests/test_engineering_simulation.py",
    "tests/test_transient_thermal.py",
    "tests/test_attitude_payload_dynamics.py",
    "tests/test_solar_power_coupling.py",
    "tests/test_solar_array_architecture.py",
    "tests/test_solar_array_deployment.py",
    "tests/test_schedule_optimization.py",
    "tests/test_incremental_execution.py",
    "tests/test_external_tool_fingerprints.py",
    "tests/test_robust_replanning.py",
    "tests/test_operations_event_bus.py",
    "tests/test_operations_runtime.py",
    "tests/test_message_transport_ccsds.py",
    "tests/test_reliable_transport.py",
    "tests/test_detailed_cad.py",
    "tests/test_telecom_antenna.py",
    "tests/test_telecom_antenna_deployment.py",
    "tests/test_ephemeris_sources.py",
    "tests/test_rag_cache.py",
]

CORE_TESTS = QUICK_TESTS + [
    "tests/test_mission_profiles.py",
    "tests/test_orbit_environment.py",
    "tests/test_opportunity_scheduler.py",
    "tests/test_long_horizon_planning.py",
    "tests/test_design_loop.py",
    "tests/test_timeline_closure.py",
    "tests/test_robustness_feedback.py",
    "tests/test_proposal_safety.py",
    "tests/test_architecture_safety.py",
    "tests/test_document_ingestion.py",
    "tests/test_knowledge_reasoning.py",
]

FULL_TESTS = CORE_TESTS + [
    "tests/test_user_mission_design.py",
    "tests/smoke_workflow.py",
    "scripts/validation/check_text_encoding.py",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run deterministic project checks by validation depth."
    )
    parser.add_argument(
        "profile",
        choices=("quick", "core", "full"),
        nargs="?",
        default="quick",
    )
    parser.add_argument(
        "--allow-pending-rebaseline",
        action="store_true",
        help=(
            "Run behavioral checks during an approved migration while excluding "
            "the zero-drift and final-acceptance checks that require rebaseline."
        ),
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    tests = {"quick": QUICK_TESTS, "core": CORE_TESTS, "full": FULL_TESTS}[
        args.profile
    ]
    if args.allow_pending_rebaseline:
        excluded = {
            "tests/test_post_freeze_change_control.py",
            "tests/test_project_final_acceptance.py",
        }
        tests = [test for test in tests if test not in excluded]
    started = time.perf_counter()
    for index, relative_path in enumerate(tests, start=1):
        print(f"[{index}/{len(tests)}] {relative_path}", flush=True)
        result = subprocess.run(
            [sys.executable, relative_path],
            cwd=ROOT,
            check=False,
        )
        if result.returncode != 0:
            print(f"FAILED: {relative_path}")
            return result.returncode
    elapsed = time.perf_counter() - started
    suffix = " (PENDING REBASELINE)" if args.allow_pending_rebaseline else ""
    print(f"{args.profile.upper()} TEST PROFILE PASSED{suffix} in {elapsed:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
