import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

try:
    from .document_registry import DEFAULT_MANIFEST, DocumentRecord, load_manifest, validate_manifest
except ImportError:
    from document_registry import DEFAULT_MANIFEST, DocumentRecord, load_manifest, validate_manifest


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "doc" / "raw"
EXTRACTED_DIR = ROOT / "doc" / "extracted"
MANIFEST_PATH = ROOT / "doc" / "references.md"


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\ufffd", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pdf(path: Path) -> tuple[str, list[dict]]:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("Install pypdf first: python -m pip install pypdf") from exc

    reader = PdfReader(str(path))
    pages = []
    metadata = []
    for index, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        if page_text.strip():
            pages.append(f"\n\n[PAGE {index}]\n{page_text}")
            metadata.append({"page": index, "chars": len(page_text)})
    return normalize_text("".join(pages)), metadata


def extract_word_xml(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        xml = archive.read("word/document.xml")
    root = ET.fromstring(xml)
    namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    paragraphs = []
    for para in root.iter(namespace + "p"):
        text = "".join(node.text or "" for node in para.iter(namespace + "t")).strip()
        if text:
            paragraphs.append(text)
    return normalize_text("\n".join(paragraphs))


def extract_plain(path: Path) -> str:
    return normalize_text(path.read_text(encoding="utf-8", errors="ignore"))


def classify_doc(path: Path) -> str:
    name = path.name.lower()
    if "cds" in name or "specification" in name:
        return "standard"
    if "nasa" in name or "101" in name:
        return "guide"
    if "智能化" in path.name:
        return "practice_guide"
    if "assessment" in name or "language model" in name:
        return "paper"
    if "mathematical programming" in name:
        return "method_paper"
    if "19950018008" in name:
        return "handbook"
    if "978-1-4419-7671-0" in name:
        return "handbook"
    if "handbook" in name or "technology" in name or "antenna" in name:
        return "handbook"
    if "总体设计" in path.name:
        return "design_report"
    return "reference"


def extract_one(
    path: Path,
    extracted_dir: Path = EXTRACTED_DIR,
    registry_record: DocumentRecord | None = None,
) -> dict:
    suffix = path.suffix.lower()
    page_meta: list[dict] = []
    output_name = (
        registry_record.document_id if registry_record else path.stem
    ) + ".txt"
    extraction_mode = "direct_source"
    if suffix == ".pdf":
        try:
            text, page_meta = extract_pdf(path)
        except Exception as exc:
            if "cryptography" not in str(exc).lower():
                raise
            cached_path = EXTRACTED_DIR / output_name
            output_path = extracted_dir / output_name
            if not cached_path.exists() or cached_path.resolve() == output_path.resolve():
                raise RuntimeError(
                    f"Encrypted PDF requires cryptography and no trusted cached "
                    f"extraction exists: {path}"
                ) from exc
            text = extract_plain(cached_path)
            extraction_mode = "trusted_cached_text_for_encrypted_pdf"
            print(f"using trusted cached extraction: {cached_path.name}")
    elif suffix in {".docx", ".docm"}:
        text = extract_word_xml(path)
    elif suffix in {".txt", ".md"}:
        text = extract_plain(path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

    output_path = extracted_dir / output_name
    output_path.write_text(text, encoding="utf-8")
    return {
        "document_id": registry_record.document_id if registry_record else path.stem,
        "chunk_id_prefix": (
            registry_record.metadata.get("chunk_id_prefix", path.stem)
            if registry_record
            else path.stem
        ),
        "source": registry_record.document_id if registry_record else path.stem,
        "title": registry_record.title if registry_record else path.stem,
        "file_name": path.name,
        "file_path": str(path),
        "doc_type": registry_record.document_type if registry_record else classify_doc(path),
        "production_allowed": registry_record.production_allowed if registry_record else True,
        "use_policy": registry_record.use_policy if registry_record else "legacy_compatibility",
        "case_copy_risk": registry_record.case_copy_risk if registry_record else classify_doc(path) == "design_report",
        "registry_metadata": registry_record.metadata if registry_record else {},
        "extracted_path": str(output_path),
        "chars": len(text),
        "pages": page_meta,
        "extraction_mode": extraction_mode,
    }


def write_manifest(records: list[dict], path: Path = MANIFEST_PATH) -> None:
    lines = [
        "# 知识库资料清单",
        "",
        "| 来源 | 类型 | 生产准入 | 使用策略 | 字符数 | 原始文件 | 抽取文本 |",
        "|---|---|---|---|---:|---|---|",
    ]
    for record in records:
        lines.append(
            "| {source} | {doc_type} | {production_allowed} | {use_policy} | {chars} | {file_name} | {extracted} |".format(
                source=record["source"],
                doc_type=record["doc_type"],
                production_allowed=record.get("production_allowed", True),
                use_policy=record.get("use_policy", "legacy_compatibility"),
                chars=record["chars"],
                file_name=record["file_name"],
                extracted=Path(record["extracted_path"]).name,
            )
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def discover_legacy_files() -> list[Path]:
    supported = {".pdf", ".docx", ".docm", ".txt", ".md"}
    return [
        path
        for path in RAW_DIR.rglob("*")
        if path.is_file() and path.suffix.lower() in supported
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=EXTRACTED_DIR)
    parser.add_argument("--references-output", type=Path, default=MANIFEST_PATH)
    parser.add_argument("--include-quarantine", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    registry_records = load_manifest(args.manifest)
    if registry_records:
        errors = validate_manifest(registry_records)
        if errors:
            for error in errors:
                print(f"manifest error: {error}")
            return 1
        selected = [
            record
            for record in registry_records
            if record.production_allowed or args.include_quarantine
        ]
        print(
            f"manifest mode: {len(selected)} selected / "
            f"{len(registry_records)} registered"
        )
    else:
        selected = [
            DocumentRecord(
                document_id=path.stem,
                path=path,
                title=path.stem,
                document_type=classify_doc(path),
                production_allowed=True,
                use_policy="legacy_compatibility",
                case_copy_risk=classify_doc(path) == "design_report",
                metadata={},
            )
            for path in discover_legacy_files()
        ]
        print("legacy compatibility mode: manifest not found or empty")
    if args.dry_run:
        for record in selected:
            print(
                f"would extract: {record.document_id} | {record.document_type} | "
                f"production={record.production_allowed} | {record.path}"
            )
        return 0

    args.output_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for registry_record in sorted(selected, key=lambda item: item.document_id):
        print(f"extracting: {registry_record.path.name}")
        records.append(
            extract_one(
                registry_record.path,
                extracted_dir=args.output_dir,
                registry_record=registry_record,
            )
        )

    metadata_path = args.output_dir / "metadata.json"
    metadata_path.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    args.references_output.parent.mkdir(parents=True, exist_ok=True)
    write_manifest(records, args.references_output)
    print(f"extracted {len(records)} documents")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
