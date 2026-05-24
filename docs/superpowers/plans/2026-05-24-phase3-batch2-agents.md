# Phase 3 Batch 2: 批量对比 + 智能调度 Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现 BatchCompareAgent（多组参数批量仿真对比）和 SchedulerAgent（推荐仿真配置），注册到 AgentRegistry，集成到 Controller。

**Architecture:** BatchCompareAgent 内部调用 RunSimulationTool.run() 执行批量仿真（确定性），LLM 用于解析参数组合和生成对比报告。SchedulerAgent 分析进水数据特征推荐仿真配置。两者都通过 PipelineExecutor 编排。

**Tech Stack:** Python 3.10+, CrewAI, pytest

---

## 文件结构

### 新增文件
| 文件 | 职责 |
|------|------|
| `src/agents/batch_compare_agent.py` | 批量对比 Agent |
| `src/agents/scheduler_agent.py` | 智能调度 Agent |
| `prompts/agents/batch_compare_agent.yaml` | 批量对比 prompt |
| `prompts/agents/scheduler_agent.yaml` | 智能调度 prompt |
| `src/tools/batch_sim_tool.py` | 批量仿真工具 |
| `src/tasks/batch_compare_task.py` | 批量对比 Task |
| `src/tasks/scheduler_task.py` | 智能调度 Task |
| `tests/test_batch_compare_agent.py` | 测试 |
| `tests/test_scheduler_agent.py` | 测试 |

### 修改文件
| 文件 | 变更 |
|------|------|
| `src/intent_parser.py` | 添加 batch_compare + scheduler 意图 |
| `src/controller.py` | 添加 _handle_batch_compare + _handle_scheduler |
| `README.md` | 更新 Agent 状态 |

---

## Task 1: Agent + YAML Prompt

**Files:**
- Create: `prompts/agents/batch_compare_agent.yaml`
- Create: `src/agents/batch_compare_agent.py`
- Create: `prompts/agents/scheduler_agent.yaml`
- Create: `src/agents/scheduler_agent.py`

- [ ] **Step 1: 创建 batch_compare_agent.yaml**

```yaml
role: "污水处理仿真对比分析专家"
goal: |
  对比多组参数的仿真结果，找出最优参数组合。
  分析各组的达标率、能耗、成本差异，给出推荐。

  输出格式（严格 JSON）：
  {
    "groups": [
      {"params": {"DO": 2.0}, "compliance": {"TCOD": 60, "TN": 50}, "energy": {"AE": 500}},
      {"params": {"DO": 2.5}, "compliance": {"TCOD": 80, "TN": 70}, "energy": {"AE": 550}}
    ],
    "best_group_index": 1,
    "comparison_summary": "DO=2.5 综合最优"
  }

backstory: |
  你是污水处理工艺对比分析专家，擅长通过多组仿真对比找出最优运行参数。
  你会综合考虑达标率、能耗、成本三个维度给出推荐。
```

- [ ] **Step 2: 创建 batch_compare_agent.py**

```python
"""批量对比 Agent — 多组参数仿真对比。"""

from src.agents.base_agent import BaseAgent
from prompts.loader import load_agent_prompt


class BatchCompareAgent(BaseAgent):
    def __init__(self, llm=None, tools=None):
        cfg = load_agent_prompt("batch_compare")
        super().__init__(llm=llm, role=cfg["role"], goal=cfg["goal"],
                         backstory=cfg["backstory"], tools=tools or [])
```

- [ ] **Step 3: 创建 scheduler_agent.yaml**

```yaml
role: "污水处理仿真调度专家"
goal: |
  分析进水数据特征，推荐最优仿真配置（行数、参数范围）。
  根据数据波动性和复杂度给出合理建议。

  输出格式（严格 JSON）：
  {
    "data_profile": {"rows": 297, "flow_range": "500-2000", "cod_range": "100-500"},
    "recommendations": {
      "sim_rows": 50,
      "param_ranges": {"DO": [1.5, 2.0, 2.5, 3.0], "IMLR": [30000, 35000, 40000]}
    }
  }

backstory: |
  你是污水处理仿真调度专家，擅长根据数据特征选择最优仿真策略。
  你会考虑数据量、波动性、计算成本来推荐仿真配置。
```

