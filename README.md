# SUMO 仿真智能体

基于 **CrewAI** 多智能体框架的污水处理厂**交互式**仿真系统。参照 [ADRMATS](https://github.com/Water-Quality-Risk-Control-Engineering/ADRMATS) 架构设计。

## 特性

- **交互式对话** — 在终端中用自然语言与系统交互
- **自然语言改参数** — "DO改成2.5"、"CSTR3体积改成4000"
- **@追问上下文** — "@哪些episode超标了？"自动带入上次仿真结果
- **Excel 保证生成** — 仿真结果表格直接由工具生成，不依赖 LLM
- **分析报告输出为文件** — Markdown 格式，包含达标率、指标汇总、运行建议
- **终端精简** — 只显示进度行，不打印大量数据

## 安装

```bash
pip install -r requirements.txt
cp .env.example .env    # 填入 API Key
```

支持 OpenAI / Anthropic / 本地模型（Ollama），详见 `.env.example`。

前置要求：Dynamita SUMO 24 已安装。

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

## 项目结构

```
仿真智能体2/
├── main.py                         # 交互式入口
├── prompts/agents/*.yaml           # Agent Prompt（YAML）
├── src/
│   ├── config/                     # Config + LLM 工厂
│   ├── agents/                     # BaseAgent + 4 个 Agent
│   ├── tasks/                      # Pydantic 模型 + 工厂
│   ├── tools/                      # 4 个 CrewAI BaseTool
│   ├── memory/run_recorder.py      # 运行记录
│   ├── orchestrator.py             # 4 阶段编排
│   ├── intent_parser.py            # 意图识别
│   └── utils/metrics.py            # 指标计算
├── dynamita/                       # SUMO 接口
├── assets/                         # 模型 + 初始状态
├── data/input/                     # 进水数据
├── memory/runs/                    # 运行记录（自动）
├── runtime/                        # 运行时文件（自动）
└── outputs/                        # 输出结果（自动）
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
