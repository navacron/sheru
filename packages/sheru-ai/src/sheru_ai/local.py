"""Defaults for model servers running on your own machine."""

from .types import ModelProfile

LOCAL_SERVERS = {
    "ollama": "http://localhost:11434/v1",
    "lmstudio": "http://localhost:1234/v1",
    "mlx": "http://localhost:8080/v1",
    "llama": "http://localhost:8000/v1",  # llama-server and vLLM
}


def normalize_base_url(url: str) -> str:
    """Accept a full endpoint URL too: the client adds /chat/completions itself."""
    url = url.rstrip("/")
    for suffix in ("/chat/completions", "/completions", "/models"):
        if url.endswith(suffix):
            return url.removesuffix(suffix)
    return url


def local_profile(model_id: str, *, context_window: int = 32_768) -> ModelProfile:
    """Cautious assumptions for a local model we know nothing about."""
    return ModelProfile(
        id=model_id,
        context_window=context_window,
        max_output_tokens=4_096,
        max_parallel_requests=1,
    )
