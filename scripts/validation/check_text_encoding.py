import sys
from pathlib import Path


TEXT_SUFFIXES = {
    ".csv",
    ".json",
    ".jsonl",
    ".md",
    ".py",
    ".txt",
    ".yaml",
    ".yml",
}

SKIP_DIRECTORIES = {
    "archive",
    "case_quarantine",
    "chunks",
    "extracted",
    "indexes",
    "production_raw",
    "raw",
    "staging",
}

ASCII_ONLY_CONFIGS = {
    "agents.yaml",
    "architecture_space.yaml",
    "constraints.yaml",
    "design_space.yaml",
    "interfaces.yaml",
    "model_api.yaml",
    "source_policy.yaml",
    "subsystems.yaml",
    "units.yaml",
    "verification_rules.yaml",
    "workflow.yaml",
    "mission.yaml",
}

ASCII_ONLY_SOURCE = {
    "spacecraft_design/workflow/architecture_space.py",
    "spacecraft_design/agents/cross_domain_coupling.py",
    "spacecraft_design/agents/agent_context.py",
    "spacecraft_design/agents/workflow_agents.py",
    "spacecraft_design/agents/multi_agent.py",
    "spacecraft_design/workflow/design_loop.py",
    "spacecraft_design/workflow/design_space.py",
    "ephemeris_sources.py",
    "spacecraft_design/gates/knowledge_engine.py",
    "spacecraft_design/engineering/long_horizon_planning.py",
    "spacecraft_design/missions/mission_profiles.py",
    "spacecraft_design/engineering/operations_schedule.py",
    "spacecraft_design/engineering/observation_performance.py",
    "spacecraft_design/engineering/orbit_environment.py",
    "spacecraft_design/gates/physics_constraints.py",
    "spacecraft_design/workflow/proposal_engine.py",
    "spacecraft_design/integration/settings.py",
    "spacecraft_design/agents/specialist_negotiation.py",
    "spacecraft_design/engineering/timeline_simulation.py",
    "spacecraft_design/integration/tools.py",
    "spacecraft_design/workflow/user_mission_design.py",
}

MOJIBAKE_MARKERS = {
    "\ufffd",
    "\u951b",
    "\u9286",
    "\u9428",
    "\u93c4",
    "\u7f01",
    "\u95bf",
    "\u93c8",
    "\u6d7c",
    "\u7481",
    "\u00d6\u00aa\u00ca\u00b6",
    "\u00b8\u00c5\u00c4\u00ee",
    "\u00ca\u00e4\u00b3\u00f6",
}


def iter_text_files(root: Path):
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        if "doc" in path.parts and any(part in SKIP_DIRECTORIES for part in path.parts):
            continue
        yield path


def is_ascii(text: str) -> bool:
    return all(ord(character) < 128 for character in text)


def requires_ascii(path: Path, root: Path) -> bool:
    relative = path.relative_to(root)
    if relative.parts[0] == "configs" and path.name in ASCII_ONLY_CONFIGS:
        return True
    if relative.parts[:2] == ("configs", "missions"):
        return True
    return relative.as_posix() in ASCII_ONLY_SOURCE or path.name in ASCII_ONLY_SOURCE


def escaped(value: object) -> str:
    return str(value).encode("unicode_escape").decode("ascii")


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    issues = []
    for path in iter_text_files(root):
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as exc:
            issues.append((path, f"not UTF-8: {exc}"))
            continue
        markers = sorted(marker for marker in MOJIBAKE_MARKERS if marker in text)
        if markers:
            issues.append((path, f"mojibake markers: {markers}"))
        if requires_ascii(path, root) and not is_ascii(text):
            issues.append((path, "internal contract must be ASCII-only"))
        if path.name == "release_agents.py":
            boundary = text.find("class DocumentAgent")
            if boundary < 0 or not is_ascii(text[:boundary]):
                issues.append(
                    (path, "Agent internals before DocumentAgent must be ASCII-only")
                )

    if issues:
        print("TEXT ENCODING CHECK FAILED")
        for path, message in issues:
            print(f"- {escaped(path.relative_to(root))}: {escaped(message)}")
        return 1
    print("TEXT ENCODING CHECK PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
