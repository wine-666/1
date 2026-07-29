import argparse
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

QUICK_TESTS = [
    "tests/validation/test_architecture_dependencies.py",
    "tests/validation/test_cli_entrypoints.py",
    "tests/validation/evaluate_config.py",
    "tests/integration/test_configuration_registry.py",
    "tests/integration/test_provider_configuration.py",
    "tests/integration/test_document_rendering.py",
    "tests/integration/test_run_manifest.py",
    "tests/workflow/test_request_localization.py",
    "tests/workflow/test_trade_decisions.py",
    "tests/workflow/test_guided_session.py",
    "tests/workflow/test_requirements_compiler.py",
    "tests/missions/test_mission_capability_router.py",
    "tests/agents/test_capability_composition.py",
    "tests/agents/test_design_review.py",
    "tests/validation/test_dual_track_baseline.py",
    "tests/validation/test_convergence_release.py",
    "tests/validation/test_post_freeze_change_control.py",
    "tests/validation/test_task_capability_closure_plan.py",
    "tests/validation/test_project_final_acceptance.py",
    "tests/validation/test_self_evaluation_coverage.py",
    "tests/gates/test_product_evidence.py",
    "tests/gates/test_task_open_item_closure.py",
    "tests/gates/test_evidence_parameter_promotion.py",
    "tests/integration/test_product_interface_budget.py",
    "tests/integration/test_product_assembly_integration.py",
    "tests/integration/test_product_geometry_allocation.py",
    "tests/integration/test_product_installed_interface.py",
    "tests/integration/test_cross_domain_routing.py",
    "tests/integration/test_electrical_interface_integrity.py",
    "tests/integration/test_verified_product_integration_benchmark.py",
    "tests/engineering/test_payload_portfolio.py",
    "tests/integration/test_payload_interfaces.py",
    "tests/engineering/test_payload_mode_matrix.py",
    "tests/engineering/test_celestial_environment.py",
    "tests/workflow/test_unbounded_design_space.py",
    "tests/gates/test_physics_constraints.py",
    "tests/agents/test_robustness_recovery_transaction.py",
    "tests/agents/test_specialist_negotiation.py",
    "tests/agents/test_cross_domain_coupling.py",
    "tests/engineering/test_physical_sizing.py",
    "tests/engineering/test_platform_resizing.py",
    "tests/engineering/test_communications_capacity.py",
    "tests/engineering/test_material_model.py",
    "tests/engineering/test_propulsion_transient.py",
    "tests/engineering/test_propulsion_architecture.py",
    "tests/engineering/test_propulsion_nozzle.py",
    "tests/engineering/test_observation_performance.py",
    "tests/engineering/test_engineering_simulation.py",
    "tests/engineering/test_transient_thermal.py",
    "tests/engineering/test_attitude_payload_dynamics.py",
    "tests/engineering/test_solar_power_coupling.py",
    "tests/engineering/test_solar_array_architecture.py",
    "tests/engineering/test_solar_array_deployment.py",
    "tests/engineering/test_schedule_optimization.py",
    "tests/workflow/test_incremental_execution.py",
    "tests/integration/test_external_tool_fingerprints.py",
    "tests/engineering/test_robust_replanning.py",
    "tests/engineering/test_operations_event_bus.py",
    "tests/engineering/test_operations_runtime.py",
    "tests/integration/test_message_transport_ccsds.py",
    "tests/integration/test_reliable_transport.py",
    "tests/engineering/test_detailed_cad.py",
    "tests/engineering/test_telecom_antenna.py",
    "tests/engineering/test_telecom_antenna_deployment.py",
    "tests/engineering/test_ephemeris_sources.py",
    "tests/knowledge/test_rag_cache.py",
]

CORE_TESTS = QUICK_TESTS + [
    "tests/missions/test_mission_profiles.py",
    "tests/engineering/test_orbit_environment.py",
    "tests/engineering/test_opportunity_scheduler.py",
    "tests/engineering/test_long_horizon_planning.py",
    "tests/workflow/test_design_loop.py",
    "tests/engineering/test_timeline_closure.py",
    "tests/agents/test_robustness_feedback.py",
    "tests/workflow/test_proposal_safety.py",
    "tests/workflow/test_architecture_safety.py",
    "tests/knowledge/test_document_ingestion.py",
    "tests/knowledge/test_knowledge_reasoning.py",
]

FULL_TESTS = CORE_TESTS + [
    "tests/workflow/test_user_mission_design.py",
    "tests/validation/smoke_workflow.py",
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
            "tests/validation/test_convergence_release.py",
            "tests/validation/test_post_freeze_change_control.py",
            "tests/validation/test_project_final_acceptance.py",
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
