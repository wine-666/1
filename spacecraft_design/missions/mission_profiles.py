from pathlib import Path
from typing import Any

import yaml

from spacecraft_design.integration.settings import PROJECT_ROOT
from spacecraft_design.integration.config_registry import config_by_id


MISSION_PROFILE_DIR = config_by_id("missions.lunar_orbiter").parent
DEFAULT_PROFILE = "lunar_orbiter"


def available_profiles() -> list[str]:
    return sorted(path.stem for path in MISSION_PROFILE_DIR.glob("*.yaml"))


def load_mission_profile(profile: str | Path = DEFAULT_PROFILE) -> dict[str, Any]:
    path = Path(profile)
    if not path.suffix:
        path = MISSION_PROFILE_DIR / f"{path}.yaml"
    elif not path.is_absolute():
        path = PROJECT_ROOT / path
    if not path.exists():
        raise FileNotFoundError(
            f"Unknown mission profile: {profile}; available={available_profiles()}"
        )
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    scenario = payload.get("scenario", {})
    if not scenario.get("id") or not scenario.get("output_root"):
        raise ValueError(f"Mission profile requires scenario.id and output_root: {path}")
    return payload
