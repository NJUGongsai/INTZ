# ZNT2 Phase 3 Batch 2: 批量对比 + 智能调度 Agent 设计文档

**日期**: 2026-05-24
**状态**: 待用户审核
**范围**: Phase 3 第二批 — 批量对比 Agent + 智能调度 Agent

---

## 1. 背景

Phase 3 Batch 1 完成了 DiagnosisAgent（自动诊断）和 OptimizerAgent（参数优化）。Batch 2 新增 2 个 Agent。

---

## 2. 批量对比 Agent（BatchCompareAgent）

### 2.1 触发方式

用户请求。触发示例：
- "对比 DO=2.0/2.5/3.0"
- "多组参数对比"
- "批量仿真"

### 2.2 功能

1. 解析用户指定的参数组合，或自动生成变化组合
2. 对每组参数调用 `RunSimulationTool.run()` 执行仿真
3. 汇总对比结果，生成对比报告（Markdown 表格）

### 2.3 输入

用户指定的参数组合，或从 MemoryStore 读取当前参数自动生成。

### 2.4 输出

写入 `memory.agent_outputs["batch_compare"]`：

```python
{
    "status": "success",
    "groups": [
        {"params": {"DO": 2.0}, "compliance": {"TCOD_达标率": 60, "TN_达标率": 50}},
        {"params": {"DO": 2.5}, "compliance": {"TCOD_达标率": 80, "TN_达标率": 70}},
    ],
    "best_group": 1,
    "comparison_report": "| DO | TCOD达标 | TN达标 |",
}
```

### 2.5 工具

新增 `src/tools/batch_sim_tool.py`：封装批量仿真逻辑，对每组参数调用 `RunSimulationTool.run()`，收集结果。

### 2.6 用户交互流程

```
🔵 对比 DO=2.0/2.5/3.0
  [批量对比] 运行 3 组仿真...
  [1/3] DO=2.0 ... 完成 (达标率 60%)
  [2/3] DO=2.5 ... 完成 (达标率 80%)
  [3/3] DO=3.0 ... 完成 (达标率 90%)
  [对比报告] 最优方案: DO=3.0 (达标率 90%)
  ✅ 报告: outputs/batch_xxx/comparison_report.md
```

---

## 3. 智能调度 Agent（SchedulerAgent）

### 3.1 触发方式

用户请求。触发示例：
- "帮我选参数"
- "推荐仿真配置"
- "智能调度"

### 3.2 功能

1. 读取进水数据特征（流量范围、COD 范围、SNHx 范围）
2. 基于数据特征推荐仿真行数
3. 推荐参数搜索范围

### 3.3 输入

从 MemoryStore 读取：
- 进水数据（通过 ReadInfluentDataTool.read()）
- 当前参数
- 历史仿真结果（如有）

### 3.4 输出

写入 `memory.agent_outputs["scheduler"]`：

```python
{
    "status": "success",
    "data_profile": {
        "rows": 297, "flow_range": "500-2000", "cod_range": "100-500",
    },
    "recommendations": {
        "sim_rows": 50,
        "param_ranges": {
            "DO": [1.5, 2.0, 2.5, 3.0],
            "IMLR": [30000, 35000, 40000],
        },
    },
}
```

### 3.5 用户交互流程

```
🔵 推荐仿真配置
  [智能调度] 分析进水数据...
  数据概况: 297 行, 流量 500-2000, COD 100-500
  推荐: 先跑前 50 行, DO 在 1.5-3.0 范围搜索
🔵 是否按推荐配置运行？(y/n)
```

---

## 4. 意图系统更新

### 4.1 新增意图

| 意图 | 触发示例 | 正则 |
|------|---------|------|
| `batch_compare` | "对比 DO=2.0/2.5"、"批量仿真" | `(对比|批量).*(参数|仿真)` |
| `scheduler` | "推荐配置"、"帮我选参数" | `(推荐|选择).*(配置|参数|仿真行)` |

### 4.2 Controller 路由

```python
"batch_compare": self._handle_batch_compare,
"scheduler": self._handle_scheduler,
```

---

## 5. 文件变更清单

### 新增文件
| 文件 | 说明 |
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

## 6. 验收标准

- [ ] BatchCompareAgent 用户指定参数组合后批量仿真并对比
- [ ] BatchCompareAgent 自动生成参数变化组合
- [ ] SchedulerAgent 分析进水数据推荐仿真配置
- [ ] 用户可确认应用推荐配置
- [ ] 意图识别支持 "对比"、"推荐配置" 等表达
- [ ] `pytest tests/` 全部通过
- [ ] README 更新
