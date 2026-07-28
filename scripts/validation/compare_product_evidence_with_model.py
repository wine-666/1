import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from openai import OpenAI


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.gates.product_evidence import ProductEvidenceEvaluator  # noqa: E402
from scripts.missions.run_large_earth_observation_stage_test import build_profile  # noqa: E402
from spacecraft_design.integration.settings import get_model_settings  # noqa: E402


EVIDENCE_PATH = (
    ROOT
    / "tasks"
    / "large_earth_observation_stage_test"
    / "inputs"
    / "evidence"
    / "component_specific_web_search_evidence.json"
)
OUTPUT_PATH = (
    ROOT
    / "tasks"
    / "large_earth_observation_stage_test"
    / "outputs"
    / "state"
    / "component_product_trade_study.json"
)


def build_model_payload() -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    profile = build_profile()
    evidence = json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))
    source_lookup = {}
    studies = []
    for item in profile["product_evidence"]["items"]:
        sources = []
        results = evidence.get("queries", {}).get(item["search_id"], {}).get(
            "result", {}
        ).get("results", [])
        tokens = [token.casefold() for token in item.get("relevance_tokens", [])]
        official_domains = [
            domain.casefold() for domain in item.get("official_domains", [])
        ]

        def relevance_score(result: dict[str, Any]) -> tuple[int, int]:
            searchable = " ".join(
                str(result.get(key, "")) for key in ("title", "url", "snippet")
            ).casefold()
            host = (urlparse(str(result.get("url", ""))).hostname or "").casefold()
            official = any(
                host == domain or host.endswith("." + domain)
                for domain in official_domains
            )
            token_hits = sum(token in searchable for token in tokens)
            return (int(official), token_hits)

        ranked_results = sorted(results, key=relevance_score, reverse=True)
        for index, result in enumerate(ranked_results[:20], start=1):
            source_id = f"{item['evidence_id']}-SRC-{index:02d}"
            source = {
                "source_id": source_id,
                "title": result.get("title", ""),
                "url": result.get("url", ""),
                "snippet": str(result.get("snippet", ""))[:1200],
                "provider": result.get("provider", ""),
                "source_priority": result.get("source_priority", "P4"),
            }
            source_lookup[source_id] = source
            sources.append(source)
        studies.append(
            {
                "evidence_id": item["evidence_id"],
                "domain": item["domain"],
                "gap_statement": item["gap_statement"],
                "required_attributes": item["required_attributes"],
                "official_domains": item["official_domains"],
                "sources": sources,
            }
        )
    return {"studies": studies}, source_lookup


def compare_with_model(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_model_settings()
    if not settings.chat_api_key:
        raise RuntimeError("Missing MONI_API_KEY or OPENAI_API_KEY.")
    client_args: dict[str, Any] = {"api_key": settings.chat_api_key}
    if settings.chat_base_url:
        client_args["base_url"] = settings.chat_base_url
    client = OpenAI(**client_args)
    response = client.chat.completions.create(
        model=settings.chat_model,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a spacecraft product evidence review agent. Compare only "
                    "the supplied search results. Never invent product names, values, "
                    "qualification claims, URLs, or missing attributes. A search snippet "
                    "is discovery evidence, not a verified datasheet. Prefer official "
                    "manufacturer domains, then agencies or peer-reviewed sources."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Return JSON with a studies array. For every evidence_id return "
                    "assessment, ranked_candidates, rejected_or_irrelevant_source_ids, "
                    "unresolved_attributes, and recommended_next_step. Each candidate "
                    "must contain rank, candidate_name, manufacturer, source_ids, "
                    "source_class, suitability, extracted_claims, and limitations. "
                    "Each extracted claim must contain attribute, value_text, source_id, "
                    "and evidence_excerpt copied verbatim from that source snippet. If "
                    "A clearly relevant partial candidate may be retained with suitability "
                    "set to evidence_limited and all missing attributes listed. Return no "
                    "candidate only when product identity or relevance is unsupported. Never "
                    "fill a missing value by inference. Write assessment, suitability, "
                    "limitations, and recommended_next_step in Simplified Chinese; preserve "
                    "product names, attribute identifiers, URLs, values, and verbatim evidence "
                    "excerpts in their source language.\n"
                    + json.dumps(payload, ensure_ascii=False)
                ),
            },
        ],
    )
    return json.loads(response.choices[0].message.content or "{}")


def validate_comparison(
    comparison: dict[str, Any],
    source_lookup: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    invalid_source_ids = []
    invalid_excerpts = []
    for study in comparison.get("studies", []):
        for candidate in study.get("ranked_candidates", []):
            for source_id in candidate.get("source_ids", []):
                if source_id not in source_lookup:
                    invalid_source_ids.append(source_id)
            for claim in candidate.get("extracted_claims", []):
                source_id = claim.get("source_id", "")
                source = source_lookup.get(source_id)
                excerpt = str(claim.get("evidence_excerpt", "")).strip()
                if source is None:
                    invalid_source_ids.append(source_id)
                    claim["traceability_status"] = "invalid_source"
                elif not excerpt or excerpt not in source["snippet"]:
                    invalid_excerpts.append(
                        {
                            "source_id": source_id,
                            "attribute": claim.get("attribute"),
                        }
                    )
                    claim["traceability_status"] = "unverified_paraphrase"
                else:
                    claim["traceability_status"] = "snippet_traceable"
    comparison["validation"] = {
        "status": "pass" if not invalid_source_ids else "fail",
        "invalid_source_ids": sorted(set(invalid_source_ids)),
        "invalid_excerpt_count": len(invalid_excerpts),
        "invalid_excerpts": invalid_excerpts,
        "policy": (
            "Only snippet-traceable claims may be shown as search evidence; none are "
            "promoted to verified engineering interface values without a registered source."
        ),
    }
    return comparison


def main() -> int:
    payload, source_lookup = build_model_payload()
    comparison = validate_comparison(
        compare_with_model(payload),
        source_lookup,
    )
    profile = build_profile()
    deterministic_evidence = ProductEvidenceEvaluator(ROOT).evaluate(profile)
    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": get_model_settings().chat_model,
        "deterministic_evidence_gate": deterministic_evidence[
            "release_gate_status"
        ],
        "deterministic_candidate_coverage": deterministic_evidence[
            "candidate_coverage"
        ],
        "comparison": comparison,
        "source_catalog": source_lookup,
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "output": str(OUTPUT_PATH),
                "model": output["model"],
                "study_count": len(comparison.get("studies", [])),
                "validation": comparison["validation"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if comparison["validation"]["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