- [ ] **Step 4: 创建 scheduler_agent.py**

```python
"""智能调度 Agent — 推荐仿真配置。"""

from src.agents.base_agent import BaseAgent
from prompts.loader import load_agent_prompt


class SchedulerAgent(BaseAgent):
    def __init__(self, llm=None, tools=None):
        cfg = load_agent_prompt("scheduler")
        super().__init__(llm=llm, role=cfg["role"], goal=cfg["goal"],
                         backstory=cfg["backstory"], tools=tools or [])
```

- [ ] **Step 5: 验证 import**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -c "from src.agents.batch_compare_agent import BatchCompareAgent; print('OK')"
python3 -c "from src.agents.scheduler_agent import SchedulerAgent; print('OK')"
```

- [ ] **Step 6: Commit**

```bash
git add prompts/agents/batch_compare_agent.yaml src/agents/batch_compare_agent.py
git commit -m "feat: add BatchCompareAgent with YAML prompt"
git add prompts/agents/scheduler_agent.yaml src/agents/scheduler_agent.py
git commit -m "feat: add SchedulerAgent with YAML prompt"
```

---

## Task 2: 批量仿真工具 + Task 定义

**Files:**
- Create: `src/tools/batch_sim_tool.py`
- Create: `src/tasks/batch_compare_task.py`
- Create: `src/tasks/scheduler_task.py`

- [ ] **Step 1: 创建 batch_sim_tool.py**

```python
"""批量仿真工具 — 对多组参数执行仿真并收集结果。"""

from src.tools.sim_tool import RunSimulationTool
from src.tools.data_tool import ReadInfluentDataTool
from src.tools.output_tool import SaveResultsTool
from src.config.config import config


def run_batch_simulation(param_groups: list[dict], limit: int = None) -> list[dict]:
    """对多组参数执行仿真，返回每组的结果摘要。

    Args:
        param_groups: 参数组合列表，如 [{"DO": 2.0}, {"DO": 2.5}]
        limit: 每组仿真行数限制

    Returns:
        每组的参数 + 达标率 + 统计
    """
    sc = config.sumo

    # 读取进水数据
    data_result = ReadInfluentDataTool.read(sc.input_excel)
    if isinstance(data_result, str):
        raise RuntimeError(data_result)
    records = data_result["data"]
    if limit:
        records = records[:limit]

    results = []
    for i, params in enumerate(param_groups):
        # 合并默认参数和自定义参数
        do = params.get("DO", sc.do_fixed)
        imlr = params.get("IMLR", sc.imlr_fixed)
        carbon = params.get("Carbon", sc.carbon_fixed)

        # 执行仿真
        sim_results = RunSimulationTool.run(
            records, sc.runtime_dir,
            do, imlr, carbon,
            sc.do_sat, sc.v_cstr, sc.v_cstr2, sc.v_cstr3, sc.v_cstr4,
        )

        # 计算统计
        save_data = SaveResultsTool.save(sim_results, sc.output_dir)
        results.append({
            "group_index": i,
            "params": params,
            "compliance": save_data.get("compliance", {}),
            "statistics": save_data.get("statistics", {}),
            "total": save_data.get("total", 0),
            "success": save_data.get("success", 0),
        })

    return results
```

- [ ] **Step 2: 创建 batch_compare_task.py**

```python
"""批量对比 Task 定义。"""
from crewai import Task


