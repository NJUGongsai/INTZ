"""批量对比 Agent — 多组参数仿真对比。"""

from src.agents.base_agent import BaseAgent
from prompts.loader import load_agent_prompt


class BatchCompareAgent(BaseAgent):
    def __init__(self, llm=None, tools=None):
        cfg = load_agent_prompt("batch_compare")
        super().__init__(llm=llm, role=cfg["role"], goal=cfg["goal"],
                         backstory=cfg["backstory"], tools=tools or [])
