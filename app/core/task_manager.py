import uuid
from datetime import datetime, timezone

from app.agents.manager import AgentManager
from app.core.memory_engine import MemoryEngine


class TaskManager:
    """Coordinates AI execution, memory and usage tracking."""

    def __init__(
        self,
        agent_manager=None,
        memory_engine=None,
        usage_monitor=None
    ):
        self.agent_manager = agent_manager or AgentManager()
        self.memory_engine = memory_engine or MemoryEngine()
        self.usage_monitor = usage_monitor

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
        messages = history + [
            {"role": "user", "content": task}
        ]

        result = self.agent_manager.execute(
            task=task,
            language=language,
            config=config,
            agent_id=agent_id,
            conversation_history=messages
        )

        answer = result.get("result")

        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Agent returned an invalid result.")

        self.memory_engine.add(user_id, "user", task)
        self.memory_engine.add(user_id, "assistant", answer)

        if self.usage_monitor is not None:
            self.usage_monitor.record_success(
                user_id=user_id,
                agent_id=result["agent"],
                input_characters=len(task),
                output_characters=len(answer)
            )

        return {
            "task_id": str(uuid.uuid4()),
            "status": "completed",
            "agent": result["agent"],
            "result": answer,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "usage": (
                self.usage_monitor.get_summary(user_id)
                if self.usage_monitor is not None
                else None
            )
        }
        
