"""Builds the model client every agent shares, pointed at a local Ollama server.

Everything runs against Ollama so the whole pipeline is free to run and
doesn't depend on an external API key — see README.md for how to install
Ollama and pull a model tag.
"""

from __future__ import annotations

from .config import Settings

# Model info Ollama doesn't ship metadata for on its own; AutoGen needs this
# to know the model can follow a system prompt and doesn't support vision
# or native tool-calling (we don't rely on tool-calling anywhere — every
# agent just reads and writes plain text/markdown).
_DEFAULT_MODEL_INFO = {
    "vision": False,
    "function_calling": False,
    "json_output": False,
    "family": "unknown",
    "structured_output": False,
}


def build_model_client(settings: Settings):
    """Returns an autogen_ext OllamaChatCompletionClient configured from settings.yaml."""
    from autogen_ext.models.ollama import OllamaChatCompletionClient

    return OllamaChatCompletionClient(
        model=settings.model_name,
        host=settings.ollama_host,
        # Ollama defaults new requests to a 2048-token context window
        # regardless of what the model itself supports — without num_ctx
        # here, a real requirements document gets silently truncated.
        options={"temperature": settings.temperature, "num_ctx": settings.context_window_tokens},
        model_info=_DEFAULT_MODEL_INFO,
    )
