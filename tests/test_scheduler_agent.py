"""SchedulerAgent 测试。"""
import pytest
from unittest.mock import MagicMock, patch


def test_scheduler_agent_creation():
    from src.agents.scheduler_agent import SchedulerAgent
    with patch("crewai.Agent"):
        agent = SchedulerAgent(llm=MagicMock())
        assert agent is not None


def test_scheduler_registered():
    from src.agent_registry import AgentRegistry
    from src.agents.scheduler_agent import SchedulerAgent
    registry = AgentRegistry()
    registry.register("scheduler", SchedulerAgent)
    assert "scheduler" in registry.list_agents()
