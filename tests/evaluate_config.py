import sys
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rag.document_registry import load_manifest, validate_manifest  # noqa: E402


CONFIG_DIR = ROOT / "configs"
sys.path.insert(0, str(ROOT))

from spacecraft_design.missions.mission_profiles import available_profiles, load_mission_profile  # noqa: E402


def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def configured_missions() -> list[tuple[str, dict]]:
    return [(name, load_mission_profile(name)) for name in available_profiles()]


def check_required_configs() -> list[str]:
    errors = []
    for name in [
        "agents.yaml",
        "architecture_space.yaml",
        "constraints.yaml",
        "design_loop.yaml",
        "design_space.yaml",
        "interfaces.yaml",
        "knowledge_reasoning.yaml",
        "model_api.yaml",
        "simulation.yaml",
        "subsystems.yaml",
        "units.yaml",
        "workflow.yaml",
        "verification_rules.yaml",
    ]:
        if not (CONFIG_DIR / name).exists():
            errors.append(f"missing config: {name}")
    return errors


def check_agents() -> list[str]:
    errors = []
    config = load_yaml(CONFIG_DIR / "agents.yaml")
    required_agents = {
        "coordinator",
        "knowledge",
        "mission",
        "design_loop",
        "negotiation",
        "cross_domain_coupling",
        "observation_performance",
        "payload_interfaces",
        "payload_modes",
        "engineering_simulation",
        "attitude_payload_dynamics",
        "attitude_solar_power",
        "physics",
        "mass",
        "power",
        "telecom",
        "orbit_propulsion",
        "thermal",
        "adcs",
        "structure_cad",
        "verification",
        "document",
    }
    actual_agents = set(config.get("agents", {}))
    missing = required_agents - actual_agents
    if missing:
        errors.append(f"missing agents: {sorted(missing)}")
    return errors


def check_workflow() -> list[str]:
    errors = []
    agents = load_yaml(CONFIG_DIR / "agents.yaml").get("agents", {})
    workflow = load_yaml(CONFIG_DIR / "workflow.yaml")
    output_keys = set()
    for step in workflow.get("steps", []):
        if step.get("agent") not in agents:
            errors.append(f"workflow step uses unknown agent: {step.get('agent')}")
        output_key = step.get("output_key")
        if not output_key:
            errors.append(f"workflow step missing output_key: {step.get('id')}")
            continue
        for dependency in step.get("depends_on", []):
            if dependency not in output_keys:
                errors.append(
                    f"workflow step {step.get('id')} depends on unavailable "
                    f"state key: {dependency}"
                )
        output_keys.add(output_key)
    if "report" not in output_keys:
        errors.append("workflow must produce output_key: report")
    return errors


def check_mass_budget() -> list[str]:
    errors = []
    subsystems = load_yaml(CONFIG_DIR / "subsystems.yaml")["subsystems"]
    for profile, mission in configured_missions():
        mass = mission["budgets"]["mass"]
        total_mass = sum(mass["subsystems_kg"].values())
        limit = mass.get("system_limit_kg")
        if limit is not None and total_mass > limit:
            errors.append(
                f"{profile} mass budget exceeds limit: {total_mass:.2f} kg > {limit:.2f} kg"
            )
        unknown_subsystems = set(mass["subsystems_kg"]) - set(subsystems)
        if unknown_subsystems:
            errors.append(
                f"{profile} mass budget uses unknown subsystems: {sorted(unknown_subsystems)}"
            )
    return errors


def check_power_budget() -> list[str]:
    errors = []
    for profile, mission in configured_missions():
        power = mission["budgets"]["power"]
        average_load = sum(
            power.get(key, 0.0)
            for key in [
                "payload_power_w",
                "bus_power_w",
                "telecom_power_w",
                "adcs_power_w",
                "thermal_power_w",
                "propulsion_power_w",
            ]
        )
        if average_load > power["solar_array_power_w"]:
            errors.append(
                f"{profile} average load exceeds solar array power: "
                f"{average_load:.1f} W > {power['solar_array_power_w']:.1f} W"
            )
    return errors


