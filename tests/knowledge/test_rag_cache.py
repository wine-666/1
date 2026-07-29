import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from rag.common import file_version, load_json_cached, load_jsonl_cached  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        json_path = root / "index.json"
        jsonl_path = root / "cards.jsonl"
        json_path.write_text('{"revision": 1}', encoding="utf-8")
        jsonl_path.write_text('{"id": "first"}\n', encoding="utf-8")

        first_json = load_json_cached(json_path, file_version(json_path))
        second_json = load_json_cached(json_path, file_version(json_path))
        first_cards = load_jsonl_cached(jsonl_path, file_version(jsonl_path))
        second_cards = load_jsonl_cached(jsonl_path, file_version(jsonl_path))
        if first_json is not second_json or first_cards is not second_cards:
            print("RAG CACHE TEST FAILED: unchanged files were reloaded")
            return 1

        json_path.write_text('{"revision": 200}', encoding="utf-8")
        jsonl_path.write_text(
            "\n".join(json.dumps({"id": value}) for value in ("first", "second"))
            + "\n",
            encoding="utf-8",
        )
        updated_json = load_json_cached(json_path, file_version(json_path))
        updated_cards = load_jsonl_cached(jsonl_path, file_version(jsonl_path))
        if updated_json["revision"] != 200 or len(updated_cards) != 2:
            print("RAG CACHE TEST FAILED: changed files did not invalidate cache")
            return 1

    print("RAG CACHE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
