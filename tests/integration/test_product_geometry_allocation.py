import copy
import math
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.product_geometry_allocation import ProductGeometryAllocationEvaluator  # noqa: E402


def profile() -> dict:
    return {
        "product_evidence": {
            "items": [
                {
                    "evidence_id": "EVID-PAYLOAD",
                    "domain": "payload",
                    "geometry_integration": {
                        "mode": "single",
                        "envelope_attribute": "envelope_mm",
                        "target_component": "payload_camera",
                        "volume_domain": "payload",
                        "volume_allowance_factor": 1.05,
                    },
                },
                {
                    "evidence_id": "EVID-BATTERY",
                    "domain": "battery",
                    "geometry_integration": {
                        "mode": "packed_grid",
                        "envelope_attribute": "envelope_mm",
                        "target_component": "battery_pack",
                        "volume_domain": "power",
                        "volume_allowance_factor": 1.10,
                    },
                },
            ]
        }
    }


def promotion() -> dict:
    return {
        "approved_patches": [
            {
                "evidence_id": "EVID-PAYLOAD",
                "attribute": "envelope_mm",
                "value": [600.0, 600.0, 900.0],
                "source_id": "FIXTURE-PAYLOAD",
                "source_priority": "P0",
                "evidence_classification": "synthetic_fixture",
                "engineering_use": "evaluation_only",
            },
            {
                "evidence_id": "EVID-BATTERY",
                "attribute": "envelope_mm",
                "value": [360.0, 260.0, 180.0],
                "source_id": "FIXTURE-BATTERY",
                "source_priority": "P0",
                "evidence_classification": "synthetic_fixture",
                "engineering_use": "evaluation_only",
            },
        ]
    }


def assemblies() -> dict:
    return {
        "assemblies": [
            {
                "evidence_id": "EVID-PAYLOAD",
                "candidate_id": "payload-fixture",
                "installed_quantity": 1,
                "status": "pass",
            },
            {
                "evidence_id": "EVID-BATTERY",
                "candidate_id": "battery-fixture",
                "installed_quantity": 5,
                "status": "pass",
            },
        ]
    }


def main() -> int:
    evaluator = ProductGeometryAllocationEvaluator()
    baseline = profile()
    result = evaluator.allocate(baseline, promotion(), assemblies())
    assert result["status"] == "applied"
    assert result["transaction_status"] == (
        "committed_pending_physics_and_cad_verification"
    )
    allocations = {item["evidence_id"]: item for item in result["allocations"]}
    battery = allocations["EVID-BATTERY"]
    assert math.prod(battery["packing_grid"]) >= 5
    assert max(battery["packed_envelope_mm"]) <= 540.0
    assert math.isclose(result["volume_minima_l"]["payload"], 340.2)
    assert math.isclose(result["volume_minima_l"]["power"], 92.664)
    assert "product_geometry_allocations" not in baseline

    invalid_promotion = copy.deepcopy(promotion())
    invalid_promotion["approved_patches"][1]["value"] = [360.0, -1.0, 180.0]
    rejected = evaluator.allocate(baseline, invalid_promotion, assemblies())
    assert rejected["status"] == "rejected"
    assert rejected["transaction_status"] == "rolled_back"
    assert rejected["selected_config"] == baseline
    assert evaluator.allocate({}, {}, {})["status"] == "not_applicable"
    print("PRODUCT GEOMETRY ALLOCATION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
