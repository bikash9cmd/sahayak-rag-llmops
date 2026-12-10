"""All settings in one place, read from environment variables.

Changing the model or a retrieval threshold is a config change, and config
changes go through the same pipeline and eval gate as code changes.
"""

import os
from dataclasses import dataclass, field


def _env(name: str, default: str) -> str:
    return os.getenv(name, default)


@dataclass(frozen=True)
class Settings:
    region: str = field(default_factory=lambda: _env("AWS_REGION", "ap-southeast-2"))
    chat_model_id: str = field(default_factory=lambda: _env("CHAT_MODEL_ID", "apac.amazon.nova-lite-v1:0"))
    embed_model_id: str = field(
        default_factory=lambda: _env("EMBED_MODEL_ID", "amazon.titan-embed-text-v2:0")
    )
    embed_dimensions: int = field(default_factory=lambda: int(_env("EMBED_DIMENSIONS", "512")))
    top_k: int = field(default_factory=lambda: int(_env("TOP_K", "3")))
    # Below this similarity the question is probably not covered by the documents,
    # so we refuse instead of letting the model guess. Tuned with the eval set.
    min_score: float = field(default_factory=lambda: float(_env("MIN_SCORE", "0.3")))
    guardrail_id: str = field(default_factory=lambda: _env("GUARDRAIL_ID", ""))
    guardrail_version: str = field(default_factory=lambda: _env("GUARDRAIL_VERSION", "DRAFT"))
