import argparse
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Sequence


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = ROOT / "dist"
PACKAGE_ROOT = "cubesat_mvp"
CORE_ROOT_FILES = {
    ".editorconfig",
    ".env.example",
    ".gitattributes",
    ".gitignore",
    "CHANGELOG.md",
    "PROJECT_MEMORY.md",
    "README.md",
    "cadquery_deps.txt",
    "environment.yml",
    "main.py",
}
CORE_DIRECTORIES = {
    "configs",
    "rag",
    "scripts",
    "spacecraft_design",
    "tests",
}
CORE_REQUEST_FILES = {
    "requests/design_decision.json",
    "requests/mission_request.txt",
}
KNOWLEDGE_PATHS = {
    "doc/chunks",
    "doc/extracted",
    "doc/indexes",
    "doc/production_raw",
    "doc/raw",
    "doc/document_manifest.yaml",
    "doc/references.md",
}
EXCLUDED_NAMES = {"__pycache__", ".git", ".agents", ".cache"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".tmp", ".partial"}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_file(path: Path) -> bool:
    return not any(part in EXCLUDED_NAMES for part in path.parts) and (
        path.suffix.lower() not in EXCLUDED_SUFFIXES
    )


def distribution_files(project_root: Path, profile: str) -> list[Path]:
    project_root = project_root.resolve()
    files: set[Path] = set()
    if profile == "core":
        for relative in CORE_ROOT_FILES | CORE_REQUEST_FILES:
            path = project_root / relative
            if path.is_file():
                files.add(path)
        framework = project_root / "doc/framework"
        if framework.is_dir():
            files.update(path for path in framework.rglob("*") if path.is_file())
        for directory in CORE_DIRECTORIES:
            root = project_root / directory
            if root.is_dir():
                files.update(path for path in root.rglob("*") if path.is_file())
    elif profile == "knowledge":
        for relative in KNOWLEDGE_PATHS:
            path = project_root / relative
            if path.is_file():
                files.add(path)
            elif path.is_dir():
                files.update(item for item in path.rglob("*") if item.is_file())
    else:
        raise ValueError(f"Unsupported distribution profile: {profile}")
    return sorted(
        (path for path in files if _safe_file(path.relative_to(project_root))),
        key=lambda path: path.relative_to(project_root).as_posix(),
    )


def build_distribution(
    *, project_root: Path, output_dir: Path, profile: str, version: str
) -> dict[str, object]:
    project_root = project_root.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    files = distribution_files(project_root, profile)
    archive = output_dir / f"cubesat_sandbox_v{version}_{profile}.zip"
    records = []
    with zipfile.ZipFile(
        archive,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=1,
        allowZip64=True,
    ) as bundle:
        for path in files:
            relative = path.relative_to(project_root).as_posix()
            bundle.write(path, f"{PACKAGE_ROOT}/{relative}")
            records.append(
                {
                    "path": relative,
                    "size_bytes": path.stat().st_size,
                    "sha256": _sha256(path),
                }
            )
    manifest = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "workflow_version": version,
        "profile": profile,
        "archive": str(archive),
        "archive_size_bytes": archive.stat().st_size,
        "archive_sha256": _sha256(archive),
        "file_count": len(records),
        "uncompressed_size_bytes": sum(item["size_bytes"] for item in records),
        "files": records,
        "excluded": [
            ".env and local credentials",
            ".git and tool caches",
            "tasks and generated mission outputs",
            "quarantined knowledge sources",
        ],
        "secrets_included": False,
    }
    manifest_path = archive.with_suffix(".manifest.json")
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    archive.with_suffix(".sha256").write_text(
        f"{manifest['archive_sha256']}  {archive.name}\n", encoding="ascii"
    )
    return manifest


def _workflow_version(project_root: Path) -> str:
    import yaml

    payload = yaml.safe_load(
        (project_root / "configs/workflow.yaml").read_text(encoding="utf-8")
    )
    return str(payload["workflow"]["version"])


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build secret-free core and knowledge sandbox distributions."
    )
    parser.add_argument(
        "--profile", choices=("core", "knowledge", "all"), default="all"
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    profiles: Iterable[str] = (
        ("core", "knowledge") if args.profile == "all" else (args.profile,)
    )
    version = _workflow_version(ROOT)
    results = [
        build_distribution(
            project_root=ROOT,
            output_dir=args.output_dir,
            profile=profile,
            version=version,
        )
        for profile in profiles
    ]
    print(
        json.dumps(
            [
                {
                    key: result[key]
                    for key in (
                        "profile",
                        "archive",
                        "archive_size_bytes",
                        "archive_sha256",
                        "file_count",
                        "uncompressed_size_bytes",
                    )
                }
                for result in results
            ],
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
