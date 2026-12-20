# NOVA AI — Global AI Operating System
Phase 1: AI Core Foundation (starter scaffold)

## What is included
- Flask application factory and versioned API blueprint
- Provider-neutral OpenAI-compatible model gateway
- Agent registry and task orchestration foundation
- Health endpoint and configuration validation
- Unit tests with mocked model responses
- Render/Gunicorn deployment files

## Android-friendly setup
1. Create a GitHub repository named `nova-ai`.
2. Upload the contents of this ZIP to the repository root.
3. In Render, create a new Web Service from that repository.
4. Build command: `pip install -r requirements.txt`
5. Start command: `gunicorn --workers 1 --threads 4 --timeout 60 --bind 0.0.0.0:$PORT run:app`
6. Add environment variables:
   - `SECRET_KEY` = a long random secret
   - `AI_BASE_URL` = `https://api.openai.com/v1`
   - `AI_API_KEY` = your provider API key (keep secret; never commit it)
   - `AI_MODEL` = the exact model ID available to your provider

## Local run
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

## API
- `GET /api/health` — service health (does not expose secrets)
- `POST /api/v1/agents/execute` — execute the registered `general_assistant` agent

Example request:
```json
{
  "task": "Create a 5-step launch checklist for a small online store.",
  "language": "en"
}
```

The execute endpoint requires `X-NOVA-API-KEY` to match `NOVA_INTERNAL_API_KEY` when that environment variable is configured. For production, configure it and keep it private. User accounts, tenant isolation, persistent memory, billing, and external tool execution are deliberately scheduled for later phases; this scaffold is not yet a public multi-tenant production service.

## Cost and safety defaults
- One model call per task
- Bounded input length and output tokens
- No autonomous external actions
- No fake AI fallback: provider failures return a clear error
- No secrets in logs or API responses
