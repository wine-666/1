from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
DOC_ROOT = ROOT / "doc"
DEFAULT_MANIFEST = DOC_ROOT / "document_manifest.yaml"


@dataclass(frozen=True)
class DocumentRecord:
    document_id: str
    path: Path
    title: str
    document_type: str
    production_allowed: bool
    use_policy: str
    case_copy_risk: bool
    metadata: dict[str, Any]


def load_manifest(path: Path = DEFAULT_MANIFEST) -> list[DocumentRecord]:
    if not path.exists():
        return []
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    defaults = payload.get("default_policy", {})
    records = []
    seen_ids = set()
    seen_paths = set()
    for item in payload.get("documents", []):
        document_id = item.get("id")
        relative_file = item.get("file")
        if not document_id or not relative_file:
            raise ValueError("Every manifest document requires id and file.")
        if document_id in seen_ids:
            raise ValueError(f"Duplicate document id: {document_id}")
        resolved = (path.parent / relative_file).resolve()
        if resolved in seen_paths:
            raise ValueError(f"Duplicate document file: {relative_file}")
        manifest_root = path.parent.resolve()
        if manifest_root != resolved and manifest_root not in resolved.parents:
            raise ValueError(f"Document must stay inside doc/: {relative_file}")
        seen_ids.add(document_id)
        seen_paths.add(resolved)
        production_allowed = bool(
            item.get(
                "production_allowed",
                defaults.get("production_allowed", False),
            )
        )
        use_policy = item.get("use_policy", defaults.get("use_policy", "review_required"))
        records.append(
            DocumentRecord(
                document_id=document_id,
                path=resolved,
                title=item.get("title", resolved.stem),
                document_type=item.get("document_type", "reference"),
                production_allowed=production_allowed,
                use_policy=use_policy,
                case_copy_risk=bool(item.get("case_copy_risk", False)),
                metadata=dict(item),
            )
        )
    return records


def validate_manifest(
    records: list[DocumentRecord], require_files: bool = True
) -> list[str]:
    errors = []
    allowed_policies = {
        "constraint_evidence",
        "method_reference",
        "method_and_constraint_reference",
        "capability_reference",
        "evaluation_only",
        "review_required",
    }
    for record in records:
        if require_files and not record.path.exists():
            errors.append(f"missing document file: {record.path}")
        if record.use_policy not in allowed_policies:
            errors.append(
                f"unsupported use_policy for {record.document_id}: {record.use_policy}"
            )
        if record.case_copy_risk and record.production_allowed:
            errors.append(
                f"case-copy-risk document cannot enter production: {record.document_id}"
            )
        if record.use_policy == "evaluation_only" and record.production_allowed:
            errors.append(
                f"evaluation-only document cannot enter production: {record.document_id}"
            )
    return errors
