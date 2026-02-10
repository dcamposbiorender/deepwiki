# DeepWiki (Open)

AI-powered wiki generator that creates interactive documentation for code repositories.

## Architecture

**Dual-service application:**
- **Frontend**: Next.js 15.3.1 (port 3000) — UI, markdown rendering, mermaid diagrams
- **Backend**: Python FastAPI (port 8001) — AI providers, RAG pipeline, WebSocket streaming

The frontend proxies API routes to the backend via `next.config.ts` rewrites. **Both must be running.**

## Startup

### Prerequisites (first time)

```bash
# 1. Create Python venv and install deps
python3 -m venv venv
./venv/bin/pip3 install fastapi "uvicorn[standard]" pydantic google-generativeai \
  tiktoken adalflow numpy faiss-cpu langid requests jinja2 python-dotenv \
  openai ollama aiohttp boto3 websockets azure-identity azure-core

# 2. Create .env from template and add your API keys
cp .env.example .env
# Then edit .env and add at least ONE of:
#   ANTHROPIC_API_KEY  (required if using default Anthropic provider)
#   GOOGLE_API_KEY     (required if using Google/Gemini provider)
#   OPENAI_API_KEY     (required if using OpenAI provider or OpenAI embeddings)

# 3. Node deps (if node_modules missing)
npm install
```

### API Keys

You **must** provide at least one API key in `.env`. Which key depends on your chosen provider:

| Provider | Key Required | How to Get |
|----------|-------------|------------|
| Anthropic (default) | `ANTHROPIC_API_KEY` | https://console.anthropic.com/settings/keys |
| Google Gemini | `GOOGLE_API_KEY` | https://aistudio.google.com/apikey |
| OpenAI | `OPENAI_API_KEY` | https://platform.openai.com/api-keys |

The default provider is **Anthropic** (set in `api/config/generator.json`). To change it, edit the `"default_provider"` field.

For **embeddings**, the default is OpenAI (`text-embedding-3-small`). If you don't have an OpenAI key, set `DEEPWIKI_EMBEDDER_TYPE=ollama` in `.env` and run Ollama locally with `nomic-embed-text`.

### Start (two terminals)

```bash
# Terminal 1 — Backend
./venv/bin/python3 -m api.main

# Terminal 2 — Frontend
npm run dev
```

### Verify

```bash
curl -s http://localhost:8001/auth/status    # {"auth_required": false}
curl -s http://localhost:8001/lang/config    # languages JSON
open http://localhost:3000
```

## Environment Variables

| Variable | Required | Default | Notes |
|----------|----------|---------|-------|
| `ANTHROPIC_API_KEY` | See above | — | For Anthropic/Claude provider |
| `GOOGLE_API_KEY` | See above | — | For Google/Gemini provider |
| `OPENAI_API_KEY` | See above | — | For OpenAI provider & default embeddings |
| `DEEPWIKI_EMBEDDER_TYPE` | No | `openai` | `openai`, `ollama`, `google`, `bedrock` |
| `OLLAMA_HOST` | No | `http://localhost:11434` | If using Ollama embedder |
| `DEEPWIKI_AUTH_MODE` | No | `False` | Enable auth gate |
| `PORT` | No | `8001` | Backend port |
| `SERVER_BASE_URL` | No | `http://localhost:8001` | Frontend→backend URL |

## Configuration Files

All in `api/config/`:

| File | Purpose |
|------|---------|
| `generator.json` | AI providers and models (default: Anthropic Claude) |
| `embedder.json` | Embedding model config (OpenAI, Ollama, Google, Bedrock) |
| `repo.json` | File/directory exclusion filters, max repo size |
| `lang.json` | Supported UI languages |

## Key Files

| File | Purpose |
|------|---------|
| `next.config.ts` | API rewrites (frontend→backend proxy) |
| `api/main.py` | Backend entry point (uvicorn) |
| `api/api.py` | REST endpoints |
| `api/websocket_wiki.py` | WebSocket for streaming wiki generation |
| `api/rag.py` | RAG pipeline for Ask/DeepResearch |
| `api/data_pipeline.py` | Repo cloning, code processing, embedding |
| `api/config.py` | Config loader, env vars, provider setup |

## Data Storage

Everything persists in `~/.adalflow/`:
- `repos/` — Cloned repositories
- `databases/` — FAISS indexes and embeddings
- `wikicache/` — Generated wiki cache (JSON)

## API Endpoints (Backend :8001)

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/auth/status` | GET | Check if auth is required |
| `/lang/config` | GET | Language configuration |
| `/models/config` | GET | Available providers/models |
| `/api/wiki_cache` | GET | List cached wikis |
| `/export/wiki` | POST | Export wiki (MD, JSON, HTML) |
| `/chat` | WebSocket | Streaming RAG Q&A |
| `/ws/generate_wiki` | WebSocket | Streaming wiki generation |

## Gotchas

- **Must start backend first** — frontend proxied routes return 500 without it
- `GOOGLE_API_KEY` / `OPENAI_API_KEY` missing warnings are non-fatal if using Anthropic
- Ollama embeddings require `ollama serve` and `ollama pull nomic-embed-text`
- Wiki generation uses WebSockets, not REST — check browser console for WS errors
- Docker available (`docker-compose up`) if you want single-command startup
