# TikTok Viral Trend Finder and Content Generator

An async FastAPI backend that finds TikTok trend ideas for a creator profile, analyzes them with an LLM, generates tailored TikTok content scripts, stores the results in SQLite, and writes both raw and clean Markdown reports.

## Features

- Submit creator profiles through a REST API.
- Run long trend-generation jobs in the background with Celery and Redis.
- Search trend context with Tavily.
- Analyze trends and generate scripts through an OpenRouter-compatible chat completion API.
- Store requests, trends, and generated content with SQLModel.
- Generate paired Markdown reports:
  - Raw report with rich Markdown formatting.
  - Clean report for direct reading, without code fences, inline backticks, blockquotes, tables, HTML tags, or hashtag tokens.
- Browse the API with Scalar docs at `/docs`.

## Tech Stack

- Python 3.12+
- FastAPI
- Celery
- Redis
- SQLite
- SQLModel
- Alembic
- Tavily
- OpenAI SDK with OpenRouter-compatible configuration
- Scalar FastAPI
- uv

## Project Structure

```text
app/
  api/
    routes.py              # API endpoints
  core/
    settings.py            # Environment-based settings
  models/
    database.py            # SQLModel database tables
    engine.py              # Database engine and sessions
    schemas.py             # Request and response schemas
  prompt/
    prompts.py             # LLM prompt templates
  services/
    llm_service.py         # LLM calls and JSON parsing
    markdown_service.py    # Raw and clean Markdown report generation
    tavily_service.py      # Tavily trend search
  tasks/
    trend_tasks.py         # Celery trend generation pipeline
  main.py                  # FastAPI app
  worker.py                # Celery app
alembic/                   # Database migration files
outputs/markdown/
  raw/                     # Rich Markdown reports
  clean/                   # Human-readable clean reports
scripts/
  smoke_markdown.py        # Markdown report smoke test
```

## Requirements

- Python 3.12 or newer
- uv
- Redis server
- Tavily API key
- OpenRouter API key, or another OpenAI-compatible provider configured through the OpenAI SDK settings

## Environment Variables

Create a `.env` file from the example:

```bash
cp .env.example .env
```

Required values:

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
MODEL=your_model_here
TAVILY_API_KEY=your_tavily_api_key_here
REDIS_URL=redis://localhost:6379/0
DATABASE_URL=sqlite:///./tiktok_trends.db
MARKDOWN_OUTPUT_RAW_DIR=outputs/markdown/raw
MARKDOWN_OUTPUT_CLEAN_DIR=outputs/markdown/clean
```

`OPENAI_API_KEY` and `OPENAI_BASE_URL` are also present in `.env.example`, but the current LLM service uses the OpenRouter settings.

## Installation

Install dependencies:

```bash
uv sync
```

If you only need to run commands without explicitly syncing first, `uv run ...` will also create and use the project environment.

## Database Setup

Apply the existing Alembic migration:

```bash
make migrate
```

The FastAPI app also creates database tables on startup through SQLModel metadata. Alembic is still the recommended path when you want migration-controlled schema changes.

## Running the Application

Start Redis first. For example:

```bash
redis-server
```

Start the API server:

```bash
make dev
```

Start the Celery worker in another terminal:

```bash
make worker
```

Optional Celery monitoring:

```bash
make flowers
```

After the API starts, open:

- API root: `http://localhost:8000/`
- Health check: `http://localhost:8000/health`
- API docs: `http://localhost:8000/docs`

## API Usage

Submit a trend and content generation request:

```bash
curl -X POST http://localhost:8000/api/v1/generate \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Acme Creator",
    "niche": "productivity",
    "target_audience": "young professionals",
    "goal": "grow TikTok followers",
    "tone": "friendly and practical",
    "language": "English",
    "region": "United States",
    "duration": "30 seconds"
  }'
```

The response includes a `request_id` and a `check_status_url`.

Check status and retrieve results:

```bash
curl http://localhost:8000/api/v1/status/<request_id>
```

List all submitted requests:

```bash
curl http://localhost:8000/api/v1/requests
```

## Processing Flow

1. `POST /api/v1/generate` stores the creator profile as a pending `ContentRequest`.
2. The API queues `process_tiktok_request` as a Celery task.
3. The worker marks the request as `processing`.
4. Tavily searches for TikTok trend context using the submitted niche and region.
5. The LLM analyzes search results and returns 3 to 5 relevant trends.
6. Trends are stored in the database.
7. The LLM generates hooks, scripts, shot lists, captions, and hashtags.
8. Generated content is stored in the database.
9. Markdown reports are written to `outputs/markdown/raw` and `outputs/markdown/clean`.
10. The request status becomes `done`, and the clean report path is saved on the request.

If processing fails, the task updates the request status to `failed`.

## Markdown Reports

Each completed request writes two reports with the same filename:

- `outputs/markdown/raw/<filename>.md`
- `outputs/markdown/clean/<filename>.md`

The raw report keeps richer formatting such as tables, blockquotes, code fences, and hashtag lines. The clean report is generated from the same source data and is designed for easier reading or submission, with technical Markdown decorations removed.

## Validation

Run Python compilation checks:

```bash
uv run python -m py_compile app/main.py app/api/routes.py app/tasks/trend_tasks.py app/services/llm_service.py app/services/tavily_service.py app/services/markdown_service.py
```

Run the Markdown smoke test:

```bash
uv run python -m scripts.smoke_markdown
```

The smoke test writes a sample raw/clean report pair and verifies that the clean report does not contain forbidden Markdown decorations.

## Makefile Commands

```bash
make dev       # Start FastAPI with reload
make migrate   # Apply Alembic migrations
make init-db   # Create a new autogenerated Alembic revision
make worker    # Start Celery worker
make flowers   # Start Flower on port 5555
```

## Notes

- `settings.py` reads configuration from `.env` with case-insensitive environment names.
- The default database is `sqlite:///./tiktok_trends.db`.
- The current Tavily search queries include `2025` in the search phrase. Update `app/services/tavily_service.py` if you want year-specific behavior to follow the current year automatically.
- The current LLM service expects the model response to be valid JSON arrays. Invalid JSON from the model will raise during processing and mark the request as failed.
