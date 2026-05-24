"""AgentRegistry 测试。"""
import pytest
from unittest.mock import MagicMock


def test_register_and_get():
    from src.agent_registry import AgentRegistry
    registry = AgentRegistry()
    mock_factory = MagicMock(return_value=MagicMock())
    registry.register("test_agent", mock_factory)
    agent = registry.get("test_agent", llm="mock_llm")
    mock_factory.assert_called_once_with(llm="mock_llm")
    assert agent is not None


def test_list_agents():
    from src.agent_registry import AgentRegistry
    registry = AgentRegistry()
    registry.register("agent_a", MagicMock())
    registry.register("agent_b", MagicMock())
    names = registry.list_agents()
    assert "agent_a" in names
    assert "agent_b" in names
    assert len(names) == 2


def test_get_unregistered_raises():
    from src.agent_registry import AgentRegistry
    registry = AgentRegistry()
    with pytest.raises(KeyError):
        registry.get("nonexistent")


def test_overwrite_registration():
    from src.agent_registry import AgentRegistry
    registry = AgentRegistry()
    factory_a = MagicMock(return_value="A")
    factory_b = MagicMock(return_value="B")
    registry.register("x", factory_a)
    registry.register("x", factory_b)
    result = registry.get("x")
    assert result == "B"
