import copy
import json
from pathlib import Path
from typing import Any


DESIGN_LOOP_DECISION_ID = "design_loop_candidate"


def resolve_feasible_candidate(
    *,
    mission_config: dict[str, Any],
    decision_id: str,
    candidates: list[dict[str, Any]],
    default_candidate: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    feasible = {
        candidate["candidate_id"]: candidate
        for candidate in candidates
        if candidate.get("status") == "pass"
    }
    requested = (
        mission_config.get("scenario", {})
        .get("design_decisions", {})
        .get(decision_id)
    )
    if requested is not None:
        requested = str(requested)
        if requested not in {candidate["candidate_id"] for candidate in candidates}:
            raise ValueError(f"Unknown candidate for {decision_id}: {requested}")
        if requested not in feasible:
            raise ValueError(
                f"User-selected candidate failed deterministic checks for "
                f"{decision_id}: {requested}"
            )
        selected = feasible[requested]
        authority = "user"
        status = "user_selected"
    else:
        selected = default_candidate
        authority = "automatic"
        status = "selection_available" if len(feasible) > 1 else "automatic_selection"
    record = {
        "decision_id": decision_id,
        "status": status,
        "selection_authority": authority,
        "selected_candidate": selected["candidate_id"],
        "eligible_candidate_ids": sorted(feasible),
        "rejected_candidate_ids": sorted(
            {candidate["candidate_id"] for candidate in candidates} - set(feasible)
        ),
        "candidate_summaries": [
            {
                "candidate_id": candidate["candidate_id"],
                "status": candidate.get("status"),
                "score": candidate.get("engineering_score", candidate.get("score")),
                "details": {
                    key: value
                    for key, value in candidate.items()
                    if key
                    not in {
                        "checks",
                        "failed_checks",
                        "rejection_reasons",
                    }
                },
            }
            for candidate in candidates
        ],
        "selection_rule": (
            "User selection is restricted to candidates that pass the domain's "
            "deterministic checks. All downstream gates remain binding."
        ),
    }
    return selected, record


def apply_design_loop_decision(
    result: dict[str, Any],
    mission_config: dict[str, Any],
) -> dict[str, Any]:
    updated = copy.deepcopy(result)
    candidates = {
        candidate["candidate_id"]: candidate
        for candidate in updated.get("candidates", [])
    }
    eligible = {
        candidate_id: candidate
        for candidate_id, candidate in candidates.items()
        if candidate.get("converged", False)
    }
    requested = (
        mission_config.get("scenario", {})
        .get("design_decisions", {})
        .get(DESIGN_LOOP_DECISION_ID)
    )
    if requested is not None:
        requested = str(requested)
        if requested not in candidates:
            raise ValueError(f"Unknown design-loop candidate: {requested}")
        if requested not in eligible:
            raise ValueError(
                f"User-selected candidate did not pass design rules: {requested}"
            )
        selected = candidates[requested]
        updated["selected_candidate"] = requested
        updated["selected_config"] = selected["final_config"]
        updated["selected_architecture"] = selected["candidate_proposal"][
            "architecture"
        ]
        updated["selected_score"] = selected["score"]
        authority = "user"
        status = "user_selected"
    else:
        authority = "deterministic_score"
        status = "selection_available" if len(eligible) > 1 else "automatic_selection"

    updated["trade_decision"] = {
        "decision_id": DESIGN_LOOP_DECISION_ID,
        "status": status,
        "selection_authority": authority,
        "selected_candidate": updated["selected_candidate"],
        "eligible_candidate_ids": sorted(eligible),
        "rejected_candidate_ids": sorted(set(candidates) - set(eligible)),
        "candidate_summaries": [
            {
                "candidate_id": candidate["candidate_id"],
                "rationale": candidate["candidate_proposal"].get("rationale", ""),
                "origin": candidate["candidate_proposal"].get("origin", ""),
                "converged": bool(candidate.get("converged", False)),
                "robust": bool(candidate.get("robustness", {}).get("robust", False)),
                "score": candidate.get("score"),
                "score_breakdown": candidate.get("score_breakdown", {}),
                "architecture": candidate["candidate_proposal"].get(
                    "architecture", {}
                ),
            }
            for candidate in updated.get("candidates", [])
        ],
        "selection_rule": (
            "User selection is limited to candidates that pass deterministic "
            "design rules. Downstream physics, robustness, simulation, CAD, and "
            "verification gates remain binding."
        ),
    }
    return updated


def write_trade_decision_artifacts(
    state: dict[str, Any],
    output_root: Path,
) -> dict[str, str] | None:
    decisions = []
    design_decision = state.get("design_loop", {}).get("trade_decision")
    if isinstance(design_decision, dict):
        decisions.append(design_decision)
    for state_key in ("solar_array_architecture", "propulsion_architecture"):
        decision = state.get(state_key, {}).get("trade_decision")
        if isinstance(decision, dict):
            decisions.append(decision)
    decisions.extend(state.get("product_evidence", {}).get("trade_decisions", []))
    if not decisions:
        return None
    json_path = output_root / "outputs" / "state" / "trade_decision.json"
    markdown_path = output_root / "docs" / "trade_decisions.md"
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(
            {"schema_version": 1, "decisions": decisions},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    sections = []
    for decision in decisions:
        rows = []
        for candidate in decision.get("candidate_summaries", []):
            rows.append(
                f"| {candidate['candidate_id']} | {candidate.get('status', candidate.get('converged'))} | "
                f"{candidate.get('robust', '')} | {candidate.get('score')} |"
            )
        sections.extend(
            [
                f"## {decision['decision_id']}",
                "",
                f"- Status: `{decision['status']}`",
                f"- Selection authority: `{decision['selection_authority']}`",
                f"- Selected candidate: `{decision.get('selected_candidate')}`",
                f"- Eligible candidates: `{decision.get('eligible_candidate_ids', [])}`",
                "",
                "| Candidate | Feasible | Robust | Score |",
                "|---|---:|---:|---:|",
                *rows,
                "",
                decision.get("selection_rule", ""),
                "",
            ]
        )
    markdown_path.write_text(
        "\n".join(
            [
                "# Design Trade Decision",
                "",
                *sections,
                "",
                "To override the automatic selection, write an eligible candidate ID "
                "to `requests/design_decision.json` and rerun with `--decision-file`.",
            ]
        ),
        encoding="utf-8",
    )
    return {"json": str(json_path), "markdown": str(markdown_path)}
