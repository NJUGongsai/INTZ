# ZNT2 Phase 3 Batch 1: 异常诊断 + 参数优化 Agent 设计文档

**日期**: 2026-05-24
**状态**: 待用户审核
**范围**: Phase 3 第一批 — 异常诊断 Agent + 参数优化 Agent

---

## 1. 背景

Phase 2 完成了 Agent 框架（MemoryStore + AgentRegistry + PipelineExecutor）。当前只有 OutputAgent（分析报告）。Phase 3 第一批新增 2 个 Agent。

---

## 2. 异常诊断 Agent（DiagnosisAgent）

### 2.1 触发方式

仿真完成后自动运行。PipelineExecutor 执行步骤变为 `["simulation", "diagnosis", "report"]`。

### 2.2 输入

从 MemoryStore 读取：
- `sim_results` — 仿真结果列表
- `save_data` — 达标率、统计、异常 episode
- `current_params` — 当前仿真参数

### 2.3 输出

写入 `memory.agent_outputs["diagnosis"]`：

```python
{
    "status": "success",
    "issues": [
        {"type": "超标", "episodes": [2,5], "metric": "SNHx", "avg": 4.2, "limit": 3},
        {"type": "能耗偏高", "metric": "AE", "avg": 650, "suggestion": "降低 DO"},
    ],
    "root_causes": ["DO 设定偏低 (2.0 mg/L)，氨氮硝化不充分"],
    "suggestions": ["将 DO 提高到 2.5-3.0 mg/L"],
}
```

### 2.4 Agent 定义

继承 BaseAgent，从 `prompts/agents/diagnosis_agent.yaml` 加载 prompt。

### 2.5 Prompt 设计（YAML）

```yaml
role: "污水处理仿真诊断专家"
goal: |
  分析仿真结果，识别出水超标、能耗异常等问题，
  诊断根因并给出具体可操作的建议。
backstory: |
  你是污水处理工艺专家，擅长分析 AA/O 工艺的运行数据。
  你会关注出水达标率（TCOD/SNHx/TN）、能耗指标（AE/PE/ME）、
  以及控制参数（DO/IMLR/碳源）的合理性。
```

### 2.6 错误处理

- 无超标 episode 时：输出 "全部达标，无需诊断"
- LLM 调用失败时：PipelineExecutor 重试后跳过

---

## 3. 参数优化 Agent（OptimizerAgent）

### 3.1 触发方式

用户请求时运行。新增 intent: "optimize"。

触发示例：
- "优化参数"
- "推荐参数"
- "怎么提高达标率"

### 3.2 输入

从 MemoryStore 读取：
- `sim_results` — 最近仿真结果
- `current_params` — 当前参数
- `save_data` — 达标率和统计

### 3.3 输出

写入 `memory.agent_outputs["optimizer"]`：

```python
{
    "status": "success",
    "recommendations": [
        {"params": {"DO": 2.5, "IMLR": 40000}, "reason": "提高 DO 和 IMLR 改善硝化"},
        {"params": {"Carbon": 1.0}, "reason": "增加碳源改善反硝化"},
    ],
    "current_score": 60,
    "expected_score": 85,
}
```

### 3.4 用户确认流程

Controller 中实现：
```
[参数优化 Agent] 推荐方案：
  方案 1: DO=2.5, IMLR=40000（预期达标率 85%）
  方案 2: Carbon=1.0（预期达标率 75%）
🔵 是否应用方案 1？(y/n)
```

用户输入 `y` → `session.apply_params(recommendations[0]["params"])`
用户输入 `n` → 不做任何修改

### 3.5 Agent 定义

继承 BaseAgent，从 `prompts/agents/optimizer_agent.yaml` 加载 prompt。

### 3.6 Prompt 设计（YAML）

```yaml
role: "污水处理工艺参数优化专家"
goal: |
  基于仿真结果分析当前参数的不足，
  推荐 1-2 组优化参数组合，说明理由和预期效果。
backstory: |
  你熟悉 AA/O 工艺的参数调控：
  - DO 影响硝化效果（氨氮去除）
  - IMLR 影响反硝化效果（总氮去除）
  - 碳源影响反硝化效率
  - CSTR 体积影响水力停留时间
  你会基于数据给出具体数值建议，而非泛泛而谈。
```

---

## 4. 意图系统更新

### 4.1 新增 "optimize" 意图

正则匹配：
```python
# 在 intent_parser.py 中添加
m = re.search(r"(优化|推荐|改进).*(参数|方案)", lower)
if m:
    return UserIntent(intent="optimize", confidence=0.95,
                      response="好的，将分析仿真结果并推荐优化参数。")
```

快捷匹配：
```python
if lower in ("优化参数", "推荐参数", "参数优化"):
    return UserIntent(intent="optimize", confidence=0.95, ...)
```

### 4.2 Controller 路由更新

```python
# 新增 handler
def _handle_optimize(self, intent: UserIntent):
    if not self.session.last_stats:
        print("  ⚠️ 暂无仿真结果，请先运行仿真")
        return
    # 通过 PipelineExecutor 运行 optimizer Agent
    ...

# 仿真后自动触发诊断
def _handle_run(self, intent: UserIntent):
    # ... 仿真 ...
    # steps = ["report", "diagnosis"]  (diagnosis 自动触发)
```

---

## 5. 文件变更清单

### 新增文件
| 文件 | 说明 |
|------|------|
| `src/agents/diagnosis_agent.py` | 异常诊断 Agent |
| `src/agents/optimizer_agent.py` | 参数优化 Agent |
| `prompts/agents/diagnosis_agent.yaml` | 诊断 Agent prompt |
| `prompts/agents/optimizer_agent.yaml` | 优化 Agent prompt |
| `tests/test_diagnosis_agent.py` | 诊断 Agent 测试 |
| `tests/test_optimizer_agent.py` | 优化 Agent 测试 |

### 修改文件
| 文件 | 变更 |
|------|------|
| `src/intent_parser.py` | 添加 "optimize" 意图正则 |
| `src/controller.py` | 添加 _handle_optimize + 仿真后自动诊断 |
| `src/orchestrator.py` | PipelineExecutor 步骤加入 diagnosis |

---

## 6. 验收标准

- [ ] DiagnosisAgent 仿真后自动运行，输出诊断结果
- [ ] OptimizerAgent 用户请求时运行，推荐参数方案
- [ ] 用户可确认应用优化方案
- [ ] 无超标时诊断输出 "全部达标"
- [ ] 意图识别支持 "优化参数" 等表达
- [ ] 现有功能不受影响
- [ ] `pytest tests/` 全部通过
