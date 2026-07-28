import json
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.agents.multi_agent import WorkflowRunner  # noqa: E402


TASK_ROOT = ROOT / "tasks" / "lunar_12u_stage_test"


def build_profile() -> dict:
    profile = load_mission_profile("lunar_orbiter")
    profile["scenario"].update(
        {
            "id": "lunar_12u_stage_test",
            "output_root": "tasks/lunar_12u_stage_test",
            "maturity": "stage_concept_design",
            "proposal_mode": "deterministic",
            "mission_goal": (
                "Perform multispectral and near-infrared lunar surface "
                "observation from a 100 km polar orbit using a 12U spacecraft."
            ),
        }
    )
    profile["mission"].update(
        {
            "mission_name": "12U lunar multispectral observation satellite",
            "unit_size": 12,
            "model_file_name": (
                "tasks/lunar_12u_stage_test/outputs/cad/"
                "lunar_12u_stage_design.step"
            ),
        }
    )
    profile["budgets"]["mass"]["system_limit_kg"] = None
    profile["budgets"]["mass"]["objective"] = "minimize_wet_mass"
    profile["budgets"]["mass"]["subsystems_kg"]["structure"] = max(
        2.5,
        float(profile["budgets"]["mass"]["subsystems_kg"]["structure"]),
    )
    profile["platform"] = {
        "class": "constrained_12u_lunar_observer",
        "sizing_mode": "explicit_user_12u_envelope",
        "material_model": {
            "equivalent_poisson_ratio": 0.30,
            "stiffness_factors": {
                "joint_efficiency": 0.55,
                "cutout_stiffness_retention": 0.72,
                "load_path_panel_coverage": 0.65,
                "boundary_and_mount_flexibility": 0.32,
            },
            "strength_factors": {
                "joint_strength_retention": 0.55,
                "local_detail_retention": 0.55,
            },
            "component_materials": {
                "structure": "aluminum_7075_t6",
                "solar_array": "cfrp_aluminum_honeycomb",
                "deployable": "titanium_6al4v_and_steel",
                "payload": "aluminum_housing_fr4_electronics",
                "power": "lithium_ion_pack_fr4_aluminum",
                "avionics": "fr4_aluminum_electronics",
                "adcs": "aluminum_steel_electronics",
                "propulsion": (
                    "titanium_6al4v_tank_and_aluminum_valves"
                ),
                "telecom": "rf_laminate_copper_aluminum",
            },
        },
    }
    requirements = profile.setdefault("requirements", {}).setdefault(
        "requirements", []
    )
    requirements.append(
        {
            "requirement_id": "REQ-SYS-12U-001",
            "category": "platform",
            "statement": (
                "The primary spacecraft bus shall use the explicit 12U "
                "reference geometry of 300 x 200 x 200 mm. Deployed appendages "
                "are evaluated in the on-orbit configuration."
            ),
            "value": [300, 200, 200],
            "unit": "mm",
            "source": "user",
            "status": "parsed",
            "mapped_paths": ["mission.unit_size"],
            "verification_rules": ["cad_geometry_gate"],
        }
    )
    return profile


def main() -> int:
    profile = build_profile()
    input_dir = TASK_ROOT / "inputs"
    input_dir.mkdir(parents=True, exist_ok=True)
    profile_path = input_dir / "lunar_12u_stage_profile.yaml"
    profile_path.write_text(
        yaml.safe_dump(profile, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    report = WorkflowRunner(profile).run()
    result = {
        "status": "completed",
        "profile_path": str(profile_path),
        "workflow_report_path": str(
            TASK_ROOT / "docs" / "latest_multi_agent_report.md"
        ),
        "state_path": str(
            TASK_ROOT / "outputs" / "state" / "design_state.json"
        ),
        "cad_path": str(
            TASK_ROOT / "outputs" / "cad" / "lunar_12u_stage_design.step"
        ),
        "report_length": len(report),
    }
    result_path = TASK_ROOT / "outputs" / "stage_test_result.json"
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
