from .base_agent import BaseAgent
from prompts.loader import load_agent_prompt


class DataAgent(BaseAgent):
    def __init__(self, llm, tools=None):
        cfg = load_agent_prompt("data")
        super().__init__(llm=llm, role=cfg["role"], goal=cfg["goal"],
                         backstory=cfg["backstory"], tools=tools or [])
