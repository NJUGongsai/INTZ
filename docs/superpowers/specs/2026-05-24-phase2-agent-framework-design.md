# ZNT2 Phase 2 Agent 框架升级设计文档

**日期**: 2026-05-24
**状态**: 待用户审核
**范围**: Phase 2 — Agent 框架升级（不含新 Agent 实现）

---

## 1. 背景与目标

Phase 1 完成了架构重构（Controller 模式、配置外置、参数校验、正则意图识别）。当前系统只有 1 个 Agent（OutputAgent 生成分析报告），编排方式是线性 pipeline。

**Phase 2 目标**：构建可扩展的多 Agent 编排框架，支持 Phase 3 的 4 个新 Agent（参数优化、异常诊断、批量对比、智能调度）即插即用。

**约束**：
- 保留并扩展 CrewAI
- 部署环境：远程 Linux 服务器
- 面向生产发布

---

## 2. 设计内容

### 2.1 MemoryStore — Agent 间共享数据

所有 Agent 共享的上下文数据存储。Controller 创建，传给 PipelineExecutor。

```python
@dataclass
class MemoryStore:
    """Agent 间共享的上下文数据。"""
    sim_results: list[dict]          # 仿真结果
    save_data: dict                  # 保存数据（达标率、统计、异常）
    current_params: dict             # 当前仿真参数
    analysis_report: str             # 分析报告文本
    agent_outputs: dict[str, dict]   # 各 Agent 输出 (key=agent_name)
```

**数据流**：
- Orchestrator 写入 `sim_results`、`save_data`
- OutputAgent 读取 `save_data`，写入 `analysis_report`
- 未来：OptimizerAgent 读取 `sim_results` + `current_params`，写入 `agent_outputs["optimizer"]`

### 2.2 AgentRegistry — Agent 注册与发现

```python
class AgentRegistry:
    """Agent 工厂注册表，支持按名称惰性创建。"""

    def register(self, name: str, agent_factory: Callable[..., BaseAgent]) -> None:
        """注册 Agent 工厂函数。"""

    def get(self, name: str, **kwargs) -> BaseAgent:
        """获取 Agent 实例，传入 LLM 等参数。"""

    def list_agents(self) -> list[str]:
        """列出所有已注册的 Agent 名称。"""
```

**设计要点**：
- 注册的是工厂函数（不是实例），惰性创建
- `get()` 接受 `**kwargs` 传给工厂函数（如 `llm=get_llm()`）
- Phase 3 新 Agent 只需 `registry.register("optimizer", OptimizerAgent)` 即可

### 2.3 PipelineExecutor — 动态编排执行

```python
@dataclass
class ExecutionResult:
    success: bool
    completed_steps: list[str]
    failed_steps: list[str]
    agent_outputs: dict[str, dict]

class PipelineExecutor:
    """动态 Agent 编排器。"""

    def __init__(self, registry: AgentRegistry, memory: MemoryStore):
        ...

    def execute(self, steps: list[str], retry_count: int = 1) -> ExecutionResult:
        """按步骤执行 Agent，失败重试后跳过。"""
```

**执行流程**：
1. 从 `steps` 列表取出下一个 Agent 名称
2. 从 `registry.get(name)` 获取 Agent 实例
3. 执行 Agent（调用 CrewAI kickoff）
4. 失败时重试 `retry_count` 次
5. 仍失败则跳过，记录 `agent_outputs[name] = {"status": "failed", "error": "..."}`
6. 成功则写入 `memory.agent_outputs[name]`
7. 返回 `ExecutionResult`

**Controller 中的路由逻辑**（Phase 3 实现）：
```python
# 用户说 "跑仿真" → steps = ["simulation"]
# 用户说 "跑仿真并优化" → steps = ["simulation", "optimizer"]
# 用户说 "跑仿真并诊断" → steps = ["simulation", "diagnosis"]
# 默认仿真后 → steps = ["simulation", "report"]
```

