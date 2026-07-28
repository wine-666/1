import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.external_tool_fingerprints import ExternalToolFingerprinter  # noqa: E402


def config(active: Path, inactive: Path) -> dict:
    return {
        "backends": {
            "orbit": {
                "gmat": {
                    "enabled": True,
                    "executable": str(active),
                    "declared_version": "test-active",
                }
            },
            "structure": {
                "fem": {
                    "enabled": False,
                    "gmsh_executable": str(inactive),
                    "gmsh_declared_version": "test-inactive",
                }
            },
            "multiphysics": {"ansys_2024_r2": {"enabled": False}},
        }
    }


def main() -> int:
    with tempfile.TemporaryDirectory() as temporary_directory:
        root = Path(temporary_directory)
        active = root / "active.exe"
        inactive = root / "inactive.exe"
        active.write_bytes(b"active-v1")
        inactive.write_bytes(b"inactive-v1")
        evaluator = ExternalToolFingerprinter()
        first = evaluator.inspect(config(active, inactive))
        assert first["active_tool_count"] == 1
        assert first["configured_tool_count"] == 2
        assert first["tools"]["gmat"]["affects_results"] is True
        assert first["tools"]["gmsh"]["affects_results"] is False

        inactive.write_bytes(b"inactive-v2")
        inactive_changed = evaluator.inspect(config(active, inactive))
        assert (
            inactive_changed["active_result_fingerprint"]
            == first["active_result_fingerprint"]
        )
        assert (
            inactive_changed["inventory_fingerprint"]
            != first["inventory_fingerprint"]
        )

        active.write_bytes(b"active-v2")
        active_changed = evaluator.inspect(config(active, inactive))
        assert (
            active_changed["active_result_fingerprint"]
            != first["active_result_fingerprint"]
        )
    print("EXTERNAL TOOL FINGERPRINT TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
