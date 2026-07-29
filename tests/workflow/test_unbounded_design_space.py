import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.workflow.design_space import DesignSpace  # noqa: E402


def main() -> int:
    config = yaml.safe_load(
        (ROOT / "configs" / "design_space.yaml").read_text(encoding="utf-8")
    )
    design_space = DesignSpace(config)
    payload_mass = design_space.variables[
        "budgets.mass.subsystems_kg.payload"
    ]
    assert payload_mass.maximum is None
    accepted, reason = design_space.validate_patch(
        {
            "path": "budgets.mass.subsystems_kg.payload",
            "value": 500.0,
            "confidence": 0.9,
        }
    )
    assert accepted, reason
    rejected, reason = design_space.validate_patch(
        {
            "path": "budgets.mass.subsystems_kg.payload",
            "value": 0.01,
            "confidence": 0.9,
        }
    )
    assert not rejected
    assert reason == "value_out_of_bounds"
    assert design_space.variables[
        "budgets.power.solar_array_power_w"
    ].maximum is None
    assert design_space.variables[
        "budgets.power.battery_capacity_wh"
    ].maximum is None
    print("UNBOUNDED DESIGN SPACE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
