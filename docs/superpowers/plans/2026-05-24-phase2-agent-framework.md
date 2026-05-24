# Phase 2: Agent 框架升级 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建 MemoryStore + AgentRegistry + PipelineExecutor 多 Agent 编排框架，支持 Phase 3 新 Agent 即插即用。

**Architecture:** 三个核心组件解耦：MemoryStore（共享数据）、AgentRegistry（Agent 注册发现）、PipelineExecutor（动态编排执行）。Orchestrator 重构为使用 PipelineExecutor 执行 LLM 阶段。

**Tech Stack:** Python 3.10+, CrewAI, dataclasses, pytest

---

## 文件结构

### 新增文件
| 文件 | 职责 |
|------|------|
| `src/memory_store.py` | MemoryStore dataclass — Agent 间共享数据 |
| `src/agent_registry.py` | AgentRegistry — Agent 注册与发现 |
| `src/pipeline_executor.py` | PipelineExecutor + ExecutionResult — 动态编排 |
| `tests/test_memory_store.py` | MemoryStore 测试 |
| `tests/test_agent_registry.py` | AgentRegistry 测试 |
| `tests/test_pipeline_executor.py` | PipelineExecutor 测试 |

### 修改文件
| 文件 | 变更 |
|------|------|
| `src/orchestrator.py` | 使用 MemoryStore + PipelineExecutor |
| `src/controller.py` | 路由逻辑支持多 Agent 步骤 |

---

## Task 1: MemoryStore — Agent 间共享数据

**Files:**
- Create: `src/memory_store.py`
- Create: `tests/test_memory_store.py`

- [ ] **Step 1: 写 test_memory_store.py**

```python
"""MemoryStore 测试。"""
import pytest


def test_memory_store_defaults():
    """默认值合理。"""
    from src.memory_store import MemoryStore
    m = MemoryStore()
    assert m.sim_results == []
    assert m.save_data == {}
    assert m.current_params == {}
    assert m.analysis_report == ""
    assert m.agent_outputs == {}


def test_memory_store_write_read():
    """写入后可读取。"""
    from src.memory_store import MemoryStore
    m = MemoryStore()
    m.sim_results = [{"Episode": 1, "Status": "success"}]
    m.save_data = {"compliance": {"TCOD_达标率": 80.0}}
    m.agent_outputs["diagnosis"] = {"status": "success", "result": "DO 不足"}
    assert m.sim_results[0]["Episode"] == 1
    assert m.save_data["compliance"]["TCOD_达标率"] == 80.0
    assert m.agent_outputs["diagnosis"]["result"] == "DO 不足"


def test_memory_store_from_simulation():
    """从仿真结果构建 MemoryStore。"""
    from src.memory_store import MemoryStore
    m = MemoryStore(
        sim_results=[{"Episode": 1}, {"Episode": 2}],
        current_params={"DO": 2.0, "V_CSTR3": 3000},
        save_data={"total": 2, "success": 2},
    )
    assert len(m.sim_results) == 2
    assert m.current_params["DO"] == 2.0
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_memory_store.py -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'src.memory_store'`

- [ ] **Step 3: 创建 src/memory_store.py**

```python
"""MemoryStore — Agent 间共享的上下文数据存储。"""

from dataclasses import dataclass, field


@dataclass
class MemoryStore:
    """所有 Agent 共享的上下文数据。"""

    sim_results: list[dict] = field(default_factory=list)
    save_data: dict = field(default_factory=dict)
    current_params: dict = field(default_factory=dict)
    analysis_report: str = ""
    agent_outputs: dict[str, dict] = field(default_factory=dict)
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_memory_store.py -v
```
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add src/memory_store.py tests/test_memory_store.py
git commit -m "feat: add MemoryStore for inter-agent shared data"
```

---

## Task 2: AgentRegistry — Agent 注册与发现

**Files:**
- Create: `src/agent_registry.py`
- Create: `tests/test_agent_registry.py`

- [ ] **Step 1: 写 test_agent_registry.py**

```python
"""AgentRegistry 测试。"""
import pytest
from unittest.mock import MagicMock


