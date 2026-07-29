import argparse
import json
import sys
from pathlib import Path
from typing import Sequence


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.integration.sandbox_setup import (  # noqa: E402
    initialize_sandbox as _initialize_sandbox,
    validate_sandbox as _validate_sandbox,
)


def initialize_sandbox(project_root: Path = ROOT) -> dict[str, object]:
    return _initialize_sandbox(project_root)


def validate_sandbox(project_root: Path = ROOT) -> dict[str, object]:
    return _validate_sandbox(project_root)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Initialize or validate the user-facing spacecraft sandbox."
    )
    parser.add_argument("action", choices=("init", "validate"))
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    result = initialize_sandbox() if args.action == "init" else validate_sandbox()
    print(json.dumps(result, indent=2))
    return 0 if result["status"] in {"initialized", "ready"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
