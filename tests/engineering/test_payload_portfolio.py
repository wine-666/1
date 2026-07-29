import copy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.cross_domain_coupling import CrossDomainCouplingEvaluator  # noqa: E402
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator  # noqa: E402


from tests.support.hybrid_mission import hybrid_mission  # noqa: E402



def main() -> int:
    mission = hybrid_mission()
    result = ObservationPerformanceEvaluator().synchronize(mission)
    assert result["status"] == "pass", result["failed_checks"]
    assert result["domain"] == "multi_payload_portfolio"
    assert set(result["performance_models"]) == {
        "optical_imaging",
        "scalable_multibeam_communications",
    }
    payload_results = result["payload_results"]
    expected_mass = sum(
        item["required_payload_mass_kg"] for item in payload_results.values()
    ) + result["interface_closure"]["interface_mass_kg"]
    expected_power = sum(
        item["required_payload_power_w"] for item in payload_results.values()
    ) + result["interface_closure"]["interface_power_loss_w"]
    expected_heat = sum(
        item["required_payload_heat_w"] for item in payload_results.values()
    ) + result["interface_closure"]["interface_power_loss_w"]
    assert abs(result["required_payload_mass_kg"] - expected_mass) < 1.0e-6
    assert abs(result["required_payload_power_w"] - expected_power) < 1.0e-6
    assert abs(result["required_payload_heat_w"] - expected_heat) < 1.0e-6
    assert result["required_payload_power_w"] > 250.0
    assert result["required_payload_mass_kg"] > 7.0
    assert result["interface_closure"]["status"] == "pass"
    assert result["interface_closure"]["interface_mass_kg"] > 0.0
    assert result["interface_closure"]["interface_power_loss_w"] > 0.0
    assert result["selected_config"]["budgets"]["power"][
        "solar_array_power_w"
    ] > 666.0

    coupled = CrossDomainCouplingEvaluator().synchronize(mission)
    assert coupled["status"] == "pass"
    assert coupled["observation_performance"]["domain"] == (
        "multi_payload_portfolio"
    )
    assert coupled["physical_sizing"]["optimized_total_mass_kg"] > 30.0

    print("PAYLOAD PORTFOLIO TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
