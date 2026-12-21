
import uuid

from flask import Blueprint, current_app, jsonify, request, session

from app.core.ai_gateway import AIProviderError
from app.core.memory_engine import MemoryEngine
from app.core.task_manager import TaskManager


api_bp = Blueprint("api", __name__)


@api_bp.post("/v1/agents/execute")
def execute_agent():
    expected = current_app.config.get("NOVA_INTERNAL_API_KEY", "")

    if expected and request.headers.get("X-NOVA-API-KEY", "") != expected:
        return jsonify({"error": "unauthorized"}), 401

    payload = request.get_json(silent=True) or {}

    task = payload.get("task")
    language = payload.get("language", "en")

    if not isinstance(task, str) or not task.strip():
        return jsonify({
            "error": "task must be a non-empty string"
        }), 400

    if len(task) > 6000:
        return jsonify({
            "error": "task is too long; maximum is 6000 characters"
        }), 413

    if language not in ("en", "hi"):
        return jsonify({
            "error": "language must be 'en' or 'hi'"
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

        task_manager = TaskManager(
            memory_engine=memory_engine
        )

        result = task_manager.execute(
            task=task.strip(),
            language=language,
            config=current_app.config,
            user_id=session["nova_memory_id"]
        )

        return jsonify(result), 200

    except AIProviderError as exc:
        return jsonify({
            "error": "ai_provider_error",
            "message": str(exc)
        }), 502
        
