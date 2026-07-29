import json
from dataclasses import asdict, dataclass
from typing import Any, Protocol, Sequence

from openai import OpenAI

from spacecraft_design.integration.settings import (
    ModelSettings,
    get_model_settings,
    get_search_settings,
)


class JsonChatProvider(Protocol):
    provider_id: str
    model: str

    def complete_json(
        self,
        *,
        system_prompt: str,
        user_payload: dict[str, Any],
        instruction: str = "",
    ) -> dict[str, Any]:
        ...


class EmbeddingProvider(Protocol):
    provider_id: str
    model: str

    def embed(self, texts: str | Sequence[str]) -> list[list[float]]:
        ...


@dataclass(frozen=True)
class ProviderReadiness:
    provider_id: str
    model: str | None
    endpoint_configured: bool
    credential_configured: bool
    status: str


class OpenAICompatibleJsonChatProvider:
    provider_id = "openai_compatible"

    def __init__(self, settings: ModelSettings | None = None) -> None:
        self.settings = settings or get_model_settings()
        if self.settings.chat_provider != self.provider_id:
            raise ValueError(
                f"Unsupported chat provider: {self.settings.chat_provider}"
            )
        if not self.settings.chat_api_key:
            raise RuntimeError(
                "Missing MONI_API_KEY or OPENAI_API_KEY for the chat provider."
            )
        kwargs: dict[str, Any] = {"api_key": self.settings.chat_api_key}
        if self.settings.chat_base_url:
            kwargs["base_url"] = self.settings.chat_base_url
        self.client = OpenAI(**kwargs)
        self.model = self.settings.chat_model

    def complete_json(
        self,
        *,
        system_prompt: str,
        user_payload: dict[str, Any],
        instruction: str = "",
    ) -> dict[str, Any]:
        content = instruction
        if content:
            content += "\n"
        content += json.dumps(user_payload, ensure_ascii=False)
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": content},
            ],
        )
        payload = json.loads(response.choices[0].message.content or "{}")
        if not isinstance(payload, dict):
            raise ValueError("JSON chat provider returned a non-object payload")
        return payload


class OpenAICompatibleEmbeddingProvider:
    provider_id = "openai_compatible"

    def __init__(self, settings: ModelSettings | None = None) -> None:
        self.settings = settings or get_model_settings()
        if self.settings.embedding_provider != self.provider_id:
            raise ValueError(
                f"Unsupported embedding provider: {self.settings.embedding_provider}"
            )
        if not self.settings.embedding_api_key:
            raise RuntimeError(
                "Missing MONI_API_KEY or OPENAI_API_KEY for the embedding provider."
            )
        kwargs: dict[str, Any] = {"api_key": self.settings.embedding_api_key}
        if self.settings.embedding_base_url:
            kwargs["base_url"] = self.settings.embedding_base_url
        self.client = OpenAI(**kwargs)
        self.model = self.settings.embedding_model

    def embed(self, texts: str | Sequence[str]) -> list[list[float]]:
        response = self.client.embeddings.create(model=self.model, input=texts)
        return [item.embedding for item in response.data]


def build_json_chat_provider() -> JsonChatProvider:
    settings = get_model_settings()
    if settings.chat_provider == "openai_compatible":
        return OpenAICompatibleJsonChatProvider(settings)
    raise ValueError(f"Unsupported chat provider: {settings.chat_provider}")


def build_embedding_provider() -> EmbeddingProvider:
    settings = get_model_settings()
    if settings.embedding_provider == "openai_compatible":
        return OpenAICompatibleEmbeddingProvider(settings)
    raise ValueError(
        f"Unsupported embedding provider: {settings.embedding_provider}"
    )


def build_langchain_chat_model(*, temperature: float = 0.0) -> Any:
    from langchain_openai import ChatOpenAI

    settings = get_model_settings()
    if settings.chat_provider != "openai_compatible":
        raise ValueError(f"Unsupported chat provider: {settings.chat_provider}")
    kwargs: dict[str, Any] = {
        "model": settings.chat_model,
        "temperature": temperature,
    }
    if settings.chat_api_key:
        kwargs["api_key"] = settings.chat_api_key
    if settings.chat_base_url:
        kwargs["base_url"] = settings.chat_base_url
    return ChatOpenAI(**kwargs)


def provider_environment_report() -> dict[str, Any]:
    model = get_model_settings()
    search = get_search_settings()
    chat = ProviderReadiness(
        provider_id=model.chat_provider,
        model=model.chat_model,
        endpoint_configured=bool(model.chat_base_url),
        credential_configured=bool(model.chat_api_key),
        status=(
            "ready"
            if model.chat_provider == "openai_compatible" and model.chat_api_key
            else "credential_required"
            if model.chat_provider == "openai_compatible"
            else "unsupported_provider"
        ),
    )
    embedding = ProviderReadiness(
        provider_id=model.embedding_provider,
        model=model.embedding_model,
        endpoint_configured=bool(model.embedding_base_url),
        credential_configured=bool(model.embedding_api_key),
        status=(
            "ready"
            if model.embedding_provider == "openai_compatible"
            and model.embedding_api_key
            else "credential_required"
            if model.embedding_provider == "openai_compatible"
            else "unsupported_provider"
        ),
    )
    search_disabled = search.provider.lower() in {"", "disabled", "none"}
    search_status = (
        "disabled"
        if search_disabled
        else "ready"
        if search.api_key
        else "credential_required"
    )
    return {
        "status": (
            "ready"
            if chat.status == "ready" and embedding.status == "ready"
            else "configuration_required"
        ),
        "chat": asdict(chat),
        "embedding": asdict(embedding),
        "search": {
            "provider_id": search.provider,
            "endpoint_configured": bool(search.endpoint),
            "credential_configured": bool(search.api_key),
            "status": search_status,
        },
        "secrets_exposed": False,
    }