def create_batch_compare_task(agent, compare_input: str) -> Task:
    return Task(
        description=(
            f"你是污水处理仿真对比分析专家。基于以下多组仿真结果，对比分析并推荐最优方案。\n\n"
            f"对比数据：\n{compare_input}\n\n"
            f"请严格按以下 JSON 格式输出：\n"
            f'{{"groups": [{{"params": {{"DO": 2.0}}, "compliance": {{"TCOD": 60}}, "energy": {{"AE": 500}}}}], '
            f'"best_group_index": 0, "comparison_summary": "最优方案说明"}}\n\n'
            f"综合考虑达标率、能耗、成本三个维度。"
        ),
        expected_output="JSON 格式对比结果，包含 groups、best_group_index、comparison_summary",
        agent=agent,
    )
```

- [ ] **Step 3: 创建 scheduler_task.py**

```python
"""智能调度 Task 定义。"""
from crewai import Task


def create_scheduler_task(agent, scheduler_input: str) -> Task:
    return Task(
        description=(
            f"你是污水处理仿真调度专家。基于以下进水数据特征，推荐仿真配置。\n\n"
            f"数据：\n{scheduler_input}\n\n"
            f"请严格按以下 JSON 格式输出：\n"
            f'{{"data_profile": {{"rows": 297, "flow_range": "500-2000"}}, '
            f'"recommendations": {{"sim_rows": 50, "param_ranges": {{"DO": [1.5, 2.0, 2.5]}}}}}}'
        ),
        expected_output="JSON 格式仿真配置推荐",
        agent=agent,
    )
```

- [ ] **Step 4: Commit**

```bash
git add src/tools/batch_sim_tool.py src/tasks/batch_compare_task.py src/tasks/scheduler_task.py
git commit -m "feat: add batch simulation tool and task definitions"
```

---

## Task 3: PipelineExecutor + 意图 + Controller 集成

**Files:**
- Modify: `src/pipeline_executor.py`
- Modify: `src/intent_parser.py`
- Modify: `src/controller.py`

- [ ] **Step 1: 修改 pipeline_executor.py**

在 `_run_agent` 中添加 "batch_compare" 和 "scheduler" 分支：

```python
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
```

- [ ] **Step 2: 修改 intent_parser.py**

添加快捷匹配：
```python
    if lower in ("批量对比", "多组对比", "参数对比"):
        return UserIntent(intent="batch_compare", confidence=0.95,
                          response="好的，将执行多组参数仿真对比。")

    if lower in ("推荐配置", "帮我选参数", "智能调度"):
        return UserIntent(intent="scheduler", confidence=0.95,
                          response="好的，将分析数据并推荐仿真配置。")
```

添加正则匹配：
```python
    m = re.search(r"(对比|批量).*(参数|仿真)", lower)
    if m:
        return UserIntent(intent="batch_compare", confidence=0.95,
                          response="好的，将执行多组参数仿真对比。")

    m = re.search(r"(推荐|选择).*(配置|参数|仿真行)", lower)
    if m:
        return UserIntent(intent="scheduler", confidence=0.95,
                          response="好的，将分析数据并推荐仿真配置。")
