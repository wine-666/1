import argparse
import json
import sys
from pathlib import Path
from typing import Sequence


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.design_review import (  # noqa: E402
    DesignReviewAgent,
    write_design_review,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run an advisory LLM review against an existing design state."
    )
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--output-root", type=Path)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    state_path = args.state.resolve()
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if not isinstance(state, dict):
        raise ValueError("Design state must contain a JSON object")
    output_root = args.output_root.resolve() if args.output_root else state_path.parents[2]
    review = DesignReviewAgent().evaluate(state)
    paths = write_design_review(review, output_root)
    print(
        json.dumps(
            {
                "status": review["status"],
                "supported_finding_count": len(review.get("supported_findings", [])),
                "unsupported_finding_count": len(
                    review.get("unsupported_findings", [])
                ),
                "paths": paths,
            },
            indent=2,
        )
    )
    return 0 if review["status"] != "unavailable" else 2


if __name__ == "__main__":
    raise SystemExit(main())
