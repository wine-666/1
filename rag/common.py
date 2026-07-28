import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CHUNKS_FILE = ROOT / "doc" / "chunks" / "chunks.jsonl"
KEYWORD_INDEX_FILE = ROOT / "doc" / "indexes" / "keyword_index.json"
VECTOR_INDEX_FILE = ROOT / "doc" / "indexes" / "vector_index.json"
CONSTRAINT_CARDS_FILE = ROOT / "doc" / "indexes" / "constraint_cards.jsonl"


def tokenize(text: str) -> list[str]:
    text = text.lower()
    return re.findall(r"[a-z0-9_+\-.]+|[\u4e00-\u9fff]{1,4}", text)


def load_chunks(path: Path = CHUNKS_FILE) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def file_version(path: Path) -> tuple[int, int]:
    stat = path.stat()
    return stat.st_mtime_ns, stat.st_size


@lru_cache(maxsize=4)
def load_json_cached(
    path: Path, version: tuple[int, int]
) -> dict[str, Any]:
    del version
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=4)
def load_jsonl_cached(
    path: Path, version: tuple[int, int]
) -> tuple[dict[str, Any], ...]:
    del version
    with path.open("r", encoding="utf-8") as handle:
        return tuple(json.loads(line) for line in handle if line.strip())


def cosine_similarity(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return dot / (left_norm * right_norm)


def normalize_scores(results: list[dict[str, Any]], score_key: str) -> list[dict[str, Any]]:
    if not results:
        return []
    max_score = max(item[score_key] for item in results) or 1.0
    for item in results:
        item["normalized_score"] = item[score_key] / max_score
    return results


def keyword_scores(query: str, top_k: int = 6) -> list[dict[str, Any]]:
    if not KEYWORD_INDEX_FILE.exists():
        return []

    index = load_json_cached(KEYWORD_INDEX_FILE, file_version(KEYWORD_INDEX_FILE))
    query_terms = tokenize(query)
    scored = []
    for chunk in index["chunks"]:
        terms = tokenize(chunk["text"])
        counts = Counter(terms)
        length = max(sum(counts.values()), 1)
        score = 0.0
        k1 = 1.5
        b = 0.75
        for term in query_terms:
            tf = counts.get(term, 0)
            if tf == 0:
                continue
            df = index["document_frequency"].get(term, 0)
            idf = math.log(1 + (index["total_chunks"] - df + 0.5) / (df + 0.5))
            denom = tf + k1 * (1 - b + b * length / max(index["average_length"], 1.0))
            score += idf * (tf * (k1 + 1)) / denom
        if score > 0:
            scored.append({"score": score, **chunk})
    scored.sort(key=lambda item: item["score"], reverse=True)
    return normalize_scores(scored[:top_k], "score")
