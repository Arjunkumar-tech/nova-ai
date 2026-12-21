import pytest

from app.core.memory_engine import MemoryEngine


def test_add_and_get_recent_messages():
    memory = MemoryEngine()

    memory.add("user_1", "user", "Hello NOVA")
    memory.add("user_1", "assistant", "Hello! How can I help?")

    messages = memory.get_recent("user_1")

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"


def test_memory_is_isolated_between_users():
    memory = MemoryEngine()

    memory.add("user_1", "user", "Private message")
    memory.add("user_2", "user", "Another message")

    assert memory.count("user_1") == 1
    assert memory.count("user_2") == 1
    assert memory.get_recent("user_1")[0]["content"] == "Private message"


def test_memory_limit_removes_oldest_message():
    memory = MemoryEngine(memory_limit=2)

    memory.add("user_1", "user", "First")
    memory.add("user_1", "user", "Second")
    memory.add("user_1", "user", "Third")

    messages = memory.get_recent("user_1")

    assert len(messages) == 2
    assert messages[0]["content"] == "Second"
    assert messages[1]["content"] == "Third"


def test_get_recent_with_limit():
    memory = MemoryEngine()

    for number in range(5):
        memory.add("user_1", "user", f"Message {number}")

    messages = memory.get_recent("user_1", limit=2)

    assert len(messages) == 2
    assert messages[0]["content"] == "Message 3"
    assert messages[1]["content"] == "Message 4"


def test_clear_user_memory():
    memory = MemoryEngine()

    memory.add("user_1", "user", "Test message")
    memory.clear("user_1")

    assert memory.count("user_1") == 0
    assert memory.get_recent("user_1") == []


def test_invalid_role_is_rejected():
    memory = MemoryEngine()

    with pytest.raises(ValueError):
        memory.add("user_1", "system", "Invalid role")


def test_empty_content_is_rejected():
    memory = MemoryEngine()

    with pytest.raises(ValueError):
        memory.add("user_1", "user", "   ")


def test_invalid_memory_limit_is_rejected():
    with pytest.raises(ValueError):
        MemoryEngine(memory_limit=0)


def test_returned_messages_are_copies():
    memory = MemoryEngine()

    memory.add("user_1", "user", "Original")
    messages = memory.get_recent("user_1")
    messages[0]["content"] = "Changed"

    assert memory.get_recent("user_1")[0]["content"] == "Original"
