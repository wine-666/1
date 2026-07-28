import json
import sys
from pathlib import Path
from typing import Any

from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.settings import get_model_settings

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


def build_client() -> tuple[OpenAI, str]:
    settings = get_model_settings()
    if not settings.embedding_api_key:
        raise RuntimeError("Missing MONI_API_KEY or OPENAI_API_KEY for embedding API.")

    kwargs: dict[str, Any] = {"api_key": settings.embedding_api_key}
    if settings.embedding_base_url:
        kwargs["base_url"] = settings.embedding_base_url
    return OpenAI(**kwargs), settings.embedding_model


def embed_query(text: str) -> list[float]:
    client, model = build_client()
    response = client.embeddings.create(model=model, input=text)
    return response.data[0].embedding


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
