import json
from typing import Any, Protocol

from openai import OpenAI

from spacecraft_design.workflow.architecture_space import ArchitectureSpace
from spacecraft_design.workflow.design_space import DesignSpace, get_path
from spacecraft_design.integration.settings import get_model_settings


class ProposalProvider(Protocol):
    name: str

    def propose_candidates(
        self,
        mission_config: dict[str, Any],
        design_space: DesignSpace,
        architecture_space: ArchitectureSpace,
    ) -> list[dict[str, Any]]:
        ...

    def propose_adjustments(
        self,
        mission_config: dict[str, Any],
        failed_rules: list[dict[str, Any]],
        design_space: DesignSpace,
    ) -> list[dict[str, Any]]:
        ...


class DeterministicProposalProvider:
    name = "deterministic"

    def propose_candidates(
        self,
        mission_config: dict[str, Any],
        design_space: DesignSpace,
        architecture_space: ArchitectureSpace,
    ) -> list[dict[str, Any]]:
        mass_patches = []
        for subsystem in ["structure", "power", "adcs", "telecom"]:
            path = f"budgets.mass.subsystems_kg.{subsystem}"
            mass_patches.append(
                {
                    "path": path,
                    "value": get_path(mission_config, path) * 0.97,
                    "rationale": "Create a concept-stage mass-reserve candidate.",
                    "confidence": 0.55,
                }
            )
        mass_architecture = architecture_space.baseline()
        mass_architecture["subsystems"]["structure"] = "monocoque_frame"
        mass_architecture["subsystems"]["power"] = "deployed_fixed_array"
        energy_architecture = architecture_space.baseline()
        energy_architecture["subsystems"]["cdh"] = "distributed_payload_processing"
        return [
            {
                "candidate_id": "mass_reserve",
                "rationale": "Reduce selected allocations to explore mass reserve.",
                "architecture": mass_architecture,
                "patches": mass_patches,
            },
            {
                "candidate_id": "energy_reserve",
                "rationale": "Increase generation and storage to explore energy reserve.",
                "architecture": energy_architecture,
                "patches": [
                    {
                        "path": "budgets.power.solar_array_power_w",
                        "value": mission_config["budgets"]["power"]["solar_array_power_w"] * 1.08,
                        "rationale": "Increase conceptual solar-array margin.",
                        "confidence": 0.60,
                    },
                    {
                        "path": "budgets.power.battery_capacity_wh",
                        "value": mission_config["budgets"]["power"]["battery_capacity_wh"] * 1.08,
                        "rationale": "Increase eclipse energy-storage margin.",
                        "confidence": 0.60,
                    },
                ],
            },
        ]

    def propose_adjustments(
        self,
        mission_config: dict[str, Any],
        failed_rules: list[dict[str, Any]],
        design_space: DesignSpace,
    ) -> list[dict[str, Any]]:
        return []


class OpenAIProposalProvider:
    name = "openai_compatible"

    def __init__(self) -> None:
        settings = get_model_settings()
        if not settings.chat_api_key:
            raise RuntimeError("Missing MONI_API_KEY or OPENAI_API_KEY for AI proposals.")
        kwargs: dict[str, Any] = {"api_key": settings.chat_api_key}
        if settings.chat_base_url:
            kwargs["base_url"] = settings.chat_base_url
        self.client = OpenAI(**kwargs)
        self.model = settings.chat_model

    def propose_candidates(
        self,
        mission_config: dict[str, Any],
        design_space: DesignSpace,
        architecture_space: ArchitectureSpace,
    ) -> list[dict[str, Any]]:
        payload = self._request(
            "Generate two distinct concept design candidates. Return JSON with a candidates array. "
            "Each candidate must contain candidate_id, rationale, architecture, and patches. "
            "Architecture must select exactly one allowed capability per required subsystem, include required interfaces and modes, "
            "and use only allowed mode transitions. Do not include vendors, products, models, or part numbers. "
            "Patches may use only listed design-variable paths.",
            {
                "mission": mission_config["mission"],
                "architecture_space": architecture_space.describe(),
                "design_variables": design_space.describe(mission_config),
            },
        )
        return payload.get("candidates", [])

    def propose_adjustments(
        self,
        mission_config: dict[str, Any],
        failed_rules: list[dict[str, Any]],
        design_space: DesignSpace,
    ) -> list[dict[str, Any]]:
        payload = self._request(
            "Propose the smallest changes that address the failed rules. Return JSON with a patches array. "
            "Every patch must contain path, numeric value, rationale, and confidence from 0 to 1. Use only listed paths.",
            {
                "failed_rules": failed_rules,
                "design_variables": design_space.describe(mission_config),
            },
        )
        return payload.get("patches", [])

    def _request(self, instruction: str, payload: dict[str, Any]) -> dict[str, Any]:
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a spacecraft concept design proposal agent. You do not approve designs. "
                        "You only propose bounded design-variable changes; deterministic tools and rules decide acceptance."
                    ),
                },
                {"role": "user", "content": instruction + "\n" + json.dumps(payload, ensure_ascii=False)},
            ],
        )
        return json.loads(response.choices[0].message.content or "{}")


def build_proposal_provider(mode: str) -> ProposalProvider:
    if mode == "deterministic":
        return DeterministicProposalProvider()
    if mode == "ai":
        return OpenAIProposalProvider()
    raise ValueError(f"Unknown proposal mode: {mode}")