def check_thermal_budget() -> list[str]:
    errors = []
    required_keys = {
        "absorptivity",
        "emissivity",
        "sun_flux_w_m2",
        "projected_sun_area_m2",
        "radiating_area_m2",
        "hot_case_internal_power_w",
        "cold_case_internal_power_w",
        "heater_peak_power_w",
        "min_operating_temp_c",
        "max_operating_temp_c",
    }
    for profile, mission in configured_missions():
        thermal = mission["budgets"].get("thermal", {})
        missing = required_keys - set(thermal)
        if missing:
            errors.append(f"{profile} thermal budget missing keys: {sorted(missing)}")
        if thermal and thermal.get("min_operating_temp_c", 0) >= thermal.get(
            "max_operating_temp_c", 0
        ):
            errors.append(
                f"{profile} thermal min_operating_temp_c must be below max_operating_temp_c"
            )
    return errors


def check_adcs_budget() -> list[str]:
    errors = []
    required_keys = {
        "payload_pointing_requirement_deg",
        "payload_pointing_estimate_deg",
        "antenna_pointing_requirement_deg",
        "antenna_pointing_estimate_deg",
        "required_slew_rate_deg_s",
        "max_slew_rate_deg_s",
    }
    for profile, mission in configured_missions():
        adcs = mission["budgets"].get("adcs", {})
        missing = required_keys - set(adcs)
        if missing:
            errors.append(f"{profile} adcs budget missing keys: {sorted(missing)}")
    return errors


def check_operations_timeline() -> list[str]:
    errors = []
    required_modes = {"safe", "sun_acquisition", "payload_imaging", "high_gain_downlink", "orbit_correction"}
    valid_loads = {
        "payload", "bus", "telecom", "adcs", "thermal", "propulsion"
    }
    positive_keys = {
        "simulation_duration_hours", "time_step_min", "orbit_period_min",
        "storage_capacity_gb", "payload_compressed_data_rate_mbps",
        "downlink_effective_rate_mbps",
    }
    for profile, mission in configured_missions():
        operations = mission.get("operations", {})
        assumptions = operations.get("assumptions", {})
        timeline = operations.get("mode_timeline", [])
        for key in positive_keys:
            if not isinstance(assumptions.get(key), (int, float)) or assumptions[key] <= 0:
                errors.append(f"{profile} operations assumption must be positive: {key}")
        for key in {"battery_charge_efficiency", "battery_discharge_efficiency", "solar_generation_efficiency", "protocol_efficiency"}:
            value = assumptions.get(key)
            if not isinstance(value, (int, float)) or not 0 < value <= 1:
                errors.append(f"{profile} operations efficiency must be in (0, 1]: {key}")
        period = assumptions.get("orbit_period_min", 0)
        step = assumptions.get("time_step_min", 0)
        if period and step and period % step != 0:
            errors.append(f"{profile} orbit period must be divisible by time step")
        if assumptions.get("eclipse_duration_min", 0) > period:
            errors.append(f"{profile} eclipse duration exceeds orbit period")
        covered = set()
        modes = set()
        for item in timeline:
            start = item.get("start_min")
            duration = item.get("duration_min")
            if not isinstance(start, int) or not isinstance(duration, int) or duration <= 0:
                errors.append(f"{profile} invalid timeline interval: {item.get('mode')}")
                continue
            interval = set(range(start, start + duration))
            if covered & interval:
                errors.append(f"{profile} overlapping interval: {item.get('mode')}")
            covered |= interval
            modes.add(item.get("mode"))
            unknown_loads = set(item.get("active_loads", [])) - valid_loads
            if unknown_loads:
                errors.append(f"{profile} mode uses unknown loads: {sorted(unknown_loads)}")
        if period and covered != set(range(period)):
            errors.append(f"{profile} timeline must cover exactly one orbit")
        missing_modes = required_modes - modes
        if missing_modes:
            errors.append(f"{profile} timeline missing modes: {sorted(missing_modes)}")
    return errors


