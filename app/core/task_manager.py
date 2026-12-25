import uuid
from datetime import datetime, timezone

from app.agents.manager import AgentManager
from app.core.memory_engine import MemoryEngine


MAX_MEMORY_CONTENT_LENGTH = 4000
MAX_HISTORY_MESSAGES = 4
MAX_HISTORY_ITEM_LENGTH = 1200
WORKFLOW_MAX_OUTPUT_TOKENS = 1000


class TaskManager:

    def __init__(self, agent_manager=None, memory_engine=None, usage_monitor=None):
        self.agent_manager = agent_manager or AgentManager()
        self.memory_engine = memory_engine or MemoryEngine()
        self.usage_monitor = usage_monitor

    def execute_workflow(self, task, language, config, user_id,
                         agent_id="general_assistant"):
        """Run an orchestration step without cross-agent chat-history pollution."""
        workflow_config = dict(config)
        configured_tokens = int(
            workflow_config.get("AI_MAX_OUTPUT_TOKENS", WORKFLOW_MAX_OUTPUT_TOKENS)
        )
        workflow_config["AI_MAX_OUTPUT_TOKENS"] = min(
            max(configured_tokens, 256), WORKFLOW_MAX_OUTPUT_TOKENS
        )
        return self.execute(
            task=task, language=language, config=workflow_config,
            user_id=user_id, agent_id=agent_id, remember=False
        )

    def execute(self, task, language, config, user_id,
                agent_id="general_assistant", remember=True):
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task must be a non-empty string.")
        if language not in ("en", "hi"):
            raise ValueError("Unsupported language.")
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("User ID is required.")

        task = task.strip()
        safe_history = []

        if remember:
            history = self.memory_engine.get_recent(
                user_id, limit=MAX_HISTORY_MESSAGES
            )
            for item in history:
                if not isinstance(item, dict):
                    continue
                role = item.get("role")
                content = item.get("content")
                if role not in ("user", "assistant") or not isinstance(content, str):
                    continue
                safe_history.append({
                    "role": role,
                    "content": content[:MAX_HISTORY_ITEM_LENGTH]
                })

        messages = safe_history + [{"role": "user", "content": task}]
        result = self.agent_manager.execute(
            task=task, language=language, config=config,
            agent_id=agent_id, conversation_history=messages
        )

        answer = result.get("result")
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Agent returned an empty response.")

        if remember:
            self.memory_engine.add(
                user_id, "user", task[:MAX_MEMORY_CONTENT_LENGTH]
            )
            self.memory_engine.add(
                user_id, "assistant", answer[:MAX_MEMORY_CONTENT_LENGTH]
            )

        if self.usage_monitor is not None:
            self.usage_monitor.record_success(
                user_id=user_id, agent_id=result["agent"],
                input_characters=len(task), output_characters=len(answer)
            )

        return {
            "task_id": str(uuid.uuid4()),
            "status": "completed",
            "agent": result["agent"],
            "result": answer,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "usage": (
                self.usage_monitor.get_summary(user_id)
                if self.usage_monitor is not None else None
            )
        }
