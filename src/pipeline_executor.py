"""PipelineExecutor — 动态 Agent 编排器。"""

import json
from dataclasses import dataclass, field
from typing import Any

from crewai import Crew
from src.agent_registry import AgentRegistry
from src.memory_store import MemoryStore
from src.tasks.output_task import create_analysis_task
from src.config.llm import get_llm


@dataclass
class ExecutionResult:
    """编排执行结果。"""
    success: bool = True
    completed_steps: list[str] = field(default_factory=list)
    failed_steps: list[str] = field(default_factory=list)
    agent_outputs: dict[str, dict] = field(default_factory=dict)


class PipelineExecutor:
    """动态 Agent 编排器。按步骤执行 Agent，失败重试后跳过。"""

    def __init__(self, registry: AgentRegistry, memory: MemoryStore,
                 retry_count: int = 1):
        self.registry = registry
        self.memory = memory
        self.retry_count = retry_count

    def execute(self, steps: list[str]) -> ExecutionResult:
        """按步骤执行 Agent。"""
        result = ExecutionResult()

        for step_name in steps:
            success = self._execute_step(step_name, result)
            if success:
                result.completed_steps.append(step_name)
            else:
                result.failed_steps.append(step_name)

        result.success = len(result.completed_steps) > 0
        return result

    def _execute_step(self, step_name: str, result: ExecutionResult) -> bool:
        """执行单个步骤，支持重试。返回是否成功。"""
        for attempt in range(self.retry_count + 1):
            try:
                agent = self.registry.get(step_name, llm=get_llm())
                output = self._run_agent(step_name, agent)
                self.memory.agent_outputs[step_name] = {
                    "status": "success", "output": output,
                }
                return True
            except Exception as e:
                if attempt < self.retry_count:
                    continue
                self.memory.agent_outputs[step_name] = {
                    "status": "failed", "error": str(e),
                }
                return False
        return False

    def _run_agent(self, step_name: str, agent: Any) -> str:
        """执行 Agent 并返回输出。"""
        if step_name == "report":
            analysis_input = json.dumps(self.memory.save_data, ensure_ascii=False, default=str)
            task = create_analysis_task(agent.agent, analysis_input)
            crew = Crew(agents=[agent.agent], tasks=[task], verbose=False, memory=False)
            return str(crew.kickoff())

        if step_name == "diagnosis":
            from src.tasks.diagnosis_task import create_diagnosis_task
            diagnosis_input = json.dumps({
                "save_data": self.memory.save_data,
                "current_params": self.memory.current_params,
                "sim_results_count": len(self.memory.sim_results),
            }, ensure_ascii=False, default=str)
            task = create_diagnosis_task(agent.agent, diagnosis_input)
            crew = Crew(agents=[agent.agent], tasks=[task], verbose=False, memory=False)
            return str(crew.kickoff())

        if step_name == "optimizer":
            from src.tasks.optimizer_task import create_optimizer_task
            optimizer_input = json.dumps({
                "save_data": self.memory.save_data,
                "current_params": self.memory.current_params,
                "sim_results_count": len(self.memory.sim_results),
            }, ensure_ascii=False, default=str)
            task = create_optimizer_task(agent.agent, optimizer_input)
            crew = Crew(agents=[agent.agent], tasks=[task], verbose=False, memory=False)
            return str(crew.kickoff())

        if step_name == "batch_compare":
            from src.tasks.batch_compare_task import create_batch_compare_task
            batch_input = json.dumps({
                "current_params": self.memory.current_params,
                "save_data": self.memory.save_data,
            }, ensure_ascii=False, default=str)
            task = create_batch_compare_task(agent.agent, batch_input)
            crew = Crew(agents=[agent.agent], tasks=[task], verbose=False, memory=False)
            return str(crew.kickoff())

        if step_name == "scheduler":
            from src.tasks.scheduler_task import create_scheduler_task
            scheduler_input = json.dumps({
                "current_params": self.memory.current_params,
                "save_data": self.memory.save_data,
            }, ensure_ascii=False, default=str)
            task = create_scheduler_task(agent.agent, scheduler_input)
            crew = Crew(agents=[agent.agent], tasks=[task], verbose=False, memory=False)
            return str(crew.kickoff())

        crew = Crew(agents=[agent.agent], tasks=[], verbose=False, memory=False)
        return str(crew.kickoff())
