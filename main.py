import sys

from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

from spacecraft_design.agents.multi_agent import run_mission_design
from spacecraft_design.workflow.user_mission_design import compile_and_run_mission
from spacecraft_design.integration.settings import get_model_settings


@tool
def run_multi_agent_mission_design(mission_profile: str = "lunar_orbiter") -> str:
    """Run a configured spacecraft mission profile through the multi-agent workflow."""
    return run_mission_design(mission_profile)


@tool
def design_from_user_requirements(requirement_text: str) -> str:
    """Compile natural-language mission requirements and run the concept design workflow."""
    return str(compile_and_run_mission(requirement_text))


def build_llm() -> ChatOpenAI:
    """Build an OpenAI-compatible chat model client."""
    settings = get_model_settings()
    llm_kwargs = {
        "model": settings.chat_model,
        "temperature": 0,
    }
    if settings.chat_api_key:
        llm_kwargs["api_key"] = settings.chat_api_key
    if settings.chat_base_url:
        llm_kwargs["base_url"] = settings.chat_base_url
    return ChatOpenAI(**llm_kwargs)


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


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    test_input = (
        "Design a 6U lunar-orbit near-infrared imaging CubeSat with a "
        "180-day mission lifetime and a 100 km lunar polar orbit. Use the "
        "multi-agent workflow to define mission requirements, mass budget, "
        "power budget, telecom link budget, propulsion estimate, thermal "
        "check, ADCS check, structure CAD model, and consistency verification."
    )
    agent = build_agent()
    result = agent.invoke({"messages": [{"role": "user", "content": test_input}]})
    print(result["messages"][-1].content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
