
import hmac
import uuid

from flask import (
    Blueprint,
    current_app,
    jsonify,
    request,
    session,
)

from app.agents.registry import AGENT_REGISTRY
from app.agents.orchestrator import (
    AgentOrchestrator,
    OrchestrationError,
)
from app.core.ai_gateway import AIProviderError
from app.core.memory_engine import MemoryEngine
from app.core.task_manager import TaskManager


api_bp = Blueprint("api", __name__)


def validate_internal_api_key():
    expected_key = current_app.config.get("NOVA_INTERNAL_API_KEY")
    provided_key = request.headers.get("X-NOVA-API-KEY")

    if not isinstance(expected_key, str) or not expected_key.strip():
        return False, "api_key_not_configured"

    if not isinstance(provided_key, str) or not provided_key.strip():
        return False, "missing_api_key"

    if not hmac.compare_digest(
        expected_key.strip(),
        provided_key.strip()
    ):
        return False, "key_mismatch"

    return True, None


def api_error(error, status_code, message):
    return jsonify({
        "error": error,
        "message": message,
    }), status_code


def get_task_manager():
    if not session.get("nova_memory_id"):
        session["nova_memory_id"] = str(uuid.uuid4())

    session_factory = current_app.extensions[
        "nova_session_factory"
    ]

    memory_engine = MemoryEngine(
        session_factory=session_factory
    )

    usage_monitor = current_app.extensions[
        "nova_usage_monitor"
    ]

    return TaskManager(
        memory_engine=memory_engine,
        usage_monitor=usage_monitor,
    )


def validate_request_data(payload):
    if not isinstance(payload, dict):
        return None, api_error(
            "invalid_json",
            400,
            "A JSON object is required."
        )

    task = payload.get("task")

    if not isinstance(task, str) or not task.strip():
        return None, api_error(
            "invalid_task",
            400,
            "A non-empty task is required."
        )

    if len(task) > 6000:
        return None, api_error(
            "task_too_long",
            413,
            "Task must not exceed 6000 characters."
        )

    language = payload.get("language", "en")

    if language not in ("en", "hi"):
        return None, api_error(
            "invalid_language",
            400,
            "Language must be 'en' or 'hi'."
        )

    return {
        "task": task.strip(),
        "language": language,
    }, None


@api_bp.post("/v1/agents/execute")
def execute_agent():
    authorized, auth_error = validate_internal_api_key()

    if not authorized:
        if auth_error == "api_key_not_configured":
            return api_error(
                "api_key_not_configured",
                503,
                "Internal API key is not configured."
            )

        return api_error(
            "unauthorized",
            401,
            "A valid internal API key is required."
        )

    payload = request.get_json(silent=True)
    data, validation_error = validate_request_data(payload)

    if validation_error:
        return validation_error

    agent_id = payload.get(
        "agent_id",
        "general_assistant"
    )

    if (
        not isinstance(agent_id, str)
        or agent_id not in AGENT_REGISTRY
    ):
        return api_error(
            "invalid_agent",
            400,
            "The requested agent is not registered."
        )

    try:
        task_manager = get_task_manager()

        result = task_manager.execute(
            task=data["task"],
            language=data["language"],
            config=current_app.config,
            user_id=session["nova_memory_id"],
            agent_id=agent_id,
        )

        return jsonify(result), 200

    except AIProviderError:
        current_app.logger.exception(
            "AI provider execution failed."
        )

        return api_error(
            "ai_provider_error",
            502,
            "AI provider execution failed. Check Render logs."
        )

    except Exception:
        current_app.logger.exception(
            "Agent execution failed."
        )

        return api_error(
            "execution_error",
            500,
            "Agent execution failed. Check server logs."
        )


@api_bp.post("/v1/workflows/execute")
def execute_workflow():
    authorized, auth_error = validate_internal_api_key()

    if not authorized:
        if auth_error == "api_key_not_configured":
            return api_error(
                "api_key_not_configured",
                503,
                "Internal API key is not configured."
            )

        return api_error(
            "unauthorized",
            401,
            "A valid internal API key is required."
        )

    payload = request.get_json(silent=True)
    data, validation_error = validate_request_data(payload)

    if validation_error:
        return validation_error

    agent_ids = payload.get("agent_ids")

    if not isinstance(agent_ids, list) or not agent_ids:
        return api_error(
            "invalid_agent_ids",
            400,
            "A non-empty agent_ids list is required."
        )

    try:
        task_manager = get_task_manager()

        orchestrator = AgentOrchestrator(
            task_manager=task_manager
        )

        result = orchestrator.execute(
            task=data["task"],
            language=data["language"],
            config=current_app.config,
            user_id=session["nova_memory_id"],
            agent_ids=agent_ids,
        )

        return jsonify(result), 200

    except OrchestrationError as exc:
        return api_error(
            "invalid_workflow",
            400,
            str(exc)
        )

    except ValueError as exc:
        return api_error(
            "invalid_workflow",
            400,
            str(exc)
        )

    except AIProviderError:
        current_app.logger.exception(
            "Workflow AI provider execution failed."
        )

        return api_error(
            "ai_provider_error",
            502,
            "Workflow AI execution failed. Check Render logs."
        )

    except Exception:
        current_app.logger.exception(
            "Workflow execution failed."
        )

        return api_error(
            "workflow_execution_error",
            500,
            "Workflow execution failed. Check server logs."
        )
        
