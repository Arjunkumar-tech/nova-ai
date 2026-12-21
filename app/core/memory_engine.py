
from collections import defaultdict, deque
from threading import RLock


class MemoryEngine:
    """
    Short-term memory engine for NOVA AI.

    Stores recent conversation messages separately
    for each user within the current process.
    """

    ALLOWED_ROLES = {"user", "assistant"}
    MAX_CONTENT_LENGTH = 4000
    DEFAULT_MEMORY_LIMIT = 20
    MAX_MEMORY_LIMIT = 100

    def __init__(self, memory_limit=DEFAULT_MEMORY_LIMIT):
        if not isinstance(memory_limit, int) or isinstance(memory_limit, bool):
            raise ValueError("Memory limit must be an integer.")

        if not 1 <= memory_limit <= self.MAX_MEMORY_LIMIT:
            raise ValueError("Memory limit must be between 1 and 100.")

        self.memory_limit = memory_limit
        self._memories = defaultdict(
            lambda: deque(maxlen=self.memory_limit)
        )
        self._lock = RLock()

    def add(self, user_id, role, content):
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("A valid user ID is required.")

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

        with self._lock:
            self._memories[user_id.strip()].append(message)

        return dict(message)

    def get_recent(self, user_id, limit=None):
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("A valid user ID is required.")

        if limit is not None:
            if not isinstance(limit, int) or isinstance(limit, bool):
                raise ValueError("Limit must be an integer.")

            if limit < 1:
                raise ValueError("Limit must be positive.")

        with self._lock:
            messages = list(self._memories.get(user_id.strip(), []))

        if limit is not None:
            messages = messages[-limit:]

        return [dict(message) for message in messages]

    def clear(self, user_id):
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("A valid user ID is required.")

        with self._lock:
            self._memories.pop(user_id.strip(), None)

        return True

    def count(self, user_id):
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("A valid user ID is required.")

        with self._lock:
            return len(self._memories.get(user_id.strip(), []))
            
