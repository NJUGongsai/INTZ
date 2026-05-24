"""异常诊断 Agent — 仿真后自动诊断出水超标和能耗异常。"""

from src.agents.base_agent import BaseAgent
from prompts.loader import load_agent_prompt


class DiagnosisAgent(BaseAgent):
    def __init__(self, llm=None, tools=None):
        cfg = load_agent_prompt("diagnosis")
        super().__init__(llm=llm, role=cfg["role"], goal=cfg["goal"],
                         backstory=cfg["backstory"], tools=tools or [])
