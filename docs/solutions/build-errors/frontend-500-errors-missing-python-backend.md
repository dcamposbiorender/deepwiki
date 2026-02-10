---
title: "Frontend 500 errors on startup - Python backend not running"
category: build-errors
tags: [startup, frontend, backend, fastapi, next.js, proxy, 500-error]
module: api
severity: high
symptoms:
  - "HTTP error! status: 500 on /api/lang/config"
  - "Failed to fetch projects on /api/wiki/projects"
  - "HTTP error! status: 500 on /api/auth/status"
  - "Frontend loads but shows error overlay"
root_cause: "Next.js frontend proxies API calls to Python backend which is not running"
date_documented: 2026-02-10
---

# Frontend 500 Errors on Startup - Python Backend Not Running

## Symptom

After running `npm run dev`, the frontend loads at http://localhost:3000 but immediately shows error overlays:

```
Error: HTTP error! status: 500
    at LanguageProvider.useEffect.getSupportedLanguages
    → fetch('/api/lang/config')

Error: Failed to fetch projects: Internal Server Error
    → fetch('/api/wiki/projects')

Error: HTTP error! status: 500
    at fetch('/api/auth/status')
```

## Root Cause

DeepWiki is a **dual-service application**. The Next.js frontend proxies specific API routes to a Python FastAPI backend via `next.config.ts` rewrites:

```typescript
// next.config.ts
const TARGET_SERVER_BASE_URL = process.env.SERVER_BASE_URL || 'http://localhost:8001';

async rewrites() {
  return [
    { source: '/api/auth/status', destination: `${TARGET_SERVER_BASE_URL}/auth/status` },
    { source: '/api/lang/config', destination: `${TARGET_SERVER_BASE_URL}/lang/config` },
    { source: '/api/wiki_cache/:path*', destination: `${TARGET_SERVER_BASE_URL}/api/wiki_cache/:path*` },
    // ... more routes
  ];
}
```

Starting only the frontend (`npm run dev`) without the backend causes all proxied requests to fail with 500.

## Solution

### 1. Create Python virtual environment (first time only)

```bash
cd /Users/david.campos/VibeCode/Vercel/projects/wiki
python3 -m venv venv
```

### 2. Install Python dependencies

```bash
./venv/bin/pip3 install fastapi "uvicorn[standard]" pydantic google-generativeai \
  tiktoken adalflow numpy faiss-cpu langid requests jinja2 python-dotenv \
  openai ollama aiohttp boto3 websockets azure-identity azure-core
```

### 3. Set up environment variables

```bash
# Symlink to shared env (has ANTHROPIC_API_KEY)
ln -sf ../../.env.shared .env
```

### 4. Start both services

**Terminal 1 - Backend (port 8001):**
```bash
cd /Users/david.campos/VibeCode/Vercel/projects/wiki
./venv/bin/python3 -m api.main
```

**Terminal 2 - Frontend (port 3000):**
```bash
cd /Users/david.campos/VibeCode/Vercel/projects/wiki
npm run dev
```

### 5. Verify

```bash
curl -s http://localhost:8001/lang/config  # Should return JSON with languages
curl -s http://localhost:8001/auth/status   # Should return {"auth_required": false}
```

## Environment Variables

| Variable | Required | Notes |
|----------|----------|-------|
| `ANTHROPIC_API_KEY` | Yes (default provider) | In `.env.shared` |
| `GOOGLE_API_KEY` | No | Warns but non-fatal |
| `OPENAI_API_KEY` | No | Warns but non-fatal |
| `DEEPWIKI_EMBEDDER_TYPE` | No | Defaults to `openai`; set to `ollama` for local embeddings |

## Prevention

- Always start the Python backend before or alongside the frontend
- Add a CLAUDE.md with startup instructions (done)
- Consider adding a `start-all.sh` script
