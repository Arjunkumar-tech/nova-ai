
from sqlalchemy import delete, func, select

from app.core.memory_models import ConversationMemory


class MemoryEngine:
    """Persistent, user-isolated conversation memory."""

    ALLOWED_ROLES = {"user", "assistant"}
    MAX_CONTENT_LENGTH = 4000
    DEFAULT_MEMORY_LIMIT = 20
    MAX_MEMORY_LIMIT = 100

    def __init__(self, session_factory=None, memory_limit=DEFAULT_MEMORY_LIMIT):
        if not isinstance(memory_limit, int) or isinstance(memory_limit, bool):
            raise ValueError("Memory limit must be an integer.")

        if not 1 <= memory_limit <= self.MAX_MEMORY_LIMIT:
            raise ValueError("Memory limit must be between 1 and 100.")

        self.session_factory = session_factory
        self.memory_limit = memory_limit

    def _validate_user(self, user_id):
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("A valid user ID is required.")
        return user_id.strip()

    def add(self, user_id, role, content):
        user_id = self._validate_user(user_id)

        if role not in self.ALLOWED_ROLES:
            raise ValueError("Unsupported memory role.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Memory content must not be empty.")

        if len(content) > self.MAX_CONTENT_LENGTH:
            raise ValueError("Memory content is too long.")

        message = {
            "role": role,
            "content": content.strip()
        }

        if self.session_factory:
            with self.session_factory() as db:
                db.add(ConversationMemory(
                    user_id=user_id,
                    role=role,
                    content=content.strip()
                ))
                db.commit()
        else:
            raise RuntimeError("Persistent database session is not configured.")

        return dict(message)

    def get_recent(self, user_id, limit=None):
        user_id = self._validate_user(user_id)

        if limit is None:
            limit = self.memory_limit

        if not isinstance(limit, int) or isinstance(limit, bool):
            raise ValueError("Limit must be an integer.")

        if limit < 1:
            raise ValueError("Limit must be positive.")

        statement = (
            select(ConversationMemory)
            .where(ConversationMemory.user_id == user_id)
            .order_by(
                ConversationMemory.created_at.desc(),
                ConversationMemory.id.desc()
            )
            .limit(limit)
        )

        with self.session_factory() as db:
            records = db.scalars(statement).all()

        records = list(reversed(records))

        return [
            {
                "role": record.role,
                "content": record.content
            }
            for record in records
        ]

    def clear(self, user_id):
        user_id = self._validate_user(user_id)

        statement = delete(ConversationMemory).where(
            ConversationMemory.user_id == user_id
        )

        with self.session_factory() as db:
            db.execute(statement)
            db.commit()

        return True

    def count(self, user_id):
        user_id = self._validate_user(user_id)

        statement = select(func.count()).select_from(
            ConversationMemory
        ).where(
            ConversationMemory.user_id == user_id
        )

        with self.session_factory() as db:
            return db.scalar(statement) or 0
            
