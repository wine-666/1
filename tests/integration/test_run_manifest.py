import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.run_manifest import write_run_manifest  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        artifact = root / "design_state.json"
        artifact.write_text('{"status": "pass"}\n', encoding="utf-8")
        path = Path(
            write_run_manifest(
                output_root=root,
                request_id="test-request",
                execution_mode="full",
                artifacts={"design_state": artifact, "missing": root / "missing.step"},
            )
        )
        manifest = json.loads(path.read_text(encoding="utf-8"))
        assert manifest["request_id"] == "test-request"
        assert manifest["artifacts"]["design_state"]["exists"] is True
        assert len(manifest["artifacts"]["design_state"]["sha256"]) == 64
        assert manifest["artifacts"]["missing"]["exists"] is False
        assert manifest["secrets_included"] is False
        assert "api_key" not in json.dumps(manifest).lower()

    print("RUN MANIFEST TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
