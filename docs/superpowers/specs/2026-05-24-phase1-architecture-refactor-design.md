# ZNT2 Phase 1 架构重构设计文档

**日期**: 2026-05-24
**状态**: 待用户审核
**范围**: Phase 1 — 架构重构（不含新 Agent 实现）

---

## 1. 背景与目标

ZNT2 是基于 CrewAI 的污水处理厂 SUMO 仿真多智能体系统。当前已完成初步优化（死代码清理、性能修复、代码质量提升），但架构层面仍有问题需要解决，为后续多 Agent 扩展铺路。

**Phase 1 目标**：重构基础设施，使代码结构清晰、可测试、可部署，为 Phase 2（Agent 框架升级）和 Phase 3（新 Agent 实现）打下坚实基础。

**约束**：
- 部署环境：远程 Linux 服务器
- 保留并扩展 CrewAI 多智能体框架
- 面向生产发布，需要完善错误处理和测试

---

## 2. 设计内容

### 2.1 main.py 解耦 → Controller 模式

**现状**：main.py 287 行，Session Context + 意图分发 + 参数应用 + 结果处理全在一个 while 循环里。

**设计**：拆分为 3 层。

| 文件 | 职责 | 预估行数 |
|------|------|---------|
| `main.py` | 入口：启动 banner + 调 `controller.run()` | ~30 |
| `src/controller.py` | 交互循环 + 意图分发 + handler 调用 | ~120 |
| `src/session.py` | `SessionContext` 类 + 参数管理 + 参数校验 | ~100 |

**controller.py 核心逻辑**：
```python
class Controller:
    def __init__(self):
        self.session = SessionContext()

    def run(self):
        self._print_banner()
        while True:
            user_input = input("🔵 请输入请求: ").strip()
            intent = self._parse_intent(user_input)
            handler = self._get_handler(intent.intent)
            handler(intent)
```

**session.py 核心逻辑**：
```python
class SessionContext:
    current_params: dict
    last_result: OrchestratorResult | None
    last_stats: dict
    last_results_json: str

    def apply_params(self, params: dict) -> list[str]:
        """应用参数修改，返回变更描述列表。越界参数拒绝并返回错误。"""

    def validate_param(self, key: str, value: float) -> str | None:
        """校验参数范围，返回错误信息或 None。"""
```

### 2.2 SUMO 单例 → 惰性工厂

**现状**：`dynamita/scheduler.py` 末尾 `sumo = SumoScheduler()`，import 时加载 DLL。

**设计**：
```python
# dynamita/scheduler.py
_sumo_instance = None

def get_sumo() -> SumoScheduler:
    """获取 SUMO 调度器单例，首次调用时加载 DLL。"""
    global _sumo_instance
    if _sumo_instance is None:
        _sumo_instance = SumoScheduler()
    return _sumo_instance
```

`sim_tool.py` 中所有 `ds.sumo` 引用改为 `ds.get_sumo()`。

### 2.3 参数校验

在 `session.py` 中定义参数边界：
```python
PARAM_BOUNDS = {
    "DO": (0.0, 10.0, "溶解氧 (mg/L)"),
    "IMLR": (0, 200000, "内循环流量 (m3/d)"),
    "Carbon": (0, 100, "碳源投加 (m3/d)"),
    "V_CSTR": (100, 10000, "厌氧池体积 (m3)"),
    "V_CSTR2": (100, 10000, "缺氧池体积 (m3)"),
    "V_CSTR3": (100, 10000, "好氧池体积 (m3)"),
    "V_CSTR4": (100, 10000, "后缺氧池体积 (m3)"),
    "DO_sat": (5, 15, "DO 饱和值 (mg/L)"),
}
```

`apply_params()` 在修改前校验，越界时返回错误信息不修改。

### 2.4 意图识别优化：正则优先 + LLM 兜底

**现状**：几乎所有输入都走 LLM（~1-2s 延迟）。

**设计**：3 层匹配。

**Layer 1 — 精确匹配**（<1ms）：
- `quit/exit/q/退出` → quit
- `config/参数/当前参数` → show_config

**Layer 2 — 正则匹配**（<10ms）：
- `跑前(\d+)行` → run(limit=N)
- `跑(仿真|全部|全部仿真)` → run()
- `(DO|IMLR|...)[改设]成?(\d+\.?\d*)` → modify({key: value})
- `(DO|IMLR|...)[改设]成?(\d+\.?\d*).*再跑` → modify_and_run
- `@(.+)` → query(text)
- `解释(.+)` → explain(text)

**Layer 3 — LLM 兜底**（~1-2s）：
- 复合指令、模糊表达、多参数修改
- 加载 `prompts/intent_prompt.yaml` 构造 prompt

### 2.5 配置外置

**现状**：路径和默认值硬编码在 config.py。

**设计**：`config.yaml` + 环境变量覆盖。

```yaml
# config.yaml
sumo:
  model_path: "assets/model/AA'OA'.sumo"
  initial_state: "assets/initial_state/episode_initial_state.xml"
  input_excel: "data/input/test data.xlsx"
  runtime_dir: "runtime"
  output_dir: "outputs"
  memory_dir: "memory"
  do_fixed: 2.0
  imlr_fixed: 34560
  carbon_fixed: 0.0
  do_sat: 9.458
  v_cstr: 750
  v_cstr2: 1500
  v_cstr3: 3000
  v_cstr4: 1500
  compliance:
    tcod_max: 40.0
    snhx_max: 3.0
    tn_max: 15.0
    snox_min: 1.0

llm:
  model: "gpt-4o-mini"
  temperature: 0.7
  max_tokens: 4096
  timeout: 180
```

