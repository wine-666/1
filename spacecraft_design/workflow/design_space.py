import math
from dataclasses import dataclass
from typing import Any


def get_path(data: dict[str, Any], path: str) -> Any:
    current: Any = data
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            raise KeyError(path)
        current = current[part]
    return current


def set_path(data: dict[str, Any], path: str, value: Any) -> None:
    parts = path.split(".")
    current: Any = data
    for part in parts[:-1]:
        if not isinstance(current, dict) or part not in current:
            raise KeyError(path)
        current = current[part]
    if not isinstance(current, dict) or parts[-1] not in current:
        raise KeyError(path)
    current[parts[-1]] = value


def has_path(data: dict[str, Any], path: str) -> bool:
    try:
        get_path(data, path)
        return True
    except KeyError:
        return False


@dataclass(frozen=True)
class DesignVariable:
    path: str
    unit: str
    minimum: float
    maximum: float | None
    source: str
    confidence: float
    applicability: str
    relative_uncertainty: float
    evidence_ids: tuple[str, ...]


class DesignSpace:
    def __init__(self, config: dict[str, Any], minimum_confidence: float = 0.0) -> None:
        self.minimum_confidence = minimum_confidence
        self.variables = {
            item["path"]: DesignVariable(
                path=item["path"],
                unit=item["unit"],
                minimum=float(item["minimum"]),
                maximum=(
                    float(item["maximum"])
                    if item.get("maximum") is not None
                    else None
                ),
                source=item["source"],
                confidence=float(item["confidence"]),
                applicability=item["applicability"],
                relative_uncertainty=float(item["relative_uncertainty"]),
                evidence_ids=tuple(item.get("evidence_ids", [])),
            )
            for item in config["variables"]
        }
        self.effective_bounds = {
            path: {"minimum": variable.minimum, "maximum": variable.maximum}
            for path, variable in self.variables.items()
        }

    def apply_effective_bounds(
        self, effective_bounds: dict[str, dict[str, float | None]]
    ) -> None:
        for path, bounds in effective_bounds.items():
            if path not in self.variables:
                continue
            variable = self.variables[path]
            minimum = max(variable.minimum, float(bounds["minimum"]))
            evidence_maximum = bounds.get("maximum")
            maximum_candidates = [
                value
                for value in (
                    variable.maximum,
                    float(evidence_maximum)
                    if evidence_maximum is not None
                    else None,
                )
                if value is not None
            ]
            maximum = min(maximum_candidates) if maximum_candidates else None
            if maximum is not None and minimum > maximum:
                raise ValueError(f"Effective bounds conflict for {path}")
            self.effective_bounds[path] = {
                "minimum": minimum,
                "maximum": maximum,
            }

    def describe(self, mission_config: dict[str, Any]) -> list[dict[str, Any]]:
        return [
            {
                "path": variable.path,
                "value": get_path(mission_config, variable.path),
                "unit": variable.unit,
                "minimum": variable.minimum,
                "maximum": variable.maximum,
                "effective_minimum": self.effective_bounds[variable.path]["minimum"],
                "effective_maximum": self.effective_bounds[variable.path]["maximum"],
                "source": variable.source,
                "confidence": variable.confidence,
                "applicability": variable.applicability,
                "relative_uncertainty": variable.relative_uncertainty,
                "evidence_ids": list(variable.evidence_ids),
            }
            for variable in self.variables.values()
            if has_path(mission_config, variable.path)
        ]

    def validate_patch(self, patch: dict[str, Any]) -> tuple[bool, str]:
        path = patch.get("path")
        if path not in self.variables:
            return False, "path_not_in_design_space"
        value = patch.get("value")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False, "value_must_be_numeric"
        if not math.isfinite(float(value)):
            return False, "value_must_be_finite"
        variable = self.variables[path]
        bounds = self.effective_bounds[path]
        if float(value) < bounds["minimum"]:
            return False, "value_out_of_bounds"
        if bounds["maximum"] is not None and float(value) > bounds["maximum"]:
            return False, "value_out_of_bounds"
        confidence = patch.get("confidence", 0.0)
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
            return False, "confidence_must_be_numeric"
        if not 0.0 <= float(confidence) <= 1.0:
            return False, "confidence_out_of_bounds"
        if float(confidence) < self.minimum_confidence:
            return False, "confidence_below_minimum"
        return True, "accepted"

    def apply_patches(
        self, mission_config: dict[str, Any], patches: list[dict[str, Any]], origin: str
    ) -> dict[str, list[dict[str, Any]]]:
        accepted = []
        rejected = []
        for patch in patches:
            valid, reason = self.validate_patch(patch)
            if valid and not has_path(mission_config, patch["path"]):
                valid, reason = False, "path_not_applicable_to_mission"
            record = {**patch, "origin": origin, "validation": reason}
            if not valid:
                rejected.append(record)
                continue
            before = get_path(mission_config, patch["path"])
            after = round(float(patch["value"]), 6)
            if after == before:
                rejected.append({**record, "validation": "no_value_change"})
                continue
            set_path(mission_config, patch["path"], after)
            accepted.append({**record, "before": before, "after": get_path(mission_config, patch["path"])})
        return {"accepted": accepted, "rejected": rejected}
