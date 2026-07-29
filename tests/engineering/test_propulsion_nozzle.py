import copy
import math
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.propulsion_nozzle import (  # noqa: E402
    PropulsionNozzleEvaluator,
    STANDARD_GRAVITY_M_S2,
)


def mission_config() -> dict:
    return {
        "budgets": {
            "propulsion": {
                "thrust_n": 5.0,
                "specific_impulse_s": 220.0,
                "propellant_model": "hydrazine_classical_screening",
            }
        },
        "platform": {"physical_assumptions": {}},
    }


def main() -> int:
    source = mission_config()
    result = PropulsionNozzleEvaluator().synchronize(copy.deepcopy(source))
    assert result["status"] == "pass", result
    expected_mass_flow = 5.0 / (220.0 * STANDARD_GRAVITY_M_S2)
    assert math.isclose(result["mass_flow_kg_s"], expected_mass_flow, rel_tol=1e-9)
    assert 1.8 < result["nozzle_throat_diameter_mm"] < 2.0
    assert result["nozzle_throat_diameter_mm"] < 7.354
    assert 10.0 < result["nozzle_exit_diameter_mm"] < 20.0
    assert 20.0 < result["expansion_ratio"] < 100.0
    assert result["minimum_tank_regulated_pressure_pa"] > result[
        "minimum_feed_pressure_pa"
    ] > result["chamber_pressure_pa"]
    assert not result["failed_checks"]
    geometry = result["selected_config"]["platform"]["physical_assumptions"][
        "propulsion_geometry"
    ]
    assert geometry["nozzle_throat_diameter_mm"] == result[
        "nozzle_throat_diameter_mm"
    ]
    print("PROPULSION NOZZLE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
