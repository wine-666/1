import copy
import copy
import itertools
import math
from typing import Any

from spacecraft_design.integration.product_interface_budget import set_nested


class ProductGeometryAllocationEvaluator:
    def allocate(
        self,
        mission_config: dict[str, Any],
        promotion: dict[str, Any],
        assembly_integration: dict[str, Any],
    ) -> dict[str, Any]:
        contract = mission_config.get("product_evidence")
        if not contract:
            return self._result(
                mission_config,
                status="not_applicable",
                gate="not_applicable",
                reason="mission_declares_no_product_evidence_contract",
            )
        assemblies = {
            item["evidence_id"]: item
            for item in assembly_integration.get("assemblies", [])
            if item.get("status") == "pass"
        }
        if not assemblies:
            return self._result(
                mission_config,
                status="hold",
                gate="pass_with_gaps",
                reason="no_integrated_product_assemblies",
            )
        approved = {
            (patch["evidence_id"], patch["attribute"]): patch
            for patch in promotion.get("approved_patches", [])
        }
        candidate = copy.deepcopy(mission_config)
        allocations = []
        findings = []
        volume_minima_l: dict[str, float] = {}
        for item in contract.get("items", []):
            evidence_id = item["evidence_id"]
            assembly = assemblies.get(evidence_id)
            if assembly is None:
                continue
            rule = item.get("geometry_integration")
            if not rule:
                findings.append(
                    {
                        "type": "missing_geometry_integration_rule",
                        "evidence_id": evidence_id,
                    }
                )
                continue
            envelope_patch = approved.get(
                (evidence_id, rule.get("envelope_attribute", "envelope_mm"))
            )
            envelope = envelope_patch.get("value") if envelope_patch else None
            if not self._valid_envelope(envelope):
                findings.append(
                    {
                        "type": "invalid_product_envelope",
                        "evidence_id": evidence_id,
                        "actual": envelope,
                    }
                )
                continue
            unit_envelope = tuple(float(value) for value in envelope)
            quantity = int(assembly["installed_quantity"])
            mode = rule.get("mode", "single")
            if mode == "single":
                if quantity != 1:
                    findings.append(
                        {
                            "type": "single_geometry_quantity_mismatch",
                            "evidence_id": evidence_id,
                            "quantity": quantity,
                        }
                    )
                    continue
                packed_envelope = unit_envelope
                grid = [1, 1, 1]
            elif mode == "packed_grid":
                packing_objective = rule.get("packing_objective", "compact")
                if packing_objective not in {"compact", "minimum_height"}:
                    findings.append(
                        {
                            "type": "unsupported_packing_objective",
                            "evidence_id": evidence_id,
                            "packing_objective": packing_objective,
                        }
                    )
                    continue
                packed_envelope, grid = self._packed_grid(
                    unit_envelope,
                    quantity,
                    objective=packing_objective,
                )
            elif mode == "distributed_units":
                packed_envelope = unit_envelope
                grid = None
            else:
                findings.append(
                    {
                        "type": "unsupported_geometry_integration_mode",
                        "evidence_id": evidence_id,
                        "mode": mode,
                    }
                )
                continue
            allowance = float(rule.get("volume_allowance_factor", 1.0))
            if allowance < 1.0:
                findings.append(
                    {
                        "type": "invalid_geometry_volume_allowance",
                        "evidence_id": evidence_id,
                        "actual": allowance,
                    }
                )
                continue
            aggregate_volume_l = (
                math.prod(unit_envelope) * quantity * allowance / 1.0e6
            )
            volume_domain = rule["volume_domain"]
            volume_minima_l[volume_domain] = round(
                volume_minima_l.get(volume_domain, 0.0) + aggregate_volume_l,
                9,
            )
            allocations.append(
                {
                    "evidence_id": evidence_id,
                    "domain": item["domain"],
                    "candidate_id": assembly["candidate_id"],
                    "target_component": rule["target_component"],
                    "mode": mode,
                    "installed_quantity": quantity,
                    "unit_envelope_mm": list(unit_envelope),
                    "packed_envelope_mm": list(packed_envelope),
                    "packing_grid": grid,
                    "packing_objective": rule.get("packing_objective", "compact"),
                    "aggregate_product_volume_l": round(
                        math.prod(unit_envelope) * quantity / 1.0e6, 9
                    ),
                    "allocated_minimum_volume_l": round(aggregate_volume_l, 9),
                    "volume_domain": volume_domain,
                    "source_id": envelope_patch["source_id"],
                    "source_priority": envelope_patch["source_priority"],
                    "evidence_classification": envelope_patch.get(
                        "evidence_classification", "engineering_evidence"
                    ),
                    "engineering_use": envelope_patch.get(
                        "engineering_use", "engineering_selection"
                    ),
                    "status": "pass",
                }
            )
        if findings:
            return {
                **self._result(
                    mission_config,
                    status="rejected",
                    gate="blocked",
                    reason="product_geometry_allocation_failed",
                ),
                "allocations": allocations,
                "findings": findings,
                "transaction_status": "rolled_back",
            }
        set_nested(candidate, "product_geometry_allocations.items", allocations)
        set_nested(
            candidate,
            "product_geometry_allocations.volume_minima_l",
            volume_minima_l,
        )
        return {
            **self._result(
                candidate,
                status="applied",
                gate="pass",
                reason="product_envelopes_allocated_as_physical_volume_minima",
            ),
            "allocations": allocations,
            "volume_minima_l": volume_minima_l,
            "findings": [],
            "transaction_status": "committed_pending_physics_and_cad_verification",
            "downstream_reverification_required": True,
        }

    @staticmethod
    def _valid_envelope(value: Any) -> bool:
        return (
            isinstance(value, list)
            and len(value) == 3
            and all(
                isinstance(dimension, (int, float)) and dimension > 0
                for dimension in value
            )
        )

    @staticmethod
    def _packed_grid(
        unit_envelope: tuple[float, float, float],
        quantity: int,
        *,
        objective: str = "compact",
    ) -> tuple[tuple[float, float, float], list[int]]:
        candidates = []
        for counts in itertools.product(range(1, quantity + 1), repeat=3):
            capacity = math.prod(counts)
            if capacity < quantity:
                continue
            packed = tuple(
                unit_envelope[axis] * counts[axis] for axis in range(3)
            )
            surface_area = 2.0 * (
                packed[0] * packed[1]
                + packed[0] * packed[2]
                + packed[1] * packed[2]
            )
            unused = capacity - quantity
            if objective == "minimum_height":
                score = (
                    round(packed[2], 9),
                    round(max(packed[:2]), 9),
                    unused,
                    round(surface_area, 9),
                    counts,
                )
            else:
                score = (
                    round(max(packed), 9),
                    unused,
                    round(surface_area, 9),
                    counts,
                )
            candidates.append((score, packed, list(counts)))
        _, packed, grid = min(candidates, key=lambda item: item[0])
        return packed, grid

    @staticmethod
    def _result(
        selected_config: dict[str, Any],
        *,
        status: str,
        gate: str,
        reason: str,
    ) -> dict[str, Any]:
        return {
            "agent": "ProductGeometryAllocationAgent",
            "status": status,
            "release_gate_status": gate,
            "reason": reason,
            "transaction_status": "noop",
            "allocations": [],
            "volume_minima_l": {},
            "findings": [],
            "selected_config": copy.deepcopy(selected_config),
            "downstream_reverification_required": False,
            "policy": (
                "Approved product envelopes and installed quantities create physical "
                "volume minima. Missing geometry rules, invalid dimensions, or unsupported "
                "packing modes roll back the complete allocation transaction."
            ),
        }
