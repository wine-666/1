import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.providers import (
    EmbeddingProvider,
    build_embedding_provider,
)

try:
    from .common import (
        VECTOR_INDEX_FILE,
        cosine_similarity,
        file_version,
        load_json_cached,
        normalize_scores,
    )
except ImportError:
    from common import (
        VECTOR_INDEX_FILE,
        cosine_similarity,
        file_version,
        load_json_cached,
        normalize_scores,
    )


def build_client() -> tuple[EmbeddingProvider, str]:
    provider = build_embedding_provider()
    return provider, provider.model


def embed_query(text: str) -> list[float]:
    client, model = build_client()
    return client.embed(text)[0]


def vector_query(text: str, top_k: int = 6) -> list[dict[str, Any]]:
    if not VECTOR_INDEX_FILE.exists():
        raise RuntimeError("Vector index is missing. Run: python rag/embed_index.py")

    index = load_json_cached(VECTOR_INDEX_FILE, file_version(VECTOR_INDEX_FILE))
    query_vector = embed_query(text)
    results = []
    for chunk in index["chunks"]:
        score = cosine_similarity(query_vector, chunk["embedding"])
        result = {key: value for key, value in chunk.items() if key != "embedding"}
        result["score"] = score
        results.append(result)
    results.sort(key=lambda item: item["score"], reverse=True)
    return normalize_scores(results[:top_k], "score")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print('Usage: python rag/vector_query.py "query"')
        return 1

    for index, result in enumerate(vector_query(" ".join(sys.argv[1:])), start=1):
        print(
            f"\n[{index}] score={result['score']:.3f} "
            f"source={result['source']} chunk={result['chunk_index']}"
        )
        print(result["text"][:600].replace("\n", " "))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