def test_register_and_get():
    """注册工厂函数后可获取实例。"""
    from src.agent_registry import AgentRegistry
    registry = AgentRegistry()

    mock_factory = MagicMock(return_value=MagicMock())
    registry.register("test_agent", mock_factory)

    agent = registry.get("test_agent", llm="mock_llm")
    mock_factory.assert_called_once_with(llm="mock_llm")
    assert agent is not None


def test_list_agents():
    """列出所有已注册 Agent。"""
    from src.agent_registry import AgentRegistry
    registry = AgentRegistry()
    registry.register("agent_a", MagicMock())
    registry.register("agent_b", MagicMock())

    names = registry.list_agents()
    assert "agent_a" in names
    assert "agent_b" in names
    assert len(names) == 2


def test_get_unregistered_raises():
    """获取未注册 Agent 抛出 KeyError。"""
    from src.agent_registry import AgentRegistry
    registry = AgentRegistry()
    with pytest.raises(KeyError):
        registry.get("nonexistent")


def test_overwrite_registration():
    """重复注册覆盖旧工厂。"""
    from src.agent_registry import AgentRegistry
    registry = AgentRegistry()
    factory_a = MagicMock(return_value="A")
    factory_b = MagicMock(return_value="B")

    registry.register("x", factory_a)
    registry.register("x", factory_b)

    result = registry.get("x")
    assert result == "B"
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_agent_registry.py -v
```
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: 创建 src/agent_registry.py**

```python
"""AgentRegistry — Agent 工厂注册表。"""

from typing import Any, Callable


class AgentRegistry:
    """Agent 工厂注册表，支持按名称惰性创建。"""

    def __init__(self):
        self._factories: dict[str, Callable[..., Any]] = {}

    def register(self, name: str, agent_factory: Callable[..., Any]) -> None:
        """注册 Agent 工厂函数。重复注册覆盖。"""
        self._factories[name] = agent_factory

    def get(self, name: str, **kwargs) -> Any:
        """获取 Agent 实例。未注册抛出 KeyError。"""
        if name not in self._factories:
            raise KeyError(f"Agent '{name}' 未注册。可用: {list(self._factories.keys())}")
        return self._factories[name](**kwargs)

    def list_agents(self) -> list[str]:
        """列出所有已注册 Agent 名称。"""
        return list(self._factories.keys())
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_agent_registry.py -v
```
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add src/agent_registry.py tests/test_agent_registry.py
git commit -m "feat: add AgentRegistry for agent discovery"
```

---

## Task 3: PipelineExecutor — 动态编排执行

**Files:**
- Create: `src/pipeline_executor.py`
- Create: `tests/test_pipeline_executor.py`

- [ ] **Step 1: 写 test_pipeline_executor.py**

```python
"""PipelineExecutor 测试。"""
import pytest
from unittest.mock import MagicMock, patch
from src.memory_store import MemoryStore
from src.agent_registry import AgentRegistry


def test_execute_single_step():
    """单步骤正常执行。"""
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
    """失败步骤被跳过，不影响后续。"""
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
    assert result.success is True  # 部分成功也算成功


def test_execute_all_fail():
    """全部失败时 success=False。"""
    registry = AgentRegistry()
    registry.register("bad", lambda **kwargs: (_ for _ in ()).throw(RuntimeError("fail")))

    memory = MemoryStore()

    from src.pipeline_executor import PipelineExecutor
    executor = PipelineExecutor(registry, memory, retry_count=0)
    result = executor.execute(["bad"])

    assert result.success is False
    assert "bad" in result.failed_steps
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_pipeline_executor.py -v
```
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: 创建 src/pipeline_executor.py**