### 2.4 Orchestrator 重构

当前 `run_simulation_crew()` 重构为：

**确定性阶段**（Stage 1-3）：保持直接调用工具，不走 Agent 框架。通过 MemoryStore 共享数据。

**LLM 阶段**（Stage 4）：通过 AgentRegistry + PipelineExecutor 执行。

```python
# 重构后的 orchestrator.py
def run_simulation_crew(input_excel, limit, start_row, ...) -> OrchestratorResult:
    memory = MemoryStore()

    # Stage 1-3: 确定性阶段，直接调用工具
    # ... (existing code, writes to memory.sim_results)

    # Stage 4: LLM 阶段，通过 PipelineExecutor 执行
    registry = AgentRegistry()
    registry.register("report", OutputAgent)

    executor = PipelineExecutor(registry, memory)
    result = executor.execute(["report"])

    # 保存报告
    ...
```

### 2.5 文件结构

```
src/
├── agent_registry.py      # AgentRegistry
├── pipeline_executor.py   # PipelineExecutor + ExecutionResult
├── memory_store.py        # MemoryStore
├── orchestrator.py        # 重构：使用 PipelineExecutor
├── controller.py          # 修改：路由逻辑支持多 Agent
└── agents/
    ├── base_agent.py      # 保持
    └── output_agent.py    # 保持（第一个注册的 Agent）
```

### 2.6 错误恢复机制

- 每个 Agent 执行前重试 `retry_count` 次（默认 1 次）
- 重试间隔：立即重试（无 delay）
- 失败后跳过，不阻塞后续 Agent
- `ExecutionResult` 记录成功/失败步骤

### 2.7 测试策略

| 测试文件 | 覆盖范围 |
|---------|---------|
| `tests/test_memory_store.py` | 创建、读写、字段默认值 |
| `tests/test_agent_registry.py` | 注册、获取、列出、未注册报错 |
| `tests/test_pipeline_executor.py` | 正常执行、重试、跳过、全部失败 |

---

## 3. 文件变更清单

### 新增文件
| 文件 | 说明 |
|------|------|
| `src/memory_store.py` | MemoryStore dataclass |
| `src/agent_registry.py` | AgentRegistry 类 |
| `src/pipeline_executor.py` | PipelineExecutor + ExecutionResult |
| `tests/test_memory_store.py` | MemoryStore 测试 |
| `tests/test_agent_registry.py` | AgentRegistry 测试 |
| `tests/test_pipeline_executor.py` | PipelineExecutor 测试 |

### 修改文件
| 文件 | 变更 |
|------|------|
| `src/orchestrator.py` | 使用 MemoryStore + PipelineExecutor |
| `src/controller.py` | 路由逻辑支持多 Agent 步骤 |

---

## 4. 验收标准

- [ ] `MemoryStore` 可创建，字段有合理默认值
- [ ] `AgentRegistry` 注册/获取/列出正常
- [ ] `PipelineExecutor` 正常执行步骤列表
- [ ] Agent 失败时重试后跳过，不阻塞
- [ ] `ExecutionResult` 记录成功/失败步骤
- [ ] 现有功能（跑仿真、生成报告）不受影响
- [ ] `pytest tests/` 全部通过
- [ ] README 更新

---

## 5. Phase 3 路线图（概要）

Phase 2 完成后，Phase 3 的新 Agent 只需：
1. 实现 Agent 类（继承 BaseAgent）
2. 注册到 AgentRegistry
3. 在 Controller 路由逻辑中添加步骤映射

新 Agent：
1. **参数优化 Agent** — 基于历史仿真结果推荐参数组合
2. **异常诊断 Agent** — 仿真失败/超标时自动诊断原因
3. **批量对比 Agent** — 多组参数仿真对比报告
4. **智能调度 Agent** — 自动选择仿真行数和参数范围
