import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.gates.evidence_parameter_promotion import EvidenceParameterPromotionEvaluator  # noqa: E402
from spacecraft_design.integration.product_assembly_integration import ProductAssemblyIntegrationEvaluator  # noqa: E402
from spacecraft_design.integration.product_interface_budget import ProductInterfaceBudgetReconciler  # noqa: E402
from spacecraft_design.integration.product_geometry_allocation import ProductGeometryAllocationEvaluator  # noqa: E402
from spacecraft_design.integration.product_installed_interface import ProductInstalledInterfaceEvaluator  # noqa: E402
from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator  # noqa: E402
from scripts.missions.run_verified_product_integration_benchmark import (  # noqa: E402
    ENGINEERING_USE,
    FIXTURE_CLASSIFICATION,
    build_profile,
)


def main() -> int:
    profile = build_profile()
    formal_profile = copy.deepcopy(profile)
    assert profile["scenario"]["output_root"] == (
        "tasks/verified_product_integration_benchmark"
    )
    assert profile["scenario"]["fixture_classification"] == FIXTURE_CLASSIFICATION
    assert profile["product_evidence"]["knowledge_indexing_allowed"] is False
    assert profile["product_evidence"]["fixture_requirements"][
        "battery_capacity_wh"
    ] == 3000.0

    selected = [
        item
        for item in profile["product_evidence"]["items"]
        if item.get("selected_candidate")
    ]
    assert len(selected) == 3
    records = [
        record
        for item in selected
        for record in item["verified_attributes"].values()
    ]
    assert all(record["source_priority"] == "P0" for record in records)
    assert all(
        record["evidence_classification"] == FIXTURE_CLASSIFICATION
        and record["engineering_use"] == ENGINEERING_USE
        for record in records
    )

    evidence_state = {
        "items": [
            {
                "evidence_id": item["evidence_id"],
                "maturity": "interface_data_verified",
            }
            for item in profile["product_evidence"]["items"]
        ]
    }
    promotion = EvidenceParameterPromotionEvaluator().evaluate(
        profile, evidence_state
    )
    assert promotion["approved_patch_count"] == len(records)
    assert all(
        patch["evidence_classification"] == FIXTURE_CLASSIFICATION
        and patch["engineering_use"] == ENGINEERING_USE
        for patch in promotion["approved_patches"]
    )

    profile["budgets"]["propulsion"].update(
        {"thruster_count": 4, "unit_thrust_n": 0.5}
    )
    assembly = ProductAssemblyIntegrationEvaluator().integrate(profile, promotion)
    assert assembly["status"] == "applied"
    assemblies = {item["evidence_id"]: item for item in assembly["assemblies"]}
    assert len(assemblies) == 3
    assert assemblies["EVID-PROP-001"]["installed_quantity"] == 4
    assert assemblies["EVID-PROP-001"]["aggregate_attributes"][
        "installed_total_thrust_n"
    ] == 2.0
    assert assemblies["EVID-PWR-001"]["installed_quantity"] == 5

    reconciled = ProductInterfaceBudgetReconciler().reconcile(
        assembly["selected_config"], promotion, assembly
    )
    assert reconciled["status"] == "applied"
    assert reconciled["transaction_status"] == (
        "committed_pending_downstream_verification"
    )
    assert len(reconciled["budget_patches"]) > 0
    geometry = ProductGeometryAllocationEvaluator().allocate(
        reconciled["selected_config"], promotion, assembly
    )
    assert geometry["status"] == "applied"
    assert len(geometry["allocations"]) == 3
    assert geometry["volume_minima_l"]["payload"] == 340.2
    assert geometry["volume_minima_l"]["power"] == 92.664
    assert geometry["volume_minima_l"]["propulsion"] == 15.2064
    installed_interfaces = ProductInstalledInterfaceEvaluator().allocate(
        geometry["selected_config"], promotion, geometry
    )
    assert installed_interfaces["status"] == "applied"
    assert len(installed_interfaces["interfaces"]) == 3
    assert all(
        item["aggregate_thermal_contact_area_mm2"] > 0
        for item in installed_interfaces["interfaces"]
    )
    observed = ObservationPerformanceEvaluator().synchronize(
        installed_interfaces["selected_config"]
    )
    assert observed["selected_config"]["budgets"]["mass"]["subsystems_kg"][
        "payload"
    ] >= 92.0
    assert observed["selected_config"]["budgets"]["power"][
        "payload_power_w"
    ] >= 550.0
    assert formal_profile["scenario"]["output_root"] == (
        "tasks/verified_product_integration_benchmark"
    )
    assert "product_interfaces" not in formal_profile
    assert "product_installed_interfaces" not in formal_profile
    print("VERIFIED PRODUCT INTEGRATION BENCHMARK TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
