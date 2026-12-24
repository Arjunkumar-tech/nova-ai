from app.agents.registry import AGENT_REGISTRY
from app.core.ai_gateway import AIGateway


class AgentManager:

    def execute(
        self,
        task,
        language,
        config,
        agent_id="general_assistant",
        conversation_history=None
    ):
        agent = AGENT_REGISTRY.get(agent_id)

        if not agent:
            raise ValueError("Unknown agent.")

        gateway = AIGateway(config)

        language_instruction = (
            "Respond in Hindi."
            if language == "hi"
            else "Respond in English."
        )

        messages = [
            {
                "role": "system",
                "content": (
                    agent["system_prompt"]
                    + " "
                    + language_instruction
                )
            }
        ]

        if conversation_history:
            messages.extend(conversation_history)
        else:
            messages.append({
                "role": "user",
                "content": task
            })

        result = gateway.chat(messages)

        return {
            "agent": agent_id,
            "result": result
        }
        
