import json
import re
from html import escape
from pathlib import Path
from typing import Any

from spacecraft_design.integration.providers import (
    JsonChatProvider,
    build_json_chat_provider,
)
from spacecraft_design.integration.document_rendering import render_html_to_pdf


REVIEW_STATE_KEYS = (
    "mission",
    "mission_design_contract",
    "requirements_traceability",
    "design_loop",
    "mass",
    "power",
    "telecom",
    "propulsion",
    "thermal",
    "attitude_payload_dynamics",
    "structure",
    "engineering_simulation",
    "physics",
    "system_robustness",
    "verification",
    "product_evidence",
    "convergence_assessment",
)
SEVERITY_ALIASES = {
    "critical": "high",
    "major": "high",
    "minor": "low",
    "informational": "info",
}


class DesignReviewAgent:
    def __init__(self, provider: JsonChatProvider | None = None) -> None:
        self.provider = provider

    def evaluate(self, state: dict[str, Any]) -> dict[str, Any]:
        provider = self.provider
        if provider is None:
            try:
                provider = build_json_chat_provider()
            except Exception as error:
                return {
                    "status": "unavailable",
                    "reason": "llm_provider_unavailable",
                    "error": str(error),
                    "authority": "advisory_only",
                    "deterministic_gates_remain_authoritative": True,
                    "supported_findings": [],
                    "unsupported_findings": [],
                }
        bundle = {
            key: state[key]
            for key in REVIEW_STATE_KEYS
            if key in state
        }
        payload = provider.complete_json(
            system_prompt=(
                "You are an independent spacecraft preliminary-design review Agent. "
                "Deterministic physics, robustness, simulation, CAD, evidence, and "
                "verification gates are authoritative. Do not change the design, "
                "invent values, claim manufacturing or flight readiness, or treat "
                "missing evidence as passed. Every finding must cite one or more "
                "exact dotted paths from the supplied design state. Return a JSON "
                "object with summary, maturity_assessment, scores, findings, "
                "recommended_actions, and limitations. Each finding must contain "
                "finding_id, category, severity, statement, evidence_paths, and "
                "recommendation. Scores are advisory values from 0 to 100."
            ),
            instruction="Review only the supplied evidence bundle.",
            user_payload={"design_state": bundle},
        )
        return self._validate(payload, state, provider.model)

    def _validate(
        self,
        payload: dict[str, Any],
        state: dict[str, Any],
        model: str,
    ) -> dict[str, Any]:
        supported = []
        unsupported = []
        for index, source in enumerate(payload.get("findings", []), start=1):
            finding = source if isinstance(source, dict) else {}
            paths = finding.get("evidence_paths", [])
            missing_paths = [
                str(path)
                for path in paths
                if not self._path_exists(state, str(path))
            ]
            errors = []
            if not paths:
                errors.append("evidence_paths_required")
            if missing_paths:
                errors.append("unknown_evidence_paths")
            raw_severity = str(finding.get("severity", "medium")).lower()
            severity = SEVERITY_ALIASES.get(raw_severity, raw_severity)
            if severity not in {"info", "low", "medium", "high"}:
                errors.append("invalid_severity")
            normalized = {
                "finding_id": str(finding.get("finding_id", f"LLM-REV-{index:03d}")),
                "category": str(finding.get("category", "unspecified")),
                "severity": severity,
                "statement": str(finding.get("statement", "")),
                "evidence_paths": [str(path) for path in paths],
                "recommendation": str(finding.get("recommendation", "")),
                "validation_errors": errors,
                "missing_evidence_paths": missing_paths,
            }
            (unsupported if errors else supported).append(normalized)
        scores = {}
        for key, value in payload.get("scores", {}).items():
            if isinstance(value, (int, float)):
                scores[str(key)] = max(0.0, min(100.0, float(value)))
        return {
            "status": (
                "completed"
                if not unsupported
                else "completed_with_unsupported_findings"
            ),
            "authority": "advisory_only",
            "deterministic_gates_remain_authoritative": True,
            "model": model,
            "summary": str(payload.get("summary", "")),
            "maturity_assessment": str(payload.get("maturity_assessment", "")),
            "scores": scores,
            "supported_findings": supported,
            "unsupported_findings": unsupported,
            "recommended_actions": self._text_list(
                payload.get("recommended_actions", [])
            ),
            "limitations": self._text_list(payload.get("limitations", [])),
            "reviewed_state_keys": [key for key in REVIEW_STATE_KEYS if key in state],
        }

    @staticmethod
    def _path_exists(state: dict[str, Any], dotted_path: str) -> bool:
        current: Any = state
        for part in dotted_path.split("."):
            match = re.fullmatch(r"([^\[\]]+)((?:\[\d+\])*)", part)
            if not match or not isinstance(current, dict) or match.group(1) not in current:
                return False
            current = current[match.group(1)]
            for index_text in re.findall(r"\[(\d+)\]", match.group(2)):
                index = int(index_text)
                if not isinstance(current, list) or index >= len(current):
                    return False
                current = current[index]
        return True

    @staticmethod
    def _text_list(value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value]
        if isinstance(value, list):
            return [str(item) for item in value]
        return [str(value)]


