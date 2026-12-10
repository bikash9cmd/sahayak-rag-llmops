"""Sahayak HTTP API (FastAPI on AWS Lambda via Mangum)."""

import json
import logging
import os
import time
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI
from mangum import Mangum
from pydantic import BaseModel, Field

from sahayak.config import Settings
from sahayak.rag import RagPipeline
from sahayak.retriever import Retriever

ROOT = Path(__file__).resolve().parent
INDEX_PATH = Path(os.getenv("INDEX_PATH", ROOT / "index.json"))
_BUILD_FILE = ROOT.parent / "BUILD_VERSION"
APP_VERSION = _BUILD_FILE.read_text().strip() if _BUILD_FILE.exists() else "dev"

logger = logging.getLogger("sahayak")
logger.setLevel(logging.INFO)

app = FastAPI(title="Sahayak", version=APP_VERSION)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@lru_cache(maxsize=1)
def get_pipeline() -> RagPipeline:
    """Built once per Lambda container and reused across requests (warm starts)."""
    from sahayak.bedrock import ClaudeChat, TitanEmbedder

    settings = Settings()
    return RagPipeline(
        retriever=Retriever.from_file(INDEX_PATH),
        embedder=TitanEmbedder(settings),
        llm=ClaudeChat(settings),
        top_k=settings.top_k,
        min_score=settings.min_score,
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/version")
def version() -> dict:
    return {"version": APP_VERSION, "env": os.getenv("APP_ENV", "local")}


@app.post("/ask")
def ask(body: Question) -> dict:
    started = time.perf_counter()
    answer = get_pipeline().ask(body.question)
    latency_ms = round((time.perf_counter() - started) * 1000)
    # One structured log line per question: searchable in CloudWatch Logs Insights
    # (status counts, token cost, latency) without logging the question text itself.
    logger.info(
        json.dumps(
            {
                "event": "ask",
                "status": answer.status,
                "sources": [s["id"] for s in answer.sources],
                "input_tokens": answer.input_tokens,
                "output_tokens": answer.output_tokens,
                "latency_ms": latency_ms,
            }
        )
    )
    return {**answer.to_dict(), "latency_ms": latency_ms}


handler = Mangum(app, lifespan="off")
