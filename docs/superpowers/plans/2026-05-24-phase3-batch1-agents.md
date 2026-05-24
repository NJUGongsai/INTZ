# Phase 3 Batch 1: 异常诊断 + 参数优化 Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现 DiagnosisAgent（仿真后自动诊断）和 OptimizerAgent（用户请求时推荐参数），注册到 AgentRegistry，集成到 Controller。

**Architecture:** 两个新 Agent 继承 BaseAgent，通过 YAML prompt 定义角色，注册到 AgentRegistry。DiagnosisAgent 仿真后自动触发，OptimizerAgent 由用户意图触发。PipelineExecutor 统一编排。

**Tech Stack:** Python 3.10+, CrewAI, PyYAML, pytest

---

## 文件结构

### 新增文件
| 文件 | 职责 |
|------|------|
| `src/agents/diagnosis_agent.py` | DiagnosisAgent 类 |
| `src/agents/optimizer_agent.py` | OptimizerAgent 类 |
| `prompts/agents/diagnosis_agent.yaml` | 诊断 Agent prompt |
| `prompts/agents/optimizer_agent.yaml` | 优化 Agent prompt |
| `tests/test_diagnosis_agent.py` | 诊断 Agent 测试 |
| `tests/test_optimizer_agent.py` | 优化 Agent 测试 |

### 修改文件
| 文件 | 变更 |
|------|------|
| `src/intent_parser.py` | 添加 "optimize" 意图正则 |
| `src/orchestrator.py` | PipelineExecutor 步骤加入 diagnosis |
| `src/controller.py` | 添加 _handle_optimize |

---

## Task 1: DiagnosisAgent — Agent + YAML Prompt

**Files:**
- Create: `prompts/agents/diagnosis_agent.yaml`
- Create: `src/agents/diagnosis_agent.py`

- [ ] **Step 1: 创建 diagnosis_agent.yaml**

```yaml
role: "污水处理仿真诊断专家"
goal: |
  分析仿真结果，识别出水超标、能耗异常等问题，
  诊断根因并给出具体可操作的建议。

  重点关注：
  - 出水达标率（TCOD ≤ 40, SNHx ≤ 3, TN ≤ 15）
  - 能耗指标（AE 曝气 / PE 泵送 / ME 搅拌）
  - 控制参数合理性（DO 1.5-4.0, IMLR 20000-60000）

  输出格式（严格 JSON）：
  {
    "issues": [
      {"type": "超标/能耗/参数", "detail": "具体描述", "severity": "high/medium/low"}
    ],
    "root_causes": ["原因1", "原因2"],
    "suggestions": ["建议1", "建议2"]
  }

backstory: |
  你是拥有 20 年经验的污水处理工艺专家，擅长 AA/O 工艺优化。
  你通过分析运行数据快速定位问题，并给出可操作的改善建议。
```

- [ ] **Step 2: 创建 diagnosis_agent.py**

```python
"""异常诊断 Agent — 仿真后自动诊断出水超标和能耗异常。"""

from src.agents.base_agent import BaseAgent
from prompts.loader import load_agent_prompt


class DiagnosisAgent(BaseAgent):
    def __init__(self, llm=None, tools=None):
        cfg = load_agent_prompt("diagnosis")
        super().__init__(llm=llm, role=cfg["role"], goal=cfg["goal"],
                         backstory=cfg["backstory"], tools=tools or [])
```

- [ ] **Step 3: 验证 import**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -c "from src.agents.diagnosis_agent import DiagnosisAgent; print('OK')"
```

- [ ] **Step 4: Commit**

```bash
git add prompts/agents/diagnosis_agent.yaml src/agents/diagnosis_agent.py
git commit -m "feat: add DiagnosisAgent with YAML prompt"
```

---

## Task 2: OptimizerAgent — Agent + YAML Prompt

**Files:**
- Create: `prompts/agents/optimizer_agent.yaml`
- Create: `src/agents/optimizer_agent.py`

- [ ] **Step 1: 创建 optimizer_agent.yaml**

```yaml
role: "污水处理工艺参数优化专家"
goal: |
  基于仿真结果分析当前参数的不足，
  推荐 1-2 组优化参数组合，说明理由和预期效果。

  参数范围：
  - DO: 0.5-6.0 mg/L（典型 1.5-4.0）
  - IMLR: 10000-80000 m3/d（典型 20000-50000）
  - Carbon: 0-50 m3/d（典型 0-10）
  - V_CSTR/CSTR2/CSTR3/CSTR4: 100-10000 m3

  输出格式（严格 JSON）：
  {
    "recommendations": [
      {"params": {"DO": 2.5}, "reason": "提高 DO 改善硝化", "expected_improvement": "SNHx 达标率提升至 90%"}
    ],
    "current_score": 60,
    "expected_score": 85
  }

backstory: |
  你是污水处理工艺参数优化专家，擅长通过调整 DO、IMLR、碳源等
  关键参数来改善出水水质和降低运行成本。你基于数据驱动的分析
  给出具体数值建议，而非泛泛而谈。
```

- [ ] **Step 2: 创建 optimizer_agent.py**

```python
"""参数优化 Agent — 基于仿真结果推荐优化参数组合。"""

