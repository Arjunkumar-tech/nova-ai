import pytest
from app.agents.orchestrator import AgentOrchestrator, OrchestrationError


class FakeTaskManager:
    def __init__(self, fail_agent=None):
        self.calls = []
        self.fail_agent = fail_agent
        self.failed_once = False

    def execute(self, task, language, config, user_id, agent_id="general_assistant"):
        self.calls.append(agent_id)
        if agent_id == self.fail_agent and not self.failed_once:
            self.failed_once = True
            raise RuntimeError("simulated provider failure")
        return {"task_id": f"task-{len(self.calls)}", "status": "completed", "agent": agent_id,
                "result": f"result-{agent_id}-{len(self.calls)}", "usage": None}


def make_orchestrator(app, manager):
    return AgentOrchestrator(manager, session_factory=app.extensions["nova_session_factory"])


def test_persists_workflow_and_completed_steps(app):
    manager = FakeTaskManager()
    orch = make_orchestrator(app, manager)
    result = orch.execute("Build a plan", "en", {}, "user-1", ["research_agent", "business_agent"])
    assert result["status"] == "completed"
    assert len(result["workflow_id"]) == 36
    assert [s["status"] for s in result["steps"]] == ["completed", "completed"]
    assert manager.calls == ["manager_agent", "research_agent", "business_agent", "manager_agent"]


def test_completed_workflow_resume_does_not_repeat_agents(app):
    manager = FakeTaskManager()
    orch = make_orchestrator(app, manager)
    result = orch.execute("Build a plan", "en", {}, "user-1", ["research_agent"])
    calls_before = list(manager.calls)
    resumed = orch.resume(result["workflow_id"], "Build a plan", "en", {}, "user-1", ["research_agent"])
    assert resumed["status"] == "completed"
    assert manager.calls == calls_before


def test_resume_rejects_other_user_and_changed_payload(app):
    manager = FakeTaskManager()
    orch = make_orchestrator(app, manager)
    result = orch.execute("Build a plan", "en", {}, "user-1", ["research_agent"])
    with pytest.raises(OrchestrationError):
        orch.resume(result["workflow_id"], "Build a plan", "en", {}, "user-2", ["research_agent"])
    with pytest.raises(OrchestrationError):
        orch.resume(result["workflow_id"], "Different task", "en", {}, "user-1", ["research_agent"])


def test_resume_retries_failed_step_and_skips_completed_steps(app):
    manager = FakeTaskManager(fail_agent="business_agent")
    orch = make_orchestrator(app, manager)
    with pytest.raises(RuntimeError):
        orch.execute("Build a plan", "en", {}, "user-1", ["research_agent", "business_agent"])
    # First manager plan and research step succeeded; business step failed.
    assert manager.calls == ["manager_agent", "research_agent", "business_agent"]
    from sqlalchemy import select
    from app.core.workflow_models import WorkflowRun
    with app.extensions["nova_session_factory"]() as db:
        run = db.scalar(select(WorkflowRun).where(WorkflowRun.user_id == "user-1"))
        workflow_id = run.id
    resumed = orch.resume(workflow_id, "Build a plan", "en", {}, "user-1", ["research_agent", "business_agent"])
    assert resumed["status"] == "completed"
    assert manager.calls == ["manager_agent", "research_agent", "business_agent", "business_agent", "manager_agent"]
