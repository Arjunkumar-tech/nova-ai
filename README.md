# NOVA AI — Global AI Operating System

NOVA AI is being built as a modular AI workforce that coordinates specialized agents to help complete user-authorized digital work.

## Current foundation
- Flask application factory and versioned API
- OpenAI-compatible primary and fallback model gateway
- Registered specialist agents and sequential workflow orchestration
- PostgreSQL support through SQLAlchemy and psycopg
- Persistent conversation memory and usage records
- Internal API-key protection for execution endpoints
- Database-aware health endpoint
- Hindi and English response mode
- Automated tests through GitHub Actions

## Important current limitations
- The execution API uses a shared internal API key; it is not customer login.
- The Flask session ID is an anonymous conversation identifier, not verified identity.
- There is not yet full multi-tenant authentication, customer billing, web browsing, source verification, PDF export, or external app execution.
- Workflows currently run specialist agents sequentially.
- Research responses must not be treated as externally verified unless a source-retrieval feature is added and evidence is shown.

## API
- `GET /api/health` — checks application and database availability.
- `POST /api/v1/agents/execute` — executes one registered agent.
- `POST /api/v1/workflows/execute` — runs a sequential multi-agent workflow.

Both execution endpoints require the `X-NOVA-API-KEY` header to match `NOVA_INTERNAL_API_KEY`.

Example agent request:
```json
{
  "task": "Create a practical launch checklist for a small online store.",
  "language": "en",
  "agent_id": "general_assistant"
}
```

Example workflow request:
```json
{
  "task": "Prepare a launch plan for a small online store.",
  "language": "en",
  "agent_ids": ["research_agent", "business_agent", "marketing_agent"]
}
```

## Environment variables
- `SECRET_KEY`
- `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`
- Optional fallback: `AI_FALLBACK_API_KEY`, `AI_FALLBACK_BASE_URL`, `AI_FALLBACK_MODEL`
- `NOVA_INTERNAL_API_KEY`
- `DATABASE_URL`
- Optional: `AI_TIMEOUT_SECONDS`, `AI_MAX_OUTPUT_TOKENS`, `SESSION_COOKIE_SECURE`

Never put real API keys, database passwords, or secret values in GitHub.

## Render deployment
Build command:
```bash
pip install -r requirements.txt
```

Start command:
```bash
gunicorn --workers 2 --threads 4 --timeout 60 --bind 0.0.0.0:$PORT run:app
```

Set `DATABASE_URL` to the Neon PostgreSQL connection string and configure the AI and internal API secrets in Render Environment. Do not deploy the development branch to the live service until its CI and acceptance tests pass.

## Local tests
```bash
pip install -r requirements.txt
python -m pytest -q
```

## Development releases
- Release 1: AI Core hardening
- Release 2: AI Workforce and workflow recovery
- Release 3: Execution intelligence, evidence-based research and reports
- Release 4: SaaS authentication, tenant dashboard and billing foundation
