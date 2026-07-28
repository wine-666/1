import copy
import json
import random
from pathlib import Path
from typing import Any, Callable

from spacecraft_design.workflow.design_space import get_path, set_path


class EvidenceResolver:
    def __init__(self, cards_path: Path) -> None:
        self.cards = {}
        if cards_path.exists():
            with cards_path.open("r", encoding="utf-8") as handle:
                self.cards = {
                    item["id"]: item
                    for item in (json.loads(line) for line in handle if line.strip())
                }

    def resolve(
        self, design_space_config: dict[str, Any], evidence_config: dict[str, Any]
    ) -> dict[str, Any]:
        variables = []
        effective_bounds = {}
        conflicts = []
        weights = evidence_config["evidence"]
        for item in design_space_config["variables"]:
            path = item["path"]
            evidence_ids = item.get("evidence_ids", [])
            missing = [item_id for item_id in evidence_ids if item_id not in self.cards]
            valid_ids = [item_id for item_id in evidence_ids if item_id in self.cards]
            lower = float(item["minimum"])
            upper = (
                float(item["maximum"])
                if item.get("maximum") is not None
                else None
            )
            accepted_claims = []
            rejected_claims = []
            for claim in item.get("bound_claims", []):
                result = self._validate_claim(claim, lower, upper, weights)
                if result["status"] == "accepted":
                    accepted_claims.append(result)
                    if claim.get("minimum") is not None:
                        lower = max(lower, float(claim["minimum"]))
                    if claim.get("maximum") is not None:
                        upper = (
                            min(upper, float(claim["maximum"]))
                            if upper is not None
                            else float(claim["maximum"])
                        )
                else:
                    rejected_claims.append(result)
            if upper is not None and lower > upper:
                conflicts.append(
                    {
                        "path": path,
                        "reason": "dynamic_bounds_do_not_overlap",
                        "minimum": lower,
                        "maximum": upper,
                    }
                )
                lower = float(item["minimum"])
                upper = (
                    float(item["maximum"])
                    if item.get("maximum") is not None
                    else None
                )
            effective_bounds[path] = {"minimum": lower, "maximum": upper}
            if accepted_claims:
                grade = "direct_bound"
                coverage = float(weights["direct_bound_weight"])
            elif valid_ids:
                grade = "relationship"
                coverage = float(weights["relationship_weight"])
            else:
                grade = "none"
                coverage = float(weights["no_evidence_weight"])
            variables.append(
                {
                    "path": path,
                    "evidence_grade": grade,
                    "coverage": coverage,
                    "valid_evidence_ids": valid_ids,
                    "missing_evidence_ids": missing,
                    "accepted_bound_claims": accepted_claims,
                    "rejected_bound_claims": rejected_claims,
                    "static_bounds": {
                        "minimum": float(item["minimum"]),
                        "maximum": (
                            float(item["maximum"])
                            if item.get("maximum") is not None
                            else None
                        ),
                    },
                    "effective_bounds": {"minimum": lower, "maximum": upper},
                }
            )
        coverage = (
            sum(item["coverage"] for item in variables) / len(variables)
            if variables
            else 0.0
        )
        return {
            "variables": variables,
            "effective_bounds": effective_bounds,
            "coverage": round(coverage, 4),
            "conflicts": conflicts,
        }

    def _validate_claim(
        self,
        claim: dict[str, Any],
        static_minimum: float,
        static_maximum: float | None,
        weights: dict[str, Any],
    ) -> dict[str, Any]:
        evidence_id = claim.get("evidence_id")
        confidence = claim.get("confidence", 0.0)
        result = {**claim, "status": "rejected", "reason": ""}
        if evidence_id not in self.cards:
            result["reason"] = "missing_evidence"
            return result
        if not isinstance(confidence, (int, float)) or isinstance(confidence, bool):
            result["reason"] = "invalid_confidence"
            return result
        if float(confidence) < float(weights["minimum_direct_confidence"]):
            result["reason"] = "confidence_below_direct_threshold"
            return result
        minimum = claim.get("minimum")
        maximum = claim.get("maximum")
        if minimum is None and maximum is None:
            result["reason"] = "claim_has_no_bound"
            return result
        if minimum is not None and float(minimum) < static_minimum:
            result["reason"] = "minimum_expands_static_space"
            return result
        if (
            maximum is not None
            and static_maximum is not None
            and float(maximum) > static_maximum
        ):
            result["reason"] = "maximum_expands_static_space"
            return result
        if minimum is not None and maximum is not None and float(minimum) > float(maximum):
            result["reason"] = "claim_bounds_invalid"
            return result
        result["status"] = "accepted"
        result["reason"] = "direct_bound_evidence"
        return result


