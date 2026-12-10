"""Thin wrappers around Amazon Bedrock.

Kept behind two small classes so tests can swap in fakes and the RAG logic
never imports boto3 directly.
"""

import json
from dataclasses import dataclass

import boto3

from sahayak.config import Settings


class TitanEmbedder:
    """Amazon Titan Text Embeddings V2: text -> normalised vector."""

    def __init__(self, settings: Settings, client=None):
        self.settings = settings
        self.client = client or boto3.client("bedrock-runtime", region_name=settings.region)

    def embed(self, text: str) -> list[float]:
        body = {"inputText": text, "dimensions": self.settings.embed_dimensions, "normalize": True}
        response = self.client.invoke_model(modelId=self.settings.embed_model_id, body=json.dumps(body))
        return json.loads(response["body"].read())["embedding"]


@dataclass
class LLMResult:
    text: str
    blocked: bool  # True when the Bedrock Guardrail intervened
    input_tokens: int
    output_tokens: int


class ClaudeChat:
    """Calls the chat model through the Bedrock Converse API, with an optional Guardrail.

    Only the user's question is wrapped in a `guardContent` block, so the guardrail
    checks the untrusted input (prompt attacks, PII) but not our own trusted
    context documents. That keeps guardrail cost and false positives down.
    """

    def __init__(self, settings: Settings, client=None):
        self.settings = settings
        self.client = client or boto3.client("bedrock-runtime", region_name=settings.region)

    def answer(self, system: str, context: str, question: str) -> LLMResult:
        guarded = bool(self.settings.guardrail_id)
        question_block = {"guardContent": {"text": {"text": question}}} if guarded else {"text": question}
        content = [{"text": context}, question_block]
        kwargs = {
            "modelId": self.settings.chat_model_id,
            "system": [{"text": system}],
            "messages": [{"role": "user", "content": content}],
            "inferenceConfig": {"maxTokens": 400, "temperature": 0},
        }
        if guarded:
            kwargs["guardrailConfig"] = {
                "guardrailIdentifier": self.settings.guardrail_id,
                "guardrailVersion": self.settings.guardrail_version,
            }
        response = self.client.converse(**kwargs)
        text = "".join(block.get("text", "") for block in response["output"]["message"]["content"])
        usage = response.get("usage", {})
        return LLMResult(
            text=text.strip(),
            blocked=response.get("stopReason") == "guardrail_intervened",
            input_tokens=usage.get("inputTokens", 0),
            output_tokens=usage.get("outputTokens", 0),
        )
