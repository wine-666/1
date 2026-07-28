import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.settings import get_model_settings

try:
    from .common import CHUNKS_FILE, VECTOR_INDEX_FILE, load_chunks
except ImportError:
    from common import CHUNKS_FILE, VECTOR_INDEX_FILE, load_chunks


DEFAULT_BATCH_SIZE = 8
DEFAULT_MAX_RETRIES = 10
DEFAULT_SAVE_EVERY_BATCHES = 10


def build_client() -> tuple[OpenAI, str]:
    settings = get_model_settings()
    if not settings.embedding_api_key:
        raise RuntimeError("Missing MONI_API_KEY or OPENAI_API_KEY for embedding API.")

    kwargs: dict[str, Any] = {"api_key": settings.embedding_api_key}
    if settings.embedding_base_url:
        kwargs["base_url"] = settings.embedding_base_url
    return OpenAI(**kwargs), settings.embedding_model


def embed_texts(
    client: OpenAI,
    model: str,
    texts: list[str],
    max_retries: int = DEFAULT_MAX_RETRIES,
) -> list[list[float]]:
    for attempt in range(1, max_retries + 1):
        try:
            response = client.embeddings.create(model=model, input=texts)
            return [item.embedding for item in response.data]
        except Exception:
            if attempt >= max_retries:
                raise
            sleep_seconds = min(2**attempt, 30)
            print(f"embedding request failed; retrying in {sleep_seconds}s")
            time.sleep(sleep_seconds)
    raise RuntimeError("unreachable embedding retry state")


def load_existing_index(
    model: str,
    current_chunks: dict[str, dict[str, Any]],
    vector_index_path: Path = VECTOR_INDEX_FILE,
) -> list[dict[str, Any]]:
    if not vector_index_path.exists():
        return []
    try:
        payload = json.loads(vector_index_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    if payload.get("model") != model:
        return []
    unique: dict[str, dict[str, Any]] = {}
    for item in payload.get("chunks", []):
        item_id = item.get("id")
        if item_id in current_chunks:
            current = current_chunks[item_id]
            if item.get("text") != current.get("text"):
                continue
            unique[item_id] = {
                "id": item_id,
                "source": current["source"],
                "document_id": current.get("document_id", current["source"]),
                "doc_type": current["doc_type"],
                "file_name": current["file_name"],
                "production_allowed": current.get("production_allowed", True),
                "use_policy": current.get("use_policy", "legacy_compatibility"),
                "case_copy_risk": current.get("case_copy_risk", False),
                "chunk_index": current["chunk_index"],
                "text": current["text"],
                "embedding": item["embedding"],
            }
    return list(unique.values())


def save_index(
    model: str,
    embedded: list[dict[str, Any]],
    vector_index_path: Path = VECTOR_INDEX_FILE,
) -> None:
    vector_index_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = vector_index_path.with_suffix(vector_index_path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(
            {
                "model": model,
                "total_chunks": len(embedded),
                "chunks": embedded,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    os.replace(temporary_path, vector_index_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--chunks-input", type=Path, default=CHUNKS_FILE)
    parser.add_argument("--output", type=Path, default=VECTOR_INDEX_FILE)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    args = parse_args()
    chunks = load_chunks(args.chunks_input)
    if args.dry_run:
        print(
            f"would embed {len(chunks)} chunks from {args.chunks_input} "
            f"to {args.output}"
        )
        return 0
    client, model = build_client()
    batch_size = int(os.getenv("EMBEDDING_BATCH_SIZE", str(DEFAULT_BATCH_SIZE)))
    save_every_batches = int(
        os.getenv("EMBEDDING_SAVE_EVERY_BATCHES", str(DEFAULT_SAVE_EVERY_BATCHES))
    )
    if save_every_batches <= 0:
        raise ValueError("EMBEDDING_SAVE_EVERY_BATCHES must be a positive integer.")
    current_chunks = {item["id"]: item for item in chunks}
    embedded = load_existing_index(model, current_chunks, args.output)
    embedded_ids = {item["id"] for item in embedded}
    if embedded:
        print(f"resuming vector index with {len(embedded)} existing chunks")
        save_index(model, embedded, args.output)

    pending_batches = 0
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        batch = [item for item in batch if item["id"] not in embedded_ids]
        if not batch:
            continue
        print(f"embedding {start + 1}-{start + len(batch)} / {len(chunks)}")
        vectors = embed_texts(client, model, [item["text"] for item in batch])
        for chunk, vector in zip(batch, vectors):
            embedded_item = {
                "id": chunk["id"],
                "source": chunk["source"],
                "document_id": chunk.get("document_id", chunk["source"]),
                "doc_type": chunk["doc_type"],
                "file_name": chunk["file_name"],
                "production_allowed": chunk.get("production_allowed", True),
                "use_policy": chunk.get("use_policy", "legacy_compatibility"),
                "case_copy_risk": chunk.get("case_copy_risk", False),
                "chunk_index": chunk["chunk_index"],
                "text": chunk["text"],
                "embedding": vector,
            }
            embedded.append(embedded_item)
            embedded_ids.add(chunk["id"])
        pending_batches += 1
        if pending_batches >= save_every_batches:
            save_index(model, embedded, args.output)
            pending_batches = 0
        time.sleep(0.1)

    if pending_batches:
        save_index(model, embedded, args.output)
    print(f"vector index: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
