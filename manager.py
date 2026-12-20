from app.agents.registry import AGENT_REGISTRY
from app.core.ai_gateway import AIGateway

class AgentManager:
    def execute(self, task, language, config, agent_id="general_assistant"):
        agent = AGENT_REGISTRY.get(agent_id)
        if not agent:
            raise ValueError("Unknown agent.")
        gateway = AIGateway(config)
        language_instruction = (
            "Respond in Hindi." if language == "hi" else "Respond in English."
        )
        result = gateway.chat([
            {"role": "system", "content": agent["system_prompt"] + " " + language_instruction},
            {"role": "user", "content": task}
        ])
        return {"agent": agent_id, "result": result}