from src.agents.base_agent import BaseAgent
from prompts.loader import load_agent_prompt


class OptimizerAgent(BaseAgent):
    def __init__(self, llm=None, tools=None):
        cfg = load_agent_prompt("optimizer")
        super().__init__(llm=llm, role=cfg["role"], goal=cfg["goal"],
                         backstory=cfg["backstory"], tools=tools or [])
```

- [ ] **Step 3: 验证 import**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -c "from src.agents.optimizer_agent import OptimizerAgent; print('OK')"
```

- [ ] **Step 4: Commit**

```bash
git add prompts/agents/optimizer_agent.yaml src/agents/optimizer_agent.py
git commit -m "feat: add OptimizerAgent with YAML prompt"
```

---

## Task 3: PipelineExecutor 扩展 — 支持新 Agent 类型

**Files:**
- Modify: `src/pipeline_executor.py`

- [ ] **Step 1: 修改 _run_agent 方法**

当前 `_run_agent` 只处理 "report" 类型。需要扩展支持 "diagnosis" 和 "optimizer" 类型。

在 `src/pipeline_executor.py` 的 `_run_agent` 方法中，添加：

```python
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

    # 通用 fallback
    crew = Crew(agents=[agent.agent], tasks=[], verbose=False, memory=False)
    return str(crew.kickoff())
```

- [ ] **Step 2: 运行测试**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_pipeline_executor.py -v
```
Expected: 3 passed (existing tests still work)

- [ ] **Step 3: Commit**

```bash
git add src/pipeline_executor.py
git commit -m "feat: PipelineExecutor supports diagnosis and optimizer agents"
```

---

## Task 4: Task 定义 — diagnosis_task + optimizer_task

**Files:**
- Create: `src/tasks/diagnosis_task.py`
- Create: `src/tasks/optimizer_task.py`

- [ ] **Step 1: 创建 diagnosis_task.py**

```python
"""异常诊断 Task 定义。"""
from crewai import Task


def create_diagnosis_task(agent, diagnosis_input: str) -> Task:
    return Task(
        description=(
            f"你是污水处理仿真诊断专家。基于以下仿真数据，诊断出水超标和能耗异常问题。\n\n"
            f"仿真数据：\n{diagnosis_input}\n\n"
            f"请严格按以下 JSON 格式输出诊断结果：\n"
            f'{{"issues": [{{"type": "超标/能耗/参数", "detail": "描述", "severity": "high/medium/low"}}], '
            f'"root_causes": ["原因1"], "suggestions": ["建议1"]}}\n\n'
            f"如果没有异常，issues 为空数组，suggestions 中说明'全部达标，无需优化'。"
        ),
        expected_output="JSON 格式的诊断结果，包含 issues、root_causes、suggestions",
        agent=agent,
    )
```

- [ ] **Step 2: 创建 optimizer_task.py**

```python
"""参数优化 Task 定义。"""
from crewai import Task


def create_optimizer_task(agent, optimizer_input: str) -> Task:
    return Task(
        description=(
            f"你是污水处理工艺参数优化专家。基于以下仿真数据和当前参数，推荐优化方案。\n\n"
            f"数据：\n{optimizer_input}\n\n"
            f"请严格按以下 JSON 格式输出：\n"
            f'{{"recommendations": [{{"params": {{"DO": 2.5}}, "reason": "理由", '
            f'"expected_improvement": "预期效果"}}], '
            f'"current_score": 60, "expected_score": 85}}\n\n'
            f"推荐 1-2 组方案，每组只修改 1-2 个参数（不要同时改太多）。"
        ),
        expected_output="JSON 格式的优化方案，包含 recommendations、current_score、expected_score",
        agent=agent,
    )
```

- [ ] **Step 3: Commit**

```bash
git add src/tasks/diagnosis_task.py src/tasks/optimizer_task.py
git commit -m "feat: add diagnosis and optimizer task definitions"
```

---

## Task 5: 意图识别 + Controller 集成

**Files:**
- Modify: `src/intent_parser.py`
- Modify: `src/orchestrator.py`
- Modify: `src/controller.py`

- [ ] **Step 1: 修改 intent_parser.py — 添加 optimize 意图**

在 `parse_intent()` 的正则匹配层中，添加：

```python
    # optimize（参数优化）
    m = re.search(r"(优化|推荐|改进).*(参数|方案)", lower)
    if m:
        return UserIntent(intent="optimize", confidence=0.95,
                          response="好的，将分析仿真结果并推荐优化参数。")
```

在快捷匹配中添加：
```python
    if lower in ("优化参数", "推荐参数", "参数优化"):
        return UserIntent(intent="optimize", confidence=0.95,
                          response="好的，将分析仿真结果并推荐优化参数。")
