"""PipelineExecutor 测试。"""
import pytest
from unittest.mock import MagicMock, patch
from src.memory_store import MemoryStore
from src.agent_registry import AgentRegistry


def test_execute_single_step():
    registry = AgentRegistry()
    mock_agent = MagicMock()
    mock_agent.agent = MagicMock()
    mock_task = MagicMock()
    mock_crew = MagicMock()
    mock_crew.kickoff.return_value = "报告内容"

    registry.register("report", lambda llm=None: mock_agent)

    memory = MemoryStore(save_data={"total": 10, "success": 8})

    from src.pipeline_executor import PipelineExecutor
    with patch("src.pipeline_executor.Crew", return_value=mock_crew), \
         patch("src.pipeline_executor.create_analysis_task", return_value=mock_task):
        executor = PipelineExecutor(registry, memory)
        result = executor.execute(["report"])

    assert result.success is True
    assert "report" in result.completed_steps
    assert len(result.failed_steps) == 0


def test_execute_skips_failed_step():
    registry = AgentRegistry()

    def failing_factory(**kwargs):
        raise RuntimeError("Agent 创建失败")

    mock_agent = MagicMock()
    mock_agent.agent = MagicMock()
    mock_task = MagicMock()

    registry.register("bad_agent", failing_factory)
    registry.register("good_agent", lambda llm=None: mock_agent)

    memory = MemoryStore(save_data={"total": 10})

    from src.pipeline_executor import PipelineExecutor
    with patch("src.pipeline_executor.Crew") as mock_crew_cls, \
         patch("src.pipeline_executor.create_analysis_task", return_value=mock_task):
        mock_crew_cls.return_value.kickoff.return_value = "OK"
        executor = PipelineExecutor(registry, memory, retry_count=0)
        result = executor.execute(["bad_agent", "good_agent"])

    assert "bad_agent" in result.failed_steps
    assert "good_agent" in result.completed_steps
    assert result.success is True


def test_execute_all_fail():
    registry = AgentRegistry()
    registry.register("bad", lambda **kwargs: (_ for _ in ()).throw(RuntimeError("fail")))

    memory = MemoryStore()

    from src.pipeline_executor import PipelineExecutor
    executor = PipelineExecutor(registry, memory, retry_count=0)
    result = executor.execute(["bad"])

    assert result.success is False
    assert "bad" in result.failed_steps
