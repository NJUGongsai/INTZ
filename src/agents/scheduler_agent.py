"""智能调度 Agent — 推荐仿真配置。"""

from src.agents.base_agent import BaseAgent
from prompts.loader import load_agent_prompt


class SchedulerAgent(BaseAgent):
    def __init__(self, llm=None, tools=None):
        cfg = load_agent_prompt("scheduler")
        super().__init__(llm=llm, role=cfg["role"], goal=cfg["goal"],
                         backstory=cfg["backstory"], tools=tools or [])
