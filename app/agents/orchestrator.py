import uuid

from sqlalchemy import select

from app.agents.registry import AGENT_REGISTRY
from app.core.workflow_models import WorkflowRun, WorkflowStep


class OrchestrationError(ValueError):
    """Raised when an orchestration request is invalid."""


class AgentOrchestrator:
    """Runs sequential agent workflows with optional database persistence."""

    ALLOWED_AGENTS = (
        "research_agent", "business_agent", "developer_agent",
        "marketing_agent", "finance_agent", "general_assistant",
    )
    MAX_AGENTS = 5
    MAX_RESULT_LENGTH = 3500
    MAX_STEP_CONTEXT_LENGTH = 2200
    MAX_PLAN_CONTEXT_LENGTH = 3000

    def __init__(self, task_manager, session_factory=None):
        self.task_manager = task_manager
        self.session_factory = session_factory

    def _execute_agent_task(self, **kwargs):
        # Real TaskManager isolates workflow calls from user chat memory.
        # Keep compatibility with lightweight test doubles and older managers.
        workflow_execute = getattr(self.task_manager, "execute_workflow", None)
        if callable(workflow_execute):
            return workflow_execute(**kwargs)
        return self.task_manager.execute(**kwargs)

    def _validate(self, task, language, user_id, agent_ids):
        if not isinstance(task, str) or not task.strip():
            raise OrchestrationError("Task must not be empty.")
        if len(task) > 6000:
            raise OrchestrationError("Task cannot exceed 6000 characters.")
        if language not in ("en", "hi"):
            raise OrchestrationError("Unsupported language.")
        if not isinstance(user_id, str) or not user_id.strip():
            raise OrchestrationError("A valid workflow user is required.")
        if not isinstance(agent_ids, list) or not agent_ids:
            raise OrchestrationError("At least one specialist agent is required.")
        if len(agent_ids) > self.MAX_AGENTS:
            raise OrchestrationError("A maximum of five specialist agents is allowed.")
        if len(set(agent_ids)) != len(agent_ids):
            raise OrchestrationError("Duplicate agent IDs are not allowed.")
        for agent_id in agent_ids:
            if (not isinstance(agent_id, str) or agent_id not in self.ALLOWED_AGENTS
                    or agent_id not in AGENT_REGISTRY):
                raise OrchestrationError("An unsupported specialist agent was requested.")

    def _save_run(self, workflow_id, **values):
        with self.session_factory() as db:
            run = db.get(WorkflowRun, workflow_id)
            if run is None:
                raise OrchestrationError("Workflow was not found.")
            for key, value in values.items():
                setattr(run, key, value)
            db.commit()

    def _save_step(self, workflow_id, position, agent_id, **values):
        with self.session_factory() as db:
            stmt = select(WorkflowStep).where(
                WorkflowStep.workflow_id == workflow_id,
                WorkflowStep.step_order == position,
            )
            step = db.scalar(stmt)
            if step is None:
                step = WorkflowStep(
                    id=str(uuid.uuid4()), workflow_id=workflow_id,
                    step_order=position, agent_id=agent_id, status="pending",
                )
                db.add(step)
            for key, value in values.items():
                setattr(step, key, value)
            db.commit()

    def _create_run(self, workflow_id, task, language, user_id, agent_ids):
        with self.session_factory() as db:
            db.add(WorkflowRun(
                id=workflow_id, user_id=user_id, task=task, language=language,
                agent_ids=list(agent_ids), status="running",
            ))
            db.commit()
        for position, agent_id in enumerate(agent_ids, start=1):
            self._save_step(workflow_id, position, agent_id, status="pending")

    def _run_plan(self, task, language, config, user_id, agent_ids):
        result = self._execute_agent_task(
            task=(
                "Prepare a concise coordination plan for this goal. Explain the "
                "objective, dependencies, risks, and expected deliverables for "
                "the requested specialist agents. Keep the plan brief and actionable.\n\n"
                f"USER GOAL:\n{task}\n\nREQUESTED AGENTS:\n{', '.join(agent_ids)}"
            ),
            language=language, config=config, user_id=user_id,
            agent_id="manager_agent",
        )
        return result["result"][:self.MAX_RESULT_LENGTH]

    def _run_specialists(self, workflow_id, task, language, config, user_id,
                         agent_ids, plan_text, existing_steps=None):
        existing_steps = existing_steps or {}
        completed = []

        for position, agent_id in enumerate(agent_ids, start=1):
            saved = existing_steps.get(position)
            if saved and saved.status == "completed":
                completed.append({
                    "agent": agent_id, "task_id": saved.task_id,
                    "status": "completed", "result": saved.result,
                })
                continue

            previous_context = "\n\n".join(
                f"AGENT: {item['agent']}\nRESULT:\n"
                f"{item['result'][:self.MAX_STEP_CONTEXT_LENGTH]}"
                for item in completed
            ) or "No previous specialist results."

            handoff_task = (
                f"WORKFLOW ID: {workflow_id}\nSTEP: {position}\n\n"
                f"ORIGINAL USER GOAL:\n{task}\n\n"
                f"MANAGER COORDINATION PLAN:\n"
                f"{plan_text[:self.MAX_PLAN_CONTEXT_LENGTH]}\n\n"
                f"PREVIOUS SPECIALIST RESULTS:\n{previous_context}\n\n"
                "YOUR ASSIGNMENT:\nComplete only your specialist contribution. "
                "Be concise and actionable. Clearly label assumptions and missing "
                "information. Do not repeat the entire manager plan. "
                "Do not claim external actions were performed."
            )

            if self.session_factory:
                self._save_step(
                    workflow_id, position, agent_id,
                    status="running", result=None
                )

            try:
                result = self._execute_agent_task(
                    task=handoff_task, language=language, config=config,
                    user_id=user_id, agent_id=agent_id,
                )
            except Exception:
                if self.session_factory:
                    self._save_step(
                        workflow_id, position, agent_id, status="failed"
                    )
                raise

            item = {
                "agent": agent_id,
                "task_id": result["task_id"],
                "status": result["status"],
                "result": result["result"][:self.MAX_RESULT_LENGTH],
            }
            completed.append(item)

            if self.session_factory:
                self._save_step(
                    workflow_id, position, agent_id,
                    status="completed",
                    task_id=result.get("task_id"),
                    result=item["result"],
                )

        return completed

    def _run_final(self, task, language, config, user_id, plan_text, steps):
        specialist_report = "\n\n".join(
            f"AGENT: {step['agent']}\nRESULT:\n"
            f"{step['result'][:self.MAX_STEP_CONTEXT_LENGTH]}"
            for step in steps
        )
        final_task = (
            "Prepare a concise unified final report for this workflow. "
            "Avoid repeating content. Clearly identify any missing information.\n\n"
            f"ORIGINAL USER GOAL:\n{task}\n\n"
            f"INITIAL MANAGER PLAN:\n{plan_text[:self.MAX_PLAN_CONTEXT_LENGTH]}\n\n"
            f"SPECIALIST OUTPUTS:\n{specialist_report}\n\n"
            "Combine the outputs, identify disagreements, missing information, "
            "assumptions, risks and recommended next actions. Do not claim that "
            "external actions or deliverables were completed unless the specialist "
            "outputs provide evidence."
        )
        return self._execute_agent_task(
            task=final_task, language=language, config=config,
            user_id=user_id, agent_id="manager_agent",
        )

    def _response(self, workflow_id, plan_text, steps, final_result):
        return {
            "workflow_id": workflow_id,
            "status": "completed",
            "manager_plan": plan_text,
            "steps": steps,
            "final_result": final_result,
            "usage": None,
        }

    def execute(self, task, language, config, user_id, agent_ids):
        self._validate(task, language, user_id, agent_ids)
        original_task = task.strip()
        workflow_id = str(uuid.uuid4())

        if self.session_factory:
            self._create_run(
                workflow_id, original_task, language, user_id, agent_ids
            )

        try:
            plan_text = self._run_plan(
                original_task, language, config, user_id, agent_ids
            )
            if self.session_factory:
                self._save_run(workflow_id, manager_plan=plan_text)

            steps = self._run_specialists(
                workflow_id, original_task, language, config,
                user_id, agent_ids, plan_text
            )
            final = self._run_final(
                original_task, language, config, user_id, plan_text, steps
            )

            if self.session_factory:
                self._save_run(
                    workflow_id, status="completed",
                    final_result=final["result"]
                )

            response = self._response(
                workflow_id, plan_text, steps, final["result"]
            )
            response["usage"] = final.get("usage")
            return response

        except Exception:
            if self.session_factory:
                self._save_run(workflow_id, status="failed")
            raise

    def resume(self, workflow_id, task, language, config, user_id, agent_ids):
        if not self.session_factory:
            raise OrchestrationError("Workflow persistence is not configured.")

        self._validate(task, language, user_id, agent_ids)
        if not isinstance(workflow_id, str) or not workflow_id:
            raise OrchestrationError("A valid workflow ID is required.")

        with self.session_factory() as db:
            run = db.get(WorkflowRun, workflow_id)
            if run is None or run.user_id != user_id:
                raise OrchestrationError("Workflow was not found for this user.")
            if (run.task != task.strip() or run.language != language
                    or list(run.agent_ids or []) != list(agent_ids)):
                raise OrchestrationError(
                    "Workflow payload does not match the original request."
                )

            if run.status == "completed":
                saved_steps = db.scalars(
                    select(WorkflowStep)
                    .where(WorkflowStep.workflow_id == workflow_id)
                    .order_by(WorkflowStep.step_order)
                ).all()
                return self._response(
                    workflow_id,
                    run.manager_plan or "",
                    [{
                        "agent": step.agent_id,
                        "task_id": step.task_id,
                        "status": step.status,
                        "result": step.result,
                    } for step in saved_steps],
                    run.final_result or "",
                )

            plan_text = run.manager_plan
            saved_steps = db.scalars(
                select(WorkflowStep)
                .where(WorkflowStep.workflow_id == workflow_id)
                .order_by(WorkflowStep.step_order)
            ).all()
            existing = {step.step_order: step for step in saved_steps}

        try:
            if not plan_text:
                plan_text = self._run_plan(
                    task.strip(), language, config, user_id, agent_ids
                )
                self._save_run(
                    workflow_id, manager_plan=plan_text, status="running"
                )

            steps = self._run_specialists(
                workflow_id, task.strip(), language, config,
                user_id, agent_ids, plan_text, existing_steps=existing
            )
            final = self._run_final(
                task.strip(), language, config, user_id, plan_text, steps
            )
            self._save_run(
                workflow_id, status="completed",
                final_result=final["result"]
            )

            response = self._response(
                workflow_id, plan_text, steps, final["result"]
            )
            response["usage"] = final.get("usage")
            return response

        except Exception:
            self._save_run(workflow_id, status="failed")
            raise
