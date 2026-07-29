import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from spacecraft_design.integration.providers import provider_environment_report


def _artifact_record(path: str | Path | None) -> dict[str, Any] | None:
    if path is None:
        return None
    artifact = Path(path)
    record: dict[str, Any] = {
        "path": str(artifact),
        "exists": artifact.is_file(),
    }
    if artifact.is_file():
        record["size_bytes"] = artifact.stat().st_size
        record["sha256"] = hashlib.sha256(artifact.read_bytes()).hexdigest()
    return record


def write_run_manifest(
    *,
    output_root: Path,
    request_id: str,
    execution_mode: str,
    artifacts: dict[str, str | Path | None],
) -> str:
    providers = provider_environment_report()
    manifest = {
        "schema_version": 1,
        "request_id": request_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "execution_mode": execution_mode,
        "python_contract": "3.11",
        "providers": {
            "chat": {
                "provider_id": providers["chat"]["provider_id"],
                "model": providers["chat"]["model"],
                "status": providers["chat"]["status"],
            },
            "embedding": {
                "provider_id": providers["embedding"]["provider_id"],
                "model": providers["embedding"]["model"],
                "status": providers["embedding"]["status"],
            },
            "search": {
                "provider_id": providers["search"]["provider_id"],
                "status": providers["search"]["status"],
            },
        },
        "artifacts": {
            name: _artifact_record(path) for name, path in artifacts.items()
        },
        "secrets_included": False,
    }
    path = output_root / "outputs" / "state" / "run_manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return str(path)


def update_run_manifest_artifacts(
    manifest_path: str | Path,
    artifacts: dict[str, str | Path | None],
) -> str:
    path = Path(manifest_path)
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or not isinstance(
        manifest.get("artifacts"), dict
    ):
        raise ValueError(f"Invalid run manifest: {path}")
    manifest["artifacts"].update(
        {name: _artifact_record(artifact) for name, artifact in artifacts.items()}
    )
    manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return str(path)
