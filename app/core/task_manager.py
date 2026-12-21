
import uuid
from datetime import datetime, timezone

from app.agents.manager import AgentManager


class TaskManager:
    """Coordinates task execution through the NOVA agent system."""

    def __init__(self, agent_manager=None):
        self.agent_manager = agent_manager or AgentManager()

    def execute(self, task, language, config, agent_id="general_assistant"):
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task must not be empty.")

        if language not in ("en", "hi"):
            raise ValueError("Unsupported language.")

        task_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat()

        result = self.agent_manager.execute(
            task=task.strip(),
            language=language,
            config=config,
            agent_id=agent_id
        )

        return {
            "task_id": task_id,
            "status": "completed",
            "agent": result["agent"],
            "result": result["result"],
            "created_at": created_at
        }
      