def check_mission_profiles() -> list[str]:
    errors = []
    profiles = available_profiles()
    required = {"lunar_orbiter", "earth_observation_leo"}
    if not required.issubset(profiles):
        errors.append(f"missing mission profiles: {sorted(required - set(profiles))}")
    output_roots = set()
    required_scenario_keys = {
        "id", "family", "central_body", "maturity", "output_root",
        "mission_goal", "communication_context", "propulsion_scope",
        "propulsion_assumption", "operations_scope_note", "knowledge_queries",
    }
    for profile in profiles:
        config = load_mission_profile(profile)
        scenario = config.get("scenario", {})
        missing = required_scenario_keys - set(scenario)
        if missing:
            errors.append(f"mission profile {profile} missing scenario keys: {sorted(missing)}")
        if scenario.get("id") != profile:
            errors.append(f"mission profile filename/id mismatch: {profile}")
        output_root = scenario.get("output_root")
        if output_root in output_roots:
            errors.append(f"duplicate mission profile output_root: {output_root}")
        output_roots.add(output_root)
        mission = config.get("mission", {})
        if not all(mission.get(key) for key in {"mission_name", "target_orbit", "payload", "model_file_name"}):
            errors.append(f"mission profile {profile} has incomplete mission definition")
        assumptions = config.get("operations", {}).get("assumptions", {})
        operations = config.get("operations", {})
        timeline = operations.get("mode_timeline", [])
        period = assumptions.get("orbit_period_min", 0)
        covered = set()
        for item in timeline:
            start = item.get("start_min")
            duration = item.get("duration_min")
            if isinstance(start, int) and isinstance(duration, int) and duration > 0:
                interval = set(range(start, start + duration))
                if covered & interval:
                    errors.append(f"mission profile {profile} has overlapping modes")
                covered |= interval
        if period and covered != set(range(period)):
            errors.append(f"mission profile {profile} timeline must cover one orbit")
        schedule = operations.get("schedule", {})
        definitions = schedule.get("mode_definitions", {})
        if schedule.get("strategy") in {"opportunity_windows", "environment_windows"}:
            if schedule.get("default_mode") not in definitions:
                errors.append(f"mission profile {profile} has unknown default mode")
            for segment in schedule.get("fixed_segments", []):
                if segment.get("mode") not in definitions:
                    errors.append(f"mission profile {profile} fixed segment uses unknown mode")
                start = segment.get("start_min", -1)
                duration = segment.get("duration_min", 0)
                if start < 0 or duration <= 0 or start + duration > period:
                    errors.append(f"mission profile {profile} has invalid fixed segment")
        if schedule.get("strategy") == "opportunity_windows":
            for opportunity in schedule.get("opportunities", []):
                if opportunity.get("mode") not in definitions:
                    errors.append(f"mission profile {profile} opportunity uses unknown mode")
                duration = opportunity.get("duration_min", 0)
                if duration <= 0 or not opportunity.get("windows"):
                    errors.append(f"mission profile {profile} has invalid opportunity")
                for start, end in opportunity.get("windows", []):
                    if start < 0 or start >= end or end > period or end - start < duration:
                        errors.append(f"mission profile {profile} has invalid opportunity window")
        if schedule.get("strategy") == "environment_windows":
            environment = operations.get("environment", {})
            if environment.get("model") != "analytical_circular":
                errors.append(f"mission profile {profile} requires analytical environment")
            orbit = environment.get("orbit", {})
            if orbit.get("altitude_km", 0) <= 0:
                errors.append(f"mission profile {profile} has invalid orbit altitude")
            source_ids = {
                item.get("id")
                for item in environment.get("surface_targets", [])
                + environment.get("external_observers", [])
            }
            request_modes = set()
            for request in schedule.get("opportunity_sources", []):
                if request.get("source_id") not in source_ids:
                    errors.append(f"mission profile {profile} uses unknown window source")
                if request.get("mode") not in definitions:
                    errors.append(f"mission profile {profile} opportunity source uses unknown mode")
                if request.get("duration_min", 0) <= 0:
                    errors.append(f"mission profile {profile} has invalid opportunity duration")
                after_mode = request.get("after_mode")
                if after_mode and after_mode not in request_modes:
                    errors.append(f"mission profile {profile} has unresolved opportunity dependency")
                request_modes.add(request.get("mode"))
        long_horizon = config.get("long_horizon", {})
        if long_horizon:
            if long_horizon.get("duration_days", 0) <= 0:
                errors.append(f"mission profile {profile} has invalid long-horizon duration")
            all_sources = {
                item.get("id")
                for item in operations.get("environment", {}).get("surface_targets", [])
                + operations.get("environment", {}).get("external_observers", [])
            }
            if long_horizon.get("downlink", {}).get("source_id") not in all_sources:
                errors.append(f"mission profile {profile} has unknown long-horizon downlink source")
            request_ids = set()
            for request in long_horizon.get("mission_requests", []):
                request_id = request.get("id")
                if not request_id or request_id in request_ids:
                    errors.append(f"mission profile {profile} has invalid long-horizon request id")
                request_ids.add(request_id)
                if request.get("source_id") not in all_sources:
                    errors.append(f"mission profile {profile} request uses unknown window source")
                if request.get("mode") not in {"payload_imaging", "high_gain_downlink"}:
                    errors.append(f"mission profile {profile} has unsupported long-horizon request mode")
                if request.get("duration_min", 0) <= 0 or request.get("value", 0) < 0:
                    errors.append(f"mission profile {profile} has invalid long-horizon request")
                if request.get("earliest_hour", 0) >= request.get("deadline_hour", 0):
                    errors.append(f"mission profile {profile} has invalid request time bounds")
    return errors


