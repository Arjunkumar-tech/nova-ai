
import pytest

from app.core.database import Base, create_database
from app.core import memory_models
from app.core.memory_engine import MemoryEngine


@pytest.fixture
def persistent_memory():
    engine, session_factory = create_database(
        "sqlite:///:memory:"
    )

    Base.metadata.create_all(engine)

    memory = MemoryEngine(
        session_factory=session_factory
    )

    yield memory

    engine.dispose()


def test_persistent_memory_saves_messages(persistent_memory):
    persistent_memory.add("user_1", "user", "Hello NOVA")
    persistent_memory.add("user_1", "assistant", "Hello!")

    messages = persistent_memory.get_recent("user_1")

    assert len(messages) == 2
    assert messages[0]["content"] == "Hello NOVA"
    assert messages[1]["content"] == "Hello!"


def test_memory_isolated_between_users(persistent_memory):
    persistent_memory.add("user_1", "user", "Private message one")
    persistent_memory.add("user_2", "user", "Private message two")

    user_one = persistent_memory.get_recent("user_1")
    user_two = persistent_memory.get_recent("user_2")

    assert user_one[0]["content"] == "Private message one"
    assert user_two[0]["content"] == "Private message two"


def test_memory_survives_engine_recreation(persistent_memory):
    persistent_memory.add("user_1", "user", "Remember this")

    new_engine = MemoryEngine(
        session_factory=persistent_memory.session_factory
    )

    messages = new_engine.get_recent("user_1")

    assert messages[0]["content"] == "Remember this"


def test_memory_clear(persistent_memory):
    persistent_memory.add("user_1", "user", "Delete this")

    persistent_memory.clear("user_1")

    assert persistent_memory.count("user_1") == 0


def test_memory_limit(persistent_memory):
    memory = MemoryEngine(
        session_factory=persistent_memory.session_factory,
        memory_limit=2
    )

    memory.add("user_1", "user", "First")
    memory.add("user_1", "user", "Second")
    memory.add("user_1", "user", "Third")

    messages = memory.get_recent("user_1")

    assert len(messages) == 2
    assert messages[0]["content"] == "Second"
    assert messages[1]["content"] == "Third"
  
