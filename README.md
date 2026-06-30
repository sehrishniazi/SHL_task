# SHL Assessment Recommender

A conversational AI agent that guides hiring managers from a vague hiring intent to a grounded shortlist of SHL assessments through multi-turn dialogue.

## Features

- **Clarify** vague queries before recommending
- **Recommend** 1–10 assessments with catalog URLs
- **Refine** when constraints change mid-conversation
- **Compare** assessments when asked (e.g., "OPQ vs GSA")
- **Refuse** off-topic questions (salary, legal, etc.)

## Tech Stack

- **Backend:** FastAPI
- **LLM:** Groq API (LLaMA 3.3 70B Versatile, free tier)
- **Retrieval:** BM25 keyword search over 377 SHL catalog items
- **Catalog:** SHL Product Catalog (Individual Test Solutions)

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
cd YOUR_REPO_NAME
```

### 2. Create virtual environment

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get a free Groq API key

Sign up at [console.groq.com](https://console.groq.com) and create an API key.

### 5. Set environment variable

```powershell
# Windows PowerShell
$env:GROQ_API_KEY="gsk_your_key_here"

# macOS/Linux
export GROQ_API_KEY="gsk_your_key_here"
```

Or create a `.env` file:
```
GROQ_API_KEY=gsk_your_key_here
```

### 6. Run the server

```bash
python run.py
```

Server starts at `http://localhost:8000`

## API Endpoints

### `GET /health`

Readiness check.

```json
{"status": "ok"}
```

### `POST /chat`

Stateless conversational endpoint. Takes full conversation history, returns next reply + recommendations.

**Request:**
```json
{
  "messages": [
    {"role": "user", "content": "I need assessments for hiring a Java developer"},
    {"role": "assistant", "content": "To recommend the right assessments, I need a few details. What seniority level is the Java developer position? Junior, mid, or senior? What specific skills matter most for this role, such as Core Java, Spring, or other Java frameworks?"},
    {"role": "user", "content": "Senior level, 5+ years. Core Java, Spring, SQL, and AWS."}
  ]
}
```

**Response:**
```json
{
  "reply": "For a senior Java developer with 5+ years of experience, I recommend the following assessments: Core Java (Advanced Level) (New) to test their Core Java skills, Spring (New) to assess their knowledge of the Spring framework, SQL (New) to evaluate their SQL skills, and Amazon Web Services (AWS) Development (New) to gauge their understanding of AWS. Additionally, SHL Verify Interactive G+ can be used to assess their problem-solving and critical thinking abilities.",
  "recommendations": [
    {
      "name": "Core Java (Advanced Level) (New)",
      "url": "https://www.shl.com/products/product-catalog/view/core-java-advanced-level-new/",
      "test_type": "K"
    },
    {
      "name": "Spring (New)",
      "url": "https://www.shl.com/products/product-catalog/view/spring-new/",
      "test_type": "K"
    },
    {
      "name": "SQL (New)",
      "url": "https://www.shl.com/products/product-catalog/view/sql-new/",
      "test_type": "K"
    },
    {
      "name": "Amazon Web Services (AWS) Development (New)",
      "url": "https://www.shl.com/products/product-catalog/view/amazon-web-services-aws-development-new/",
      "test_type": "K"
    },
    {
      "name": "SHL Verify Interactive G+",
      "url": "https://www.shl.com/products/product-catalog/view/shl-verify-interactive-g/",
      "test_type": "A"
    }
  ],
  "end_of_conversation": false
}
```

**Test type codes:**
| Code | Type |
|------|------|
| K | Knowledge & Skills |
| P | Personality & Behavior |
| S | Simulations |
| A | Ability & Aptitude |
| C | Competencies |
| B | Biodata & Situational Judgment |
| D | Development & 360 |
| E | Assessment Exercises |

## Testing with Swagger

1. Open `http://localhost:8000/docs`
2. Click **POST /chat** → **Try it out**
3. For multi-turn: paste the full message history, appending new turns each time

## Project Structure

```
├── app/
│   ├── main.py          # FastAPI endpoints
│   ├── catalog.py       # Catalog loader + indexing
│   ├── curated.py       # Curated key assessments for prompt
│   ├── retrieval.py     # BM25 retrieval engine
│   ├── llm.py           # Groq API integration
│   └── prompts.py       # System prompt
├── catalog_data.json    # SHL catalog (377 items)
├── requirements.txt     # Dependencies
├── run.py               # Entry point
├── .env.example         # Env template
└── APPROACH.md          # Design document
```

## Deployment

### Render

1. Push to GitHub
2. Create new Web Service on [render.com](https://render.com)
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add env var: `GROQ_API_KEY`

### Railway

1. Push to GitHub
2. Deploy from GitHub on [railway.app](https://railway.app)
3. Add env var: `GROQ_API_KEY`
4. Enable Public Network

## License

MIT
