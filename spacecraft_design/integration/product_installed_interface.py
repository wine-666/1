import copy
import math
from typing import Any

from spacecraft_design.integration.product_interface_budget import set_nested


class ProductInstalledInterfaceEvaluator:
    def allocate(
        self,
        mission_config: dict[str, Any],
        promotion: dict[str, Any],
        geometry_allocation: dict[str, Any],
    ) -> dict[str, Any]:
        contract = mission_config.get("product_evidence")
        if not contract:
            return self._result(
                mission_config,
                status="not_applicable",
                gate="not_applicable",
                reason="mission_declares_no_product_evidence_contract",
            )
        geometries = {
            item["evidence_id"]: item
            for item in geometry_allocation.get("allocations", [])
            if item.get("status") == "pass"
        }
        if not geometries:
            return self._result(
                mission_config,
                status="hold",
                gate="pass_with_gaps",
                reason="no_product_geometry_allocations",
            )
        approved = {
            (patch["evidence_id"], patch["attribute"]): patch
            for patch in promotion.get("approved_patches", [])
        }
        interfaces = []
        findings = []
        for item in contract.get("items", []):
            evidence_id = item["evidence_id"]
            geometry = geometries.get(evidence_id)
            if geometry is None:
                continue
            rule = item.get("installed_interface_integration")
            if not rule:
                findings.append(
                    {
                        "type": "missing_installed_interface_rule",
                        "evidence_id": evidence_id,
                    }
                )
                continue
            mounting = self._patch_value(
                approved, evidence_id, rule["mounting_footprint_attribute"]
            )
            keepout = self._patch_value(
                approved, evidence_id, rule["service_keepout_attribute"]
            )
            thermal_area = self._patch_value(
                approved, evidence_id, rule["thermal_contact_area_attribute"]
            )
            if not self._valid_vector(mounting, 2, positive=True):
                findings.append(
                    {"type": "invalid_mounting_footprint", "evidence_id": evidence_id}
                )
                continue
            if not self._valid_vector(keepout, 3, positive=False):
                findings.append(
                    {"type": "invalid_service_keepout", "evidence_id": evidence_id}
                )
                continue
            if not isinstance(thermal_area, (int, float)) or thermal_area <= 0:
                findings.append(
                    {"type": "invalid_thermal_contact_area", "evidence_id": evidence_id}
                )
                continue
            unit_envelope = geometry["unit_envelope_mm"]
            if mounting[0] > unit_envelope[0] or mounting[1] > unit_envelope[1]:
                findings.append(
                    {
                        "type": "mounting_footprint_exceeds_unit_envelope",
                        "evidence_id": evidence_id,
                    }
                )
                continue
            grid = geometry.get("packing_grid") or [1, 1, 1]
            installed_mounting = [mounting[0] * grid[0], mounting[1] * grid[1]]
            installed_envelope = [
                float(geometry["packed_envelope_mm"][axis]) + 2.0 * keepout[axis]
                for axis in range(3)
            ]
            containment_axes = rule.get("containment_axes", [0, 1, 2])
            if (
                not isinstance(containment_axes, list)
                or not containment_axes
                or any(axis not in {0, 1, 2} for axis in containment_axes)
            ):
                findings.append(
                    {"type": "invalid_containment_axes", "evidence_id": evidence_id}
                )
                continue
            interfaces.append(
                {
                    "evidence_id": evidence_id,
                    "target_component": geometry["target_component"],
                    "mode": geometry["mode"],
                    "installed_quantity": geometry["installed_quantity"],
                    "unit_mounting_footprint_mm": list(mounting),
                    "installed_mounting_footprint_mm": installed_mounting,
                    "service_keepout_mm": list(keepout),
                    "installed_interface_envelope_mm": installed_envelope,
                    "containment_axes": containment_axes,
                    "aggregate_thermal_contact_area_mm2": round(
                        float(thermal_area) * geometry["installed_quantity"], 6
                    ),
                    "source_ids": [
                        approved[(evidence_id, rule[key])]["source_id"]
                        for key in (
                            "mounting_footprint_attribute",
                            "service_keepout_attribute",
                            "thermal_contact_area_attribute",
                        )
                    ],
                    "status": "pass",
                }
            )
        if findings:
            return {
                **self._result(
                    mission_config,
                    status="rejected",
                    gate="blocked",
                    reason="product_installed_interface_allocation_failed",
                ),
                "interfaces": interfaces,
                "findings": findings,
                "transaction_status": "rolled_back",
            }
        candidate = copy.deepcopy(mission_config)
        set_nested(candidate, "product_installed_interfaces.items", interfaces)
        return {
            **self._result(
                candidate,
                status="applied",
                gate="pass",
                reason="evidence_approved_installed_interfaces_allocated",
            ),
            "interfaces": interfaces,
            "findings": [],
            "transaction_status": "committed_pending_cad_verification",
        }

    @staticmethod
    def _patch_value(
        approved: dict[tuple[str, str], dict[str, Any]],
        evidence_id: str,
        attribute: str,
    ) -> Any:
        patch = approved.get((evidence_id, attribute))
        return patch.get("value") if patch else None

    @staticmethod
    def _valid_vector(value: Any, length: int, *, positive: bool) -> bool:
        return (
            isinstance(value, list)
            and len(value) == length
            and all(
                isinstance(number, (int, float))
                and math.isfinite(float(number))
                and (number > 0 if positive else number >= 0)
                for number in value
            )
        )

    @staticmethod
    def _result(
        selected_config: dict[str, Any],
        *,
        status: str,
        gate: str,
        reason: str,
    ) -> dict[str, Any]:
        return {
            "agent": "ProductInstalledInterfaceAgent",
            "status": status,
            "release_gate_status": gate,
            "reason": reason,
            "transaction_status": "noop",
            "interfaces": [],
            "findings": [],
            "selected_config": copy.deepcopy(selected_config),
            "policy": (
                "Mounting footprints, service keep-outs, and thermal contact areas "
                "must originate from approved evidence and are committed atomically."
            ),
        }