```

- [ ] **Step 3: 修改 controller.py**

添加两个 handler：

```python
    def _handle_batch_compare(self, intent: UserIntent):
        """批量对比：解析参数组合，执行批量仿真，生成对比报告。"""
        import re
        # 尝试从 intent.query_text 或 response 中提取参数组合
        # 简化实现：使用 PipelineExecutor
        from src.memory_store import MemoryStore
        from src.agent_registry import AgentRegistry
        from src.pipeline_executor import PipelineExecutor
        from src.agents.batch_compare_agent import BatchCompareAgent
        from src.tools.batch_sim_tool import run_batch_simulation

        print("  [批量对比] 执行中...")
        try:
            # 默认：对比当前参数的 DO 变化
            param_groups = [
                {"DO": max(0.5, self.session.current_params["DO"] - 0.5)},
                {"DO": self.session.current_params["DO"]},
                {"DO": min(6.0, self.session.current_params["DO"] + 0.5)},
            ]
            batch_results = run_batch_simulation(param_groups, limit=10)

            memory = MemoryStore(
                save_data={"batch_results": batch_results},
                current_params=self.session.get_params_snapshot(),
            )
            registry = AgentRegistry()
            registry.register("batch_compare", BatchCompareAgent)
            executor = PipelineExecutor(registry, memory)
            exec_result = executor.execute(["batch_compare"])

            output = memory.agent_outputs.get("batch_compare", {})
            if output.get("status") == "success":
                print(f"  ✅ 对比完成，最优方案已记录")
            else:
                print(f"  ❌ 对比失败: {output.get('error', '未知')}")
        except Exception as e:
            print(f"  ❌ 批量对比失败: {e}")

    def _handle_scheduler(self, intent: UserIntent):
        """智能调度：分析数据推荐仿真配置。"""
        from src.memory_store import MemoryStore
        from src.agent_registry import AgentRegistry
        from src.pipeline_executor import PipelineExecutor
        from src.agents.scheduler_agent import SchedulerAgent

        print("  [智能调度] 分析进水数据...")
        memory = MemoryStore(
            current_params=self.session.get_params_snapshot(),
        )
        registry = AgentRegistry()
        registry.register("scheduler", SchedulerAgent)
        executor = PipelineExecutor(registry, memory)
        exec_result = executor.execute(["scheduler"])

        output = memory.agent_outputs.get("scheduler", {})
        if output.get("status") == "success":
            import json
            try:
                result = json.loads(output["output"])
                recs = result.get("recommendations", {})
                sim_rows = recs.get("sim_rows", "全部")
                print(f"  推荐: 先跑前 {sim_rows} 行")
                confirm = input("  🔵 是否按推荐配置运行？(y/n): ").strip().lower()
                if confirm == "y":
                    intent.run_limit = sim_rows
                    self._handle_run(intent)
            except (json.JSONDecodeError, KeyError):
                print(f"  ⚠️ 结果解析失败")
        else:
            print(f"  ❌ 调度失败: {output.get('error', '未知')}")
```

在 `_get_handler` 中添加：
```python
"batch_compare": self._handle_batch_compare,
"scheduler": self._handle_scheduler,
```

- [ ] **Step 4: 运行全部测试**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/ -v --tb=short
```

- [ ] **Step 5: Commit**

```bash
git add src/pipeline_executor.py src/intent_parser.py src/controller.py
git commit -m "feat: integrate batch compare and scheduler agents"
```

---

## Task 4: 测试 + README

**Files:**
- Create: `tests/test_batch_compare_agent.py`
- Create: `tests/test_scheduler_agent.py`
- Modify: `README.md`

- [ ] **Step 1: 创建测试文件**

`tests/test_batch_compare_agent.py`:
```python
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
```

`tests/test_scheduler_agent.py`:
```python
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
```

- [ ] **Step 2: 更新 README.md**

更新 Agent 状态表：
```markdown
| Agent | 状态 | 触发方式 |
|-------|------|---------|
| OutputAgent | ✅ | 仿真后自动 |
| DiagnosisAgent | ✅ | 仿真后自动 |
| OptimizerAgent | ✅ | 用户请求 |
| BatchCompareAgent | ✅ | 用户请求（"对比参数"） |
| SchedulerAgent | ✅ | 用户请求（"推荐配置"） |
```

更新对话类型表，添加：
```markdown
| 批量对比 | "对比 DO=2.0/2.5/3.0"、"多组参数对比" |
| 智能调度 | "推荐仿真配置"、"帮我选参数" |
```

更新路线图，标记 Phase 3 全部完成。

- [ ] **Step 3: 运行全部测试**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/ -v --tb=short
```

- [ ] **Step 4: Commit**

```bash
git add tests/test_batch_compare_agent.py tests/test_scheduler_agent.py README.md
git commit -m "feat: add agent tests and update README for Phase 3 Batch 2"
```
