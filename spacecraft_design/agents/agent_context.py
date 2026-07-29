from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import yaml

from spacecraft_design.integration.settings import PROJECT_ROOT
from spacecraft_design.integration.config_registry import (
    load_config as load_registered_config,
)


CONFIG_DIR = PROJECT_ROOT / "configs"


class TraceabilityBuilder:
    def build(self, mission_config: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
        payload = mission_config.get("requirements", {})
        rule_results = {item["rule_id"]: item for item in state.get("verification", {}).get("rule_results", [])}
        records = []
        for requirement in payload.get("requirements", []):
            paths = requirement.get("mapped_paths", [])
            rules = requirement.get("verification_rules", [])
            mapped = {path: get_nested(mission_config, path) for path in paths}
            verification = [rule_results[rule] for rule in rules if rule in rule_results]
            if requirement.get("status") == "knowledge_gap_unmodeled": status = "unverified_gap"
            elif rules and len(verification) != len(rules): status = "verification_missing"
            elif verification and all(item["status"] == "pass" for item in verification): status = "verified"
            elif verification: status = "failed"
            elif mapped: status = "allocated_unverified"
            else: status = "unmapped"
            records.append({"requirement_id": requirement["requirement_id"], "statement": requirement["statement"], "category": requirement["category"], "source": requirement.get("source", "user"), "mapped_values": mapped, "verification_rules": rules, "verification_results": verification, "status": status})
        verified = sum(item["status"] == "verified" for item in records)
        traceable = sum(item["status"] in {"verified", "allocated_unverified", "failed"} for item in records)
        return {"request_id": payload.get("request_id"), "requirement_count": len(records), "traceable_count": traceable, "verified_count": verified, "traceability_coverage": round(traceable / len(records), 4) if records else 0.0, "verification_coverage": round(verified / len(records), 4) if records else 0.0, "gaps": payload.get("gaps", []), "conflicts": payload.get("conflicts", []), "records": records}


def load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def merge_nested_config(
    base: dict[str, Any], overrides: dict[str, Any]
) -> dict[str, Any]:
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merge_nested_config(base[key], value)
        else:
            base[key] = value
    return base


def get_nested(data: dict[str, Any], dotted_key: str) -> Any:
    current: Any = data
    for part in dotted_key.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


@dataclass(frozen=True)
class MissionDesignInput:
    mission_name: str
    unit_size: int
    mission_lifetime_days: int
    target_orbit: str
    payload: str
    model_file_name: str

    @classmethod
    def from_config(cls, config: dict[str, Any]) -> "MissionDesignInput":
        mission = config["mission"]
        return cls(
            mission_name=mission["mission_name"],
            unit_size=int(mission["unit_size"]),
            mission_lifetime_days=int(mission["mission_lifetime_days"]),
            target_orbit=mission["target_orbit"],
            payload=mission["payload"],
            model_file_name=mission["model_file_name"],
        )


@dataclass
class AgentContext:
    agent_config: dict[str, Any]
    mission_config: dict[str, Any]
    constraints: dict[str, Any]
    verification_rules: dict[str, Any]
    workflow_config: dict[str, Any]
    design_input: MissionDesignInput
    capability_route: dict[str, Any]
    state: dict[str, Any] = field(default_factory=dict)
    trace: list[dict[str, Any]] = field(default_factory=list)


class WorkflowAgent(Protocol):
    def run(self, context: AgentContext) -> Any:
        ...
