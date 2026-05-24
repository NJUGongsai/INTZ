"""OptimizerAgent 测试。"""
import pytest
from unittest.mock import MagicMock, patch


def test_optimizer_agent_creation():
    with patch("src.agents.base_agent.Agent") as MockAgent:
        MockAgent.return_value = MagicMock()
        from src.agents.optimizer_agent import OptimizerAgent
        agent = OptimizerAgent(llm="fake-model")
        assert agent.agent is not None


def test_optimizer_registered():
    from src.agent_registry import AgentRegistry
    from src.agents.optimizer_agent import OptimizerAgent
    registry = AgentRegistry()
    registry.register("optimizer", OptimizerAgent)
    assert "optimizer" in registry.list_agents()
