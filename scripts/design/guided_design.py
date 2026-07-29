import argparse
import json
import sys
from pathlib import Path
from typing import Sequence


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.maintenance.sandbox_environment import validate_sandbox  # noqa: E402
from spacecraft_design.integration.sandbox_setup import read_user_text  # noqa: E402
from spacecraft_design.workflow.guided_session import GuidedDesignSession  # noqa: E402
from spacecraft_design.workflow.user_mission_design import (  # noqa: E402
    compile_and_run_mission,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run a recoverable two-pass spacecraft design session with explicit "
            "candidate confirmation and delivery acceptance."
        )
    )
    parser.add_argument(
        "--request-file",
        type=Path,
        default=ROOT / "requests" / "mission_request.txt",
    )
    parser.add_argument(
        "--decision-file",
        type=Path,
        default=ROOT / "requests" / "design_decision.json",
    )
    parser.add_argument(
        "--session-file",
        type=Path,
        default=ROOT / "requests" / "guided_session_state.json",
    )
    parser.add_argument("--llm-review", action="store_true")
    parser.add_argument(
        "--accept-defaults",
        action="store_true",
        help="Confirm deterministic recommendations without interactive prompts.",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume the saved session when its request hash still matches.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    args = parse_args(argv)
    preflight = validate_sandbox(ROOT)
    if preflight["status"] != "ready":
        print(json.dumps(preflight, ensure_ascii=False, indent=2))
        return 2
    request_path = args.request_file.resolve()
    if not request_path.is_file():
        raise FileNotFoundError(f"Mission request is missing: {request_path}")
    requirement_text = read_user_text(request_path).strip()
    if not requirement_text:
        raise ValueError("Mission request cannot be empty.")
    if not sys.stdin.isatty() and not args.accept_defaults:
        raise ValueError(
            "Non-interactive execution requires --accept-defaults."
        )
    session = GuidedDesignSession(
        execute_design=compile_and_run_mission,
        decision_path=args.decision_file.resolve(),
        session_path=args.session_file.resolve(),
    )
    receipt = session.run(
        requirement_text,
        llm_review=args.llm_review,
        accept_defaults=args.accept_defaults,
        resume=args.resume,
    )
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    if receipt["status"] in {
        "accepted",
        "accepted_with_advisory_review_unavailable",
    }:
        return 0
    return 2 if receipt["status"] == "blocked" else 3


if __name__ == "__main__":
    raise SystemExit(main())
