import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.workflow.request_localization import (  # noqa: E402
    detect_mission_family,
    detect_requested_capabilities,
    duration_days,
    is_sun_synchronous,
    payload_name,
)
from spacecraft_design.workflow.requirements_engine import (  # noqa: E402
    MissionRequirementCompiler,
)


def main() -> int:
    chinese = (
        "设计一颗近地轨道宽带通信卫星，轨道高度500 km，"
        "任务寿命2年，提供类似星链的通信和遥测中继。"
    )
    assert detect_mission_family(chinese) == "leo_communications"
    assert detect_requested_capabilities(chinese, "leo_communications") == [
        "communications_relay"
    ]
    assert duration_days(chinese) == 730
    assert duration_days("for a two-year mission lifetime") == 730
    assert "通信" in payload_name(chinese)

    earth = "设计一颗550 km太阳同步轨道地球观测卫星，分辨率5米。"
    assert detect_mission_family(earth) == "earth_observation"
    assert is_sun_synchronous(earth)
    compilation = MissionRequirementCompiler().compile(earth)
    assert compilation["profile"]["scenario"]["family"] == "earth_observation"
    assert compilation["profile"]["operations"]["environment"]["orbit"][
        "altitude_km"
    ] == 550
    assert compilation["profile"]["budgets"]["payload"][
        "target_ground_resolution_m"
    ] == 5
    assert compilation["profile"]["platform"]["sizing_mode"] == (
        "mass_optimized_unconstrained_volume"
    )
    assert "system_limit_kg" not in compilation["profile"]["budgets"]["mass"]

    assert detect_mission_family(
        "Design a lunar multispectral spacecraft in a 100 km orbit."
    ) == "lunar_observation"

    print("REQUEST LOCALIZATION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
