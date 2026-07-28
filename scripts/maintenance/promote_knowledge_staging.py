import argparse
import os
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DOC_ROOT = ROOT / "doc"
STAGING = DOC_ROOT / "staging"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Atomically promote validated staging knowledge artifacts."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and list promotion inputs without changing files.",
    )
    return parser.parse_args()


def replace_file(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".promoting")
    shutil.copy2(source, temporary)
    os.replace(temporary, target)


def main() -> int:
    args = parse_args()
    file_pairs = [
        (STAGING / "chunks" / "chunks.jsonl", DOC_ROOT / "chunks" / "chunks.jsonl"),
        (
            STAGING / "indexes" / "keyword_index.json",
            DOC_ROOT / "indexes" / "keyword_index.json",
        ),
        (
            STAGING / "indexes" / "constraint_cards.jsonl",
            DOC_ROOT / "indexes" / "constraint_cards.jsonl",
        ),
        (
            STAGING / "indexes" / "vector_index.json",
            DOC_ROOT / "indexes" / "vector_index.json",
        ),
        (STAGING / "references.md", DOC_ROOT / "references.md"),
    ]
    extracted_source = STAGING / "extracted"
    if not extracted_source.exists():
        raise FileNotFoundError(extracted_source)
    for source, _ in file_pairs:
        if not source.exists():
            raise FileNotFoundError(source)

    if args.dry_run:
        for source, target in file_pairs:
            print(f"would promote: {source} -> {target}")
        print(f"would promote extracted files from: {extracted_source}")
        return 0

    extracted_target = DOC_ROOT / "extracted"
    extracted_target.mkdir(parents=True, exist_ok=True)
    staging_names = set()
    for source in extracted_source.iterdir():
        if not source.is_file():
            continue
        staging_names.add(source.name)
        replace_file(source, extracted_target / source.name)

    metadata_name = "metadata.json"
    for existing in extracted_target.glob("*.txt"):
        if existing.name not in staging_names:
            existing.unlink()
    if metadata_name not in staging_names:
        raise RuntimeError("staging extraction is missing metadata.json")

    for source, target in file_pairs:
        replace_file(source, target)
        print(f"promoted: {source} -> {target}")
    shutil.rmtree(STAGING)
    print(f"removed promoted staging tree: {STAGING}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
