import hmac
import uuid
from flask import Blueprint, current_app, jsonify, request, session
from app.agents.registry import AGENT_REGISTRY
from app.agents.orchestrator import AgentOrchestrator, OrchestrationError
from app.core.ai_gateway import AIProviderError
from app.core.memory_engine import MemoryEngine
from app.core.task_manager import TaskManager

api_bp = Blueprint("api", __name__)


def validate_internal_api_key():
    expected = current_app.config.get("NOVA_INTERNAL_API_KEY")
    provided = request.headers.get("X-NOVA-API-KEY")
    if not isinstance(expected, str) or not expected.strip():
        return False, "api_key_not_configured"
    if not isinstance(provided, str) or not provided.strip():
        return False, "missing_api_key"
    return (True, None) if hmac.compare_digest(expected.strip(), provided.strip()) else (False, "key_mismatch")


def api_error(error, status_code, message):
    return jsonify({"error": error, "message": message}), status_code


def get_task_manager():
    if not session.get("nova_memory_id"):
        session["nova_memory_id"] = str(uuid.uuid4())
    factory = current_app.extensions["nova_session_factory"]
    return TaskManager(memory_engine=MemoryEngine(session_factory=factory), usage_monitor=current_app.extensions["nova_usage_monitor"])


def validate_request_data(payload):
    if not isinstance(payload, dict):
        return None, api_error("invalid_json", 400, "A JSON object is required.")
    task = payload.get("task")
    if not isinstance(task, str) or not task.strip():
        return None, api_error("invalid_task", 400, "A non-empty task is required.")
    if len(task) > 6000:
        return None, api_error("task_too_long", 413, "Task must not exceed 6000 characters.")
    language = payload.get("language", "en")
    if not isinstance(language, str) or language not in ("en", "hi"):
        return None, api_error("invalid_language", 400, "Language must be 'en' or 'hi'.")
    return {"task": task.strip(), "language": language}, None


def _authorize():
    ok, error = validate_internal_api_key()
    if ok:
        return None
    if error == "api_key_not_configured":
        return api_error("api_key_not_configured", 503, "Internal API key is not configured.")
    return api_error("unauthorized", 401, "A valid internal API key is required.")


def _workflow_manager():
    factory = current_app.extensions["nova_session_factory"]
    return AgentOrchestrator(get_task_manager(), session_factory=factory)


def _workflow_error(exc):
    if isinstance(exc, OrchestrationError):
        return api_error("invalid_workflow", 400, str(exc))
    if isinstance(exc, AIProviderError):
        current_app.logger.exception("Workflow AI provider execution failed.")
        return api_error("ai_provider_error", 502, "Workflow AI execution failed. Check server logs.")
    current_app.logger.exception("Workflow execution failed.")
    return api_error("workflow_execution_error", 500, "Workflow execution failed. Check server logs.")


@api_bp.post("/v1/agents/execute")
def execute_agent():
    denied = _authorize()
    if denied: return denied
    payload = request.get_json(silent=True)
    data, error = validate_request_data(payload)
    if error: return error
    agent_id = payload.get("agent_id", "general_assistant") if isinstance(payload, dict) else "general_assistant"
    if not isinstance(agent_id, str) or agent_id not in AGENT_REGISTRY:
        return api_error("invalid_agent", 400, "The requested agent is not registered.")
    try:
        result = get_task_manager().execute(task=data["task"], language=data["language"], config=current_app.config, user_id=session["nova_memory_id"], agent_id=agent_id)
        return jsonify(result), 200
    except AIProviderError:
        current_app.logger.exception("AI provider execution failed.")
        return api_error("ai_provider_error", 502, "AI provider execution failed. Check server logs.")
    except Exception:
        current_app.logger.exception("Agent execution failed.")
        return api_error("execution_error", 500, "Agent execution failed. Check server logs.")


@api_bp.post("/v1/workflows/execute")
def execute_workflow():
    denied = _authorize()
    if denied: return denied
    payload = request.get_json(silent=True)
    data, error = validate_request_data(payload)
    if error: return error
    agent_ids = payload.get("agent_ids") if isinstance(payload, dict) else None
    if not isinstance(agent_ids, list) or not agent_ids or any(not isinstance(a, str) for a in agent_ids):
        return api_error("invalid_agent_ids", 400, "A non-empty list of string agent IDs is required.")
    try:
        result = _workflow_manager().execute(task=data["task"], language=data["language"], config=current_app.config, user_id=session["nova_memory_id"], agent_ids=agent_ids)
        return jsonify(result), 200
    except Exception as exc:
        return _workflow_error(exc)


@api_bp.post("/v1/workflows/resume")
def resume_workflow():
    denied = _authorize()
    if denied: return denied
    payload = request.get_json(silent=True)
    data, error = validate_request_data(payload)
    if error: return error
    if not isinstance(payload, dict) or not isinstance(payload.get("workflow_id"), str):
        return api_error("invalid_workflow_id", 400, "workflow_id is required.")
    agent_ids = payload.get("agent_ids")
    if not isinstance(agent_ids, list) or not agent_ids or any(not isinstance(a, str) for a in agent_ids):
        return api_error("invalid_agent_ids", 400, "A non-empty list of string agent IDs is required.")
    try:
        result = _workflow_manager().resume(workflow_id=payload["workflow_id"], task=data["task"], language=data["language"], config=current_app.config, user_id=session.get("nova_memory_id", ""), agent_ids=agent_ids)
        return jsonify(result), 200
    except Exception as exc:
        return _workflow_error(exc)
