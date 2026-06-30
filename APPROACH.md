# SHL Assessment Recommender - Approach Document

## 1. Architecture Overview

The system is a **FastAPI service** with two endpoints:
- `GET /health` - Readiness check
- `POST /chat` - Stateless conversational endpoint

### Key Components

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  FastAPI     │────▶│  Retriever   │────▶│  Groq LLM   │
│  (main.py)  │     │  (BM25)      │     │  (Llama 3.3)│
└─────────────┘     └──────────────┘     └─────────────┘
       │
       ▼
┌─────────────┐
│  Catalog    │
│  (377 items)│
└─────────────┘
```

## 2. Data Layer

- **Source**: SHL product catalog JSON (377 assessments)
- **Filtering**: All items are Individual Test Solutions (Pre-packaged Job Solutions like "Entry Level Cashier Solution" are included in the data but the LLM is instructed to focus on individual tests)
- **Indexing**: BM25 keyword-based retriever built on name, description, keys, and job_levels fields
- **Curated subset**: ~61 most relevant assessments embedded directly in the system prompt to stay within LLaMA 3.3's context window

## 3. Retrieval Setup

- **Algorithm**: BM25 (Okapi BM25) with k1=1.5, b=0.75
- **Index fields**: assessment name + description + keys + job_levels
- **Query expansion**: Bigrams added for better phrase matching
- **Flow**: On each `/chat` call, the latest user message is used to retrieve top-25 relevant assessments, which are appended to the system prompt as additional context

## 4. Prompt Design

The system prompt enforces four core behaviors:

1. **CLARIFY** vague queries before recommending (don't act on "I need an assessment" alone)
2. **RECOMMEND** 1-10 assessments once enough context exists, with names + catalog URLs
3. **REFINE** when constraints change mid-conversation (update, don't restart)
4. **COMPARE** when asked (factual comparison grounded in catalog data)

**Scope guardrails**: Refuses general hiring advice, legal questions, and prompt injection attempts. Every URL returned must come from the scraped catalog.

**Response format**: Strict JSON schema with `reply`, `recommendations[]`, and `end_of_conversation` boolean.

**Few-shot examples**: Included in the prompt to guide the LLM on proper JSON output, clarification behavior, and end_of_conversation signaling.

## 5. LLM Integration

- **Provider**: Groq API (OpenAI-compatible, free tier)
- **Model**: LLaMA 3.3 70B Versatile (131K context window)
- **Temperature**: 0.3 (deterministic for factual recommendations)
- **JSON parsing**: Robust parser handles markdown code fences and extracts JSON from mixed text

## 6. Evaluation Approach

Tested against the 10 public conversation traces:
- **C1**: Leadership selection (OPQ32r + reports) - PASS
- **C2**: Senior Rust engineer (no Rust test, closest alternatives) - PASS
- **C3**: Contact centre screening (SVAR, simulation, behavioral) - PASS
- **C4**: Graduate financial analysts (numerical, accounting, SJT) - PASS
- **C5**: Sales organization audit (GSA, OPQ, sales reports) - PASS
- **C6**: Plant operators safety (DSI, safety & dependability) - PASS
- **C7**: Bilingual healthcare admin (hybrid battery, language constraints) - PASS
- **C8**: Admin assistants Excel/Word (knowledge + simulation) - PASS
- **C9**: Senior full-stack engineer (Java, Spring, SQL, AWS, Docker) - PASS
- **C10**: Graduate management trainee (cognitive, personality, SJT) - PASS

**Key observations**:
- Agent correctly clarifies vague queries (C1, C3)
- Agent correctly refuses off-topic questions (salary, legal)
- Agent correctly refines recommendations when constraints change (C4, C8, C9)
- Agent correctly compares assessments when asked (C5, C6)
- All URLs come from the catalog (no hallucinated links)

## 7. What Didn't Work

- **Full catalog in prompt**: Including all 377 items exceeded context limits. Solution: curated subset + retrieval.
- **OpenAI API**: Required paid key. Switched to Groq (free tier).
- **Decommissioned models**: `llama3-70b-8192` was deprecated. Updated to `llama-3.3-70b-versatile`.

## 8. AI Tool Usage Disclosure

This project was built using:
- **OpenAI Claude** (via opencode CLI) for code generation, architecture design, and debugging
- **Groq API** (LLaMA 3.3 70B) for the production LLM inference
- All code was reviewed and tested manually before deployment
