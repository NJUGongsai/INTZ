from .base_agent import BaseAgent
from prompts.loader import load_agent_prompt


class PrepAgent(BaseAgent):
    def __init__(self, llm, tools=None):
        cfg = load_agent_prompt("prep")
        super().__init__(llm=llm, role=cfg["role"], goal=cfg["goal"],
                         backstory=cfg["backstory"], tools=tools or [])
