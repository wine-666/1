import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.capability_resource_arbitration import (  # noqa: E402
    CapabilityResourceArbitrator,
)
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.missions.mission_routing import MissionCapabilityRouter  # noqa: E402
from spacecraft_design.agents.multi_agent import WorkflowRunner  # noqa: E402


def main() -> int:
    router = MissionCapabilityRouter()
    hybrid = load_mission_profile("earth_observation_leo")
    hybrid["scenario"]["requested_capabilities"] = [
        "communications_relay"
    ]
    route = router.resolve(hybrid)
    assert "optical_observation" in route["capabilities"]
    assert "communications_relay" in route["capabilities"]
    assert route["performance_models"] == ["optical_imaging"]
    assert "telecom" in route["active_agents"]
    assert "communications_relay" in route["agent_activation_reasons"][
        "telecom"
    ]

    arbitration = CapabilityResourceArbitrator().evaluate(hybrid, route)
    assert arbitration["status"] == "pass"
    assert arbitration["scheduling_constraints"]
    assert "pointing" in arbitration["resource_domains"]

    conflicting = copy.deepcopy(hybrid)
    conflicting["scenario"]["simultaneous_capability_groups"] = [
        ["optical_observation", "communications_relay"]
    ]
    conflict_result = CapabilityResourceArbitrator().evaluate(
        conflicting,
        router.resolve(conflicting),
    )
    assert conflict_result["status"] == "fail"
    assert conflict_result["conflicts"][0]["type"] == (
        "simultaneous_attitude_target_conflict"
    )
    try:
        WorkflowRunner(conflicting).run()
    except RuntimeError as exc:
        assert "Capability resource arbitration failed" in str(exc)
    else:
        raise AssertionError("capability conflict did not trigger an early veto")

    resource_conflict = copy.deepcopy(hybrid)
    resource_conflict["scenario"]["simultaneous_capability_groups"] = [
        ["optical_observation", "time_resolved_operations"]
    ]
    resource_conflict["scenario"]["shared_resource_limits"] = {
        "power_w": 80.0
    }
    resource_conflict["scenario"]["capability_resource_demands"] = {
        "optical_observation": {"power_w": 60.0},
        "time_resolved_operations": {"power_w": 30.0},
    }
    resource_result = CapabilityResourceArbitrator().evaluate(
        resource_conflict,
        router.resolve(resource_conflict),
    )
    assert resource_result["status"] == "fail"
    assert resource_result["quantitative_checks"][0]["demand"] == 90.0
    assert any(
        item["type"] == "shared_resource_limit_exceeded"
        for item in resource_result["conflicts"]
    )

    reduced = load_mission_profile("earth_observation_leo")
    reduced["scenario"]["capability_mode"] = "replace"
    reduced["scenario"]["requested_capabilities"] = [
        "optical_observation",
        "physical_sizing",
        "structural_screening",
    ]
    reduced_route = router.resolve(reduced)
    assert "telecom" not in reduced_route["active_agents"]
    runner = WorkflowRunner(reduced)
    telecom_step = next(
        item
        for item in runner.context.capability_route["execution_plan"]
        if item["agent"] == "telecom"
    )
    assert telecom_step["active"] is False

    print("CAPABILITY COMPOSITION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
