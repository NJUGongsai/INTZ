"""BatchCompareAgent 测试。"""
import pytest
from unittest.mock import MagicMock, patch


def test_batch_compare_agent_creation():
    from src.agents.batch_compare_agent import BatchCompareAgent
    with patch("crewai.Agent"):
        agent = BatchCompareAgent(llm=MagicMock())
        assert agent is not None


def test_batch_compare_registered():
    from src.agent_registry import AgentRegistry
    from src.agents.batch_compare_agent import BatchCompareAgent
    registry = AgentRegistry()
    registry.register("batch_compare", BatchCompareAgent)
    assert "batch_compare" in registry.list_agents()
