
from collections import defaultdict
from threading import RLock
from datetime import datetime, timezone


class UsageMonitor:
    """Tracks successful NOVA AI task usage without storing prompts."""

    def __init__(self):
        self._lock = RLock()
        self._usage = defaultdict(self._new_user_stats)

    @staticmethod
    def _new_user_stats():
        return {
            "total_tasks": 0,
            "successful_tasks": 0,
            "input_characters": 0,
            "output_characters": 0,
            "agents": {}
        }

    def record_success(
        self,
        user_id,
        agent_id,
        input_characters,
        output_characters
    ):
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("A valid user ID is required.")

        if not isinstance(agent_id, str) or not agent_id.strip():
            raise ValueError("A valid agent ID is required.")

        for value in (input_characters, output_characters):
            if (
                not isinstance(value, int)
                or isinstance(value, bool)
                or value < 0
            ):
                raise ValueError("Character counts must be non-negative integers.")

        with self._lock:
            stats = self._usage[user_id]

            stats["total_tasks"] += 1
            stats["successful_tasks"] += 1
            stats["input_characters"] += input_characters
            stats["output_characters"] += output_characters

            agents = stats["agents"]
            agents[agent_id] = agents.get(agent_id, 0) + 1

    def get_summary(self, user_id):
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("A valid user ID is required.")

        with self._lock:
            stats = self._usage[user_id]

            return {
                "total_tasks": stats["total_tasks"],
                "successful_tasks": stats["successful_tasks"],
                "input_characters": stats["input_characters"],
                "output_characters": stats["output_characters"],
                "agents": dict(stats["agents"])
            }

    def reset(self, user_id):
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("A valid user ID is required.")

        with self._lock:
            self._usage.pop(user_id, None)
          
