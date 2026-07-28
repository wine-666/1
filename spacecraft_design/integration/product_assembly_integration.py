import copy
import math
from typing import Any

from spacecraft_design.integration.product_interface_budget import get_nested, set_nested


class ProductAssemblyIntegrationEvaluator:
    def integrate(
        self,
        mission_config: dict[str, Any],
        promotion: dict[str, Any],
    ) -> dict[str, Any]:
        contract = mission_config.get("product_evidence")
        if not contract:
            return self._result(
                mission_config,
                status="not_applicable",
                gate="not_applicable",
                reason="mission_declares_no_product_evidence_contract",
            )
        approved_patches = list(promotion.get("approved_patches", []))
        if not approved_patches:
            return self._result(
                mission_config,
                status="hold",
                gate="pass_with_gaps",
                reason="no_evidence_approved_product_parameters",
            )

        patches_by_item: dict[str, dict[str, dict[str, Any]]] = {}
        for patch in approved_patches:
            patches_by_item.setdefault(patch["evidence_id"], {})[
                patch["attribute"]
            ] = patch

        candidate = copy.deepcopy(mission_config)
        assemblies = []
        findings = []
        item_contracts = {
            item["evidence_id"]: item for item in contract.get("items", [])
        }
        for evidence_id, attributes in patches_by_item.items():
            item = item_contracts.get(evidence_id)
            if item is None:
                findings.append(
                    {"type": "missing_product_contract", "evidence_id": evidence_id}
                )
                continue
            integration = item.get("assembly_integration")
            if not integration:
                findings.append(
                    {
                        "type": "missing_assembly_integration_rule",
                        "evidence_id": evidence_id,
                    }
                )
                continue
            assembly = self._build_assembly(
                mission_config,
                item,
                integration,
                attributes,
            )
            assemblies.append(assembly)
            findings.extend(assembly["findings"])

        if findings:
            return {
                **self._result(
                    mission_config,
                    status="rejected",
                    gate="blocked",
                    reason="product_assembly_integration_failed",
                ),
                "assemblies": assemblies,
                "findings": findings,
                "transaction_status": "rolled_back",
            }

        for assembly in assemblies:
            set_nested(
                candidate,
                f"product_assemblies.{assembly['domain']}",
                {
                    "candidate_id": assembly["candidate_id"],
                    "installed_quantity": assembly["installed_quantity"],
                    "active_quantity": assembly["active_quantity"],
                    "aggregate_attributes": assembly["aggregate_attributes"],
                    "source_ids": assembly["source_ids"],
                },
            )
        return {
            **self._result(
                candidate,
                status="applied",
                gate="pass",
                reason="quantity_aware_product_assemblies_integrated",
            ),
            "assemblies": assemblies,
            "findings": [],
            "transaction_status": "committed_pending_budget_and_physics_verification",
        }

    def _build_assembly(
        self,
        mission_config: dict[str, Any],
        item: dict[str, Any],
        integration: dict[str, Any],
        attributes: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        findings = []
        quantity = self._resolve_quantity(
            mission_config,
            integration["quantity"],
            attributes,
            findings,
        )
        active_quantity = self._resolve_active_quantity(
            mission_config,
            integration.get("active_quantity"),
            quantity,
            findings,
        )
        if quantity is not None and active_quantity is not None:
            if active_quantity < 0 or active_quantity > quantity:
                findings.append(
                    {
                        "type": "invalid_active_quantity",
                        "actual": active_quantity,
                        "installed_quantity": quantity,
                    }
                )

        for check in integration.get("compatibility_checks", []):
            record = attributes.get(check["attribute"])
            expected = get_nested(mission_config, check["state_path"])
            if record is None or expected is None:
                findings.append(
                    {
                        "type": "missing_compatibility_value",
                        "attribute": check["attribute"],
                        "state_path": check["state_path"],
                    }
                )
                continue
            actual = record["value"]
            tolerance = float(check.get("tolerance", 0.0))
            if not isinstance(actual, (int, float)) or not isinstance(
                expected, (int, float)
            ):
                findings.append(
                    {"type": "non_numeric_compatibility_value", "attribute": check["attribute"]}
                )
            elif abs(float(actual) - float(expected)) > tolerance:
                findings.append(
                    {
                        "type": "assembly_architecture_mismatch",
                        "attribute": check["attribute"],
                        "actual": actual,
                        "expected": expected,
                        "tolerance": tolerance,
                    }
                )

        aggregates = {}
        if quantity is not None and active_quantity is not None:
            for aggregate_name, rule in integration.get("aggregates", {}).items():
                record = attributes.get(rule["attribute"])
                if record is None or not isinstance(record.get("value"), (int, float)):
                    findings.append(
                        {
                            "type": "missing_numeric_aggregate_attribute",
                            "aggregate": aggregate_name,
                            "attribute": rule["attribute"],
                        }
                    )
                    continue
                count = quantity if rule.get("quantity", "installed") == "installed" else active_quantity
                aggregates[aggregate_name] = round(
                    float(record["value"])
                    * count
                    * float(rule.get("factor", 1.0))
                    + float(rule.get("fixed_allowance", 0.0)),
                    9,
                )

        candidate = next(iter(attributes.values())).get("candidate_id") if attributes else None
        return {
            "evidence_id": item["evidence_id"],
            "domain": item["domain"],
            "candidate_id": candidate,
            "installed_quantity": quantity,
            "active_quantity": active_quantity,
            "aggregate_attributes": aggregates,
            "source_ids": sorted({record["source_id"] for record in attributes.values()}),
            "status": "pass" if not findings else "fail",
            "findings": findings,
        }

    def _resolve_quantity(
        self,
        mission_config: dict[str, Any],
        rule: dict[str, Any],
        attributes: dict[str, dict[str, Any]],
        findings: list[dict[str, Any]],
    ) -> int | None:
        mode = rule.get("mode")
        if mode == "fixed":
            raw = rule.get("value")
        elif mode == "path":
            raw = get_nested(mission_config, rule["path"])
            if isinstance(raw, (int, float)):
                raw = raw * float(rule.get("multiplier", 1.0))
        elif mode == "ceil_ratio":
            numerator = get_nested(mission_config, rule["numerator_path"])
            denominator_record = attributes.get(rule["denominator_attribute"])
            denominator = denominator_record.get("value") if denominator_record else None
            if not isinstance(numerator, (int, float)) or not isinstance(
                denominator, (int, float)
            ) or denominator <= 0:
                findings.append({"type": "invalid_ceil_ratio_quantity_inputs"})
                return None
            raw = math.ceil(float(numerator) / float(denominator)) + int(
                rule.get("spare_units", 0)
            )
        else:
            findings.append({"type": "unsupported_quantity_mode", "mode": mode})
            return None
        if not isinstance(raw, (int, float)) or raw <= 0 or int(raw) != raw:
            findings.append({"type": "invalid_installed_quantity", "actual": raw})
            return None
        return int(raw)

    @staticmethod
    def _resolve_active_quantity(
        mission_config: dict[str, Any],
        rule: dict[str, Any] | None,
        installed_quantity: int | None,
        findings: list[dict[str, Any]],
    ) -> int | None:
        if installed_quantity is None:
            return None
        if not rule:
            return installed_quantity
        mode = rule.get("mode")
        if mode == "fixed":
            raw = rule.get("value")
        elif mode == "path":
            raw = get_nested(mission_config, rule["path"])
        elif mode == "installed":
            raw = installed_quantity
        else:
            findings.append({"type": "unsupported_active_quantity_mode", "mode": mode})
            return None
        if not isinstance(raw, (int, float)) or int(raw) != raw:
            findings.append({"type": "invalid_active_quantity", "actual": raw})
            return None
        return int(raw)

    @staticmethod
    def _result(
        selected_config: dict[str, Any],
        *,
        status: str,
        gate: str,
        reason: str,
    ) -> dict[str, Any]:
        return {
            "agent": "ProductAssemblyIntegrationAgent",
            "status": status,
            "release_gate_status": gate,
            "reason": reason,
            "transaction_status": "noop",
            "assemblies": [],
            "findings": [],
            "selected_config": copy.deepcopy(selected_config),
            "policy": (
                "Installed totals require an explicit quantity rule. Architecture-state "
                "quantities override visual assumptions; missing or incompatible quantity "
                "rules roll back the complete product-assembly transaction."
            ),
        }
