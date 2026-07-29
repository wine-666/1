import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.missions.mission_routing import MissionCapabilityRouter  # noqa: E402


def main() -> int:
    router = MissionCapabilityRouter()
    earth = router.resolve(load_mission_profile("earth_observation_leo"))
    lunar = router.resolve(load_mission_profile("lunar_orbiter"))
    communications = router.resolve(
        load_mission_profile("leo_communications_demo")
    )

    assert earth["performance_model"] == "optical_imaging"
    assert lunar["performance_model"] == "optical_imaging"
    assert communications["performance_model"] == (
        "scalable_multibeam_communications"
    )
    assert earth["environment_model"] == "earth_orbit"
    assert lunar["mission_family"] == "planetary_observation"
    assert lunar["environment_model"] == "planetary_orbit"
    assert "optical_observation" in lunar["capabilities"]
    assert "multibeam_communications" in communications["capabilities"]
    assert "capability_router" in communications["active_agents"]

    invalid = copy.deepcopy(load_mission_profile("lunar_orbiter"))
    invalid["scenario"]["central_body"] = "earth"
    try:
        router.resolve(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError("mission-family central-body mismatch was accepted")

    print("MISSION CAPABILITY ROUTER TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
