import json
import hashlib
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from rag.document_registry import load_manifest, validate_manifest


MATURITY_ORDER = {
    "missing": 0,
    "method_only": 1,
    "candidate_discovered": 2,
    "official_source_identified": 3,
    "interface_data_verified": 4,
    "qualification_ready": 5,
}


class ProductEvidenceEvaluator:
    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root.resolve()

    def evaluate(self, mission_config: dict[str, Any]) -> dict[str, Any]:
        config = mission_config.get("product_evidence")
        if not config:
            return {
                "agent": "ProductEvidenceAgent",
                "status": "not_applicable",
                "release_gate_status": "not_applicable",
                "reason": "mission_declares_no_product_evidence_contract",
                "items": [],
            }

        evidence_path = self._resolve_project_path(config["web_evidence_file"])
        evidence = self._load_web_evidence(evidence_path)
        manifest_records = {record.document_id: record for record in load_manifest()}
        manifest_errors = validate_manifest(list(manifest_records.values()))
        results = [
            self._evaluate_item(item, evidence, manifest_records)
            for item in config.get("items", [])
        ]
        release_target = config.get("release_target", "pdr_support")
        required_maturity = config.get(
            "required_maturity",
            "candidate_discovered" if release_target == "pdr_support" else "qualification_ready",
        )
        required_rank = MATURITY_ORDER[required_maturity]
        mature_count = sum(
            MATURITY_ORDER[item["maturity"]] >= required_rank for item in results
        )
        method_complete = all(item["method_evidence_complete"] for item in results)
        maturity_complete = bool(results) and mature_count == len(results)

        if release_target == "pdr_support":
            release_gate_status = "pass" if method_complete and maturity_complete else "pass_with_gaps"
        else:
            release_gate_status = "pass" if method_complete and maturity_complete else "blocked"

        result = {
            "agent": "ProductEvidenceAgent",
            "status": "pass" if release_gate_status == "pass" else "review",
            "release_gate_status": release_gate_status,
            "release_target": release_target,
            "required_maturity": required_maturity,
            "evidence_file": str(evidence_path),
            "evidence_file_exists": evidence_path.is_file(),
            "manifest_errors": manifest_errors,
            "item_count": len(results),
            "mature_item_count": mature_count,
            "candidate_coverage": round(mature_count / len(results), 6) if results else 1.0,
            "method_evidence_complete": method_complete,
            "items": results,
            "open_items": [item for item in results if item["status"] != "pass"],
            "policy": (
                "Search results identify candidates only. Interface values require an "
                "official source or registered local datasheet, and qualification claims "
                "require explicit qualification evidence."
            ),
        }
        decisions = mission_config.get("scenario", {}).get("design_decisions", {})
        trade_decisions = []
        for item in result["items"]:
            decision_id = f"product_candidate:{item['evidence_id']}"
            requested = decisions.get(decision_id)
            candidates = {
                candidate["candidate_id"]: candidate
                for candidate in item["relevant_candidates"]
            }
            if requested is not None:
                requested = str(requested)
                if requested not in candidates:
                    raise ValueError(
                        f"Unknown product evidence candidate for {decision_id}: {requested}"
                    )
                item["preferred_candidate"] = candidates[requested]
                item["preferred_candidate_authority"] = "user_evidence_priority"
            trade_decisions.append(
                {
                    "decision_id": decision_id,
                    "status": (
                        "user_prioritized"
                        if requested is not None
                        else "evidence_review_available"
                        if candidates
                        else "no_candidate_available"
                    ),
                    "selection_authority": (
                        "user_evidence_priority" if requested is not None else "none"
                    ),
                    "selected_candidate": requested,
                    "eligible_candidate_ids": sorted(candidates),
                    "rejected_candidate_ids": [],
                    "candidate_summaries": [
                        {
                            "candidate_id": candidate["candidate_id"],
                            "status": "evidence_only",
                            "score": None,
                            "details": candidate,
                        }
                        for candidate in candidates.values()
                    ],
                    "selection_rule": (
                        "This preference prioritizes evidence review only. Search "
                        "results cannot promote engineering parameters without official "
                        "source and required-attribute verification."
                    ),
                }
            )
        result["trade_decisions"] = trade_decisions
        return result

    def _evaluate_item(
        self,
        item: dict[str, Any],
        evidence: dict[str, Any],
        manifest_records: dict[str, Any],
    ) -> dict[str, Any]:
        method_source_ids = list(item.get("method_sources", []))
        method_sources = []
        for source_id in method_source_ids:
            record = manifest_records.get(source_id)
            method_sources.append(
                {
                    "document_id": source_id,
                    "registered": record is not None,
                    "file_exists": bool(record and record.path.is_file()),
                    "production_allowed": bool(record and record.production_allowed),
                }
            )
        method_complete = bool(method_sources) and all(
            source["registered"]
            and source["file_exists"]
            and source["production_allowed"]
            for source in method_sources
        )

        search_payload = evidence.get("queries", {}).get(item["search_id"], {})
        search_results = search_payload.get("result", {}).get("results", [])
        relevant_results = [
            self._candidate_summary(result, item)
            for result in search_results
            if self._is_relevant(result, item)
        ]
        official_results = [
            result for result in relevant_results if result["official_domain"]
        ]
        required_attributes = set(item.get("required_attributes", []))
        verified_attributes = set(item.get("verified_attributes", {}).keys())
        attributes_complete = bool(required_attributes) and required_attributes <= verified_attributes
        qualification_evidence = list(item.get("qualification_evidence", []))

        if attributes_complete and qualification_evidence:
            maturity = "qualification_ready"
        elif attributes_complete:
            maturity = "interface_data_verified"
        elif official_results:
            maturity = "official_source_identified"
        elif relevant_results:
            maturity = "candidate_discovered"
        elif method_complete:
            maturity = "method_only"
        else:
            maturity = "missing"

        target = item.get("target_maturity", "candidate_discovered")
        passed = method_complete and MATURITY_ORDER[maturity] >= MATURITY_ORDER[target]
        return {
            "evidence_id": item["evidence_id"],
            "domain": item["domain"],
            "gap_statement": item["gap_statement"],
            "status": "pass" if passed else "gap",
            "maturity": maturity,
            "target_maturity": target,
            "method_evidence_complete": method_complete,
            "method_sources": method_sources,
            "search_id": item["search_id"],
            "search_result_count": len(search_results),
            "relevant_candidates": relevant_results,
            "official_candidate_count": len(official_results),
            "required_attributes": sorted(required_attributes),
            "verified_attributes": dict(item.get("verified_attributes", {})),
            "missing_attributes": sorted(required_attributes - verified_attributes),
            "qualification_evidence": qualification_evidence,
        }

    @staticmethod
    def _is_relevant(result: dict[str, Any], item: dict[str, Any]) -> bool:
        searchable = " ".join(
            str(result.get(key, "")) for key in ("title", "url", "snippet")
        ).casefold()
        tokens = [token.casefold() for token in item.get("relevance_tokens", [])]
        return any(token in searchable for token in tokens)

    @staticmethod
    def _candidate_summary(
        result: dict[str, Any], item: dict[str, Any]
    ) -> dict[str, Any]:
        url = str(result.get("url", ""))
        host = (urlparse(url).hostname or "").casefold()
        official = any(
            host == domain.casefold() or host.endswith("." + domain.casefold())
            for domain in item.get("official_domains", [])
        )
        return {
            "candidate_id": "product_"
            + hashlib.sha256(
                (url + "\n" + str(result.get("title", ""))).encode("utf-8")
            ).hexdigest()[:12],
            "title": result.get("title", ""),
            "url": url,
            "provider": result.get("provider", ""),
            "source_priority": result.get("source_priority", "P4"),
            "official_domain": official,
        }

    def _resolve_project_path(self, relative_path: str) -> Path:
        path = (self.project_root / relative_path).resolve()
        if path != self.project_root and self.project_root not in path.parents:
            raise ValueError("Product evidence path must stay inside the project root.")
        return path

    @staticmethod
    def _load_web_evidence(path: Path) -> dict[str, Any]:
        if not path.is_file():
            return {"queries": {}}
        return json.loads(path.read_text(encoding="utf-8"))
