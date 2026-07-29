import os
import shutil
import subprocess
from pathlib import Path
from typing import Any


KNOWN_LIBREOFFICE_PATHS = (
    Path(r"F:\program\env\LibreOffice\app\program\soffice.exe"),
)


def find_libreoffice(explicit_path: str | Path | None = None) -> Path | None:
    candidates: list[Path] = []
    if explicit_path:
        candidates.append(Path(explicit_path))
    if os.getenv("LIBREOFFICE_PATH"):
        candidates.append(Path(os.environ["LIBREOFFICE_PATH"]))
    discovered = shutil.which("soffice") or shutil.which("libreoffice")
    if discovered:
        candidates.append(Path(discovered))
    candidates.extend(KNOWN_LIBREOFFICE_PATHS)
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    return None


def render_html_to_pdf(
    *,
    html: str,
    output_path: Path,
    work_root: Path,
    libreoffice_path: str | Path | None = None,
    timeout_seconds: int = 120,
) -> dict[str, Any]:
    executable = find_libreoffice(libreoffice_path)
    if executable is None:
        return {
            "status": "unavailable",
            "path": None,
            "backend": "libreoffice",
            "reason": "libreoffice_not_found",
        }

    render_root = work_root / "libreoffice_pdf"
    profile_root = render_root / "profile"
    source_path = render_root / f"{output_path.stem}.html"
    render_root.mkdir(parents=True, exist_ok=True)
    profile_root.mkdir(parents=True, exist_ok=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    source_path.write_text(html, encoding="utf-8")
    generated_path = output_path.parent / f"{source_path.stem}.pdf"
    command = [
        str(executable),
        "--headless",
        f"-env:UserInstallation={profile_root.resolve().as_uri()}",
        "--convert-to",
        "pdf:writer_pdf_Export",
        "--outdir",
        str(output_path.parent.resolve()),
        str(source_path.resolve()),
    ]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
        )
        if completed.returncode != 0 or not generated_path.is_file():
            return {
                "status": "failed",
                "path": None,
                "backend": "libreoffice",
                "reason": "conversion_failed",
                "return_code": completed.returncode,
                "diagnostic": (completed.stderr or completed.stdout).strip()[-1000:],
            }
        if generated_path.resolve() != output_path.resolve():
            generated_path.replace(output_path)
        return {
            "status": "completed",
            "path": str(output_path),
            "backend": "libreoffice",
            "reason": None,
        }
    except subprocess.TimeoutExpired:
        return {
            "status": "failed",
            "path": None,
            "backend": "libreoffice",
            "reason": "conversion_timeout",
        }
    except OSError as error:
        return {
            "status": "failed",
            "path": None,
            "backend": "libreoffice",
            "reason": "conversion_process_error",
            "diagnostic": str(error),
        }
    finally:
        shutil.rmtree(render_root, ignore_errors=True)
