import sys
import tempfile
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.config_registry import (  # noqa: E402
    ConfigurationRegistry,
)


def write_registry(root: Path, records: list[dict]) -> Path:
    path = root / "configs" / "configuration_registry.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(
            {"registry": {"schema_version": "1.0", "records": records}},
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    return path


def assert_registry_rejected(
    project: Path,
    records: list[dict],
    expected_message: str,
) -> None:
    registry_path = write_registry(project, records)
    try:
        ConfigurationRegistry(registry_path, project)
    except ValueError as error:
        assert expected_message in str(error), str(error)
    else:
        raise AssertionError(f"Invalid registry was accepted: {expected_message}")


def main() -> int:
    registry = ConfigurationRegistry()
    audit = registry.audit()
    assert audit["status"] == "pass"
    assert audit["config_count"] == 26
    assert registry.resolve("workflow") == ROOT / "configs" / "workflow.yaml"
    assert registry.resolve("missions.lunar_orbiter") == (
        ROOT / "configs" / "missions" / "lunar_orbiter.yaml"
    )
    assert registry.load("simulation")["simulation"]["policy"]
    assert registry.record("materials").frozen_interface_id == (
        "material_property_contract"
    )
    try:
        registry.resolve("unknown.configuration")
    except KeyError as error:
        assert "Unknown configuration ID" in str(error)
    else:
        raise AssertionError("Unknown configuration ID was accepted")

    frozen_records = [
        record for record in registry.records() if record.frozen_interface_id
    ]
    assert frozen_records
    assert all(record.path.is_file() for record in frozen_records)

    with tempfile.TemporaryDirectory() as directory:
        project = Path(directory)
        config = project / "configs" / "sample.yaml"
        config.parent.mkdir(parents=True)
        config.write_text("sample: true\n", encoding="utf-8")
        base_record = {
            "id": "sample.config",
            "aliases": ["sample"],
            "category": "test",
            "path": "configs/sample.yaml",
            "required_root_keys": ["sample"],
        }
        assert_registry_rejected(project, [base_record, base_record], "Duplicate")

    with tempfile.TemporaryDirectory() as directory:
        project = Path(directory)
        escaped = project.parent / "escaped.yaml"
        escaped.write_text("sample: true\n", encoding="utf-8")
        traversal_record = {
            "id": "sample.traversal",
            "aliases": [],
            "category": "test",
            "path": "../escaped.yaml",
            "required_root_keys": ["sample"],
        }
        assert_registry_rejected(
            project,
            [traversal_record],
            "escapes configs root",
        )
        escaped.unlink()

    with tempfile.TemporaryDirectory() as directory:
        project = Path(directory)
        config = project / "configs" / "sample.yaml"
        config.parent.mkdir(parents=True)
        config.write_text("sample: true\n", encoding="utf-8")
        records = [
            {
                "id": "sample.first",
                "aliases": ["first"],
                "category": "test",
                "path": "configs/sample.yaml",
                "required_root_keys": ["sample"],
            },
            {
                "id": "sample.second",
                "aliases": ["second"],
                "category": "test",
                "path": "configs/sample.yaml",
                "required_root_keys": ["sample"],
            },
        ]
        assert_registry_rejected(project, records, "registered twice")

    with tempfile.TemporaryDirectory() as directory:
        project = Path(directory)
        config = project / "configs" / "sample.yaml"
        config.parent.mkdir(parents=True)
        config.write_text("different: true\n", encoding="utf-8")
        missing_key_record = {
            "id": "sample.config",
            "aliases": ["sample"],
            "category": "test",
            "path": "configs/sample.yaml",
            "required_root_keys": ["sample"],
        }
        assert_registry_rejected(
            project,
            [missing_key_record],
            "missing root keys",
        )

    print("CONFIGURATION REGISTRY TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
