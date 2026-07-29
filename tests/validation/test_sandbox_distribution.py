import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.release.build_sandbox_distribution import distribution_files  # noqa: E402


def main() -> int:
    core = {
        path.relative_to(ROOT).as_posix()
        for path in distribution_files(ROOT, "core")
    }
    knowledge = {
        path.relative_to(ROOT).as_posix()
        for path in distribution_files(ROOT, "knowledge")
    }
    assert ".env.example" in core
    assert ".env" not in core
    assert "main.py" in core
    assert "requests/mission_request.txt" in core
    assert "requests/guided_session_state.json" not in core
    assert all(not path.startswith("tasks/") for path in core)
    assert all("__pycache__" not in path for path in core | knowledge)
    assert "doc/document_manifest.yaml" in knowledge
    assert any(path.startswith("doc/indexes/") for path in knowledge)
    assert all(not path.startswith("doc/case_quarantine/") for path in knowledge)
    print("SANDBOX DISTRIBUTION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