```

- [ ] **Step 2: 修改 orchestrator.py — 仿真后自动诊断**

在 Stage 4 的 PipelineExecutor 步骤中，将 `["report"]` 改为 `["report", "diagnosis"]`：

```python
# 在 run_simulation_crew() 中
registry = AgentRegistry()
registry.register("report", OutputAgent)
registry.register("diagnosis", DiagnosisAgent)
executor = PipelineExecutor(registry, memory)
exec_result = executor.execute(["report", "diagnosis"])
```

需要在文件顶部添加 `from src.agents.diagnosis_agent import DiagnosisAgent`。

- [ ] **Step 3: 修改 controller.py — 添加 _handle_optimize**

在 Controller 类中添加 handler：

```python
def _handle_optimize(self, intent: UserIntent):
    if not self.session.last_stats:
        print("  ⚠️ 暂无仿真结果，请先运行仿真")
        return

    from src.memory_store import MemoryStore
    from src.agent_registry import AgentRegistry
    from src.pipeline_executor import PipelineExecutor
    from src.agents.optimizer_agent import OptimizerAgent

    memory = MemoryStore(
        sim_results=[],
        save_data=self.session.last_stats,
        current_params=self.session.get_params_snapshot(),
    )
    registry = AgentRegistry()
    registry.register("optimizer", OptimizerAgent)
    executor = PipelineExecutor(registry, memory)
    exec_result = executor.execute(["optimizer"])

    output = memory.agent_outputs.get("optimizer", {})
    if output.get("status") == "success":
        import json
        try:
            result = json.loads(output["output"])
            recs = result.get("recommendations", [])
            if not recs:
                print("  当前参数已是最优，无需调整。")
                return
            print(f"\n  [参数优化 Agent] 推荐方案：")
            for i, rec in enumerate(recs):
                params_str = ", ".join(f"{k}={v}" for k, v in rec["params"].items())
                print(f"    方案 {i+1}: {params_str}（{rec.get('reason', '')}）")

            confirm = input(f"  🔵 是否应用方案 1？(y/n): ").strip().lower()
            if confirm == "y":
                errors = self.session.apply_params(recs[0]["params"])
                if errors:
                    for err in errors:
                        print(f"  ❌ {err}")
                else:
                    print(f"  ✅ 参数已应用: {self.session.format_params_display()}")
        except (json.JSONDecodeError, KeyError):
            print(f"  ⚠️ 优化结果解析失败: {output.get('output', '')[:200]}")
    else:
        print(f"  ❌ 参数优化失败: {output.get('error', '未知错误')}")
```

在 `_get_handler` 中添加：
```python
"optimize": self._handle_optimize,
```

- [ ] **Step 4: 运行全部测试**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/ -v --tb=short
```
Expected: all passed

- [ ] **Step 5: Commit**

```bash
git add src/intent_parser.py src/orchestrator.py src/controller.py
git commit -m "feat: integrate diagnosis and optimizer agents into pipeline"
```

---

## Task 6: 集成测试 + README

**Files:**
- Create: `tests/test_diagnosis_agent.py`
- Create: `tests/test_optimizer_agent.py`
- Modify: `README.md`

- [ ] **Step 1: 创建 test_diagnosis_agent.py**

```python
"""DiagnosisAgent 测试。"""
import pytest
from unittest.mock import MagicMock


def test_diagnosis_agent_creation():
    """DiagnosisAgent 可以创建。"""
    from src.agents.diagnosis_agent import DiagnosisAgent
    agent = DiagnosisAgent(llm=MagicMock())
    assert agent.agent is not None


def test_diagnosis_registered():
    """DiagnosisAgent 可以注册到 AgentRegistry。"""
    from src.agent_registry import AgentRegistry
    from src.agents.diagnosis_agent import DiagnosisAgent
    registry = AgentRegistry()
    registry.register("diagnosis", DiagnosisAgent)
    assert "diagnosis" in registry.list_agents()
```

- [ ] **Step 2: 创建 test_optimizer_agent.py**

```python
"""OptimizerAgent 测试。"""
import pytest
from unittest.mock import MagicMock


def test_optimizer_agent_creation():
    from src.agents.optimizer_agent import OptimizerAgent
    agent = OptimizerAgent(llm=MagicMock())
    assert agent.agent is not None


def test_optimizer_registered():
    from src.agent_registry import AgentRegistry
    from src.agents.optimizer_agent import OptimizerAgent
    registry = AgentRegistry()
    registry.register("optimizer", OptimizerAgent)
    assert "optimizer" in registry.list_agents()
```

- [ ] **Step 3: 更新 README.md**

在 Agent 框架章节更新：

```markdown
| Agent | 状态 | 触发方式 |
|-------|------|---------|
| OutputAgent | ✅ | 仿真后自动 |
| DiagnosisAgent | ✅ | 仿真后自动 |
| OptimizerAgent | ✅ | 用户请求 |
| 批量对比 Agent | Phase 3 Batch 2 | 用户请求 |
| 智能调度 Agent | Phase 3 Batch 2 | 用户请求 |
```

更新路线图，标记 Batch 1 完成。

- [ ] **Step 4: 运行全部测试**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/ -v --tb=short
```
Expected: all passed

- [ ] **Step 5: Commit**

```bash
git add tests/test_diagnosis_agent.py tests/test_optimizer_agent.py README.md
git commit -m "feat: add agent tests and update README for Phase 3 Batch 1"
```
