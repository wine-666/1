import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.product_installed_interface import ProductInstalledInterfaceEvaluator  # noqa: E402


def main() -> int:
    profile = {
        "product_evidence": {
            "items": [
                {
                    "evidence_id": "EVID-TEST",
                    "installed_interface_integration": {
                        "mounting_footprint_attribute": "mounting_footprint_mm",
                        "service_keepout_attribute": "service_keepout_mm",
                        "thermal_contact_area_attribute": "thermal_contact_area_mm2",
                    },
                }
            ]
        }
    }
    promotion = {
        "approved_patches": [
            {"evidence_id": "EVID-TEST", "attribute": "mounting_footprint_mm", "value": [80.0, 60.0], "source_id": "SRC-MOUNT"},
            {"evidence_id": "EVID-TEST", "attribute": "service_keepout_mm", "value": [8.0, 8.0, 10.0], "source_id": "SRC-KEEP"},
            {"evidence_id": "EVID-TEST", "attribute": "thermal_contact_area_mm2", "value": 1200.0, "source_id": "SRC-THERMAL"},
        ]
    }
    geometry = {
        "allocations": [
            {
                "evidence_id": "EVID-TEST",
                "target_component": "test_component",
                "mode": "packed_grid",
                "installed_quantity": 4,
                "unit_envelope_mm": [100.0, 80.0, 40.0],
                "packed_envelope_mm": [200.0, 160.0, 40.0],
                "packing_grid": [2, 2, 1],
                "status": "pass",
            }
        ]
    }
    baseline = copy.deepcopy(profile)
    result = ProductInstalledInterfaceEvaluator().allocate(
        profile, promotion, geometry
    )
    assert result["status"] == "applied"
    interface = result["interfaces"][0]
    assert interface["installed_mounting_footprint_mm"] == [160.0, 120.0]
    assert interface["installed_interface_envelope_mm"] == [216.0, 176.0, 60.0]
    assert interface["aggregate_thermal_contact_area_mm2"] == 4800.0
    assert "product_installed_interfaces" not in baseline

    invalid = copy.deepcopy(promotion)
    invalid["approved_patches"][0]["value"] = [120.0, 60.0]
    rejected = ProductInstalledInterfaceEvaluator().allocate(profile, invalid, geometry)
    assert rejected["status"] == "rejected"
    assert rejected["transaction_status"] == "rolled_back"
    assert rejected["selected_config"] == profile
    assert ProductInstalledInterfaceEvaluator().allocate({}, {}, {})["status"] == "not_applicable"
    print("PRODUCT INSTALLED INTERFACE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
