import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXTRACTED_DIR = ROOT / "doc" / "extracted"
CHUNKS_DIR = ROOT / "doc" / "chunks"
INDEX_DIR = ROOT / "doc" / "indexes"
CHUNKS_FILE = CHUNKS_DIR / "chunks.jsonl"
INDEX_FILE = INDEX_DIR / "keyword_index.json"
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 150


def tokenize(text: str) -> list[str]:
    text = text.lower()
    words = re.findall(r"[a-z0-9_+\-.]+|[\u4e00-\u9fff]{1,4}", text)
    return [word for word in words if len(word.strip()) > 0]


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def load_metadata(extracted_dir: Path = EXTRACTED_DIR) -> dict[str, dict]:
    metadata_path = extracted_dir / "metadata.json"
    if not metadata_path.exists():
        return {}
    records = json.loads(metadata_path.read_text(encoding="utf-8"))
    return {Path(record["extracted_path"]).name: record for record in records}


def build_chunks(
    extracted_dir: Path = EXTRACTED_DIR,
    include_non_production: bool = False,
) -> list[dict]:
    metadata = load_metadata(extracted_dir)
    chunks = []
    if metadata:
        text_paths = [
            extracted_dir / file_name
            for file_name, record in metadata.items()
            if include_non_production or record.get("production_allowed", True)
        ]
    else:
        text_paths = sorted(extracted_dir.glob("*.txt"))
    for text_path in sorted(text_paths):
        if not text_path.exists():
            raise FileNotFoundError(f"metadata references missing extracted text: {text_path}")
        text = text_path.read_text(encoding="utf-8", errors="ignore")
        record = metadata.get(text_path.name, {})
        chunk_id_prefix = record.get("chunk_id_prefix", text_path.stem)
        for index, chunk in enumerate(chunk_text(text)):
            chunks.append(
                {
                    "id": f"{chunk_id_prefix}::{index:04d}",
                    "source": record.get("source", text_path.stem),
                    "doc_type": record.get("doc_type", "reference"),
                    "file_name": record.get("file_name", text_path.name),
                    "document_id": record.get("document_id", text_path.stem),
                    "production_allowed": record.get("production_allowed", True),
                    "use_policy": record.get("use_policy", "legacy_compatibility"),
                    "case_copy_risk": record.get("case_copy_risk", False),
                    "chunk_index": index,
                    "text": chunk,
                }
            )
    return chunks


def build_keyword_index(chunks: list[dict]) -> dict:
    document_frequency = defaultdict(int)
    chunk_terms = []
    for chunk in chunks:
        terms = tokenize(chunk["text"])
        counts = Counter(terms)
        chunk_terms.append(counts)
        for term in counts:
            document_frequency[term] += 1

    total_chunks = len(chunks)
    average_length = (
        sum(sum(counts.values()) for counts in chunk_terms) / total_chunks
        if total_chunks
        else 0.0
    )

    return {
        "total_chunks": total_chunks,
        "average_length": average_length,
        "document_frequency": dict(document_frequency),
        "chunks": chunks,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--extracted-dir", type=Path, default=EXTRACTED_DIR)
    parser.add_argument("--chunks-output", type=Path, default=CHUNKS_FILE)
    parser.add_argument("--index-output", type=Path, default=INDEX_FILE)
    parser.add_argument("--include-non-production", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    chunks = build_chunks(args.extracted_dir, args.include_non_production)
    if args.dry_run:
        sources = {chunk["document_id"] for chunk in chunks}
        print(f"would build {len(chunks)} chunks from {len(sources)} documents")
        return 0
    args.chunks_output.parent.mkdir(parents=True, exist_ok=True)
    args.index_output.parent.mkdir(parents=True, exist_ok=True)
    with args.chunks_output.open("w", encoding="utf-8") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    index = build_keyword_index(chunks)
    args.index_output.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    print(f"built {len(chunks)} chunks")
    print(f"chunks: {args.chunks_output}")
    print(f"index: {args.index_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
