"""LLM integration for generating conversational responses.

Supports Groq API (OpenAI-compatible) with free models like LLaMA 3 and Mixtral.
"""

import json
import os
from typing import Optional

import httpx


# Groq API (OpenAI-compatible)
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "llama-3.3-70b-versatile"

# Also support OpenAI as fallback
OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"


def _get_api_key() -> str:
    """Get API key from environment (GROQ_API_KEY or OPENAI_API_KEY)."""
    key = os.environ.get("GROQ_API_KEY", "") or os.environ.get("OPENAI_API_KEY", "")
    if not key:
        raise ValueError(
            "GROQ_API_KEY (or OPENAI_API_KEY) environment variable is required. "
            "Get a free key at https://console.groq.com"
        )
    return key


def _get_api_url() -> str:
    if os.environ.get("GROQ_API_KEY"):
        return GROQ_API_URL
    return OPENAI_API_URL


def _get_model() -> str:
    return os.environ.get("LLM_MODEL", DEFAULT_MODEL)


def _parse_llm_response(raw: str) -> dict:
    """Extract and validate the JSON response from the LLM.

    Handles cases where the LLM wraps JSON in markdown code fences.
    """
    text = raw.strip()

    # Strip markdown code fences if present
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first line (```json or ```) and last line (```)
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON object in the text
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            data = json.loads(text[start:end])
        else:
            raise ValueError(f"Could not parse LLM response as JSON: {text[:200]}")

    # Validate required fields
    if "reply" not in data:
        raise ValueError("LLM response missing 'reply' field")

    # Ensure recommendations is a list
    if "recommendations" not in data:
        data["recommendations"] = []
    if not isinstance(data["recommendations"], list):
        data["recommendations"] = []

    # Ensure end_of_conversation is a boolean
    if "end_of_conversation" not in data:
        data["end_of_conversation"] = False

    # Validate recommendation structure
    validated_recs = []
    for rec in data["recommendations"]:
        if isinstance(rec, dict) and "name" in rec and "url" in rec and "test_type" in rec:
            validated_recs.append({
                "name": rec["name"],
                "url": rec["url"],
                "test_type": rec["test_type"],
            })
    data["recommendations"] = validated_recs[:10]  # Cap at 10

    return data


async def call_llm(
    system_prompt: str,
    messages: list[dict],
    temperature: float = 0.3,
    max_tokens: int = 1500,
) -> dict:
    """Call the LLM API and return a parsed response dict.

    Uses Groq API by default (free, fast). Falls back to OpenAI if GROQ_API_KEY
    is not set but OPENAI_API_KEY is.

    Args:
        system_prompt: The system message with catalog context.
        messages: Full conversation history (user and assistant messages).
        temperature: Lower = more deterministic (good for factual recommendations).
        max_tokens: Max tokens in the response.

    Returns:
        Dict with 'reply', 'recommendations', and 'end_of_conversation'.
    """
    api_key = _get_api_key()
    model = _get_model()
    api_url = _get_api_url()

    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system_prompt}] + messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    # Groq doesn't support response_format for all models, so we rely on
    # prompt instructions for JSON output. Add response_format only for
    # models that support it (e.g., OpenAI models).
    if api_url == OPENAI_API_URL:
        payload["response_format"] = {"type": "json_object"}

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(api_url, json=payload, headers=headers)
        response.raise_for_status()

    data = response.json()
    raw_content = data["choices"][0]["message"]["content"]

    return _parse_llm_response(raw_content)
