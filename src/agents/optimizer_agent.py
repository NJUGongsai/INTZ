"""参数优化 Agent — 基于仿真结果推荐优化参数组合。"""

from src.agents.base_agent import BaseAgent
from prompts.loader import load_agent_prompt


class OptimizerAgent(BaseAgent):
    def __init__(self, llm=None, tools=None):
        cfg = load_agent_prompt("optimizer")
        super().__init__(llm=llm, role=cfg["role"], goal=cfg["goal"],
                         backstory=cfg["backstory"], tools=tools or [])
