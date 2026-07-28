from typing import Any


DEFAULT_ALLOWED_SOURCE_PRIORITIES = {"P0", "P1", "P2", "P3"}


class EvidenceParameterPromotionEvaluator:
    def evaluate(
        self,
        mission_config: dict[str, Any],
        product_evidence: dict[str, Any],
    ) -> dict[str, Any]:
        contract = mission_config.get("product_evidence")
        if not contract:
            return {
                "agent": "EvidenceParameterPromotionAgent",
                "status": "not_applicable",
                "release_gate_status": "not_applicable",
                "approved_patches": [],
                "items": [],
                "reason": "mission_declares_no_product_evidence_contract",
            }

        allowed_priorities = set(
            contract.get(
                "parameter_promotion_allowed_priorities",
                sorted(DEFAULT_ALLOWED_SOURCE_PRIORITIES),
            )
        )
        evidence_items = {
            item["evidence_id"]: item
            for item in product_evidence.get("items", [])
        }
        results = [
            self._evaluate_item(item, evidence_items.get(item["evidence_id"], {}), allowed_priorities)
            for item in contract.get("items", [])
        ]
        approved_patches = [
            patch
            for item in results
            for patch in item["approved_patches"]
        ]
        selected = [item for item in results if item["selection_declared"]]
        rejected = [item for item in selected if item["status"] != "approved"]
        release_target = contract.get("release_target", "pdr_support")
        if rejected and release_target != "pdr_support":
            gate = "blocked"
        elif rejected or len(selected) < len(results):
            gate = "pass_with_gaps"
        else:
            gate = "pass"
        return {
            "agent": "EvidenceParameterPromotionAgent",
            "status": "pass" if gate == "pass" else "review",
            "release_gate_status": gate,
            "release_target": release_target,
            "allowed_source_priorities": sorted(allowed_priorities),
            "item_count": len(results),
            "selected_item_count": len(selected),
            "approved_item_count": sum(item["status"] == "approved" for item in results),
            "approved_patch_count": len(approved_patches),
            "approved_patches": approved_patches,
            "items": results,
            "policy": (
                "Web-search and model-prior evidence cannot write engineering parameters. "
                "Approved values first enter product_interfaces and require a traceable "
                "P0-P3 source, exact units, complete required attributes, and an explicit "
                "candidate selection."
            ),
        }

    def _evaluate_item(
        self,
        contract_item: dict[str, Any],
        evidence_item: dict[str, Any],
        allowed_priorities: set[str],
    ) -> dict[str, Any]:
        selected_candidate = contract_item.get("selected_candidate")
        selection_declared = bool(selected_candidate)
        candidate_id = (
            selected_candidate.get("candidate_id")
            if isinstance(selected_candidate, dict)
            else None
        )
        required_attributes = set(contract_item.get("required_attributes", []))
        verified_attributes = contract_item.get("verified_attributes", {})
        bindings = contract_item.get("design_bindings", {})
        rejected_attributes = []
        approved_patches = []

        if selection_declared:
            if not candidate_id:
                rejected_attributes.append(
                    {"attribute": "selected_candidate", "reason": "missing_candidate_id"}
                )
            for attribute in sorted(required_attributes):
                record = verified_attributes.get(attribute)
                if not isinstance(record, dict):
                    rejected_attributes.append(
                        {"attribute": attribute, "reason": "missing_verified_record"}
                    )
                    continue
                source_priority = record.get("source_priority")
                if source_priority not in allowed_priorities:
                    rejected_attributes.append(
                        {
                            "attribute": attribute,
                            "reason": "source_priority_not_promotable",
                            "source_priority": source_priority,
                        }
                    )
                    continue
                if not record.get("source_id"):
                    rejected_attributes.append(
                        {"attribute": attribute, "reason": "missing_source_id"}
                    )
                    continue
                binding = bindings.get(attribute)
                if binding:
                    if record.get("unit") != binding.get("unit"):
                        rejected_attributes.append(
                            {
                                "attribute": attribute,
                                "reason": "unit_mismatch",
                                "actual": record.get("unit"),
                                "expected": binding.get("unit"),
                            }
                        )
                        continue
                    if not isinstance(record.get("value"), (int, float, list, str)):
                        rejected_attributes.append(
                            {"attribute": attribute, "reason": "invalid_value"}
                        )
                        continue
                    approved_patches.append(
                        {
                            "path": binding["path"],
                            "value": record["value"],
                            "unit": record["unit"],
                            "source_id": record["source_id"],
                            "source_priority": source_priority,
                            "candidate_id": candidate_id,
                            "evidence_id": contract_item["evidence_id"],
                            "attribute": attribute,
                            "evidence_classification": record.get(
                                "evidence_classification", "engineering_evidence"
                            ),
                            "engineering_use": record.get(
                                "engineering_use", "engineering_selection"
                            ),
                        }
                    )

        approved = selection_declared and not rejected_attributes
        return {
            "evidence_id": contract_item["evidence_id"],
            "domain": contract_item["domain"],
            "selection_declared": selection_declared,
            "selected_candidate": selected_candidate,
            "evidence_maturity": evidence_item.get("maturity", "missing"),
            "status": "approved" if approved else ("rejected" if selection_declared else "hold"),
            "rejected_attributes": rejected_attributes,
            "approved_patches": approved_patches if approved else [],
            "binding_count": len(bindings),
        }
