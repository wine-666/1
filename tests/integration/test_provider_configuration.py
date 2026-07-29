import json
import os
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.maintenance.sandbox_environment import initialize_sandbox  # noqa: E402
from spacecraft_design.integration.providers import (  # noqa: E402
    OpenAICompatibleEmbeddingProvider,
    OpenAICompatibleJsonChatProvider,
    provider_environment_report,
)
from spacecraft_design.integration.settings import get_model_settings  # noqa: E402


def main() -> int:
    names = {
        "CHAT_PROVIDER": "openai_compatible",
        "EMBEDDING_PROVIDER": "openai_compatible",
        "OPENAI_API_KEY": "provider-test-secret",
        "MONI_API_KEY": "",
        "OPENAI_BASE_URL": "https://provider.invalid/v1",
        "OPENAI_MODEL": "test-chat-model",
        "OPENAI_EMBEDDING_MODEL": "test-embedding-model",
        "SEARCH_PROVIDER": "disabled",
    }
    previous = {name: os.environ.get(name) for name in names}
    try:
        os.environ.update(names)
        settings = get_model_settings()
        assert settings.chat_provider == "openai_compatible"
        assert settings.embedding_provider == "openai_compatible"
        chat = OpenAICompatibleJsonChatProvider(settings)
        embedding = OpenAICompatibleEmbeddingProvider(settings)
        assert chat.model == "test-chat-model"
        assert embedding.model == "test-embedding-model"
        report = provider_environment_report()
        assert report["chat"]["status"] == "ready"
        assert report["embedding"]["status"] == "ready"
        assert report["search"]["status"] == "disabled"
        assert report["secrets_exposed"] is False
        assert "provider-test-secret" not in str(report)
    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value

    with tempfile.TemporaryDirectory() as directory:
        project = Path(directory)
        (project / ".env.example").write_text(
            "OPENAI_API_KEY=your_key_here\n",
            encoding="utf-8",
        )
        first = initialize_sandbox(project)
        assert len(first["created"]) == 3
        environment = project / ".env"
        request = project / "requests" / "mission_request.txt"
        decision = project / "requests" / "design_decision.json"
        environment.write_text("LOCAL_SECRET=preserve\n", encoding="utf-8")
        request.write_text("Preserve this request.\n", encoding="utf-8")
        decision.write_text('{"design_loop_candidate": "baseline"}\n', encoding="utf-8")
        second = initialize_sandbox(project)
        assert second["created"] == []
        assert len(second["preserved"]) == 3
        assert environment.read_text(encoding="utf-8") == "LOCAL_SECRET=preserve\n"
        assert request.read_text(encoding="utf-8") == "Preserve this request.\n"
        assert json.loads(decision.read_text(encoding="utf-8"))[
            "design_loop_candidate"
        ] == "baseline"

    print("PROVIDER CONFIGURATION TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
