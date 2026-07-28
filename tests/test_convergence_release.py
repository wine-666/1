import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    completed = subprocess.run(
        [sys.executable, "scripts/release/generate_convergence_release.py"],
        cwd=ROOT,
        check=False,
    )
    assert completed.returncode == 0
    output_root = ROOT / "doc/framework/convergence_release_v0.47.0"
    audit = json.loads(
        (output_root / "reproducibility_audit.json").read_text(encoding="utf-8")
    )
    assert audit["status"] == "pass", audit["failed_checks"]
    assert len(audit["mission_artifacts"]) == 3
    assert all(item["state_sha256"] for item in audit["mission_artifacts"])
    assert all(item["report_sha256"] for item in audit["mission_artifacts"])
    assert all(item["cad_sha256"] for item in audit["mission_artifacts"])
    assert (output_root / "README.md").is_file()
    assert (output_root / "CHECKSUMS.sha256").is_file()
    print("CONVERGENCE RELEASE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
