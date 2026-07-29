import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from spacecraft_design.integration.run_manifest import update_run_manifest_artifacts
from spacecraft_design.integration.sandbox_setup import read_user_json


DesignExecutor = Callable[..., dict[str, Any]]
InputFunction = Callable[[str], str]
OutputFunction = Callable[[str], None]

REQUIRED_ARTIFACT_KEYS = (
    "profile_path",
    "compilation_path",
    "report_path",
    "state_path",
    "traceability_path",
    "model_path",
    "run_manifest_path",
)


class GuidedDesignSession:
    def __init__(
        self,
        *,
        execute_design: DesignExecutor,
        decision_path: Path,
        session_path: Path,
        input_function: InputFunction = input,
        output_function: OutputFunction = print,
    ) -> None:
        self.execute_design = execute_design
        self.decision_path = decision_path
        self.session_path = session_path
        self.input_function = input_function
        self.output_function = output_function

    def run(
        self,
        requirement_text: str,
        *,
        llm_review: bool = False,
        accept_defaults: bool = False,
        resume: bool = False,
    ) -> dict[str, Any]:
        request_hash = hashlib.sha256(requirement_text.encode("utf-8")).hexdigest()
        session = self._load_session() if resume else None
        if session and session.get("request_sha256") != request_hash:
            raise ValueError(
                "The saved guided session belongs to a different mission request."
            )
        if session and bool(session.get("llm_review_requested")) != llm_review:
            raise ValueError(
                "Resume must use the same LLM-review mode as the saved session."
            )
        if session and session.get("stage") == "completed":
            receipt_path = Path(str(session["receipt_path"]))
            if receipt_path.is_file():
                return json.loads(receipt_path.read_text(encoding="utf-8"))

        baseline = None
        if session and session.get("stage") in {
            "baseline_completed",
            "choices_confirmed",
        }:
            baseline = session.get("baseline_result")
            if not self._result_paths_exist(baseline):
                baseline = None
        if baseline is None:
            self.output_function("Running the automatic deterministic baseline...")
            try:
                baseline_result = self.execute_design(
                    requirement_text,
                    incremental=False,
                    design_decisions={},
                    llm_review=False,
                )
            except Exception as error:
                return self._execution_failure_receipt(
                    request_hash=request_hash,
                    phase="baseline",
                    error=error,
                    llm_review=llm_review,
                )
            if baseline_result.get("status") == "blocked":
                return self._blocked_receipt(
                    request_hash=request_hash,
                    phase="baseline",
                    result=baseline_result,
                )
            baseline = self._result_summary(baseline_result)
            session = self._session_state(
                request_hash=request_hash,
                stage="baseline_completed",
                llm_review=llm_review,
                baseline_result=baseline,
            )
            self._write_session(session)

        if session and session.get("stage") == "choices_confirmed":
            decisions = dict(session.get("confirmed_decisions", {}))
        else:
            existing = self._load_decisions()
            options = self._load_trade_options(baseline)
            decisions = self._confirm_decisions(
                options,
                existing=existing,
                accept_defaults=accept_defaults,
            )
            self.decision_path.parent.mkdir(parents=True, exist_ok=True)
            self.decision_path.write_text(
                json.dumps(decisions, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            session = self._session_state(
                request_hash=request_hash,
                stage="choices_confirmed",
                llm_review=llm_review,
                baseline_result=baseline,
                confirmed_decisions=decisions,
            )
            self._write_session(session)

        self.output_function("Re-running affected domains with confirmed decisions...")
        try:
            final_result = self.execute_design(
                requirement_text,
                incremental=True,
                design_decisions=decisions,
                llm_review=llm_review,
            )
        except Exception as error:
            return self._execution_failure_receipt(
                request_hash=request_hash,
                phase="confirmed_recalculation",
                error=error,
                llm_review=llm_review,
                baseline_result=baseline,
                confirmed_decisions=decisions,
            )
        receipt = self._build_receipt(
            request_hash=request_hash,
            baseline=baseline,
            final_result=final_result,
            decisions=decisions,
            llm_review=llm_review,
        )
        receipt_path = Path(str(final_result.get("state_path", self.session_path)))
        if "state_path" in final_result:
            receipt_path = receipt_path.parent / "guided_design_session.json"
        else:
            receipt_path = self.session_path.with_name("guided_design_receipt.json")
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt["receipt_path"] = str(receipt_path)
        receipt_path.write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        manifest_path = final_result.get("run_manifest_path")
        if manifest_path and Path(str(manifest_path)).is_file():
            update_run_manifest_artifacts(
                manifest_path,
                {"guided_design_session": receipt_path},
            )
        self._write_session(
            self._session_state(
                request_hash=request_hash,
                stage="completed",
                llm_review=llm_review,
                baseline_result=baseline,
                confirmed_decisions=decisions,
                receipt_path=str(receipt_path),
            )
        )
        return receipt

    def _confirm_decisions(
        self,
        options: list[dict[str, Any]],
        *,
        existing: dict[str, Any],
        accept_defaults: bool,
    ) -> dict[str, str]:
        confirmed: dict[str, str] = {}
        for option in options:
            decision_id = str(option["decision_id"])
            eligible = [str(value) for value in option.get("eligible_candidate_ids", [])]
            if not eligible:
                continue
            existing_value = str(existing.get(decision_id, ""))
            if existing_value in eligible:
                default = existing_value
            else:
                selected = option.get("selected_candidate")
                default = str(selected) if selected in eligible else ""
            if decision_id.startswith("product_candidate:") and not existing_value:
                default = ""
            if accept_defaults:
                if default:
                    confirmed[decision_id] = default
                continue
            self.output_function(f"\nDecision: {decision_id}")
            for index, candidate in enumerate(eligible, start=1):
                marker = " [recommended]" if candidate == default else ""
                self.output_function(f"  {index}. {candidate}{marker}")
            prompt = "Select number or candidate ID"
            if default:
                prompt += f" [{default}]"
            elif decision_id.startswith("product_candidate:"):
                prompt += " [skip]"
            answer = self.input_function(prompt + ": ").strip()
            if not answer:
                if default:
                    confirmed[decision_id] = default
                continue
            if answer.isdigit() and 1 <= int(answer) <= len(eligible):
                answer = eligible[int(answer) - 1]
            if answer not in eligible:
                raise ValueError(f"Ineligible candidate for {decision_id}: {answer}")
            confirmed[decision_id] = answer
        return confirmed

    def _build_receipt(
        self,
        *,
        request_hash: str,
        baseline: dict[str, Any],
        final_result: dict[str, Any],
        decisions: dict[str, str],
        llm_review: bool,
    ) -> dict[str, Any]:
        artifact_checks = {
            key: bool(final_result.get(key))
            and Path(str(final_result[key])).is_file()
            for key in REQUIRED_ARTIFACT_KEYS
        }
        state_statuses: dict[str, Any] = {}
        state_path = final_result.get("state_path")
        if state_path and Path(str(state_path)).is_file():
            state = json.loads(Path(str(state_path)).read_text(encoding="utf-8"))
            for key in (
                "physics",
                "verification",
                "engineering_simulation",
                "convergence_assessment",
            ):
                if isinstance(state.get(key), dict):
                    state_statuses[key] = state[key].get("status")
        deterministic_pass = (
            final_result.get("status") == "completed"
            and all(artifact_checks.values())
            and state_statuses.get("physics") == "pass"
            and state_statuses.get("verification") == "pass"
        )
        review_status = str(final_result.get("llm_review_status", "not_requested"))
        review_complete = not llm_review or review_status.startswith("completed")
        final_blocked = final_result.get("status") == "blocked"
        return {
            "schema_version": 1,
            "status": (
                "blocked"
                if final_blocked
                else "accepted"
                if deterministic_pass and review_complete
                else "accepted_with_advisory_review_unavailable"
                if deterministic_pass
                else "incomplete"
            ),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "request_sha256": request_hash,
            "request_id": final_result.get("request_id"),
            "baseline_request_id": baseline.get("request_id"),
            "confirmed_decisions": decisions,
            "deterministic_design_passed": deterministic_pass,
            "deterministic_gates_remain_authoritative": True,
            "llm_review_requested": llm_review,
            "llm_review_status": review_status,
            "artifact_checks": artifact_checks,
            "state_statuses": state_statuses,
            "final_artifacts": self._result_summary(final_result),
            "secrets_included": False,
        }

    def _load_trade_options(self, baseline: dict[str, Any]) -> list[dict[str, Any]]:
        paths = baseline.get("trade_decision_paths") or {}
        path = Path(str(paths.get("json", "")))
        if not path.is_file():
            return []
        payload = json.loads(path.read_text(encoding="utf-8"))
        return [
            item for item in payload.get("decisions", []) if isinstance(item, dict)
        ]

    def _load_decisions(self) -> dict[str, Any]:
        if not self.decision_path.is_file():
            return {}
        payload = read_user_json(self.decision_path)
        if not isinstance(payload, dict):
            raise ValueError("The design decision file must contain a JSON object.")
        return payload

    def _load_session(self) -> dict[str, Any] | None:
        if not self.session_path.is_file():
            return None
        payload = json.loads(self.session_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("The guided session state must contain a JSON object.")
        return payload

    def _write_session(self, state: dict[str, Any]) -> None:
        self.session_path.parent.mkdir(parents=True, exist_ok=True)
        self.session_path.write_text(
            json.dumps(state, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    @staticmethod
    def _session_state(
        *,
        request_hash: str,
        stage: str,
        llm_review: bool,
        **values: Any,
    ) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "stage": stage,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "request_sha256": request_hash,
            "llm_review_requested": llm_review,
            **values,
            "secrets_included": False,
        }

    @staticmethod
    def _result_summary(result: dict[str, Any]) -> dict[str, Any]:
        keys = (
            "status",
            "request_id",
            "profile_path",
            "compilation_path",
            "report_path",
            "state_path",
            "traceability_path",
            "model_path",
            "trade_decision_paths",
            "llm_review_status",
            "llm_review_paths",
            "run_manifest_path",
            "execution_mode",
        )
        return {key: result.get(key) for key in keys if key in result}

    @staticmethod
    def _result_paths_exist(result: Any) -> bool:
        return isinstance(result, dict) and all(
            result.get(key) and Path(str(result[key])).is_file()
            for key in ("state_path", "report_path")
        )

    def _blocked_receipt(
        self,
        *,
        request_hash: str,
        phase: str,
        result: dict[str, Any],
    ) -> dict[str, Any]:
        receipt = {
            "schema_version": 1,
            "status": "blocked",
            "phase": phase,
            "request_sha256": request_hash,
            "request_id": result.get("request_id"),
            "conflicts": result.get("conflicts", []),
            "gaps": result.get("gaps", []),
            "deterministic_gates_remain_authoritative": True,
            "secrets_included": False,
        }
        self._write_session(
            self._session_state(
                request_hash=request_hash,
                stage="blocked",
                llm_review=False,
                blocked_receipt=receipt,
            )
        )
        return receipt

    def _execution_failure_receipt(
        self,
        *,
        request_hash: str,
        phase: str,
        error: Exception,
        llm_review: bool,
        **context: Any,
    ) -> dict[str, Any]:
        receipt = {
            "schema_version": 1,
            "status": "blocked",
            "phase": phase,
            "request_sha256": request_hash,
            "error_type": type(error).__name__,
            "reason": str(error),
            "blocked_state_path": (
                str(getattr(error, "blocked_state_path"))
                if getattr(error, "blocked_state_path", None)
                else None
            ),
            "deterministic_gates_remain_authoritative": True,
            "secrets_included": False,
        }
        self._write_session(
            self._session_state(
                request_hash=request_hash,
                stage="blocked",
                llm_review=llm_review,
                blocked_receipt=receipt,
                **context,
            )
        )
        return receipt
