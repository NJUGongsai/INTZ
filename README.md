# SUMO 仿真智能体

基于 **CrewAI** 多智能体框架的污水处理厂**交互式**仿真系统。参照 [ADRMATS](https://github.com/Water-Quality-Risk-Control-Engineering/ADRMATS) 架构设计。

## 特性

- **交互式对话** — 在终端中用自然语言与系统交互
- **自然语言改参数** — "DO改成2.5"、"CSTR3体积改成4000"
- **@追问上下文** — "@哪些episode超标了？"自动带入上次仿真结果
- **Excel 保证生成** — 仿真结果表格直接由工具生成，不依赖 LLM
- **分析报告输出为文件** — Markdown 格式，包含达标率、指标汇总、运行建议
- **终端精简** — 只显示进度行，不打印大量数据
- **配置外置** — `config.yaml` 集中管理，支持环境变量覆盖

## 安装

```bash
pip install -r requirements.txt
cp .env.example .env    # 填入 API Key
```

支持 OpenAI / Anthropic / 本地模型（Ollama），详见 `.env.example`。

前置要求：Dynamita SUMO 24 已安装。

## 配置

系统配置通过 `config.yaml` 外置管理，支持环境变量覆盖。

**优先级**：环境变量 > config.yaml > 代码默认值

```yaml
# config.yaml 示例
sumo:
  model_path: assets/model.mos
  init_state_path: assets/init_state.xml
  license_path: assets/license

llm:
  model: gpt-4o-mini
  temperature: 0.3
```

**环境变量覆盖**：

| 环境变量 | 说明 |
|---------|------|
| `OPENAI_API_KEY` | OpenAI API Key |
| `OPENAI_MODEL_NAME` | 模型名称 |
| `ZNT2_SUMO_MODEL_PATH` | SUMO 模型路径 |
| `ZNT2_SUMO_INIT_STATE_PATH` | 初始状态路径 |
| `ZNT2_SUMO_LICENSE_PATH` | License 路径 |

## 运行

```bash
python main.py
```

启动后进入交互式对话模式。

## 交互示例

```
============================================================
  SUMO 仿真智能体 — AAOA 工艺动态仿真系统
============================================================

当前参数: DO=2.0 | IMLR=34560 | Carbon=0 | CSTR=750 | CSTR2=1500 | CSTR3=3000 | CSTR4=1500

🔵 请输入请求: 跑前5行仿真

[Stage 1/4] 读取进水数据... 5 行
[Stage 2/4] 准备 SUMO 环境... 就绪
[Stage 3/4] 执行仿真... 5/5 成功
[Stage 4/4] 保存结果...
  ✅ Excel: outputs/sim_xxx/simulation_results.xlsx
  ✅ CSV:   outputs/sim_xxx/simulation_results.csv
  ✅ 报告:  outputs/sim_xxx/analysis_report.md
  [完成] 耗时 45.2s | 5/5 成功

🔵 请输入请求: DO改成2.5，CSTR3改成4000，再跑一次
  ⚙️  参数已更新: DO: 2.0 → 2.5
  ⚙️  参数已更新: V_CSTR3: 3000.0 → 4000.0

🔵 请输入请求: @平均出水氨氮是多少
  （基于上次仿真结果回答）

🔵 请输入请求: 当前参数是什么
  当前参数: DO=2.5 | IMLR=34560 | Carbon=0 | CSTR=750 | CSTR2=1500 | CSTR3=4000.0 | CSTR4=1500

🔵 请输入请求: quit
  👋 再见！
```

## 支持的对话类型

| 类型 | 示例 |
|------|------|
| 运行仿真 | "跑仿真"、"运行全部"、"跑前10行" |
| 修改参数 | "DO改成2.5"、"CSTR3体积改成4000" |
| 修改并运行 | "DO改成2.5再跑一次" |
| 查询结果 | "哪些episode超标了"、"平均EQI是多少" |
| @追问 | "@出水COD达标率是多少"（带入上次结果上下文） |
| 解释概念 | "解释一下EQI指标" |
| 查看配置 | "当前参数是什么" |
| 参数优化 | "优化参数"、"推荐参数"、"怎么提高达标率" |
| 批量对比 | "批量对比"、"多组对比"、"参数对比" |
| 智能调度 | "推荐配置"、"帮我选参数"、"智能调度" |
| 退出 | "quit"、"退出" |

## 可修改参数

| 参数 | 说法示例 |
|------|---------|
| DO 设定值 | "DO改成2.5" |
| IMLR 流量 | "IMLR设为50000" |
| 碳源投加 | "碳源加到1.5" |
| CSTR 体积 | "厌氧池改成1000" |
| CSTR2 体积 | "缺氧池改成2000" |
| CSTR3 体积 | "好氧池改成4000" |
| CSTR4 体积 | "后缺氧池改成800" |
| DO 饱和值 | "DO饱和值改成8.5" |

## 输出文件

每次仿真运行生成 `outputs/sim_YYYYMMDD_HHMMSS/` 目录：

| 文件 | 内容 |
|------|------|
| `simulation_results.xlsx` | 仿真结果表格（27列 + 平均值行） |
| `simulation_results.csv` | CSV 格式 |
| `analysis_report.md` | LLM 分析报告 |

### 分析报告内容

1. 运行概况（总 episode 数、成功/失败）
2. 出水达标率（TCOD/SNHx/TN）
3. 关键指标汇总（EQI/OCI/Power 均值/最小/最大）
4. 异常 episode 标注
5. 运行建议
6. 输出文件说明

### 运行记录

`memory/runs/RUN_xxx/` 下保存每阶段的 JSON + Markdown 记录和汇总报告。

## Agent 框架

多 Agent 编排框架（CrewAI）：

| Agent | 状态 | 触发方式 |
|-------|------|---------|
| OutputAgent | ✅ | 仿真后自动 |
| DiagnosisAgent | ✅ | 仿真后自动 |
| OptimizerAgent | ✅ | 用户请求（"优化参数"） |
| BatchCompareAgent | ✅ | 用户请求（"批量对比"） |
| SchedulerAgent | ✅ | 用户请求（"智能调度"） |

## 项目结构

```
ZNT2/
├── main.py                         # 交互式入口（~35行）
├── config.yaml                     # 外置配置文件
├── prompts/
│   ├── loader.py                   # YAML 加载器
│   ├── intent_prompt.yaml          # 意图识别 prompt
│   └── agents/
│       └── output_agent.yaml       # 输出 Agent prompt
├── src/
│   ├── controller.py               # 交互循环 + 意图分发
│   ├── session.py                  # SessionContext + 参数校验
│   ├── orchestrator.py             # 4 阶段编排
│   ├── intent_parser.py            # 正则优先 + LLM 兜底意图识别
│   ├── memory_store.py             # Agent 间共享数据存储
│   ├── agent_registry.py           # Agent 工厂注册与发现
│   ├── pipeline_executor.py        # 动态编排执行（重试+跳过）
│   ├── config/
│   │   ├── config.py               # Config（支持 config.yaml + 环境变量）
│   │   └── llm.py                  # ChatOpenAI 工厂
│   ├── agents/
│   │   ├── base_agent.py           # BaseAgent 基类
│   │   └── output_agent.py         # 分析报告 Agent
│   ├── tasks/
│   │   └── output_task.py          # 分析报告 Task
│   ├── tools/
│   │   ├── data_tool.py            # Excel 读取
│   │   ├── prep_tool.py            # DLL 解压
│   │   ├── sim_tool.py             # SUMO 仿真
│   │   └── output_tool.py          # 结果保存
│   ├── memory/
│   │   └── run_recorder.py         # 运行记录
│   └── utils/
│       └── metrics.py              # EQI/AE/PE/ME/OCI 计算
├── dynamita/                       # SUMO 接口
├── tests/                          # 测试套件
├── assets/                         # 模型 + 初始状态
├── data/input/                     # 进水数据
└── outputs/                        # 输出结果
```

## 测试

```bash
pip install pytest
pytest tests/ -v
```

## 输入数据

`data/input/test data.xlsx` 需包含列：

| 列名 | 说明 |
|------|------|
| Time | 时间戳 |
| Influent Flow Rate (m3/d) | 进水流量 |
| Influent COD (mg/L) | 进水 COD |
| Influent SNHx (mg/L) | 进水氨氮 |
| Influent TKN (mg/L) | 进水总凯氏氮 |

## 路线图

### Phase 1: 架构重构 ✅
- Controller 模式解耦
- 配置外置（config.yaml）
- 参数校验
- 正则优先意图识别
- 仿真进度回调
- 测试套件

### Phase 2: Agent 框架升级 ✅
- MemoryStore — Agent 间共享数据存储
- AgentRegistry — Agent 工厂注册与发现
- PipelineExecutor — 动态编排执行（重试+跳过）
- OutputAgent 注册到 PipelineExecutor
- Orchestrator 重构（Stage 4 使用 PipelineExecutor）

### Phase 3 Batch 1: 新 Agent 实现 ✅
- 异常诊断 Agent（DiagnosisAgent）
- 参数优化 Agent（OptimizerAgent）

### Phase 3 Batch 2: ✅
- 批量对比 Agent（BatchCompareAgent）
- 智能调度 Agent（SchedulerAgent）