def write_design_review(
    review: dict[str, Any],
    output_root: Path,
    *,
    render_pdf: bool = True,
    libreoffice_path: str | Path | None = None,
) -> dict[str, Any]:
    json_path = output_root / "outputs" / "state" / "llm_self_evaluation.json"
    markdown_path = output_root / "docs" / "llm_self_evaluation.md"
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(review, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    finding_lines = []
    for finding in review.get("supported_findings", []):
        finding_lines.extend(
            [
                f"### {finding['finding_id']}: {finding['statement']}",
                "",
                f"- Category: `{finding['category']}`",
                f"- Severity: `{finding['severity']}`",
                f"- Evidence paths: `{finding['evidence_paths']}`",
                f"- Recommendation: {finding['recommendation']}",
                "",
            ]
        )
    unsupported_lines = [
        f"- `{item['finding_id']}`: {item['validation_errors']} "
        f"(missing={item['missing_evidence_paths']})"
        for item in review.get("unsupported_findings", [])
    ]
    markdown_path.write_text(
        "\n".join(
            [
                "# LLM Design Self-Evaluation",
                "",
                f"- Status: `{review['status']}`",
                f"- Model: `{review.get('model')}`",
                "- Authority: `advisory_only`",
                "- Deterministic engineering gates remain authoritative: `true`",
                "",
                "## Summary",
                "",
                review.get("summary", ""),
                "",
                "## Maturity Assessment",
                "",
                review.get("maturity_assessment", ""),
                "",
                "## Advisory Scores",
                "",
                f"`{review.get('scores', {})}`",
                "",
                "## Supported Findings",
                "",
                *finding_lines,
                "## Rejected Unsupported Findings",
                "",
                *(unsupported_lines or ["- None"]),
                "",
                "## Recommended Actions",
                "",
                *[f"- {item}" for item in review.get("recommended_actions", [])],
                "",
                "## Limitations",
                "",
                *[f"- {item}" for item in review.get("limitations", [])],
                "",
            ]
        ),
        encoding="utf-8",
    )
    pdf_result = {
        "status": "not_requested",
        "path": None,
        "backend": None,
        "reason": None,
    }
    if render_pdf:
        pdf_result = render_html_to_pdf(
            html=_design_review_html(review),
            output_path=output_root / "docs" / "llm_self_evaluation.pdf",
            work_root=output_root / "outputs" / "qa",
            libreoffice_path=libreoffice_path,
        )
    return {
        "json": str(json_path),
        "markdown": str(markdown_path),
        "pdf": pdf_result.get("path"),
        "pdf_status": pdf_result,
    }


def _design_review_html(review: dict[str, Any]) -> str:
    def text(value: Any) -> str:
        return escape(str(value or ""))

    scores = "".join(
        f"<tr><td>{text(name)}</td><td>{float(value):.1f}</td></tr>"
        for name, value in review.get("scores", {}).items()
    ) or '<tr><td colspan="2">No scores returned</td></tr>'
    findings = "".join(
        (
            '<article class="finding">'
            f"<h3>{text(item.get('finding_id'))}: {text(item.get('statement'))}</h3>"
            f"<p><strong>Category:</strong> {text(item.get('category'))} &nbsp; "
            f"<strong>Severity:</strong> {text(item.get('severity'))}</p>"
            f"<p><strong>Evidence:</strong> {text(', '.join(item.get('evidence_paths', [])))}</p>"
            f"<p><strong>Recommendation:</strong> {text(item.get('recommendation'))}</p>"
            "</article>"
        )
        for item in review.get("supported_findings", [])
    ) or "<p>No supported findings.</p>"
    rejected = "".join(
        f"<li><code>{text(item.get('finding_id'))}</code>: "
        f"{text(', '.join(item.get('validation_errors', [])))}</li>"
        for item in review.get("unsupported_findings", [])
    ) or "<li>None</li>"
    actions = "".join(
        f"<li>{text(item)}</li>" for item in review.get("recommended_actions", [])
    ) or "<li>None</li>"
    limitations = "".join(
        f"<li>{text(item)}</li>" for item in review.get("limitations", [])
    ) or "<li>None stated</li>"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>LLM Design Self-Evaluation</title>
<style>
@page {{ size: A4; margin: 18mm 17mm 18mm 17mm; }}
body {{ font-family: "Noto Sans SC", "Microsoft YaHei", Arial, sans-serif; color: #172033; font-size: 10.5pt; line-height: 1.45; }}
h1 {{ color: #123b63; font-size: 24pt; margin: 28mm 0 5mm; text-align: center; }}
h2 {{ color: #1d5c8f; border-bottom: 1px solid #b8c8d8; padding-bottom: 2mm; margin-top: 8mm; }}
h3 {{ color: #244a6b; font-size: 11.5pt; margin-bottom: 2mm; }}
.subtitle {{ text-align: center; color: #58697a; margin-bottom: 15mm; }}
.notice {{ border-left: 4px solid #d38b16; background: #fff7e7; padding: 4mm; margin: 7mm 0; }}
.meta {{ width: 100%; border-collapse: collapse; margin: 8mm 0; }}
.meta td {{ border: 1px solid #ccd6df; padding: 2.5mm; }}
.meta td:first-child {{ width: 38%; background: #eef3f7; font-weight: bold; }}
.finding {{ border: 1px solid #d4dde5; border-radius: 3px; padding: 3mm 4mm; margin: 4mm 0; page-break-inside: avoid; }}
table.scores {{ border-collapse: collapse; width: 65%; page-break-inside: avoid; }}
table.scores th, table.scores td {{ border: 1px solid #ccd6df; padding: 2.5mm; text-align: left; }}
table.scores th {{ background: #e8f0f6; }}
code {{ font-family: Consolas, monospace; font-size: 9pt; }}
li {{ margin-bottom: 1.5mm; }}
</style>
</head>
<body>
<h1>LLM Design Self-Evaluation</h1>
<p class="subtitle">Independent advisory review of deterministic spacecraft design evidence</p>
<div class="notice"><strong>Authority:</strong> advisory only. Deterministic physics, energy, robustness, simulation, CAD, evidence, and verification gates remain authoritative.</div>
<table class="meta">
<tr><td>Status</td><td>{text(review.get('status'))}</td></tr>
<tr><td>Model</td><td>{text(review.get('model', 'unavailable'))}</td></tr>
<tr><td>Reviewed state domains</td><td>{text(', '.join(review.get('reviewed_state_keys', [])))}</td></tr>
</table>
<h2>Executive Summary</h2><p>{text(review.get('summary'))}</p>
<h2>Maturity Assessment</h2><p>{text(review.get('maturity_assessment'))}</p>
<h2>Advisory Scores</h2><table class="scores"><tr><th>Domain</th><th>Score / 100</th></tr>{scores}</table>
<h2>Supported Findings</h2>{findings}
<h2>Rejected Unsupported Findings</h2><ul>{rejected}</ul>
<h2>Recommended Actions</h2><ol>{actions}</ol>
<h2>Limitations</h2><ul>{limitations}</ul>
</body>
</html>"""
