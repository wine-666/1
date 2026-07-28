import csv
import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "configs"
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402


def load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def resolve_output_dir(workflow: dict[str, Any]) -> Path:
    state_path = ROOT / workflow["workflow"]["save_state_path"]
    return state_path.parent.parent / "budgets"


def build_mass_rows(
    mission: dict[str, Any],
    state: dict[str, Any],
    subsystems: dict[str, Any],
) -> list[dict[str, Any]]:
    subsystem_masses = mission["budgets"]["mass"]["subsystems_kg"]
    total_mass = state.get("mass", {}).get("total_mass_kg") or sum(subsystem_masses.values())
    rows = []
    for key, mass_kg in subsystem_masses.items():
        subsystem = subsystems["subsystems"].get(key, {})
        rows.append(
            {
                "subsystem_id": key,
                "subsystem_name": subsystem.get("name", key),
                "owner_agent": subsystem.get("owner_agent", ""),
                "mass_kg": mass_kg,
                "fraction_percent": round(mass_kg / total_mass * 100.0, 2)
                if total_mass
                else 0.0,
                "description": subsystem.get("description", ""),
            }
        )
    return rows


def build_power_rows(
    mission: dict[str, Any],
    state: dict[str, Any],
    subsystems: dict[str, Any],
) -> list[dict[str, Any]]:
    power = mission["budgets"]["power"]
    subsystem_by_power_key = {
        item.get("power_budget_key"): key
        for key, item in subsystems["subsystems"].items()
        if item.get("power_budget_key")
    }
    rows = []
    for key, value in power.items():
        subsystem_id = subsystem_by_power_key.get(key, "")
        subsystem = subsystems["subsystems"].get(subsystem_id, {})
        if key.endswith("_w"):
            unit = "W"
            category = "power"
        elif key.endswith("_wh"):
            unit = "Wh"
            category = "energy"
        elif key.endswith("_min"):
            unit = "min"
            category = "duration"
        else:
            unit = ""
            category = "parameter"
        rows.append(
            {
                "parameter": key,
                "subsystem_id": subsystem_id,
                "subsystem_name": subsystem.get("name", ""),
                "value": value,
                "unit": unit,
                "category": category,
            }
        )

    for key in [
        "average_load_w",
        "generation_margin_w",
        "eclipse_energy_wh",
        "battery_margin_wh",
    ]:
        if key in state.get("power", {}):
            rows.append(
                {
                    "parameter": key,
                    "subsystem_id": "power",
                    "subsystem_name": "Electrical power system",
                    "value": state["power"][key],
                    "unit": "Wh" if key.endswith("_wh") else "W",
                    "category": "derived",
                }
            )
    return rows


def build_simple_parameter_rows(
    payload: dict[str, Any],
    unit_map: dict[str, str],
) -> list[dict[str, Any]]:
    rows = []
    for key, value in payload.items():
        rows.append(
            {
                "parameter": key,
                "value": value,
                "unit": unit_map.get(key, ""),
            }
        )
    return rows


