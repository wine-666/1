import json
import math
import re
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INDEX_FILE = ROOT / "doc" / "indexes" / "keyword_index.json"


def tokenize(text: str) -> list[str]:
    text = text.lower()
    return re.findall(r"[a-z0-9_+\-.]+|[\u4e00-\u9fff]{1,4}", text)


def score_chunk(query_terms: list[str], chunk: dict, document_frequency: dict, total_chunks: int, average_length: float) -> float:
    terms = tokenize(chunk["text"])
    counts = Counter(terms)
    length = max(sum(counts.values()), 1)
    k1 = 1.5
    b = 0.75
    score = 0.0
    for term in query_terms:
        tf = counts.get(term, 0)
        if tf == 0:
            continue
        df = document_frequency.get(term, 0)
        idf = math.log(1 + (total_chunks - df + 0.5) / (df + 0.5))
        denom = tf + k1 * (1 - b + b * length / max(average_length, 1.0))
        score += idf * (tf * (k1 + 1)) / denom
    return score


def query(text: str, top_k: int = 5) -> list[dict]:
    index = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    query_terms = tokenize(text)
    scored = []
    for chunk in index["chunks"]:
        score = score_chunk(
            query_terms,
            chunk,
            index["document_frequency"],
            index["total_chunks"],
            index["average_length"],
        )
        if score > 0:
            scored.append((score, chunk))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [{"score": score, **chunk} for score, chunk in scored[:top_k]]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print('Usage: python rag/query_index.py "query text"')
        return 1
    results = query(" ".join(sys.argv[1:]))
    for index, result in enumerate(results, start=1):
        print(f"\n[{index}] score={result['score']:.3f} source={result['source']} chunk={result['chunk_index']}")
        print(result["text"][:600].replace("\n", " "))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
