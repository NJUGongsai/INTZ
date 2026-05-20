from abc import ABC, abstractmethod
from typing import Optional, List, Any
from crewai import Agent


class BaseAgent(ABC):
    def __init__(self, llm, role: str, goal: str, backstory: str,
                 tools: Optional[List[Any]] = None, verbose: bool = False):
        self.llm = llm
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.tools = tools or []
        self.verbose = verbose
        self._agent: Optional[Agent] = None

    def create_agent(self, **overrides) -> Agent:
        if self._agent is None:
            kwargs = dict(
                role=self.role, goal=self.goal, backstory=self.backstory,
                tools=self.tools, llm=self.llm,
                verbose=self.verbose, allow_delegation=False,
            )
            kwargs.update(overrides)
            self._agent = Agent(**kwargs)
        return self._agent

    @property
    def agent(self) -> Agent:
        return self.create_agent()
