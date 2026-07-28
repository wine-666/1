import json
import sys
import tempfile
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rag.build_index import build_chunks, build_keyword_index  # noqa: E402
from rag.document_registry import load_manifest, validate_manifest  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        doc_root = root / "doc"
        production = doc_root / "production_raw" / "standards"
        quarantine = doc_root / "case_quarantine" / "full_design_reports"
        extracted = doc_root / "extracted"
        production.mkdir(parents=True)
        quarantine.mkdir(parents=True)
        extracted.mkdir(parents=True)

        production_file = production / "standard.txt"
        quarantine_file = quarantine / "complete_design.txt"
        production_file.write_text("The system shall retain positive power margin.", encoding="utf-8")
        quarantine_file.write_text("Complete model design parameters.", encoding="utf-8")
        manifest = doc_root / "document_manifest.yaml"
        manifest.write_text(
            yaml.safe_dump(
                {
                    "version": 1,
                    "default_policy": {"production_allowed": False},
                    "documents": [
                        {
                            "id": "power_standard",
                            "file": "production_raw/standards/standard.txt",
                            "title": "Power standard",
                            "document_type": "standard",
                            "production_allowed": True,
                            "use_policy": "constraint_evidence",
                            "case_copy_risk": False,
                        },
                        {
                            "id": "complete_design_case",
                            "file": "case_quarantine/full_design_reports/complete_design.txt",
                            "title": "Complete design case",
                            "document_type": "design_report",
                            "production_allowed": False,
                            "use_policy": "evaluation_only",
                            "case_copy_risk": True,
                        },
                    ],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        records = load_manifest(manifest)
        if validate_manifest(records):
            print("DOCUMENT INGESTION TEST FAILED: valid manifest rejected")
            return 1

        production_text = extracted / "power_standard.txt"
        quarantine_text = extracted / "complete_design_case.txt"
        orphan_text = extracted / "unregistered_orphan.txt"
        production_text.write_text("The system shall retain positive power margin.", encoding="utf-8")
        quarantine_text.write_text("Complete model design parameters.", encoding="utf-8")
        orphan_text.write_text("Unregistered stale extraction.", encoding="utf-8")
        metadata = [
            {
                "document_id": "power_standard",
                "chunk_id_prefix": "legacy_power_standard",
                "source": "power_standard",
                "file_name": production_file.name,
                "doc_type": "standard",
                "extracted_path": str(production_text),
                "production_allowed": True,
                "use_policy": "constraint_evidence",
                "case_copy_risk": False,
            },
            {
                "document_id": "complete_design_case",
                "chunk_id_prefix": "legacy_complete_design_case",
                "source": "complete_design_case",
                "file_name": quarantine_file.name,
                "doc_type": "design_report",
                "extracted_path": str(quarantine_text),
                "production_allowed": False,
                "use_policy": "evaluation_only",
                "case_copy_risk": True,
            },
        ]
        (extracted / "metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False), encoding="utf-8"
        )

        production_chunks = build_chunks(extracted)
        production_sources = {item["document_id"] for item in production_chunks}
        if production_sources != {"power_standard"}:
            print(
                "DOCUMENT INGESTION TEST FAILED: production filtering returned "
                f"{sorted(production_sources)}"
            )
            return 1
        if not all(
            item["id"].startswith("legacy_power_standard::")
            for item in production_chunks
        ):
            print("DOCUMENT INGESTION TEST FAILED: chunk ID compatibility was lost")
            return 1
        all_chunks = build_chunks(extracted, include_non_production=True)
        all_sources = {item["document_id"] for item in all_chunks}
        if all_sources != {"power_standard", "complete_design_case"}:
            print("DOCUMENT INGESTION TEST FAILED: explicit quarantine inclusion is incorrect")
            return 1
        if "unregistered_orphan" in all_sources:
            print("DOCUMENT INGESTION TEST FAILED: orphan extraction entered index")
            return 1
        index = build_keyword_index(production_chunks)
        if index["total_chunks"] != len(production_chunks):
            print("DOCUMENT INGESTION TEST FAILED: keyword index count mismatch")
            return 1
        print(
            "DOCUMENT INGESTION TEST PASSED: "
            f"production={sorted(production_sources)} quarantine_excluded=True orphan_excluded=True"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
