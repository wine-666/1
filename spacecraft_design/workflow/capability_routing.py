from pathlib import Path
from typing import Any

import yaml

from spacecraft_design.engineering.celestial_environment import get_celestial_body
from spacecraft_design.integration.settings import PROJECT_ROOT
from spacecraft_design.integration.config_registry import config_by_id


DEFAULT_ROUTING_CONFIG = config_by_id("missions.families")


class MissionCapabilityRouter:
    def __init__(self, config_path: Path = DEFAULT_ROUTING_CONFIG) -> None:
        self.config = yaml.safe_load(config_path.read_text(encoding="utf-8"))

    def resolve(self, mission_config: dict[str, Any]) -> dict[str, Any]:
        scenario = mission_config.get("scenario", {})
        family = scenario.get("family")
        definitions = self.config["mission_families"]
        if family not in definitions:
            raise ValueError(
                f"Unsupported mission family: {family}; "
                f"available={sorted(definitions)}"
            )
        definition = definitions[family]
        central_body = scenario.get("central_body")
        allowed_bodies = definition["allowed_central_bodies"]
        if central_body not in allowed_bodies:
            raise ValueError(
                f"Mission family {family} does not support central body "
                f"{central_body}; allowed={allowed_bodies}"
            )
        get_celestial_body(central_body)
        capability_definitions = self.config["capability_definitions"]
        base_capabilities = list(definition.get("capabilities", []))
        requested_capabilities = list(
            scenario.get("requested_capabilities", [])
        )
        capability_mode = scenario.get("capability_mode", "extend")
        if capability_mode not in {"extend", "replace"}:
            raise ValueError(f"Unsupported capability mode: {capability_mode}")
        capabilities = (
            requested_capabilities
            if capability_mode == "replace"
            else [*base_capabilities, *requested_capabilities]
        )
        capabilities = list(dict.fromkeys(capabilities))
        unknown_capabilities = [
            name for name in capabilities if name not in capability_definitions
        ]
        if unknown_capabilities:
            raise ValueError(
                f"Unsupported mission capabilities: {unknown_capabilities}"
            )
        capability_contracts = {
            name: dict(capability_definitions[name]) for name in capabilities
        }
        performance_models = list(
            dict.fromkeys(
                contract["performance_model"]
                for contract in capability_contracts.values()
                if contract.get("performance_model")
            )
        )
        if not performance_models:
            raise ValueError("Mission requires at least one payload performance model")
        if len(performance_models) > 1:
            payload_namespaces = mission_config.get("budgets", {}).get(
                "payloads", {}
            )
            missing_payload_namespaces = [
                model for model in performance_models
                if model not in payload_namespaces
            ]
            if missing_payload_namespaces:
                raise ValueError(
                    "Multiple primary payload performance models require "
                    "namespaced payload budgets; missing="
                    f"{missing_payload_namespaces}"
                )
        active_agents = list(self.config.get("common_agents", []))
        activation_reasons = {
            agent: ["common_workflow"] for agent in active_agents
        }
        for capability, contract in capability_contracts.items():
            for agent in contract.get("agents", []):
                if agent not in active_agents:
                    active_agents.append(agent)
                activation_reasons.setdefault(agent, []).append(capability)
        return {
            "status": "resolved",
            "mission_family": family,
            "central_body": central_body,
            "base_profile": definition["base_profile"],
            "performance_model": performance_models[0],
            "performance_models": performance_models,
            "environment_model": definition["environment_model"],
            "capability_mode": capability_mode,
            "base_capabilities": base_capabilities,
            "requested_capabilities": requested_capabilities,
            "capabilities": capabilities,
            "capability_contracts": capability_contracts,
            "active_agents": active_agents,
            "agent_activation_reasons": activation_reasons,
            "default_knowledge_queries": list(
                definition.get("knowledge_queries", [])
            ),
        }

    def definition(self, family: str) -> dict[str, Any]:
        definitions = self.config["mission_families"]
        if family not in definitions:
            raise ValueError(f"Unsupported mission family: {family}")
        return definitions[family]
