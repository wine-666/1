import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[2]
POLICY_PATH = ROOT / "configs" / "post_freeze_change_control.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_approvals(directory: Path) -> list[dict[str, Any]]:
    approvals = []
    if not directory.is_dir():
        return approvals
    for path in sorted(directory.glob("*.yaml")):
        payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        batch = payload.get("change_request_batch")
        if batch is not None:
            defaults = dict(batch.get("defaults", {}))
            records = [
                {**defaults, **record} for record in batch.get("changes", [])
            ]
        else:
            records = payload.get("change_requests")
            if records is None:
                records = [payload.get("change_request", payload)]
        for source_record in records:
            record = dict(source_record)
            record["record_path"] = str(path.relative_to(ROOT))
            approvals.append(record)
    return approvals


def load_current_interfaces(path: Path) -> list[dict[str, Any]]:
    freeze = yaml.safe_load(path.read_text(encoding="utf-8"))["release"]
    records = freeze.get("frozen_interfaces")
    if records is None:
        records = [
            {"id": item, "path": item}
            for item in freeze.get("frozen_interface_files", [])
        ]
    normalized = []
    seen_ids = set()
    for record in records:
        interface_id = record["id"]
        if interface_id in seen_ids:
            raise ValueError(f"duplicate frozen interface id: {interface_id}")
        seen_ids.add(interface_id)
        normalized.append(
            {
                "interface_id": interface_id,
                "path": record["path"],
                "legacy_paths": list(record.get("legacy_paths", [])),
            }
        )
    return normalized


def match_current_interface(
    baseline_item: dict[str, Any], current_interfaces: list[dict[str, Any]]
) -> dict[str, Any] | None:
    interface_id = baseline_item.get("interface_id")
    if interface_id:
        for item in current_interfaces:
            if item["interface_id"] == interface_id:
                return item
    baseline_path = baseline_item["path"]
    for item in current_interfaces:
        if baseline_path == item["path"] or baseline_path in item["legacy_paths"]:
            return item
    return None


def approval_for(
    drift: dict[str, Any],
    approvals: list[dict[str, Any]],
    required_fields: list[str],
    required_evidence: list[str],
) -> dict[str, Any] | None:
    for approval in approvals:
        if (
            (
                approval.get("interface_id") == drift["interface_id"]
                or approval.get("path") == drift["baseline_path"]
            )
            and approval.get("baseline_path", approval.get("path"))
            == drift["baseline_path"]
            and approval.get("current_path", drift["current_path"])
            == drift["current_path"]
            and approval.get("baseline_sha256") == drift["baseline_sha256"]
            and approval.get("proposed_sha256") == drift["current_sha256"]
        ):
            missing_fields = [field for field in required_fields if not approval.get(field)]
            evidence = approval.get("validation_evidence", {})
            missing_evidence = [name for name in required_evidence if not evidence.get(name)]
            return {
                "change_id": approval.get("change_id"),
                "status": approval.get("status"),
                "record_path": approval.get("record_path"),
                "missing_fields": missing_fields,
                "missing_validation_evidence": missing_evidence,
                "complete": (
                    approval.get("status") == "approved"
                    and not missing_fields
                    and not missing_evidence
                ),
            }
    return None


def markdown(audit: dict[str, Any]) -> str:
    rows = "\n".join(
        f"| `{item['interface_id']}` | `{item['baseline_path']}` | `{item['current_path']}` | `{item['status']}` | `{(item.get('approval') or {}).get('change_id')}` |"
        for item in audit["file_results"]
    )
    return f"""# Post-Freeze Change Audit

- Status: `{audit['status']}`
- Policy version: `{audit['policy_version']}`
- Frozen files: `{audit['frozen_file_count']}`
- Drift count: `{audit['drift_count']}`
- Approved drift count: `{audit['approved_drift_count']}`

| Interface | Baseline Path | Current Path | Status | Change Request |
|---|---|---|---|---|
{rows}

Logical interface identifiers remain stable when implementation paths move. Any content drift or relocation blocks release until an approved change request contains exact old/new paths and hashes, rationale, affected missions, and all required validation evidence. Approval documents drift; it does not silently rewrite the immutable baseline.
"""


def main() -> int:
    policy = yaml.safe_load(POLICY_PATH.read_text(encoding="utf-8"))["change_control"]
    baseline_path = ROOT / policy["baseline_path"]
    if not baseline_path.is_file():
        raise FileNotFoundError(
            "schema freeze baseline is missing; run generate_convergence_release.py once"
        )
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    approvals = load_approvals(ROOT / policy["approvals_directory"])
    current_interfaces = load_current_interfaces(
        ROOT / policy.get("freeze_config_path", "configs/release_freeze.yaml")
    )
    file_results = []
    drift_count = 0
    approved_drift_count = 0
    for item in baseline["frozen_interface_files"]:
        current = match_current_interface(item, current_interfaces)
        interface_id = item.get("interface_id", (current or {}).get("interface_id", item["path"]))
        current_path = (current or {}).get("path", item["path"])
        path = ROOT / current_path
        current_hash = sha256(path) if path.is_file() else None
        drift = {
            "interface_id": interface_id,
            "path": item["path"],
            "baseline_path": item["path"],
            "current_path": current_path,
            "relocated": current_path != item["path"],
            "baseline_sha256": item["sha256"],
            "current_sha256": current_hash,
        }
        if current_hash == item["sha256"] and not drift["relocated"]:
            file_results.append({**drift, "status": "unchanged", "approval": None})
            continue
        drift_count += 1
        approval = approval_for(
            drift,
            approvals,
            policy["required_approval_fields"],
            policy["required_validation_evidence"],
        )
        if approval and approval["complete"]:
            approved_drift_count += 1
            status = "approved_drift_pending_rebaseline"
        else:
            status = "unapproved_drift"
        file_results.append({**drift, "status": status, "approval": approval})
    audit = {
        "status": "pass" if drift_count == 0 else "fail",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "policy_version": policy["policy_version"],
        "baseline_path": str(baseline_path.relative_to(ROOT)),
        "frozen_file_count": len(file_results),
        "drift_count": drift_count,
        "approved_drift_count": approved_drift_count,
        "file_results": file_results,
    }
    json_path = ROOT / policy["audit_json_path"]
    markdown_path = ROOT / policy["audit_markdown_path"]
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown_path.write_text(markdown(audit), encoding="utf-8")
    print(json.dumps({key: audit[key] for key in ("status", "frozen_file_count", "drift_count", "approved_drift_count")}, indent=2))
    return 0 if audit["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