**优先级**：环境变量 > config.yaml > 代码默认值。

环境变量命名：
- `ZNT2_SUMO_MODEL_PATH`
- `ZNT2_SUMO_INPUT_EXCEL`
- `OPENAI_API_KEY`（保持现有）
- `OPENAI_MODEL_NAME`（保持现有）

### 2.6 仿真进度回调

`RunSimulationTool.run()` 新增 `progress_callback` 参数：

```python
@staticmethod
def run(data, runtime_dir, ...,
        progress_callback: Callable[[int, int, str], None] | None = None) -> list[dict]:
    for i, row in enumerate(data):
        # ... 仿真 ...
        if progress_callback:
            status = "成功" if result["Status"] == "success" else f"失败: {result['Error']}"
            progress_callback(i + 1, len(data), status)
```

orchestrator 传入回调函数，终端实时显示进度。

### 2.7 路径管理清理

删除所有文件中的 `sys.path.insert` hack，统一在 `src/__init__.py` 中处理：

```python
# src/__init__.py
import sys
from pathlib import Path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))
```

### 2.8 测试策略

使用 pytest，mock 外部依赖（LLM、SUMO DLL）。

| 测试文件 | 覆盖范围 |
|---------|---------|
| `tests/test_config.py` | 配置加载、环境变量覆盖、config.yaml 解析 |
| `tests/test_session.py` | 参数应用、越界拒绝、参数快照 |
| `tests/test_intent_parser.py` | 正则匹配（8 种意图）、LLM 兜底（mock）、参数标准化 |
| `tests/test_metrics.py` | EQI/AE/PE/ME/OCI/Power 计算正确性 |
| `tests/test_output_tool.py` | 达标率计算、std 计算、异常检测 |
| `tests/test_controller.py` | 意图分发、handler 调用（mock orchestrator） |

目标：Phase 1 核心模块测试覆盖率 > 70%。

### 2.9 README 更新

- 更新项目结构（反映 controller.py、session.py 等新文件）
- 更新 Agent 说明（当前 1 个，规划 5 个）
- 新增"开发指南"章节（测试、配置、部署）
- 新增"路线图"章节（Phase 1/2/3 概述）

---

## 3. 文件变更清单

### 新增文件
| 文件 | 说明 |
|------|------|
| `src/controller.py` | 交互循环 + 意图分发 |
| `src/session.py` | SessionContext + 参数管理 |
| `config.yaml` | 外置配置文件 |
| `tests/test_config.py` | 配置测试 |
| `tests/test_session.py` | Session 测试 |
| `tests/test_intent_parser.py` | 意图解析测试 |
| `tests/test_metrics.py` | 指标计算测试 |
| `tests/test_output_tool.py` | 输出工具测试 |
| `tests/test_controller.py` | Controller 测试 |
| `tests/conftest.py` | pytest fixtures |

### 修改文件
| 文件 | 变更 |
|------|------|
| `main.py` | 精简为入口，调 controller |
| `src/config/config.py` | 支持 config.yaml 加载 + 环境变量覆盖 |
| `src/intent_parser.py` | 正则优先 + LLM 兜底 3 层匹配 |
| `src/orchestrator.py` | 传入 progress_callback |
| `src/tools/sim_tool.py` | `ds.sumo` → `ds.get_sumo()`，支持 progress_callback |
| `dynamita/scheduler.py` | `sumo = SumoScheduler()` → `get_sumo()` 惰性工厂 |
| `src/__init__.py` | 统一 sys.path 管理 |
| `README.md` | 更新项目结构、Agent 说明、路线图 |

### 删除文件
| 文件 | 原因 |
|------|------|
| `.env.example` | 配置迁移到 config.yaml（保留 .env 用于 API Key） |

---

## 4. 验收标准

- [ ] `python main.py` 正常启动，交互功能不变
- [ ] SUMO DLL 未安装时 import 不崩溃
- [ ] 参数越界（DO=-1）被拒绝并给出明确错误
- [ ] "跑前5行" 等简单指令不走 LLM，延迟 <10ms
- [ ] 仿真运行时终端显示进度 `[3/25] 成功`
- [ ] `config.yaml` 配置生效，环境变量可覆盖
- [ ] `pytest tests/` 全部通过
- [ ] README 与实际代码一致

---

## 5. Phase 2/3 路线图（概要）

### Phase 2: Agent 框架升级
- CrewAI 多 Agent 编排器（替代当前单 Agent 模式）
- Agent 间通信协议（共享 Memory Store）
- Agent 错误恢复机制
- 进度回调标准化

### Phase 3: 新 Agent 实现
1. **参数优化 Agent** — 基于历史仿真结果推荐参数组合
2. **异常诊断 Agent** — 仿真失败/超标时自动诊断原因
3. **批量对比 Agent** — 多组参数仿真对比报告
4. **智能调度 Agent** — 自动选择仿真行数和参数范围
