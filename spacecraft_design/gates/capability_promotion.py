from pathlib import Path
from typing import Any

import yaml

from spacecraft_design.integration.config_registry import ConfigurationRegistry


class CapabilityPromotionEvaluator:
    def __init__(self, project_root: Path, policy_path: Path) -> None:
        self.project_root = project_root
        self.policy = yaml.safe_load(policy_path.read_text(encoding="utf-8"))

    def evaluate(self) -> dict[str, Any]:
        policy = self.policy["promotion_policy"]
        minimum_references = int(policy["minimum_reference_missions"])
        forbidden_literals = list(policy["forbidden_task_literals"])
        registry = ConfigurationRegistry(
            self.project_root / "configs" / "configuration_registry.yaml",
            self.project_root,
        )
        workflow_source = registry.resolve("workflow.main").read_text(encoding="utf-8")
        agent_registry_source = (
            self.project_root / "spacecraft_design/agents/multi_agent.py"
        ).read_text(encoding="utf-8")
        capability_results = []
        for capability_id, capability in self.policy["capabilities"].items():
            module_path = self.project_root / capability["module"]
            module_exists = module_path.is_file()
            source = (
                module_path.read_text(encoding="utf-8")
                if module_exists
                else ""
            )
            references = list(capability.get("reference_missions", []))
            reference_families = {
                item.get("mission_family") for item in references
            }
            missing_reference_profiles = [
                item.get("profile")
                for item in references
                if not (self.project_root / str(item.get("profile", ""))).is_file()
            ]
            leaked_literals = [
                literal for literal in forbidden_literals if literal in source
            ]
            agent_id = str(capability["agent"])
            checks = [
                self._check("module_exists", module_exists, str(module_path)),
                self._check(
                    "parameterized_inputs_declared",
                    bool(capability.get("parameterized_inputs")),
                    capability.get("parameterized_inputs", []),
                ),
                self._check(
                    "physical_gates_declared",
                    bool(capability.get("physical_gates")),
                    capability.get("physical_gates", []),
                ),
                self._check(
                    "non_applicable_behavior_declared",
                    bool(capability.get("non_applicable_behavior")),
                    capability.get("non_applicable_behavior"),
                ),
                self._check(
                    "cross_mission_references",
                    len(references) >= minimum_references
                    and len(reference_families) >= 2,
                    references,
                ),
                self._check(
                    "reference_profiles_exist",
                    not missing_reference_profiles,
                    missing_reference_profiles,
                ),
                self._check(
                    "agent_registered",
                    f'"{agent_id}":' in agent_registry_source,
                    agent_id,
                ),
                self._check(
                    "workflow_integration",
                    f"agent: {agent_id}" in workflow_source,
                    agent_id,
                ),
                self._check(
                    "task_literal_isolation",
                    not leaked_literals,
                    leaked_literals,
                ),
            ]
            failed = [check for check in checks if check["status"] == "fail"]
            capability_results.append(
                {
                    "capability_id": capability_id,
                    "status": "pass" if not failed else "fail",
                    "module": capability["module"],
                    "agent": capability["agent"],
                    "reference_missions": references,
                    "checks": checks,
                    "failed_checks": failed,
                }
            )
        failed_capabilities = [
            result
            for result in capability_results
            if result["status"] == "fail"
        ]
        return {
            "status": "pass" if not failed_capabilities else "fail",
            "policy_version": policy["version"],
            "minimum_reference_missions": minimum_references,
            "capabilities": capability_results,
            "failed_capabilities": failed_capabilities,
            "promotion_rule": (
                "A task-derived capability enters the common core only after "
                "parameterization, physical gates, explicit non-applicable "
                "behavior, task-literal isolation, and cross-mission evidence."
            ),
        }

    @staticmethod
    def _check(check_id: str, passed: bool, actual: Any) -> dict[str, Any]:
        return {
            "check_id": check_id,
            "status": "pass" if passed else "fail",
            "actual": actual,
        }
