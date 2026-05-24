from typing import Optional, Any
from crewai import Agent


class BaseAgent:
    """Agent 基类：lazy-init CrewAI Agent。"""

    def __init__(self, llm: Any, role: str, goal: str, backstory: str,
                 tools: Optional[list[Any]] = None, verbose: bool = False):
        self.llm = llm
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.tools = tools or []
        self.verbose = verbose
        self._agent: Optional[Agent] = None

    @property
    def agent(self) -> Agent:
        if self._agent is None:
            self._agent = Agent(
                role=self.role, goal=self.goal, backstory=self.backstory,
                tools=self.tools, llm=self.llm,
                verbose=self.verbose, allow_delegation=False,
            )
        return self._agent
