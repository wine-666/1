import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.workflow.guided_session import GuidedDesignSession  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        task_root = root / "task"
        calls = []

        def execute_design(
            requirement_text: str,
            *,
            incremental: bool,
            design_decisions: dict,
            llm_review: bool,
        ) -> dict:
            calls.append(
                {
                    "incremental": incremental,
                    "design_decisions": dict(design_decisions),
                    "llm_review": llm_review,
                }
            )
            paths = {
                "profile_path": task_root / "inputs" / "profile.yaml",
                "compilation_path": task_root / "inputs" / "compilation.json",
                "report_path": task_root / "docs" / "report.md",
                "state_path": task_root / "outputs" / "state" / "design_state.json",
                "traceability_path": task_root / "outputs" / "state" / "trace.json",
                "model_path": task_root / "model.step",
                "run_manifest_path": task_root / "outputs" / "state" / "run_manifest.json",
            }
            for key, path in paths.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                if key == "state_path":
                    path.write_text(
                        json.dumps(
                            {
                                "physics": {"status": "pass"},
                                "verification": {"status": "pass"},
                                "engineering_simulation": {"status": "pass"},
                                "convergence_assessment": {"status": "pass_with_gaps"},
                            }
                        ),
                        encoding="utf-8",
                    )
                elif key == "run_manifest_path":
                    path.write_text(
                        json.dumps({"schema_version": 1, "artifacts": {}}),
                        encoding="utf-8",
                    )
                else:
                    path.write_text("test\n", encoding="utf-8")
            trade_path = task_root / "outputs" / "state" / "trade_decision.json"
            trade_path.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "decisions": [
                            {
                                "decision_id": "design_loop_candidate",
                                "selected_candidate": "baseline",
                                "eligible_candidate_ids": ["baseline", "energy_reserve"],
                            },
                            {
                                "decision_id": "solar_array_topology",
                                "selected_candidate": "serial_1x4",
                                "eligible_candidate_ids": ["serial_1x4", "branched_2x2"],
                            },
                            {
                                "decision_id": "product_candidate:OBC",
                                "selected_candidate": None,
                                "eligible_candidate_ids": ["product_a", "product_b"],
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            return {
                "status": "completed",
                "request_id": "guided-test",
                **{key: str(path) for key, path in paths.items()},
                "trade_decision_paths": {"json": str(trade_path)},
                "llm_review_status": "not_requested",
                "execution_mode": "incremental" if incremental else "full",
            }

        decision_path = root / "requests" / "design_decision.json"
        decision_path.parent.mkdir(parents=True)
        decision_path.write_text(
            json.dumps({"solar_array_topology": "branched_2x2"}),
            encoding="utf-8-sig",
        )
        session_path = root / "requests" / "guided_session_state.json"
        session = GuidedDesignSession(
            execute_design=execute_design,
            decision_path=decision_path,
            session_path=session_path,
        )
        receipt = session.run("Design a generic spacecraft", accept_defaults=True)
        assert receipt["status"] == "accepted"
        assert receipt["deterministic_design_passed"] is True
        assert len(calls) == 2
        assert calls[0]["incremental"] is False
        assert calls[0]["design_decisions"] == {}
        assert calls[1]["incremental"] is True
        assert calls[1]["design_decisions"] == {
            "design_loop_candidate": "baseline",
            "solar_array_topology": "branched_2x2",
        }
        assert "product_candidate:OBC" not in calls[1]["design_decisions"]
        receipt_path = Path(receipt["receipt_path"])
        assert receipt_path.is_file()
        manifest = json.loads(
            Path(receipt["final_artifacts"]["run_manifest_path"]).read_text(
                encoding="utf-8"
            )
        )
        assert manifest["artifacts"]["guided_design_session"]["exists"] is True
        resumed = session.run(
            "Design a generic spacecraft",
            accept_defaults=True,
            resume=True,
        )
        assert resumed["receipt_path"] == receipt["receipt_path"]
        assert len(calls) == 2
        try:
            session.run(
                "Design a generic spacecraft",
                llm_review=True,
                accept_defaults=True,
                resume=True,
            )
        except ValueError as error:
            assert "same LLM-review mode" in str(error)
        else:
            raise AssertionError("Mismatched resume mode must be rejected")

        blocked_path = root / "requests" / "blocked_session.json"

        def blocked_executor(*args, **kwargs):
            raise RuntimeError("physics publication blocked")

        blocked = GuidedDesignSession(
            execute_design=blocked_executor,
            decision_path=decision_path,
            session_path=blocked_path,
        ).run("Design an infeasible spacecraft", accept_defaults=True)
        assert blocked["status"] == "blocked"
        assert blocked["error_type"] == "RuntimeError"
        assert "physics publication blocked" in blocked["reason"]
        assert blocked_path.is_file()

    print("GUIDED DESIGN SESSION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
