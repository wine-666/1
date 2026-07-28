from itertools import combinations
from typing import Any


NON_DIRECTIONAL_TARGETS = {"none", "scheduled"}


class CapabilityResourceArbitrator:
    def evaluate(
        self,
        mission_config: dict[str, Any],
        capability_route: dict[str, Any],
    ) -> dict[str, Any]:
        capability_contracts = capability_route["capability_contracts"]
        simultaneous_groups = mission_config.get("scenario", {}).get(
            "simultaneous_capability_groups", []
        )
        resource_demands = mission_config.get("scenario", {}).get(
            "capability_resource_demands", {}
        )
        resource_limits = mission_config.get("scenario", {}).get(
            "shared_resource_limits", {}
        )
        conflicts = []
        quantitative_checks = []
        for group in simultaneous_groups:
            unknown = [name for name in group if name not in capability_contracts]
            if unknown:
                conflicts.append(
                    {"type": "unknown_capability", "capabilities": unknown}
                )
                continue
            targets = {
                capability_contracts[name].get("attitude_target", "none")
                for name in group
            } - NON_DIRECTIONAL_TARGETS
            if len(targets) > 1:
                conflicts.append(
                    {
                        "type": "simultaneous_attitude_target_conflict",
                        "capabilities": list(group),
                        "attitude_targets": sorted(targets),
                    }
                )
            for resource, limit in resource_limits.items():
                missing = [
                    name
                    for name in group
                    if resource not in resource_demands.get(name, {})
                ]
                if missing:
                    conflicts.append(
                        {
                            "type": "missing_resource_demand",
                            "resource": resource,
                            "capabilities": missing,
                        }
                    )
                    continue
                total = sum(
                    float(resource_demands[name][resource]) for name in group
                )
                passed = total <= float(limit)
                quantitative_checks.append(
                    {
                        "resource": resource,
                        "capabilities": list(group),
                        "demand": round(total, 9),
                        "limit": float(limit),
                        "status": "pass" if passed else "fail",
                    }
                )
                if not passed:
                    conflicts.append(
                        {
                            "type": "shared_resource_limit_exceeded",
                            "resource": resource,
                            "capabilities": list(group),
                            "demand": round(total, 9),
                            "limit": float(limit),
                        }
                    )

        scheduling_constraints = []
        directional = [
            name
            for name, contract in capability_contracts.items()
            if contract.get("attitude_target", "none")
            not in NON_DIRECTIONAL_TARGETS
        ]
        simultaneous_sets = [set(group) for group in simultaneous_groups]
        for first, second in combinations(directional, 2):
            if any({first, second}.issubset(group) for group in simultaneous_sets):
                continue
            if (
                capability_contracts[first]["attitude_target"]
                != capability_contracts[second]["attitude_target"]
            ):
                scheduling_constraints.append(
                    {
                        "type": "time_separation_required",
                        "capabilities": [first, second],
                        "reason": "incompatible_attitude_targets",
                    }
                )

        resource_domains = sorted(
            {
                domain
                for contract in capability_contracts.values()
                for domain in contract.get("resource_domains", [])
            }
        )
        return {
            "agent": "CapabilityResourceArbitrationAgent",
            "status": "pass" if not conflicts else "fail",
            "capabilities": list(capability_route["capabilities"]),
            "resource_domains": resource_domains,
            "quantitative_checks": quantitative_checks,
            "scheduling_constraints": scheduling_constraints,
            "conflicts": conflicts,
            "maturity": (
                "quantitative_shared_resource_screening"
                if resource_limits
                else "attitude_and_schedule_conflict_screening"
            ),
        }
