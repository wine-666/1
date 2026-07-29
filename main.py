import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from langchain.agents import create_agent
from langchain_core.tools import tool

from spacecraft_design.agents.multi_agent import run_mission_design
from spacecraft_design.workflow.user_mission_design import compile_and_run_mission
from spacecraft_design.integration.providers import build_langchain_chat_model


DEFAULT_AGENT_PROMPT = (
    "Design a 6U lunar-orbit near-infrared imaging CubeSat with a "
    "180-day mission lifetime and a 100 km lunar polar orbit. Use the "
    "multi-agent workflow to define mission requirements, mass budget, "
    "power budget, telecom link budget, propulsion estimate, thermal "
    "check, ADCS check, structure CAD model, and consistency verification."
)


@tool
def run_multi_agent_mission_design(mission_profile: str = "lunar_orbiter") -> str:
    """Run a configured spacecraft mission profile through the multi-agent workflow."""
    return run_mission_design(mission_profile)


@tool
def design_from_user_requirements(requirement_text: str) -> str:
    """Compile natural-language mission requirements and run the concept design workflow."""
    return str(compile_and_run_mission(requirement_text))


def build_llm():
    """Build an OpenAI-compatible chat model client."""
    return build_langchain_chat_model(temperature=0)


def build_agent():
    """Build the system engineering coordinator agent."""
    tools = [design_from_user_requirements, run_multi_agent_mission_design]
    return create_agent(
        model=build_llm(),
        tools=tools,
        system_prompt=(
            "You are the system engineering coordinator Agent for a configurable "
            "spacecraft design workflow. For a new user mission, call "
            "design_from_user_requirements. Use run_multi_agent_mission_design only "
            "when the user explicitly selects an existing profile. The mission, "
            "mass, power, telecom, orbit-propulsion, thermal, ADCS, structure "
            "CAD, and verification agents can work together. Base the final "
            "answer on the tool report. Do not invent mass, power, link, "
            "propulsion, thermal, ADCS, or STEP-file data."
        ),
    )


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run generic spacecraft design workflows."
    )
    subparsers = parser.add_subparsers(dest="command")

    profile_parser = subparsers.add_parser(
        "profile",
        help="Run a registered mission profile without an LLM coordinator.",
    )
    profile_parser.add_argument("mission_profile")
    profile_parser.add_argument("--incremental", action="store_true")

    requirements_parser = subparsers.add_parser(
        "requirements",
        help="Compile natural-language requirements and run the workflow.",
    )
    requirements_parser.add_argument("requirement_text", nargs="?")
    requirements_parser.add_argument("--request-file", type=Path)
    requirements_parser.add_argument("--decision-file", type=Path)
    requirements_parser.add_argument("--llm-review", action="store_true")
    requirements_parser.add_argument("--incremental", action="store_true")

    agent_parser = subparsers.add_parser(
        "agent",
        help="Use the configured LLM coordinator for a design request.",
    )
    agent_parser.add_argument("prompt", nargs="?", default=DEFAULT_AGENT_PROMPT)
    args = parser.parse_args(argv)
    setattr(args, "parser", parser)
    return args


def main(argv: Sequence[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    args = parse_args(argv)
    if args.command is None:
        args.parser.print_help()
        return 0
    if args.command == "profile":
        print(run_mission_design(args.mission_profile, incremental=args.incremental))
        return 0
    if args.command == "requirements":
        if args.requirement_text and args.request_file:
            args.parser.error(
                "Use either requirement_text or --request-file, not both."
            )
        requirement_text = args.requirement_text
        if args.request_file:
            requirement_text = args.request_file.read_text(encoding="utf-8").strip()
        if not requirement_text and sys.stdin.isatty():
            requirement_text = input("Mission requirements: ").strip()
        if not requirement_text:
            args.parser.error(
                "Provide requirement_text, --request-file, or interactive input."
            )
        design_decisions = None
        if args.decision_file:
            design_decisions = json.loads(
                args.decision_file.read_text(encoding="utf-8")
            )
            if not isinstance(design_decisions, dict):
                args.parser.error("--decision-file must contain a JSON object.")
        result = compile_and_run_mission(
            requirement_text,
            incremental=args.incremental,
            design_decisions=design_decisions,
            llm_review=args.llm_review,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
        return 0 if result.get("status") != "blocked" else 2
    agent = build_agent()
    result = agent.invoke({"messages": [{"role": "user", "content": args.prompt}]})
    print(result["messages"][-1].content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