```python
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
        # report Agent 使用分析任务
        if step_name == "report":
            analysis_input = json.dumps(self.memory.save_data, ensure_ascii=False, default=str)
            task = create_analysis_task(agent.agent, analysis_input)
            crew = Crew(agents=[agent.agent], tasks=[task], verbose=False, memory=False)
            return str(crew.kickoff())

        # 通用 Agent：创建 Crew 执行
        crew = Crew(agents=[agent.agent], tasks=[], verbose=False, memory=False)
        return str(crew.kickoff())
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_pipeline_executor.py -v
```
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add src/pipeline_executor.py tests/test_pipeline_executor.py
git commit -m "feat: add PipelineExecutor for dynamic agent orchestration"
```

---

## Task 4: Orchestrator 重构 — 使用 PipelineExecutor

**Files:**
- Modify: `src/orchestrator.py`

- [ ] **Step 1: 读取当前 orchestrator.py**

Read `src/orchestrator.py` to understand the current structure.

- [ ] **Step 2: 重构 Stage 4 使用 MemoryStore + PipelineExecutor**

在 `run_simulation_crew()` 中：

1. 创建 `MemoryStore` 实例
2. Stage 1-3 完成后写入 `memory.sim_results` 和 `memory.save_data`
3. Stage 4 使用 `AgentRegistry` + `PipelineExecutor` 替代直接 `Crew` 调用

```python
from src.memory_store import MemoryStore
from src.agent_registry import AgentRegistry
from src.pipeline_executor import PipelineExecutor

def run_simulation_crew(...) -> OrchestratorResult:
    memory = MemoryStore()
    # ... Stage 1-3 unchanged, writes to memory.sim_results ...

    # Stage 4: 使用 PipelineExecutor
    memory.save_data = save_data
    memory.sim_results = sim_results

    registry = AgentRegistry()
    registry.register("report", OutputAgent)
    executor = PipelineExecutor(registry, memory)
    exec_result = executor.execute(["report"])

    analysis_text = memory.agent_outputs.get("report", {}).get("output", "")
    # ... save report ...
```

- [ ] **Step 3: 验证 import 正常**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -c "from src.orchestrator import run_simulation_crew; print('OK')"
```

- [ ] **Step 4: 运行全部测试**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/ -v
```
Expected: all passed

- [ ] **Step 5: Commit**

```bash
git add src/orchestrator.py
git commit -m "refactor: orchestrator uses MemoryStore + PipelineExecutor"
```

---

## Task 5: Controller 路由扩展 + README

**Files:**
- Modify: `src/controller.py`
- Modify: `README.md`

- [ ] **Step 1: 修改 controller.py 路由逻辑**

在 `_handle_run` 中，仿真完成后通过 PipelineExecutor 执行报告 Agent：

```python
def _handle_run(self, intent: UserIntent):
    # ... existing param apply and simulation code ...

    if result.success:
        # 使用 PipelineExecutor 执行报告
        from src.memory_store import MemoryStore
        from src.agent_registry import AgentRegistry
        from src.pipeline_executor import PipelineExecutor

        memory = MemoryStore(
            sim_results=sim_results,  # 需要从 orchestrator 返回
            save_data=save_data,
            current_params=self.session.get_params_snapshot(),
        )
        registry = AgentRegistry()
        registry.register("report", OutputAgent)
        executor = PipelineExecutor(registry, memory)
        exec_result = executor.execute(["report"])

        # ... rest of existing code ...
```

- [ ] **Step 2: 运行全部测试**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/ -v
```
Expected: all passed

- [ ] **Step 3: 更新 README.md**

在 Agent 章节添加 Phase 2 完成状态：

```markdown
### Agent 框架

| 组件 | 状态 |
|------|------|
| MemoryStore | ✅ |
| AgentRegistry | ✅ |
| PipelineExecutor | ✅ |
| OutputAgent | ✅ |
| 参数优化 Agent | Phase 3 |
| 异常诊断 Agent | Phase 3 |
| 批量对比 Agent | Phase 3 |
| 智能调度 Agent | Phase 3 |
```

- [ ] **Step 4: Commit**

```bash
git add src/controller.py README.md
git commit -m "feat: controller uses PipelineExecutor, update README"
```

---

## Task 6: 集成验证

- [ ] **Step 1: 运行全部测试**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/ -v --tb=short
```
Expected: all passed

- [ ] **Step 2: 验证 AgentRegistry 注册**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -c "
from src.agent_registry import AgentRegistry
from src.agents.output_agent import OutputAgent
registry = AgentRegistry()
registry.register('report', OutputAgent)
print(f'Registered: {registry.list_agents()}')
"
```

- [ ] **Step 3: Final commit**

```bash
git add -A
git commit -m "chore: Phase 2 agent framework complete"
```
