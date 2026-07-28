import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.gates.capability_promotion import CapabilityPromotionEvaluator  # noqa: E402
from spacecraft_design.gates.evidence_parameter_promotion import EvidenceParameterPromotionEvaluator  # noqa: E402
from spacecraft_design.gates.mission_design_contract import MissionDesignContractEvaluator  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.missions.mission_routing import MissionCapabilityRouter  # noqa: E402
from spacecraft_design.gates.product_evidence import ProductEvidenceEvaluator  # noqa: E402
from spacecraft_design.integration.product_assembly_integration import ProductAssemblyIntegrationEvaluator  # noqa: E402
from spacecraft_design.integration.product_interface_budget import ProductInterfaceBudgetReconciler  # noqa: E402
from spacecraft_design.integration.product_geometry_allocation import ProductGeometryAllocationEvaluator  # noqa: E402
from spacecraft_design.integration.product_installed_interface import ProductInstalledInterfaceEvaluator  # noqa: E402
from scripts.missions.run_large_earth_observation_stage_test import build_profile  # noqa: E402
from spacecraft_design.engineering.telecom_antenna import TelecomAntennaGeometryEvaluator  # noqa: E402
from spacecraft_design.engineering.telecom_antenna_deployment import (  # noqa: E402
    GroundSegmentEvidenceEvaluator,
    TelecomAntennaDeploymentEvaluator,
)


def contract(profile: dict) -> tuple[dict, dict]:
    route = MissionCapabilityRouter().resolve(profile)
    result = MissionDesignContractEvaluator().evaluate(profile, route)
    assert result["status"] == "pass", result["failed_checks"]
    return route, result


def main() -> int:
    large_earth = build_profile()
    lunar = load_mission_profile(
        ROOT
        / "tasks"
        / "lunar_12u_stage_test"
        / "inputs"
        / "lunar_12u_stage_profile.yaml"
    )
    communications = load_mission_profile(
        ROOT
        / "tasks"
        / "leo_communications_demo"
        / "inputs"
        / "mission_profile.yaml"
    )

    earth_route, earth_contract = contract(large_earth)
    lunar_route, lunar_contract = contract(lunar)
    communications_route, communications_contract = contract(communications)

    for route in (earth_route, lunar_route, communications_route):
        assert "capability_router" in route["active_agents"]
        assert "resource_arbitration" in route["active_agents"]
        assert "mission_design_contract" in route["active_agents"]
        assert "product_evidence" in route["active_agents"]
        assert "evidence_parameter_promotion" in route["active_agents"]
        assert "product_interface_budget" in route["active_agents"]
        assert "product_assembly_integration" in route["active_agents"]
        assert "product_geometry_allocation" in route["active_agents"]
        assert "product_installed_interface" in route["active_agents"]
        assert "telecom_antenna" in route["active_agents"]
        assert "ground_segment_evidence" in route["active_agents"]
        assert "telecom_antenna_deployment" in route["active_agents"]
        assert "engineering_simulation" in route["active_agents"]
        assert "system_robustness" in route["active_agents"]

    assert earth_route["mission_family"] == "earth_observation"
    assert lunar_route["mission_family"] == "planetary_observation"
    assert lunar_route["central_body"] == "moon"
    assert communications_route["mission_family"] == "leo_communications"
    assert large_earth["platform"]["class"] != lunar["platform"]["class"]
    assert large_earth["platform"]["class"] != communications["platform"]["class"]
    assert lunar["budgets"]["mass"]["subsystems_kg"]["structure"] >= 2.5
    assert earth_contract["hard_requirement_count"] >= 10
    assert earth_contract["soft_objectives"]
    assert earth_contract["open_items"]
    assert lunar_contract["mission_identity"]["central_body"] == "moon"
    assert communications_contract["mission_identity"]["mission_family"] == (
        "leo_communications"
    )

    product_evidence = ProductEvidenceEvaluator(ROOT)
    earth_evidence = product_evidence.evaluate(large_earth)
    earth_promotion = EvidenceParameterPromotionEvaluator().evaluate(
        large_earth,
        earth_evidence,
    )
    assert earth_promotion["release_gate_status"] == "pass_with_gaps"
    assert earth_promotion["approved_patch_count"] == 0
    earth_assembly = ProductAssemblyIntegrationEvaluator().integrate(
        large_earth,
        earth_promotion,
    )
    assert earth_assembly["status"] == "hold"
    assert earth_assembly["selected_config"] == large_earth
    earth_budget = ProductInterfaceBudgetReconciler().reconcile(
        large_earth,
        earth_promotion,
        earth_assembly,
    )
    assert earth_budget["status"] == "hold"
    assert earth_budget["selected_config"] == large_earth
    earth_geometry = ProductGeometryAllocationEvaluator().allocate(
        large_earth,
        earth_promotion,
        earth_assembly,
    )
    assert earth_geometry["status"] == "hold"
    assert earth_geometry["selected_config"] == large_earth
    earth_installed_interface = ProductInstalledInterfaceEvaluator().allocate(
        large_earth, earth_promotion, earth_geometry
    )
    assert earth_installed_interface["status"] == "hold"
    assert earth_installed_interface["selected_config"] == large_earth
    for profile in (lunar, communications):
        antenna_result = TelecomAntennaGeometryEvaluator().evaluate(profile)
        assert antenna_result["status"] == "not_applicable"
        assert GroundSegmentEvidenceEvaluator().evaluate(profile)[
            "status"
        ] == "not_applicable"
        assert TelecomAntennaDeploymentEvaluator().evaluate(
            profile,
            antenna_result,
            {},
            {},
        )["status"] == "not_applicable"
        inactive_evidence = product_evidence.evaluate(profile)
        assert inactive_evidence["release_gate_status"] == "not_applicable"
        assert EvidenceParameterPromotionEvaluator().evaluate(
            profile,
            inactive_evidence,
        )["release_gate_status"] == "not_applicable"
        assert ProductInterfaceBudgetReconciler().reconcile(
            profile,
            {},
        )["release_gate_status"] == "not_applicable"
        assert ProductAssemblyIntegrationEvaluator().integrate(
            profile,
            {},
        )["release_gate_status"] == "not_applicable"
        assert ProductGeometryAllocationEvaluator().allocate(
            profile,
            {},
            {},
        )["release_gate_status"] == "not_applicable"
        assert ProductInstalledInterfaceEvaluator().allocate(
            profile,
            {},
            {},
        )["release_gate_status"] == "not_applicable"

    promotion = CapabilityPromotionEvaluator(
        ROOT,
        ROOT / "configs" / "capability_promotion.yaml",
    ).evaluate()
    assert promotion["status"] == "pass", promotion["failed_capabilities"]
    assert {
        result["capability_id"] for result in promotion["capabilities"]
    } == {
        "propulsion_architecture",
        "solar_array_architecture",
        "telecom_antenna",
        "ground_segment_evidence",
        "telecom_antenna_deployment",
        "engineering_simulation",
        "system_robustness",
    }
    for capability in promotion["capabilities"]:
        check_ids = {check["check_id"] for check in capability["checks"]}
        assert "reference_profiles_exist" in check_ids
        assert "agent_registered" in check_ids
        assert "workflow_integration" in check_ids

    print("DUAL TRACK BASELINE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
