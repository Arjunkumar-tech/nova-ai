
from collections import defaultdict
from threading import RLock

from sqlalchemy import delete, func, select

from app.core.usage_models import UsageRecord


class UsageMonitor:
    """Tracks successful task usage with optional database persistence."""

    def __init__(self, session_factory=None):
        self._lock = RLock()
        self._session_factory = session_factory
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

    @staticmethod
    def _validate_user(user_id):
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("A valid user ID is required.")

    @staticmethod
    def _validate_agent(agent_id):
        if not isinstance(agent_id, str) or not agent_id.strip():
            raise ValueError("A valid agent ID is required.")

    @staticmethod
    def _validate_counts(input_characters, output_characters):
        for value in (input_characters, output_characters):
            if (
                not isinstance(value, int)
                or isinstance(value, bool)
                or value < 0
            ):
                raise ValueError(
                    "Character counts must be non-negative integers."
                )

    def record_success(
        self,
        user_id,
        agent_id,
        input_characters,
        output_characters
    ):
        self._validate_user(user_id)
        self._validate_agent(agent_id)
        self._validate_counts(input_characters, output_characters)

        with self._lock:
            if self._session_factory is None:
                stats = self._usage[user_id]
                stats["total_tasks"] += 1
                stats["successful_tasks"] += 1
                stats["input_characters"] += input_characters
                stats["output_characters"] += output_characters

                agents = stats["agents"]
                agents[agent_id] = agents.get(agent_id, 0) + 1
                return

            with self._session_factory() as db:
                db.add(UsageRecord(
                    user_id=user_id,
                    agent_id=agent_id,
                    input_characters=input_characters,
                    output_characters=output_characters
                ))
                db.commit()

    def get_summary(self, user_id):
        self._validate_user(user_id)

        with self._lock:
            if self._session_factory is None:
                stats = self._usage[user_id]
                return {
                    "total_tasks": stats["total_tasks"],
                    "successful_tasks": stats["successful_tasks"],
                    "input_characters": stats["input_characters"],
                    "output_characters": stats["output_characters"],
                    "agents": dict(stats["agents"])
                }

            with self._session_factory() as db:
                totals = db.execute(
                    select(
                        func.count(UsageRecord.id),
                        func.coalesce(
                            func.sum(UsageRecord.input_characters), 0
                        ),
                        func.coalesce(
                            func.sum(UsageRecord.output_characters), 0
                        )
                    ).where(UsageRecord.user_id == user_id)
                ).one()

                agent_rows = db.execute(
                    select(
                        UsageRecord.agent_id,
                        func.count(UsageRecord.id)
                    )
                    .where(UsageRecord.user_id == user_id)
                    .group_by(UsageRecord.agent_id)
                ).all()

                total_tasks = int(totals[0] or 0)

                return {
                    "total_tasks": total_tasks,
                    "successful_tasks": total_tasks,
                    "input_characters": int(totals[1] or 0),
                    "output_characters": int(totals[2] or 0),
                    "agents": {
                        agent_id: int(count)
                        for agent_id, count in agent_rows
                    }
                }

    def reset(self, user_id):
        self._validate_user(user_id)

        with self._lock:
            if self._session_factory is None:
                self._usage.pop(user_id, None)
                return

            with self._session_factory() as db:
                db.execute(
                    delete(UsageRecord).where(
                        UsageRecord.user_id == user_id
                    )
                )
                db.commit()
                
