import copy
import math
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.gates.physics_constraints import PhysicsConstraintEvaluator  # noqa: E402
from spacecraft_design.engineering.timeline_simulation import MissionTimelineSimulator  # noqa: E402
from spacecraft_design.engineering.transient_thermal import MultiNodeThermalEvaluator  # noqa: E402


def main() -> int:
    for profile in ("earth_observation_leo", "lunar_orbiter"):
        mission = CrossDomainCouplingEvaluator().synchronize(
            load_mission_profile(profile)
        )["selected_config"]
        thermal = MultiNodeThermalEvaluator().evaluate(mission)
        assert thermal["status"] == "pass", (profile, thermal["temperature_violations"])
        assert all(math.isfinite(value) for value in thermal["node_final_temperatures_c"].values())
        assert abs(thermal["thermal_energy_accounting"]["conservation_residual_j"]) <= thermal["thermal_energy_accounting"]["residual_limit_j"]
        timeline = MissionTimelineSimulator().simulate(mission, thermal["heater_load_profile_w"])
        assert abs(timeline["additional_load_energy_wh"] - thermal["heater_energy_wh"]) <= 1e-6
        physics = PhysicsConstraintEvaluator().evaluate(mission, thermal)
        assert physics["status"] == "pass", physics["failed_checks"]

    hot_failure = copy.deepcopy(mission)
    hot_failure["budgets"]["thermal"]["radiating_area_m2"] = 0.001
    hot_result = MultiNodeThermalEvaluator().evaluate(hot_failure)
    assert hot_result["status"] == "fail"
    assert hot_result["temperature_violations"]

    print("TRANSIENT THERMAL TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
