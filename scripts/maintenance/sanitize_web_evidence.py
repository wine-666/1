import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE_ROOT = (
    ROOT
    / "tasks"
    / "large_earth_observation_stage_test"
    / "inputs"
    / "evidence"
)


def clean(value: Any) -> Any:
    if isinstance(value, str):
        return value.replace("\ufffd", "")
    if isinstance(value, list):
        return [clean(item) for item in value]
    if isinstance(value, dict):
        return {key: clean(item) for key, item in value.items()}
    return value


def main() -> int:
    changed = []
    for path in sorted(EVIDENCE_ROOT.glob("*web_search_evidence.json")):
        content = json.loads(path.read_text(encoding="utf-8"))
        cleaned = clean(content)
        if cleaned != content:
            path.write_text(
                json.dumps(cleaned, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            changed.append(str(path))
    print(json.dumps({"changed": changed}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
