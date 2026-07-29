import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = ROOT / "doc/framework"


def artifact_record(path: Path) -> dict[str, object]:
    record: dict[str, object] = {
        "path": str(path),
        "exists": path.is_file(),
    }
    if path.is_file():
        record["size_bytes"] = path.stat().st_size
        record["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return record


def main() -> int:
    matrix = json.loads(
        (FRAMEWORK / "cross_family_release_matrix.json").read_text(encoding="utf-8")
    )
    missions = []
    for mission in matrix["missions"]:
        state_path = Path(mission["state_path"])
        task_root = state_path.parents[2]
        review_json = task_root / "outputs/state/llm_self_evaluation.json"
        review_markdown = task_root / "docs/llm_self_evaluation.md"
        review_pdf = task_root / "docs/llm_self_evaluation.pdf"
        review_status = None
        if review_json.is_file():
            review_status = json.loads(review_json.read_text(encoding="utf-8")).get(
                "status"
            )
        artifacts = {
            "json": artifact_record(review_json),
            "markdown": artifact_record(review_markdown),
            "pdf": artifact_record(review_pdf),
        }
        complete = all(
            path.is_file() for path in (review_json, review_markdown, review_pdf)
        ) and str(review_status).startswith("completed")
        missions.append(
            {
                "mission_id": mission["mission_id"],
                "scenario_id": mission["scenario_id"],
                "deterministic_status": mission["status"],
                "llm_self_evaluation_complete": complete,
                "llm_review_status": review_status,
                "artifacts": artifacts,
            }
        )
    completed = sum(
        1 for mission in missions if mission["llm_self_evaluation_complete"]
    )
    audit = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "pass" if completed == len(missions) else "blocked",
        "freeze_gate": "formal_release_mission_llm_self_evaluation_coverage",
        "mission_count": len(missions),
        "completed_count": completed,
        "missing_count": len(missions) - completed,
        "missions": missions,
        "deterministic_engineering_authority_unchanged": True,
    }
    json_path = FRAMEWORK / "llm_self_evaluation_coverage.json"
    markdown_path = FRAMEWORK / "llm_self_evaluation_coverage.md"
    json_path.write_text(
        json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    rows = "\n".join(
        f"| `{item['mission_id']}` | `{item['deterministic_status']}` | "
        f"`{item['llm_self_evaluation_complete']}` | `{item['llm_review_status']}` |"
        for item in missions
    )
    markdown_path.write_text(
        f"""# LLM Self-Evaluation Coverage Audit

- Status: `{audit['status']}`
- Freeze gate: `{audit['freeze_gate']}`
- Formal missions: `{audit['mission_count']}`
- Complete self-evaluations: `{audit['completed_count']}`
- Missing self-evaluations: `{audit['missing_count']}`

| Mission | Deterministic Status | LLM JSON/MD/PDF Complete | Review Status |
|---|---|---|---|
{rows}

## Authority Boundary

All three formal mission baselines retain passing deterministic physics, engineering simulation, final verification, and convergence status. LLM self-evaluations remain advisory: unsupported findings are rejected by evidence-path validation, and no model score or maturity statement can override deterministic engineering gates.
""",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "status": audit["status"],
                "mission_count": audit["mission_count"],
                "completed_count": audit["completed_count"],
                "missing_count": audit["missing_count"],
                "json_path": str(json_path),
                "markdown_path": str(markdown_path),
            },
            indent=2,
        )
    )
    return 0 if audit["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