def build_summary_rows(mission: dict[str, Any], state: dict[str, Any]) -> list[dict[str, Any]]:
    mass_budget = mission["budgets"]["mass"]
    mass = state.get("mass", {})
    power = state.get("power", {})
    thermal = state.get("thermal", {})
    adcs = state.get("adcs", {})
    return [
        {
            "metric": "total_mass_kg",
            "value": mass.get(
                "total_mass_kg",
                round(sum(mass_budget["subsystems_kg"].values()), 3),
            ),
            "unit": "kg",
            "status": mass.get("status", ""),
        },
        {
            "metric": "mass_limit_kg",
            "value": mass_budget["system_limit_kg"],
            "unit": "kg",
            "status": "",
        },
        {
            "metric": "mass_margin_kg",
            "value": mass.get(
                "margin_kg",
                round(
                    mass_budget["system_limit_kg"]
                    - sum(mass_budget["subsystems_kg"].values()),
                    3,
                ),
            ),
            "unit": "kg",
            "status": mass.get("status", ""),
        },
        {
            "metric": "average_load_w",
            "value": power.get("average_load_w", ""),
            "unit": "W",
            "status": power.get("status", ""),
        },
        {
            "metric": "generation_margin_w",
            "value": power.get("generation_margin_w", ""),
            "unit": "W",
            "status": power.get("status", ""),
        },
        {
            "metric": "battery_margin_wh",
            "value": power.get("battery_margin_wh", ""),
            "unit": "Wh",
            "status": power.get("status", ""),
        },
        {
            "metric": "thermal_hot_margin_c",
            "value": thermal.get("hot_margin_c", ""),
            "unit": "degC",
            "status": thermal.get("status", ""),
        },
        {
            "metric": "thermal_cold_margin_c",
            "value": thermal.get("cold_margin_c", ""),
            "unit": "degC",
            "status": thermal.get("status", ""),
        },
        {
            "metric": "adcs_payload_pointing_margin_deg",
            "value": adcs.get("payload_pointing_margin_deg", ""),
            "unit": "deg",
            "status": adcs.get("status", ""),
        },
        {
            "metric": "adcs_slew_rate_margin_deg_s",
            "value": adcs.get("slew_rate_margin_deg_s", ""),
            "unit": "deg/s",
            "status": adcs.get("status", ""),
        },
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mission-profile", default="lunar_orbiter")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    mission = load_mission_profile(args.mission_profile)
    workflow = load_yaml(CONFIG_DIR / "workflow.yaml")
    subsystems = load_yaml(CONFIG_DIR / "subsystems.yaml")
    state_path = ROOT / workflow["workflow"]["save_state_path"]
    state = load_json(state_path) if state_path.exists() else {}
    output_dir = resolve_output_dir(workflow)

    write_csv(
        output_dir / "mass_budget.csv",
        build_mass_rows(mission, state, subsystems),
        [
            "subsystem_id",
            "subsystem_name",
            "owner_agent",
            "mass_kg",
            "fraction_percent",
            "description",
        ],
    )
    write_csv(
        output_dir / "power_budget.csv",
        build_power_rows(mission, state, subsystems),
        [
            "parameter",
            "subsystem_id",
            "subsystem_name",
            "value",
            "unit",
            "category",
        ],
    )
    write_csv(
        output_dir / "telecom_budget.csv",
        build_simple_parameter_rows(
            mission["budgets"]["telecom"],
            {
                "transmit_power_w": "W",
                "tx_antenna_gain_dbi": "dBi",
                "rx_antenna_gain_dbi": "dBi",
                "frequency_ghz": "GHz",
                "distance_km": "km",
                "required_margin_db": "dB",
            },
        ),
        ["parameter", "value", "unit"],
    )
    write_csv(
        output_dir / "propulsion_budget.csv",
        build_simple_parameter_rows(
            mission["budgets"]["propulsion"],
            {
                "dry_mass_kg": "kg",
                "propellant_mass_kg": "kg",
                "specific_impulse_s": "s",
            },
        ),
        ["parameter", "value", "unit"],
    )
    write_csv(
        output_dir / "thermal_budget.csv",
        build_simple_parameter_rows(
            mission["budgets"]["thermal"],
            {
                "absorptivity": "",
                "emissivity": "",
                "sun_flux_w_m2": "W/m2",
                "projected_sun_area_m2": "m2",
                "radiating_area_m2": "m2",
                "hot_case_internal_power_w": "W",
                "cold_case_internal_power_w": "W",
                "heater_peak_power_w": "W",
                "min_operating_temp_c": "degC",
                "max_operating_temp_c": "degC",
            },
        ),
        ["parameter", "value", "unit"],
    )
    write_csv(
        output_dir / "adcs_budget.csv",
        build_simple_parameter_rows(
            mission["budgets"]["adcs"],
            {
                "payload_pointing_requirement_deg": "deg",
                "payload_pointing_estimate_deg": "deg",
                "antenna_pointing_requirement_deg": "deg",
                "antenna_pointing_estimate_deg": "deg",
                "required_slew_rate_deg_s": "deg/s",
                "max_slew_rate_deg_s": "deg/s",
                "mutually_exclusive_modes": "",
            },
        ),
        ["parameter", "value", "unit"],
    )
    write_csv(
        output_dir / "budget_summary.csv",
        build_summary_rows(mission, state),
        ["metric", "value", "unit", "status"],
    )

    print(f"budget tables exported: {output_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
