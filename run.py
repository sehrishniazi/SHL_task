"""Entry point for running the SHL Assessment Recommender server."""

import os
import sys

from dotenv import load_dotenv

# Load .env file if present
load_dotenv()

# Ensure API key is set
if not os.environ.get("GROQ_API_KEY") and not os.environ.get("OPENAI_API_KEY"):
    print("WARNING: No LLM API key found.")
    print("Set GROQ_API_KEY (free at https://console.groq.com) or OPENAI_API_KEY.")
    print("Example: set GROQ_API_KEY=gsk_...")

if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "0.0.0.0")

    print(f"Starting SHL Assessment Recommender on {host}:{port}")
    print(f"LLM: {os.environ.get('LLM_MODEL', 'llama-3.3-70b-versatile')} via Groq")
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info",
    )
