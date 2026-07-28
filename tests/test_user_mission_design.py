import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents import multi_agent  # noqa: E402
from spacecraft_design.workflow.user_mission_design import compile_and_run_mission  # noqa: E402


def fake_retrieve(query: str, top_k: int = 3, allow_web_search: bool = True) -> dict:
    return {
        "query": query,
        "constraint_results": [],
        "local_results": [
            {
                "source_priority": "P1",
                "source": "requirements_e2e_test",
                "chunk_index": 0,
                "text": "General spacecraft engineering evidence.",
            }
        ],
        "web_search": {"enabled": False, "results": []},
    }


def main() -> int:
    multi_agent.retrieve = fake_retrieve
    result = compile_and_run_mission(
        "Design a 12U Earth-observation satellite for Yangtze flood monitoring in a "
        "550 km sun-synchronous orbit, with revisit 5 days, 5 m resolution, and a "
        "mission lifetime of 365 days."
    )
    assert result["status"] == "completed"
    for key in [
        "profile_path",
        "compilation_path",
        "report_path",
        "state_path",
        "traceability_path",
        "model_path",
    ]:
        assert Path(result[key]).exists(), key
    profile_text = Path(result["profile_path"]).read_text(encoding="utf-8")
    assert "unit_size: 12" in profile_text
    assert "mission_lifetime_days: 365" in profile_text
    assert "altitude_km: 550.0" in profile_text
    state = json.loads(Path(result["state_path"]).read_text(encoding="utf-8"))
    traceability = json.loads(
        Path(result["traceability_path"]).read_text(encoding="utf-8")
    )
    assert state["design_loop"]["status"] in {
        "robustly_converged",
        "nominally_converged_robustness_review",
    }
    assert state["cross_domain_coupling"]["status"] == "pass"
    assert state["physics"]["status"] == "pass"
    assert state["verification"]["status"] == "pass"
    requirement_ids = {item["requirement_id"] for item in traceability["records"]}
    assert {
        "REQ-MIS-002",
        "REQ-MIS-003",
        "REQ-SYS-001",
        "REQ-ORB-001",
        "REQ-ORB-002",
        "REQ-PLD-002",
    } <= requirement_ids
    assert traceability["traceability_coverage"] > 0.5
    assert any("CAD" in gap for gap in traceability["gaps"])
    report = Path(result["report_path"]).read_text(encoding="utf-8")
    assert "Physics Veto" in report
    print(
        "USER MISSION DESIGN TEST PASSED: "
        f"request={result['request_id']} requirements={traceability['requirement_count']} "
        f"traceability={traceability['traceability_coverage']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
