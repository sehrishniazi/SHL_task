"""FastAPI application for the SHL Assessment Recommender."""

import json
import logging
import os
import time
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .catalog import format_catalog_for_prompt, get_catalog, load_catalog
from .curated import format_curated_for_prompt
from .llm import call_llm
from .prompts import build_system_prompt
from .retrieval import get_retriever

logger = logging.getLogger("shl_recommender")

# ── Startup state ──────────────────────────────────────────────────
_catalog_loaded = False
_system_prompt_base: Optional[str] = None
_startup_time: float = 0.0


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load catalog and build retriever index on startup."""
    global _catalog_loaded, _system_prompt_base, _startup_time
    _startup_time = time.time()
    logger.info("Loading SHL product catalog...")
    catalog = load_catalog()
    logger.info(f"Loaded {len(catalog)} catalog items")

    retriever = get_retriever()
    retriever.build_index(catalog)
    logger.info("Retriever index built")

    # Use curated catalog for the base system prompt (fits in 8K context)
    curated_text = format_curated_for_prompt()
    _system_prompt_base = build_system_prompt(curated_text)
    _catalog_loaded = True
    logger.info(f"System prompt ready ({len(_system_prompt_base)} chars)")
    yield


app = FastAPI(
    title="SHL Assessment Recommender",
    description="Conversational agent for recommending SHL assessments",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response models ──────────────────────────────────────


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]


class Recommendation(BaseModel):
    name: str
    url: str
    test_type: str


class ChatResponse(BaseModel):
    reply: str
    recommendations: list[Recommendation]
    end_of_conversation: bool


class HealthResponse(BaseModel):
    status: str


# ── Endpoints ──────────────────────────────────────────────────────


@app.get("/health", response_model=HealthResponse)
async def health():
    """Readiness check. Returns ok once catalog is loaded."""
    if not _catalog_loaded:
        elapsed = time.time() - _startup_time
        if elapsed > 120:
            raise HTTPException(status_code=503, detail="Catalog still loading")
        return HealthResponse(status="loading")
    return HealthResponse(status="ok")


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Stateless conversational endpoint.

    Accepts full conversation history, returns next reply + recommendations.
    """
    if not _catalog_loaded or _system_prompt_base is None:
        raise HTTPException(status_code=503, detail="Service not ready")

    # Validate message count (max 8 turns = 16 messages)
    if len(request.messages) > 16:
        raise HTTPException(
            status_code=400,
            detail="Conversation exceeds maximum turn limit (8 turns)",
        )

    # Ensure conversation starts with a user message
    if not request.messages or request.messages[0].role != "user":
        raise HTTPException(
            status_code=400,
            detail="Conversation must start with a user message",
        )

    # Build message list for the LLM
    messages = [{"role": m.role, "content": m.content} for m in request.messages]

    # Augment system prompt with retrieval context from the latest user message
    latest_user_msg = next(
        (m.content for m in reversed(request.messages) if m.role == "user"), ""
    )

    retriever = get_retriever()
    relevant_items = retriever.search(latest_user_msg, top_k=25)

    # Add relevant assessments to the system prompt context
    retrieval_context = format_catalog_for_prompt(relevant_items, max_items=25)
    augmented_prompt = _system_prompt_base + (
        f"\n\n## Additional Relevant Assessments for Current Query\n"
        f"{retrieval_context}\n\n"
        f"Use the exact names and URLs from above when recommending."
    )

    try:
        result = await call_llm(augmented_prompt, messages)
    except Exception as e:
        logger.error(f"LLM call failed: {e}")
        raise HTTPException(status_code=500, detail=f"LLM error: {str(e)}")

    return ChatResponse(
        reply=result["reply"],
        recommendations=result["recommendations"],
        end_of_conversation=result["end_of_conversation"],
    )
