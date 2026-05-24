"""DiagnosisAgent 测试。"""
import pytest
from unittest.mock import MagicMock, patch


def test_diagnosis_agent_creation():
    with patch("src.agents.base_agent.Agent") as MockAgent:
        MockAgent.return_value = MagicMock()
        from src.agents.diagnosis_agent import DiagnosisAgent
        agent = DiagnosisAgent(llm="fake-model")
        assert agent.agent is not None


def test_diagnosis_registered():
    from src.agent_registry import AgentRegistry
    from src.agents.diagnosis_agent import DiagnosisAgent
    registry = AgentRegistry()
    registry.register("diagnosis", DiagnosisAgent)
    assert "diagnosis" in registry.list_agents()
