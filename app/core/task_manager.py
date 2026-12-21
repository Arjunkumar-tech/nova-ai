
import uuid
from datetime import datetime, timezone

from app.agents.manager import AgentManager
from app.core.memory_engine import MemoryEngine


class TaskManager:
    """Coordinates task execution and short-term conversation memory."""

    def __init__(self, agent_manager=None, memory_engine=None):
        self.agent_manager = agent_manager or AgentManager()
        self.memory_engine = memory_engine or MemoryEngine()

    def execute(
        self,
        task,
        language,
        config,
        user_id,
        agent_id="general_assistant"
    ):
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task must not be empty.")

        if language not in ("en", "hi"):
            raise ValueError("Unsupported language.")

        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("A valid user ID is required.")

        task = task.strip()

        history = self.memory_engine.get_recent(user_id)
        messages = history + [{"role": "user", "content": task}]

        result = self.agent_manager.execute(
            task=task,
            language=language,
            config=config,
            agent_id=agent_id,
            conversation_history=messages
        )

        self.memory_engine.add(user_id, "user", task)
        self.memory_engine.add(user_id, "assistant", result["result"])

        return {
            "task_id": str(uuid.uuid4()),
            "status": "completed",
            "agent": result["agent"],
            "result": result["result"],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
