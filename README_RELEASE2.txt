NOVA AI — Release 2 Workflow Persistence & Safe Resume

TARGET: Arjunkumar-tech/nova-ai, branch nova-ai-v2 ONLY. Keep main and live Render unchanged until CI passes and the user explicitly accepts the release.

Package contents (copy these exact paths):
- NEW: app/core/workflow_models.py
- REPLACE: app/agents/orchestrator.py
- REPLACE: app/api.py
- REPLACE: app/__init__.py
- NEW TEST: tests/test_workflow_persistence.py

New API endpoint:
POST /api/v1/workflows/resume
Header: X-NOVA-API-KEY: <existing internal key>
JSON body:
{
  "workflow_id": "<workflow id returned by execute>",
  "task": "Build a launch plan",
  "language": "en",
  "agent_ids": ["research_agent", "business_agent"]
}

Use the same HTTP client session/cookie used for /execute. The anonymous session cookie identifies the owner; a different session cannot resume the workflow. The internal API key remains required. Do not paste API keys into chat or commit them.

Behavior:
- Workflow run and specialist steps persist in the configured SQL database.
- Completed specialist steps are skipped on resume.
- A failed/incomplete step can be retried; completed steps remain saved.
- Resume requires an exact match for original task, language and agent list.
- Agent execution remains sequential. No parallel agents, web browsing, file processing, customer login, billing, or external action execution is added.

GitHub website steps:
1. Open repository and switch to nova-ai-v2.
2. Upload/replace the files at the exact paths listed above.
3. Commit message: Release 2 workflow persistence and safe resume.
4. Wait for Actions. Do not deploy to Render until the full test suite passes.

The app factory imports workflow_models before Base.metadata.create_all so SQLAlchemy creates the new tables. Health phase remains "1" to avoid changing the existing health contract during this release.
