import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.engineering.celestial_environment import CelestialBodyRegistry  # noqa: E402
from spacecraft_design.engineering.engineering_simulation import GmatOrbitEvaluator  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402


def main() -> int:
    registry = CelestialBodyRegistry()
    earth = registry.get("earth")
    moon = registry.get("moon")
    mars = registry.get("mars")
    assert earth["mu_km3_s2"] > moon["mu_km3_s2"]
    assert mars["radius_km"] > moon["radius_km"]
    assert moon["gmat_body_name"] == "Luna"

    lunar = load_mission_profile("lunar_orbiter")
    script = GmatOrbitEvaluator._build_script(
        lunar,
        {"propagation_duration_s": 60.0},
        Path("orbit_report.txt"),
    )
    assert "LunaMJ2000Eq.Origin = Luna" in script
    assert "PointMassModel.CentralBody = Luna" in script

    try:
        registry.get("unsupported_body")
    except ValueError:
        pass
    else:
        raise AssertionError("unsupported central body was accepted")

    print("CELESTIAL ENVIRONMENT TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
