import tempfile
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.validation.architecture_dependencies import (
    ArchitectureDependencyValidator,
)


def write_source(root: Path, relative_path: str, source: str) -> None:
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def rule_ids(root: Path) -> set[str]:
    return {
        item.rule_id
        for item in ArchitectureDependencyValidator(root).validate()
    }


def test_current_project_has_clean_dependencies() -> None:
    violations = ArchitectureDependencyValidator(ROOT).validate()
    assert not violations, [item.__dict__ for item in violations]


def test_boundary_violations_are_detected() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        write_source(
            root,
            "spacecraft_design/engineering/model.py",
            "from spacecraft_design.missions.profile import build\n",
        )
        write_source(
            root,
            "spacecraft_design/gates/release.py",
            "from tasks.reference.outputs import state\n",
        )
        write_source(
            root,
            "spacecraft_design/workflow/runner.py",
            "from tests.helpers import fixture\n",
        )
        assert rule_ids(root) >= {
            "engineering_mission_dependency",
            "gate_task_dependency",
            "production_reverse_dependency",
        }


def test_legacy_and_task_specific_imports_are_detected() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        write_source(
            root,
            "spacecraft_design/engineering/engineering_simulation.py",
            "VALUE = 1\n",
        )
        write_source(
            root,
            "spacecraft_design/workflow/runner.py",
            "from engineering_simulation import VALUE\n"
            "from external.large_earth_observation_case import build\n",
        )
        assert rule_ids(root) >= {
            "legacy_root_import",
            "task_specific_dependency",
        }


def main() -> int:
    test_current_project_has_clean_dependencies()
    test_boundary_violations_are_detected()
    test_legacy_and_task_specific_imports_are_detected()
    print("ARCHITECTURE DEPENDENCY TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
