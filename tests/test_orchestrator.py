import pytest

from app.agents.orchestrator import (
    AgentOrchestrator,
    OrchestrationError
)


class FakeTaskManager:
    def __init__(self):
        self.calls = []

    def execute(
        self,
        task,
        language,
        config,
        user_id,
        agent_id="general_assistant"
    ):
        self.calls.append({
            "task": task,
            "language": language,
            "config": config,
            "user_id": user_id,
            "agent_id": agent_id
        })

        return {
            "task_id": f"test-task-{len(self.calls)}",
            "status": "completed",
            "agent": agent_id,
            "result": f"Output from {agent_id}",
            "usage": {"successful_tasks": len(self.calls)}
        }


def test_executes_sequential_multi_agent_workflow():
    task_manager = FakeTaskManager()

    orchestrator = AgentOrchestrator(task_manager)

    result = orchestrator.execute(
        task="Launch a small online business.",
        language="en",
        config={},
        user_id="test-user",
        agent_ids=[
            "research_agent",
            "business_agent"
        ]
    )

    assert result["status"] == "completed"
    assert len(result["workflow_id"]) == 36

    assert len(task_manager.calls) == 4

    assert task_manager.calls[0]["agent_id"] == "manager_agent"
    assert task_manager.calls[1]["agent_id"] == "research_agent"
    assert task_manager.calls[2]["agent_id"] == "business_agent"
    assert task_manager.calls[3]["agent_id"] == "manager_agent"

    assert result["steps"][0]["agent"] == "research_agent"
    assert result["steps"][1]["agent"] == "business_agent"

    assert "Output from research_agent" in (
        task_manager.calls[2]["task"]
    )

    assert result["final_result"] == "Output from manager_agent"


def test_rejects_empty_task():
    orchestrator = AgentOrchestrator(FakeTaskManager())

    with pytest.raises(OrchestrationError):
        orchestrator.execute(
            task=" ",
            language="en",
            config={},
            user_id="test-user",
            agent_ids=["research_agent"]
        )


def test_rejects_empty_agent_list():
    orchestrator = AgentOrchestrator(FakeTaskManager())

    with pytest.raises(OrchestrationError):
        orchestrator.execute(
            task="Launch a business",
            language="en",
            config={},
            user_id="test-user",
            agent_ids=[]
        )


def test_rejects_unknown_agent():
    orchestrator = AgentOrchestrator(FakeTaskManager())

    with pytest.raises(OrchestrationError):
        orchestrator.execute(
            task="Launch a business",
            language="en",
            config={},
            user_id="test-user",
            agent_ids=["unknown_agent"]
        )


def test_rejects_duplicate_agents():
    orchestrator = AgentOrchestrator(FakeTaskManager())

    with pytest.raises(OrchestrationError):
        orchestrator.execute(
            task="Launch a business",
            language="en",
            config={},
            user_id="test-user",
            agent_ids=[
                "research_agent",
                "research_agent"
            ]
        )


def test_rejects_more_than_five_agents():
    orchestrator = AgentOrchestrator(FakeTaskManager())

    with pytest.raises(OrchestrationError):
        orchestrator.execute(
            task="Launch a business",
            language="en",
            config={},
            user_id="test-user",
            agent_ids=[
                "research_agent",
                "business_agent",
                "developer_agent",
                "marketing_agent",
                "finance_agent",
                "general_assistant"
            ]
        )


def test_rejects_unsupported_language():
    orchestrator = AgentOrchestrator(FakeTaskManager())

    with pytest.raises(OrchestrationError):
        orchestrator.execute(
            task="Launch a business",
            language="fr",
            config={},
            user_id="test-user",
            agent_ids=["research_agent"]
        )
        
