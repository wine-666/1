import copy
import math
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.material_model import MaterialModelEvaluator  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402


def main() -> int:
    mission = load_mission_profile("leo_communications_demo")
    evaluator = MaterialModelEvaluator()
    result = evaluator.evaluate(mission, 68.9, 276.0)
    expected_retention = 0.55 * 0.72 * 0.65 * 0.32
    assert result["mode"] == "traceable_mixed_material_equivalent"
    assert math.isclose(
        result["stiffness_retention"], expected_retention, rel_tol=1e-9
    )
    assert math.isclose(
        result["equivalent_elastic_modulus_gpa"],
        71.7 * expected_retention,
        rel_tol=1e-9,
    )
    assert math.isclose(
        result["equivalent_allowable_stress_mpa"],
        435 * 0.55 * 0.55,
        rel_tol=1e-9,
    )
    assert len(result["component_material_properties"]) == 9
    assert result["minimum_material_confidence"] == 0.3

    flexible = copy.deepcopy(mission)
    flexible["platform"]["material_model"]["stiffness_factors"][
        "boundary_and_mount_flexibility"
    ] = 0.16
    flexible_result = evaluator.evaluate(flexible, 68.9, 276.0)
    assert math.isclose(
        flexible_result["equivalent_elastic_modulus_gpa"],
        result["equivalent_elastic_modulus_gpa"] / 2.0,
        rel_tol=1e-9,
    )

    invalid = copy.deepcopy(mission)
    invalid["platform"]["material_model"]["stiffness_factors"][
        "joint_efficiency"
    ] = 1.2
    try:
        evaluator.evaluate(invalid, 68.9, 276.0)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid material retention factor was accepted")

    print("MATERIAL MODEL TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