def check_interfaces() -> list[str]:
    errors = []
    subsystems = set(load_yaml(CONFIG_DIR / "subsystems.yaml")["subsystems"])
    interfaces = load_yaml(CONFIG_DIR / "interfaces.yaml")["interfaces"]
    allowed_external_nodes = {"all", "environment", "solar_array"}
    interface_ids = set()
    for interface in interfaces:
        interface_id = interface.get("id")
        if not interface_id:
            errors.append("interface missing id")
            continue
        if interface_id in interface_ids:
            errors.append(f"duplicate interface id: {interface_id}")
        interface_ids.add(interface_id)
        for endpoint_key in ["from", "to"]:
            endpoint = interface.get(endpoint_key)
            if endpoint not in subsystems and endpoint not in allowed_external_nodes:
                errors.append(
                    f"interface {interface_id} uses unknown endpoint: {endpoint}"
                )

    for subsystem_id, subsystem in load_yaml(CONFIG_DIR / "subsystems.yaml")[
        "subsystems"
    ].items():
        for interface_id in subsystem.get("main_interfaces", []):
            if interface_id not in interface_ids:
                errors.append(
                    f"subsystem {subsystem_id} references missing interface: "
                    f"{interface_id}"
                )
    return errors


def check_units() -> list[str]:
    errors = []
    units = load_yaml(CONFIG_DIR / "units.yaml")["units"]
    for required_unit in ["mass", "power", "energy", "distance_km", "delta_v"]:
        if required_unit not in units:
            errors.append(f"missing unit definition: {required_unit}")
    return errors


def get_nested(data: dict, dotted_key: str):
    current = data
    for part in dotted_key.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def check_design_space() -> list[str]:
    errors = []
    variables = load_yaml(CONFIG_DIR / "design_space.yaml").get("variables", [])
    paths = set()
    evidence_path = ROOT / "doc" / "indexes" / "constraint_cards.jsonl"
    evidence_ids = set()
    if evidence_path.exists():
        with evidence_path.open("r", encoding="utf-8") as handle:
            evidence_ids = {
                json.loads(line)["id"] for line in handle if line.strip()
            }
    for variable in variables:
        path = variable.get("path")
        if not path:
            errors.append("design variable missing path")
            continue
        if path in paths:
            errors.append(f"duplicate design variable path: {path}")
        paths.add(path)
        minimum = variable.get("minimum")
        maximum = variable.get("maximum")
        if minimum is None or (
            maximum is not None and minimum > maximum
        ):
            errors.append(f"invalid design variable bounds: {path}")
        for profile, mission in configured_missions():
            value = get_nested(mission, path)
            if value is None:
                if mission.get("scenario", {}).get("family") != "leo_communications":
                    errors.append(f"{profile} missing design variable path: {path}")
            elif minimum is not None and value < minimum:
                errors.append(f"{profile} initial variable outside bounds: {path}={value}")
            elif maximum is not None and value > maximum:
                errors.append(f"{profile} initial variable outside bounds: {path}={value}")
        confidence = variable.get("confidence")
        if confidence is None or not 0 <= confidence <= 1:
            errors.append(f"invalid design variable confidence: {path}")
        if not variable.get("unit") or not variable.get("source"):
            errors.append(f"design variable missing unit or source: {path}")
        if not variable.get("applicability"):
            errors.append(f"design variable missing applicability: {path}")
        uncertainty = variable.get("relative_uncertainty")
        if uncertainty is None or not 0 <= uncertainty <= 1:
            errors.append(f"invalid design variable uncertainty: {path}")
        if not isinstance(variable.get("evidence_ids", []), list):
            errors.append(f"design variable evidence_ids must be a list: {path}")
        else:
            missing_evidence = set(variable.get("evidence_ids", [])) - evidence_ids
            if missing_evidence:
                errors.append(
                    f"design variable references missing evidence: {path} "
                    f"{sorted(missing_evidence)}"
                )
    if not variables:
        errors.append("design space must define at least one variable")
    return errors