class UncertaintyEngine:
    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config["robustness"]

    def evaluate(
        self,
        mission_config: dict[str, Any],
        design_variables: list[dict[str, Any]],
        evaluator: Callable[[dict[str, Any]], dict[str, Any]],
    ) -> dict[str, Any]:
        samples = int(self.config["samples"])
        random_seed = int(self.config["random_seed"])
        rule_passes: dict[str, int] = {}
        rule_severity: dict[str, str] = {}
        all_passes = 0
        for sample_index in range(samples):
            sample = copy.deepcopy(mission_config)
            for variable in design_variables:
                nominal = float(get_path(sample, variable["path"]))
                uncertainty = float(variable["relative_uncertainty"])
                minimum = float(variable["effective_minimum"])
                maximum = (
                    float(variable["effective_maximum"])
                    if variable["effective_maximum"] is not None
                    else None
                )
                randomizer = random.Random(
                    f"{random_seed}:{sample_index}:{variable['path']}"
                )
                varied = nominal * (1.0 + randomizer.uniform(-uncertainty, uncertainty))
                bounded = max(varied, minimum)
                if maximum is not None:
                    bounded = min(bounded, maximum)
                set_path(sample, variable["path"], bounded)
            evaluation = evaluator(sample)
            if not evaluation["failed_rules"]:
                all_passes += 1
            for rule in evaluation["rule_results"]:
                rule_id = rule["rule_id"]
                rule_severity[rule_id] = rule["severity"]
                rule_passes.setdefault(rule_id, 0)
                if rule["status"] == "pass":
                    rule_passes[rule_id] += 1
        rule_probabilities = {
            rule_id: round(count / samples, 4)
            for rule_id, count in rule_passes.items()
        }
        high_probabilities = [
            probability
            for rule_id, probability in rule_probabilities.items()
            if rule_severity.get(rule_id) == "high"
        ]
        all_probability = round(all_passes / samples, 4)
        minimum_high = min(high_probabilities) if high_probabilities else 1.0
        robust = (
            all_probability >= float(self.config["minimum_pass_probability"])
            and minimum_high
            >= float(self.config["minimum_high_severity_pass_probability"])
        )
        return {
            "samples": samples,
            "all_rules_pass_probability": all_probability,
            "minimum_high_severity_pass_probability": minimum_high,
            "rule_pass_probabilities": rule_probabilities,
            "robust": robust,
        }


def build_knowledge_gap_report(evidence_report: dict[str, Any]) -> dict[str, Any]:
    missing = []
    relationship_only = []
    direct = []
    for item in evidence_report["variables"]:
        target = (
            direct
            if item["evidence_grade"] == "direct_bound"
            else relationship_only
            if item["evidence_grade"] == "relationship"
            else missing
        )
        target.append(item["path"])
    return {
        "status": "complete" if not missing and not relationship_only else "gaps_present",
        "direct_bound_variables": direct,
        "relationship_only_variables": relationship_only,
        "missing_evidence_variables": missing,
        "direct_bound_coverage": round(
            len(direct) / len(evidence_report["variables"]), 4
        )
        if evidence_report["variables"]
        else 0.0,
        "recommended_action": (
            "Add standards, handbooks, or capability cards that directly support "
            "numeric ranges, applicability, and uncertainty."
        ),
    }
