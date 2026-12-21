import pytest

from app.core.memory_engine import MemoryEngine
from app.core.task_manager import TaskManager


class FakeAgentManager:
    def __init__(self):
        self.calls = []

    def execute(
        self,
        task,
        language,
        config,
        agent_id="general_assistant",
        conversation_history=None
    ):
        self.calls.append({
            "task": task,
            "language": language,
            "history": conversation_history
        })

        return {
            "agent": agent_id,
            "result": f"Answer to: {task}"
        }


def test_task_manager_saves_user_and_assistant_messages():
    agent = FakeAgentManager()
    memory = MemoryEngine()
    manager = TaskManager(agent, memory)

    result = manager.execute(
        task="Hello NOVA",
        language="en",
        config={},
        user_id="user_1"
    )

    messages = memory.get_recent("user_1")

    assert result["status"] == "completed"
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello NOVA"
    assert messages[1]["role"] == "assistant"


def test_task_manager_sends_previous_context():
    agent = FakeAgentManager()
    memory = MemoryEngine()
    manager = TaskManager(agent, memory)

    manager.execute(
        task="My name is Alex",
        language="en",
        config={},
        user_id="user_1"
    )

    manager.execute(
        task="What is my name?",
        language="en",
        config={},
        user_id="user_1"
    )

    second_history = agent.calls[1]["history"]

    assert second_history[0]["content"] == "My name is Alex"
    assert second_history[-1]["content"] == "What is my name?"


def test_task_manager_keeps_users_isolated():
    agent = FakeAgentManager()
    memory = MemoryEngine()
    manager = TaskManager(agent, memory)

    manager.execute(
        task="Private user one message",
        language="en",
        config={},
        user_id="user_1"
    )

    manager.execute(
        task="Private user two message",
        language="en",
        config={},
        user_id="user_2"
    )

    second_history = agent.calls[1]["history"]

    assert len(second_history) == 1
    assert second_history[0]["content"] == "Private user two message"


def test_task_manager_rejects_invalid_user_id():
    manager = TaskManager(
        FakeAgentManager(),
        MemoryEngine()
    )

    with pytest.raises(ValueError):
        manager.execute(
            task="Hello",
            language="en",
            config={},
            user_id=""
        )


def test_failed_agent_call_does_not_save_memory():
    class FailedAgentManager:
        def execute(self, **kwargs):
            raise RuntimeError("Agent failed")

    memory = MemoryEngine()
    manager = TaskManager(FailedAgentManager(), memory)

    with pytest.raises(RuntimeError):
        manager.execute(
            task="Hello",
            language="en",
            config={},
            user_id="user_1"
        )

    assert memory.count("user_1") == 0
    