def check_architecture_space() -> list[str]:
    errors = []
    architecture = load_yaml(CONFIG_DIR / "architecture_space.yaml")
    subsystems = set(load_yaml(CONFIG_DIR / "subsystems.yaml")["subsystems"])
    interfaces = {
        item["id"] for item in load_yaml(CONFIG_DIR / "interfaces.yaml")["interfaces"]
    }
    required_subsystems = set(architecture.get("required_subsystems", []))
    if required_subsystems != subsystems:
        errors.append("architecture required_subsystems must match subsystem dictionary")
    capability_subsystems = set(architecture.get("capabilities", {}))
    if capability_subsystems != required_subsystems:
        errors.append("architecture capabilities must cover every required subsystem")
    for subsystem, payload in architecture.get("capabilities", {}).items():
        if not payload.get("allowed"):
            errors.append(f"architecture subsystem has no allowed capabilities: {subsystem}")
    unknown_interfaces = set(architecture.get("required_interfaces", [])) - interfaces
    if unknown_interfaces:
        errors.append(f"architecture uses unknown interfaces: {sorted(unknown_interfaces)}")
    modes = set(architecture.get("required_modes", []))
    if not modes:
        errors.append("architecture must define required modes")
    for transition in architecture.get("allowed_mode_transitions", []):
        if not isinstance(transition, list) or len(transition) != 2:
            errors.append(f"invalid architecture mode transition: {transition}")
        elif not set(transition).issubset(modes):
            errors.append(f"architecture transition uses unknown mode: {transition}")
    return errors


def check_document_manifest() -> list[str]:
    try:
        records = load_manifest()
    except (ValueError, yaml.YAMLError) as exc:
        return [f"invalid document manifest: {exc}"]
    if not records:
        return ["document manifest must register at least one document"]
    errors = validate_manifest(records)
    if not any(record.production_allowed for record in records):
        errors.append("document manifest must allow at least one production document")
    return errors


def check_knowledge_reasoning() -> list[str]:
    errors = []
    config = load_yaml(CONFIG_DIR / "knowledge_reasoning.yaml")
    evidence = config.get("evidence", {})
    robustness = config.get("robustness", {})
    scoring = config.get("scoring", {})
    for key in ["direct_bound_weight", "relationship_weight", "no_evidence_weight"]:
        value = evidence.get(key)
        if value is None or not 0 <= value <= 1:
            errors.append(f"invalid evidence weight: {key}")
    threshold = evidence.get("minimum_direct_confidence")
    if threshold is None or not 0 <= threshold <= 1:
        errors.append("invalid minimum_direct_confidence")
    if not isinstance(robustness.get("samples"), int) or robustness.get("samples", 0) <= 0:
        errors.append("robustness samples must be a positive integer")
    for key in ["minimum_pass_probability", "minimum_high_severity_pass_probability"]:
        value = robustness.get(key)
        if value is None or not 0 <= value <= 1:
            errors.append(f"invalid robustness probability: {key}")
    for key in [
        "robustness_penalty",
        "evidence_gap_penalty",
        "dynamic_bound_conflict_penalty",
    ]:
        value = scoring.get(key)
        if value is None or value < 0:
            errors.append(f"invalid knowledge scoring penalty: {key}")
    return errors


def main() -> int:
    checks = [
        check_required_configs,
        check_agents,
        check_workflow,
        check_mass_budget,
        check_power_budget,
        check_thermal_budget,
        check_adcs_budget,
        check_operations_timeline,
        check_mission_profiles,
        check_interfaces,
        check_units,
        check_design_space,
        check_architecture_space,
        check_document_manifest,
        check_knowledge_reasoning,
    ]
    errors = []
    for check in checks:
        errors.extend(check())

    if errors:
        print("CONFIG EVALUATION FAILED")
        for error in errors:
            print(f"- {error}")
        return 1

    print("CONFIG EVALUATION PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
