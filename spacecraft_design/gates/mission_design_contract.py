from typing import Any


def get_nested(data: dict[str, Any], dotted_path: str) -> Any:
    current: Any = data
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


class MissionDesignContractEvaluator:
    def evaluate(
        self,
        mission_config: dict[str, Any],
        capability_route: dict[str, Any],
    ) -> dict[str, Any]:
        requirements_payload = mission_config.get("requirements", {})
        requirements = list(requirements_payload.get("requirements", []))
        declared = mission_config.get("design_contract", {})
        conflicts = list(requirements_payload.get("conflicts", []))
        requirement_ids = [item.get("requirement_id") for item in requirements]
        duplicate_ids = sorted(
            requirement_id
            for requirement_id in set(requirement_ids)
            if requirement_id and requirement_ids.count(requirement_id) > 1
        )

        hard_requirements = []
        allocated_requirements = []
        unverified_requirements = []
        for requirement in requirements:
            mapped_paths = list(requirement.get("mapped_paths", []))
            mapped_values = {
                path: get_nested(mission_config, path) for path in mapped_paths
            }
            record = {
                "requirement_id": requirement.get("requirement_id"),
                "category": requirement.get("category"),
                "statement": requirement.get("statement"),
                "source": requirement.get("source", "user"),
                "mapped_paths": mapped_paths,
                "mapped_values": mapped_values,
                "verification_rules": list(
                    requirement.get("verification_rules", [])
                ),
                "status": requirement.get("status", "parsed"),
            }
            if record["verification_rules"]:
                hard_requirements.append(record)
            elif mapped_paths:
                allocated_requirements.append(record)
            else:
                unverified_requirements.append(record)

        soft_objectives = list(declared.get("soft_objectives", []))
        if not soft_objectives:
            mass_objective = (
                mission_config.get("budgets", {})
                .get("mass", {})
                .get("objective")
            )
            if mass_objective:
                soft_objectives.append(
                    {
                        "objective_id": "OBJ-MASS-001",
                        "domain": "mass",
                        "objective": mass_objective,
                        "priority": 100,
                        "mapped_path": "budgets.mass.objective",
                    }
                )

        assumptions = list(declared.get("assumptions", []))
        scenario = mission_config.get("scenario", {})
        for key, value in scenario.items():
            if "assumption" in key or key.endswith("_scope_note"):
                assumptions.append(
                    {
                        "assumption_id": f"ASM-{key.upper().replace('_', '-')}",
                        "domain": "mission",
                        "statement": value,
                        "source_path": f"scenario.{key}",
                    }
                )

        open_items = list(declared.get("open_items", []))
        open_items.extend(
            {
                "open_item_id": f"OPEN-REQ-{index:03d}",
                "domain": "knowledge",
                "statement": statement,
                "closure_evidence": "required",
            }
            for index, statement in enumerate(
                requirements_payload.get("gaps", []), start=1
            )
        )

        required_domains = sorted(
            {
                domain
                for contract in capability_route.get(
                    "capability_contracts", {}
                ).values()
                for domain in contract.get("resource_domains", [])
            }
        )
        invalid_hard_requirements = [
            item["requirement_id"]
            for item in hard_requirements
            if not item["mapped_paths"]
            or any(value is None for value in item["mapped_values"].values())
        ]
        checks = [
            self._check("unique_requirement_ids", not duplicate_ids, duplicate_ids),
            self._check(
                "hard_requirements_mapped",
                not invalid_hard_requirements,
                invalid_hard_requirements,
            ),
            self._check("no_declared_conflicts", not conflicts, conflicts),
            self._check(
                "optimization_objective_declared",
                bool(soft_objectives),
                len(soft_objectives),
            ),
            self._check(
                "mission_capabilities_resolved",
                capability_route.get("status") == "resolved",
                capability_route.get("status"),
            ),
        ]
        failed = [check for check in checks if check["status"] == "fail"]
        return {
            "agent": "MissionDesignContractAgent",
            "status": "pass" if not failed else "fail",
            "contract_version": "1.0",
            "mission_identity": {
                "mission_name": mission_config.get("mission", {}).get(
                    "mission_name"
                ),
                "mission_family": capability_route.get("mission_family"),
                "central_body": capability_route.get("central_body"),
                "capabilities": list(capability_route.get("capabilities", [])),
            },
            "hard_requirements": hard_requirements,
            "allocated_requirements": allocated_requirements,
            "unverified_requirements": unverified_requirements,
            "soft_objectives": soft_objectives,
            "assumptions": self._unique(assumptions, "assumption_id"),
            "open_items": self._unique(open_items, "open_item_id"),
            "required_resource_domains": required_domains,
            "requirement_count": len(requirements),
            "hard_requirement_count": len(hard_requirements),
            "mapped_requirement_count": len(hard_requirements)
            + len(allocated_requirements),
            "checks": checks,
            "failed_checks": failed,
            "policy": {
                "hard_requirements": "must map to configuration and final verification rules",
                "soft_objectives": "may be traded only after hard requirements pass",
                "assumptions": "must remain explicit and traceable to a source path",
                "open_items": "cannot be silently converted into verified design facts",
            },
        }

    @staticmethod
    def _unique(items: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
        unique: dict[str, dict[str, Any]] = {}
        for index, item in enumerate(items, start=1):
            item_key = str(item.get(key) or f"UNSPECIFIED-{index:03d}")
            unique[item_key] = item
        return list(unique.values())

    @staticmethod
    def _check(check_id: str, passed: bool, actual: Any) -> dict[str, Any]:
        return {
            "check_id": check_id,
            "status": "pass" if passed else "fail",
            "actual": actual,
        }


class TaskOpenItemClosureEvaluator:
    MATURITY_RANK = {
        "unverified": 0,
        "search_candidate": 1,
        "candidate_discovered": 2,
        "official_source_identified": 3,
        "interface_data_verified": 4,
        "qualification_evidence_verified": 5,
    }

    def evaluate(
        self,
        mission_config: dict[str, Any],
        state: dict[str, Any],
    ) -> dict[str, Any]:
        contract = state.get("mission_design_contract", {})
        declared_items = list(contract.get("open_items", []))
        closure_contracts = {
            item.get("open_item_id"): item
            for item in mission_config.get("design_contract", {}).get(
                "open_item_closure", []
            )
            if item.get("open_item_id")
        }
        product_items = {
            item.get("domain"): item
            for item in state.get("product_evidence", {}).get("items", [])
            if item.get("domain")
        }

        assessed = []
        invalid_contracts = []
        for item in declared_items:
            item_id = item.get("open_item_id")
            closure_contract = closure_contracts.get(item_id)
            if closure_contract is None:
                assessed.append(
                    self._result(
                        item,
                        "open",
                        "no_explicit_closure_contract",
                        {},
                    )
                )
                continue
            method = closure_contract.get("method")
            if method == "state_conditions":
                result = self._evaluate_state_conditions(
                    item,
                    closure_contract,
                    state,
                )
            elif method == "product_evidence":
                result = self._evaluate_product_evidence(
                    item,
                    closure_contract,
                    product_items,
                )
            else:
                invalid_contracts.append(
                    {
                        "open_item_id": item_id,
                        "method": method,
                    }
                )
                result = self._result(
                    item,
                    "open",
                    "unsupported_closure_method",
                    {"method": method},
                )
            assessed.append(result)

        closed_items = [item for item in assessed if item["closure_status"] == "closed"]
        open_items = [item for item in assessed if item["closure_status"] == "open"]
        total = len(assessed)
        checks = [
            {
                "check_id": "closure_contract_methods_supported",
                "status": "pass" if not invalid_contracts else "fail",
                "actual": invalid_contracts,
            },
            {
                "check_id": "no_silent_open_item_removal",
                "status": "pass" if len(assessed) == len(declared_items) else "fail",
                "actual": {
                    "declared": len(declared_items),
                    "assessed": len(assessed),
                },
            },
        ]
        failed_checks = [check for check in checks if check["status"] == "fail"]
        return {
            "agent": "TaskOpenItemClosureAgent",
            "status": "pass" if not failed_checks else "fail",
            "target_scope": "declared_open_item_evidence_closure",
            "declared_item_count": total,
            "closed_item_count": len(closed_items),
            "open_item_count": len(open_items),
            "closure_ratio": round(len(closed_items) / total, 9) if total else 1.0,
            "closed_items": closed_items,
            "open_items": open_items,
            "assessed_items": assessed,
            "checks": checks,
            "failed_checks": failed_checks,
            "policy": {
                "closure": "requires an explicit closure contract and passing evidence",
                "scope_decision": "may close a conditional option only when the selected architecture makes it not applicable",
                "product_evidence": "closes only the declared target maturity; it does not imply procurement or qualification approval",
                "unconfigured_items": "remain open",
            },
        }

    def _evaluate_state_conditions(
        self,
        item: dict[str, Any],
        closure_contract: dict[str, Any],
        state: dict[str, Any],
    ) -> dict[str, Any]:
        evidence = []
        for condition in closure_contract.get("conditions", []):
            path = condition.get("path")
            actual = get_nested(state, path) if path else None
            allowed = list(condition.get("allowed", []))
            passed = actual in allowed
            evidence.append(
                {
                    "path": path,
                    "actual": actual,
                    "allowed": allowed,
                    "status": "pass" if passed else "fail",
                }
            )
        closed = bool(evidence) and all(record["status"] == "pass" for record in evidence)
        return self._result(
            item,
            "closed" if closed else "open",
            closure_contract.get("rationale", "state_conditions_evaluated"),
            {
                "method": "state_conditions",
                "target_maturity": closure_contract.get("target_maturity", "pdr_support"),
                "conditions": evidence,
            },
        )

    def _evaluate_product_evidence(
        self,
        item: dict[str, Any],
        closure_contract: dict[str, Any],
        product_items: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        required_domains = list(closure_contract.get("required_domains", []))
        minimum_maturity = closure_contract.get(
            "minimum_maturity", "candidate_discovered"
        )
        minimum_rank = self.MATURITY_RANK.get(minimum_maturity, -1)
        evidence = []
        for domain in required_domains:
            product_item = product_items.get(domain, {})
            actual_maturity = product_item.get("maturity", "unverified")
            passed = (
                product_item.get("status") == "pass"
                and self.MATURITY_RANK.get(actual_maturity, -1) >= minimum_rank
            )
            evidence.append(
                {
                    "domain": domain,
                    "status": product_item.get("status", "missing"),
                    "actual_maturity": actual_maturity,
                    "minimum_maturity": minimum_maturity,
                    "evidence_file": product_item.get("selected_evidence_file"),
                    "check_status": "pass" if passed else "fail",
                }
            )
        closed = bool(evidence) and all(record["check_status"] == "pass" for record in evidence)
        return self._result(
            item,
            "closed" if closed else "open",
            closure_contract.get("rationale", "product_evidence_evaluated"),
            {
                "method": "product_evidence",
                "target_maturity": closure_contract.get("target_maturity", "pdr_support"),
                "domains": evidence,
            },
        )

    @staticmethod
    def _result(
        item: dict[str, Any],
        closure_status: str,
        reason: str,
        evidence: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            **item,
            "closure_status": closure_status,
            "closure_reason": reason,
            "closure_evaluation": evidence,
        }
