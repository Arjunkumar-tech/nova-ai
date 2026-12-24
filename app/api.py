
import hmac
import uuid

from flask import Blueprint, current_app, jsonify, request, session

from app.agents.registry import AGENT_REGISTRY
from app.core.ai_gateway import AIProviderError
from app.core.memory_engine import MemoryEngine
from app.core.task_manager import TaskManager


api_bp = Blueprint("api", __name__)


def validate_internal_api_key():
    expected = current_app.config.get("NOVA_INTERNAL_API_KEY", "")
    provided = request.headers.get("X-NOVA-API-KEY", "")

    if not isinstance(expected, str) or not expected.strip():
        return False, "api_key_not_configured"

    if not isinstance(provided, str) or not provided.strip():
        return False, "missing_api_key"

    if not hmac.compare_digest(provided.strip(), expected.strip()):
        return False, "key_mismatch"

    return True, None


@api_bp.post("/v1/agents/execute")
def execute_agent():
    authorized, error = validate_internal_api_key()

    if not authorized:
        if error == "api_key_not_configured":
            return jsonify({
                "error": error,
                "message": "Internal API authentication is not configured."
            }), 503

        return jsonify({
            "error": error,
            "message": "API authentication failed."
        }), 401

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "error": "invalid_request",
            "message": "A valid JSON object is required."
        }), 400

    task = payload.get("task")
    language = payload.get("language", "en")
    agent_id = payload.get("agent_id", "general_assistant")

    if not isinstance(task, str) or not task.strip():
        return jsonify({
            "error": "invalid_task",
            "message": "Task must be a non-empty string."
        }), 400

    if len(task) > 6000:
        return jsonify({
            "error": "task_too_long",
            "message": "Maximum task length is 6000 characters."
        }), 413

    if language not in ("en", "hi"):
        return jsonify({
            "error": "invalid_language",
            "message": "Language must be 'en' or 'hi'."
        }), 400

    if not isinstance(agent_id, str) or agent_id not in AGENT_REGISTRY:
        return jsonify({
            "error": "invalid_agent",
            "message": "The requested agent is not available."
        }), 400

    if "nova_memory_id" not in session:
        session["nova_memory_id"] = str(uuid.uuid4())

    try:
        session_factory = current_app.extensions[
            "nova_session_factory"
        ]

        memory_engine = MemoryEngine(
            session_factory=session_factory
        )

        usage_monitor = current_app.extensions[
            "nova_usage_monitor"
        ]

        task_manager = TaskManager(
            memory_engine=memory_engine,
            usage_monitor=usage_monitor
        )

        result = task_manager.execute(
            task=task.strip(),
            language=language,
            config=current_app.config,
            user_id=session["nova_memory_id"],
            agent_id=agent_id
        )

        return jsonify(result), 200

    except AIProviderError:
        return jsonify({
            "error": "ai_provider_error",
            "message": "AI provider execution failed. Check Render logs."
        }), 502
        
