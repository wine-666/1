import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.document_rendering import (  # noqa: E402
    render_html_to_pdf,
)


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        result = render_html_to_pdf(
            html="<html><body><h1>Review</h1></body></html>",
            output_path=root / "docs" / "review.pdf",
            work_root=root / "qa",
            libreoffice_path=root / "missing-soffice.exe",
        )
        if result["status"] == "completed":
            assert Path(result["path"]).is_file()
            assert Path(result["path"]).read_bytes().startswith(b"%PDF")
        else:
            assert result["status"] in {"unavailable", "failed"}
            assert result["path"] is None
        assert not (root / "qa" / "libreoffice_pdf").exists()

    print("DOCUMENT RENDERING TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
