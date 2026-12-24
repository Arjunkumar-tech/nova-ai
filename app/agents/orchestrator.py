
import uuid

from app.agents.registry import AGENT_REGISTRY


class OrchestrationError(ValueError):
    """Raised when an orchestration request is invalid."""


class AgentOrchestrator:
    """
    Runs a controlled, sequential multi-agent workflow.

    The TaskManager is reused so every agent execution
    continues to use existing memory and usage tracking.
    """

    ALLOWED_AGENTS = (
        "research_agent",
        "business_agent",
        "developer_agent",
        "marketing_agent",
        "finance_agent",
        "general_assistant",
    )

    MAX_AGENTS = 5
    MAX_RESULT_LENGTH = 8000

    def __init__(self, task_manager):
        self.task_manager = task_manager

    def execute(
        self,
        task,
        language,
        config,
        user_id,
        agent_ids
    ):
        if not isinstance(task, str) or not task.strip():
            raise OrchestrationError("Task must not be empty.")

        if len(task) > 6000:
            raise OrchestrationError(
                "Task cannot exceed 6000 characters."
            )

        if language not in ("en", "hi"):
            raise OrchestrationError("Unsupported language.")

        if not isinstance(agent_ids, list) or not agent_ids:
            raise OrchestrationError(
                "At least one specialist agent is required."
            )

        if len(agent_ids) > self.MAX_AGENTS:
            raise OrchestrationError(
                "A maximum of five specialist agents is allowed."
            )

        if len(set(agent_ids)) != len(agent_ids):
            raise OrchestrationError(
                "Duplicate agent IDs are not allowed."
            )

        for agent_id in agent_ids:
            if (
                not isinstance(agent_id, str)
                or agent_id not in self.ALLOWED_AGENTS
                or agent_id not in AGENT_REGISTRY
            ):
                raise OrchestrationError(
                    "An unsupported specialist agent was requested."
                )

        workflow_id = str(uuid.uuid4())
        original_task = task.strip()

        # Step 1: Ask Manager Agent to prepare the workflow plan.
        manager_plan = self.task_manager.execute(
            task=(
                "Prepare a coordination plan for this goal. "
                "Explain the objective, dependencies, risks, "
                "and expected deliverables for the requested "
                "specialist agents.\n\n"
                f"USER GOAL:\n{original_task}\n\n"
                f"REQUESTED AGENTS:\n{', '.join(agent_ids)}"
            ),
            language=language,
            config=config,
            user_id=user_id,
            agent_id="manager_agent"
        )

        plan_text = manager_plan["result"]

        # Step 2: Run specialist agents sequentially.
        completed_steps = []

        for position, agent_id in enumerate(agent_ids, start=1):
            previous_results = []

            for step in completed_steps:
                previous_results.append(
                    f"AGENT: {step['agent']}\n"
                    f"RESULT:\n{step['result']}"
                )

            previous_context = (
                "\n\n".join(previous_results)
                if previous_results
                else "No previous specialist results."
            )

            handoff_task = (
                f"WORKFLOW ID: {workflow_id}\n"
                f"STEP: {position}\n\n"
                f"ORIGINAL USER GOAL:\n{original_task}\n\n"
                f"MANAGER COORDINATION PLAN:\n"
                f"{plan_text[:self.MAX_RESULT_LENGTH]}\n\n"
                f"PREVIOUS SPECIALIST RESULTS:\n"
                f"{previous_context}\n\n"
                "YOUR ASSIGNMENT:\n"
                "Complete your specialist contribution to the "
                "original goal. Use previous results where relevant. "
                "Clearly label assumptions and missing information. "
                "Do not claim external actions were performed."
            )

            result = self.task_manager.execute(
                task=handoff_task,
                language=language,
                config=config,
                user_id=user_id,
                agent_id=agent_id
            )

            completed_steps.append({
                "agent": agent_id,
                "task_id": result["task_id"],
                "status": result["status"],
                "result": result["result"]
            })

        # Step 3: Manager combines the specialist outputs.
        specialist_report = []

        for step in completed_steps:
            specialist_report.append(
                f"AGENT: {step['agent']}\n"
                f"RESULT:\n{step['result']}"
            )

        final_task = (
            "Prepare the unified final report for this workflow.\n\n"
            f"ORIGINAL USER GOAL:\n{original_task}\n\n"
            f"INITIAL MANAGER PLAN:\n{plan_text}\n\n"
            "SPECIALIST OUTPUTS:\n"
            + "\n\n".join(specialist_report)
            + "\n\nCombine the outputs, identify disagreements, "
            "missing information, assumptions, risks and "
            "recommended next actions. Do not claim that external "
            "actions or deliverables were completed unless the "
            "specialist outputs provide evidence."
        )

        final_result = self.task_manager.execute(
            task=final_task,
            language=language,
            config=config,
            user_id=user_id,
            agent_id="manager_agent"
        )

        return {
            "workflow_id": workflow_id,
            "status": "completed",
            "manager_plan": plan_text,
            "steps": completed_steps,
            "final_result": final_result["result"],
            "usage": final_result.get("usage")
        }
        
