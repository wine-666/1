from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from spacecraft_design.integration.config_registry import ConfigurationRegistry
from spacecraft_design.integration.external_tool_fingerprints import ExternalToolFingerprinter

ARTIFACT_KEYS = {
    "model_file",
    "step_path",
    "mesh_path",
    "input_path",
    "result_path",
}


def content_hash(value: Any) -> str:
    payload = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def changed_config_paths(previous: Any, current: Any, prefix: str = "") -> list[str]:
    if isinstance(previous, dict) and isinstance(current, dict):
        changed = []
        for key in sorted(set(previous) | set(current)):
            path = f"{prefix}.{key}" if prefix else str(key)
            if key not in previous or key not in current:
                changed.append(path)
                continue
            changed.extend(changed_config_paths(previous[key], current[key], path))
        return changed
    if previous != current:
        return [prefix or "<root>"]
    return []


class IncrementalExecutionSession:
    def __init__(
        self,
        *,
        workflow_config: dict[str, Any],
        incremental_config: dict[str, Any],
        mission_config: dict[str, Any],
        output_root: Path,
        project_root: Path,
        requested: bool,
    ) -> None:
        self.workflow_config = workflow_config
        self.incremental_config = incremental_config
        self.mission_config = mission_config
        self.output_root = output_root
        self.project_root = project_root
        self.configuration_registry = self._configuration_registry()
        workflow = workflow_config["workflow"]
        self.state_path = output_root / workflow["save_state_path"]
        self.cache_path = output_root / workflow["save_execution_cache_path"]
        self.requested = requested
        self.previous_state: dict[str, Any] = {}
        self.previous_manifest: dict[str, Any] = {}
        self.changed_paths: list[str] = []
        self.direct_invalidated_steps: set[str] = set()
        self.changed_outputs: dict[str, bool] = {}
        self.cache_hits: list[str] = []
        self.executed_steps: list[str] = []
        self.reasons: dict[str, str] = {}
        self.cache_available = False
        self.full_recompute_reason: str | None = None
        self.runtime_fingerprint = self._runtime_fingerprint()
        self.external_tool_fingerprints = self._external_tool_fingerprints()
        self._prepare()

    def _prepare(self) -> None:
        steps = self.workflow_config["steps"]
        all_step_ids = {step["id"] for step in steps if step.get("enabled", True)}
        if not self.requested:
            self.direct_invalidated_steps = set(all_step_ids)
            self.full_recompute_reason = "full_execution_requested"
            return
        if not self.state_path.is_file() or not self.cache_path.is_file():
            self.direct_invalidated_steps = set(all_step_ids)
            self.full_recompute_reason = "cache_or_previous_state_missing"
            return
        try:
            self.previous_state = json.loads(self.state_path.read_text(encoding="utf-8"))
            self.previous_manifest = json.loads(
                self.cache_path.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            self.direct_invalidated_steps = set(all_step_ids)
            self.full_recompute_reason = "cache_or_previous_state_invalid"
            return
        if self.previous_manifest.get("workflow_version") != self.workflow_config[
            "workflow"
        ]["version"]:
            self.direct_invalidated_steps = set(all_step_ids)
            self.full_recompute_reason = "workflow_version_changed"
            return
        if self.previous_manifest.get("runtime_fingerprint") != self.runtime_fingerprint:
            self.direct_invalidated_steps = set(all_step_ids)
            self.full_recompute_reason = "runtime_source_or_config_changed"
            return
        previous_config = self.previous_manifest.get("mission_config")
        if not isinstance(previous_config, dict):
            self.direct_invalidated_steps = set(all_step_ids)
            self.full_recompute_reason = "mission_config_snapshot_missing"
            return
        self.cache_available = True
        previous_tools = self.previous_manifest.get(
            "external_tool_fingerprints", {}
        )
        if previous_tools.get("active_result_fingerprint") != (
            self.external_tool_fingerprints.get("active_result_fingerprint")
        ):
            self.direct_invalidated_steps.add("engineering_simulation")
            self.reasons["external_tool_change"] = (
                "enabled result-producing solver fingerprint changed"
            )
        self.changed_paths = changed_config_paths(previous_config, self.mission_config)
        unmatched = []
        for path in self.changed_paths:
            matched = False
            for rule in self.incremental_config.get("invalidation_rules", []):
                prefix = str(rule["path_prefix"])
                if path == prefix or path.startswith(prefix + "."):
                    self.direct_invalidated_steps.update(rule["steps"])
                    matched = True
            if not matched:
                unmatched.append(path)
        self.direct_invalidated_steps.update(
            self.incremental_config.get("always_run_steps", [])
        )
        if unmatched:
            self.direct_invalidated_steps = set(all_step_ids)
            self.full_recompute_reason = "unmapped_config_change"
            self.reasons["unmapped_config_change"] = ", ".join(unmatched)

    def reusable_output(self, step: dict[str, Any]) -> Any | None:
        step_id = step["id"]
        output_key = step["output_key"]
        if not self.requested or not self.cache_available:
            self.reasons[step_id] = self.full_recompute_reason or "cache_unavailable"
            return None
        if step_id in self.direct_invalidated_steps:
            self.reasons[step_id] = "direct_config_invalidation"
            return None
        dependencies = list(step.get("depends_on", []))
        if step.get("cache_dependency_mode") == "all_previous":
            dependencies = list(self.changed_outputs)
        changed_dependencies = [
            dependency
            for dependency in dependencies
            if self.changed_outputs.get(dependency, False)
        ]
        if changed_dependencies:
            self.reasons[step_id] = (
                "changed_dependencies:" + ",".join(changed_dependencies)
            )
            return None
        if output_key not in self.previous_state:
            self.reasons[step_id] = "previous_output_missing"
            return None
        previous_output = self.previous_state[output_key]
        manifest_step = self.previous_manifest.get("steps", {}).get(step_id, {})
        if manifest_step.get("output_hash") != content_hash(previous_output):
            self.reasons[step_id] = "previous_output_hash_mismatch"
            return None
        if not self._artifacts_exist(previous_output):
            self.reasons[step_id] = "required_artifact_missing"
            return None
        self.cache_hits.append(step_id)
        self.changed_outputs[output_key] = False
        self.reasons[step_id] = "content_hash_cache_hit"
        return previous_output

    def record_execution(self, step: dict[str, Any], output: Any) -> None:
        step_id = step["id"]
        output_key = step["output_key"]
        previous_hash = (
            self.previous_manifest.get("steps", {})
            .get(step_id, {})
            .get("output_hash")
        )
        self.changed_outputs[output_key] = previous_hash != content_hash(output)
        self.executed_steps.append(step_id)
        self.reasons.setdefault(step_id, "executed")

    def audit(self) -> dict[str, Any]:
        return {
            "mode": "incremental" if self.requested else "full",
            "cache_available": self.cache_available,
            "full_recompute_reason": self.full_recompute_reason,
            "changed_config_paths": self.changed_paths,
            "direct_invalidated_steps": sorted(self.direct_invalidated_steps),
            "cache_hit_steps": self.cache_hits,
            "executed_steps": self.executed_steps,
            "cache_hit_count": len(self.cache_hits),
            "executed_step_count": len(self.executed_steps),
            "step_reasons": self.reasons,
        }

    def save_manifest(self, state: dict[str, Any]) -> None:
        manifest = {
            "schema_version": 1,
            "workflow_version": self.workflow_config["workflow"]["version"],
            "runtime_fingerprint": self.runtime_fingerprint,
            "external_tool_fingerprints": self.external_tool_fingerprints,
            "mission_config_hash": content_hash(self.mission_config),
            "mission_config": self.mission_config,
            "steps": {
                step["id"]: {
                    "agent": step["agent"],
                    "output_key": step["output_key"],
                    "output_hash": content_hash(state.get(step["output_key"])),
                }
                for step in self.workflow_config["steps"]
                if step.get("enabled", True)
            },
        }
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _runtime_fingerprint(self) -> str:
        paths = list(self.project_root.glob("*.py"))
        paths.extend((self.project_root / "rag").glob("*.py"))
        if self.configuration_registry is None:
            paths.extend((self.project_root / "configs").rglob("*.yaml"))
            paths.extend((self.project_root / "configs").rglob("*.yml"))
        else:
            paths.extend(
                record.path for record in self.configuration_registry.records()
            )
            paths.append(self.configuration_registry.registry_path)
        digest = hashlib.sha256()
        for path in sorted(set(paths), key=lambda item: item.as_posix().lower()):
            if not path.is_file():
                continue
            digest.update(path.relative_to(self.project_root).as_posix().encode("utf-8"))
            digest.update(path.read_bytes())
        return digest.hexdigest()

    def _external_tool_fingerprints(self) -> dict[str, Any]:
        if self.configuration_registry is None:
            return ExternalToolFingerprinter().inspect({})
        config = self.configuration_registry.load("integration.simulation")
        self._merge_nested(
            config,
            self.mission_config.get("simulation_overrides", {}),
        )
        return ExternalToolFingerprinter().inspect(config)

    def _configuration_registry(self) -> ConfigurationRegistry | None:
        config_root = self.project_root / "configs"
        registry_path = config_root / "configuration_registry.yaml"
        if not config_root.exists():
            return None
        if not registry_path.is_file():
            raise ValueError(
                f"Configuration registry is required for project execution: {registry_path}"
            )
        return ConfigurationRegistry(registry_path, self.project_root)

    @staticmethod
    def _merge_nested(target: dict[str, Any], override: dict[str, Any]) -> None:
        for key, value in override.items():
            if isinstance(value, dict) and isinstance(target.get(key), dict):
                IncrementalExecutionSession._merge_nested(target[key], value)
            else:
                target[key] = value

    def _artifacts_exist(self, value: Any) -> bool:
        if isinstance(value, dict):
            for key, item in value.items():
                if key in ARTIFACT_KEYS and isinstance(item, str) and item:
                    path = Path(item)
                    if not path.is_absolute():
                        path = self.project_root / path
                    if not path.exists():
                        return False
                if not self._artifacts_exist(item):
                    return False
        elif isinstance(value, list):
            return all(self._artifacts_exist(item) for item in value)
        return True
