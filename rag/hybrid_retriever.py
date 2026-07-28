import json
import os
import sys
from typing import Any

try:
    from .common import (
        CONSTRAINT_CARDS_FILE,
        VECTOR_INDEX_FILE,
        file_version,
        keyword_scores,
        load_jsonl_cached,
        tokenize,
    )
    from .source_policy import attach_source_policy
except ImportError:
    from common import (
        CONSTRAINT_CARDS_FILE,
        VECTOR_INDEX_FILE,
        file_version,
        keyword_scores,
        load_jsonl_cached,
        tokenize,
    )
    from source_policy import attach_source_policy


def try_vector_query(query: str, top_k: int) -> list[dict[str, Any]]:
    if not VECTOR_INDEX_FILE.exists():
        return []
    try:
        try:
            from .vector_query import vector_query
        except ImportError:
            from vector_query import vector_query

        return vector_query(query, top_k=top_k)
    except Exception as exc:
        print(f"vector retrieval unavailable, fallback to keyword: {exc}")
        return []


def merge_results(
    vector_results: list[dict[str, Any]],
    keyword_results: list[dict[str, Any]],
    top_k: int,
) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for result in vector_results:
        item = merged.setdefault(result["id"], dict(result))
        item["vector_score"] = result.get(
            "normalized_score", result.get("score", 0.0)
        )
    for result in keyword_results:
        item = merged.setdefault(result["id"], dict(result))
        item["keyword_score"] = result.get(
            "normalized_score", result.get("score", 0.0)
        )

    for item in merged.values():
        item["hybrid_score"] = (
            0.65 * item.get("vector_score", 0.0)
            + 0.35 * item.get("keyword_score", 0.0)
        )

    ranked = sorted(
        merged.values(), key=lambda item: item["hybrid_score"], reverse=True
    )
    return [attach_source_policy(item) for item in ranked[:top_k]]


def constraint_scores(query: str, top_k: int) -> list[dict[str, Any]]:
    if not CONSTRAINT_CARDS_FILE.exists():
        return []
    query_terms = set(tokenize(query))
    scored = []
    cards = load_jsonl_cached(
        CONSTRAINT_CARDS_FILE, file_version(CONSTRAINT_CARDS_FILE)
    )
    for source_card in cards:
        card = attach_source_policy(dict(source_card))
        searchable = " ".join(
            [
                card.get("category", ""),
                card.get("statement", ""),
                card.get("source", ""),
                card.get("file_name", ""),
            ]
        )
        terms = set(tokenize(searchable))
        overlap = len(query_terms & terms)
        if overlap == 0:
            continue
        priority_boost = {"P0": 1.25, "P1": 1.15, "P2": 1.0, "P3": 0.55}.get(
            card.get("source_priority", "P5"),
            0.7,
        )
        copy_risk_penalty = 0.45 if card.get("design_copy_risk") else 1.0
        card["constraint_score"] = overlap * priority_boost * copy_risk_penalty
        scored.append(card)
    scored.sort(key=lambda item: item["constraint_score"], reverse=True)
    return scored[:top_k]


def retrieve(
    query: str,
    top_k: int = 6,
    allow_web_search: bool | None = False,
    allow_vector: bool | None = None,
) -> dict[str, Any]:
    if allow_web_search is None:
        allow_web_search = os.getenv("RAG_DISABLE_WEB", "").lower() not in {
            "1",
            "true",
            "yes",
        }
    if allow_vector is None:
        allow_vector = os.getenv("RAG_DISABLE_VECTOR", "").lower() not in {
            "1",
            "true",
            "yes",
        }
    vector_results = try_vector_query(query, top_k=top_k * 2) if allow_vector else []
    keyword_results = keyword_scores(query, top_k=top_k * 2)
    local_results = merge_results(vector_results, keyword_results, top_k)
    constraint_results = constraint_scores(query, top_k=top_k)

    if allow_web_search:
        try:
            try:
                from .web_search import web_search
            except ImportError:
                from web_search import web_search

            web_payload = web_search(query, max_results=5)
        except Exception as exc:
            web_payload = {
                "enabled": False,
                "status": "error",
                "results": [],
                "note": f"web search failed: {exc}",
            }
    else:
        web_payload = {
            "enabled": False,
            "status": "disabled",
            "results": [],
            "note": "web search disabled for this retrieval.",
        }

    return {
        "query": query,
        "retrieval_mode": "constraint_first_design_support",
        "constraint_results": constraint_results,
        "local_results": local_results,
        "web_search": web_payload,
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print('Usage: python rag/hybrid_retriever.py "query"')
        return 1

    query = " ".join(sys.argv[1:])
    payload = retrieve(query, top_k=6, allow_web_search=None)
    print("\nCONSTRAINT CARDS")
    for index, result in enumerate(payload["constraint_results"], start=1):
        print(
            f"\n[C{index}] score={result['constraint_score']:.3f} "
            f"priority={result['source_priority']} category={result['category']} "
            f"source={result['source']}"
        )
        print(result["statement"][:700].replace("\n", " "))

    print("\nEVIDENCE CHUNKS")
    for index, result in enumerate(payload["local_results"], start=1):
        print(
            f"\n[{index}] hybrid={result['hybrid_score']:.3f} "
            f"priority={result['source_priority']} source={result['source']} "
            f"chunk={result['chunk_index']}"
        )
        print(result["text"][:700].replace("\n", " "))

    print(f"\nweb_search: {payload['web_search'].get('note', '')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
