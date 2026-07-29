import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.workflow.requirements_engine import MissionRequirementCompiler  # noqa: E402


def main() -> int:
    compiler = MissionRequirementCompiler()
    assert compiler._duration_days("mission lifetime of 365 days") == 365
    assert compiler._duration_days("lifetime: 2 years") == 730
    assert compiler._duration_days("for a two-year mission lifetime") == 730
    earth = compiler.compile(
        "设计一颗用于长江流域灾害监测的12U地球观测卫星，"
        "采用550 km太阳同步轨道，要求5天重访、5米分辨率，任务寿命1年。"
    )
    profile = earth["profile"]
    assert earth["status"] == "draft_with_gaps"
    assert profile["scenario"]["family"] == "earth_observation"
    assert profile["mission"]["unit_size"] == 12
    assert profile["mission"]["mission_lifetime_days"] == 365
    assert profile["operations"]["environment"]["orbit"]["altitude_km"] == 550
    assert any(item["requirement_id"] == "REQ-PLD-002" for item in earth["requirements"])
    assert any(item["requirement_id"] == "REQ-MIS-003" for item in earth["requirements"])
    assert "platform" not in earth["profile"] or earth["profile"]["platform"].get(
        "sizing_mode"
    ) != "mass_optimized_unconstrained_volume"

    unconstrained_earth = compiler.compile(
        "Design an Earth-observation spacecraft in a 550 km sun-synchronous "
        "orbit with 5 m resolution for a two-year mission lifetime."
    )
    unconstrained_profile = unconstrained_earth["profile"]
    assert unconstrained_profile["platform"]["sizing_mode"] == (
        "mass_optimized_unconstrained_volume"
    )
    assert "system_limit_kg" not in unconstrained_profile["budgets"]["mass"]
    assert unconstrained_profile["mission"]["mission_lifetime_days"] == 730
    assert unconstrained_profile["platform"]["physical_assumptions"][
        "internal_deck_count_for_mass"
    ] == 4

    lunar = compiler.compile(
        "Design a 6U lunar multispectral imaging CubeSat in a 100 km orbit "
        "with a mission lifetime of 180 days."
    )
    assert lunar["profile"]["scenario"]["central_body"] == "moon"
    assert lunar["profile"]["mission"]["mission_lifetime_days"] == 180
    assert lunar["profile"]["operations"]["environment"]["orbit"]["altitude_km"] == 100

    unsafe_orbit = compiler.compile(
        "Design a 6U Earth-observation CubeSat in a 50 km circular orbit."
    )
    assert unsafe_orbit["status"] == "blocked"
    assert any("below the supported" in item for item in unsafe_orbit["conflicts"])

    communications = compiler.compile(
        "设计一颗近地轨道宽带通信卫星，提供类似星链的地面通信和遥测中继能力，"
        "轨道高度500 km，任务寿命1年。"
    )
    assert communications["profile"]["scenario"]["family"] == "leo_communications"
    assert communications["profile"]["platform"]["sizing_mode"] == (
        "mass_optimized_unconstrained_volume"
    )
    assert any("平台尺度由通信容量" in item for item in communications["gaps"])
    assert not any("沿用场景基线 6U" in item for item in communications["gaps"])

    hybrid = compiler.compile(
        "Design an Earth observation satellite with communications relay "
        "capability in a 550 km orbit."
    )
    assert hybrid["profile"]["scenario"]["family"] == "earth_observation"
    assert hybrid["profile"]["scenario"]["requested_capabilities"] == [
        "communications_relay"
    ]
    assert any(
        item["requirement_id"] == "REQ-MIS-004"
        for item in hybrid["requirements"]
    )

    dual_payload = compiler.compile(
        "Design an Earth observation satellite with a broadband "
        "communications payload in a 550 km orbit."
    )
    dual_profile = dual_payload["profile"]
    assert dual_profile["scenario"]["family"] == "earth_observation"
    assert dual_profile["scenario"]["requested_capabilities"] == [
        "multibeam_communications"
    ]
    assert set(dual_profile["budgets"]["payloads"]) == {
        "optical_imaging",
        "scalable_multibeam_communications",
    }
    assert set(
        dual_profile["budgets"]["payload_interfaces"]["interfaces"]
    ) == {
        "optical_imaging",
        "scalable_multibeam_communications",
    }
    assert any(
        item["requirement_id"] == "REQ-IFC-001"
        for item in dual_payload["requirements"]
    )
    assert set(dual_profile["operations"]["payload_mode_matrix"]["modes"]) == {
        "optical_imaging",
        "scalable_multibeam_communications",
    }
    assert any(
        item["requirement_id"] == "REQ-OPS-001"
        for item in dual_payload["requirements"]
    )
    assert dual_profile["platform"]["sizing_mode"] == (
        "mass_optimized_unconstrained_volume"
    )

    try:
        compiler.compile("设计月球地球观测卫星，采用太阳同步轨道")
    except ValueError:
        pass
    else:
        raise AssertionError("conflicting mission family was not rejected")
    print("REQUIREMENTS COMPILER TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
