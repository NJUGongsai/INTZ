from crewai import Task


def create_output_task(agent, tool_input: str) -> Task:
    return Task(
        description=(
            f"使用 save_results 工具保存仿真结果为 Excel 和 CSV：\n{tool_input}"
        ),
        expected_output="保存结果 JSON：包含 xlsx/csv 路径、统计摘要、达标率",
        agent=agent,
    )


def create_analysis_task(agent, stats_json: str) -> Task:
    return Task(
        description=(
            f"你是污水处理仿真分析专家。基于以下仿真统计数据，生成结构化分析报告（Markdown 格式）。\n\n"
            f"统计数据：\n{stats_json}\n\n"
            f"═══════════════════════════════════════════════════════════\n"
            f"报告必须严格包含以下章节，用表格展示数据，不要大段文字：\n"
            f"═══════════════════════════════════════════════════════════\n\n"
            f"## 1. 运行概况\n"
            f"- 总 episode 数、成功数、失败数\n"
            f"- 控制参数：DO、IMLR、Carbon 的设定值\n\n"
            f"## 2. 进水水质概况\n"
            f"- 用表格展示进水 Flow/COD/SNHx/TKN 的均值、最小、最大\n\n"
            f"## 3. 出水达标率\n"
            f"- 用表格展示各指标达标率：\n"
            f"  - COD ≤ 40 mg/L\n"
            f"  - 氨氮 (SNHx) ≤ 3 mg/L\n"
            f"  - 总氮 (TN) ≤ 15 mg/L\n"
            f"  - 缺氧池硝态氮 (CSTR2_SNOx) > 1 mg/L\n"
            f"  - 综合达标率（全部达标）\n"
            f"- 评价：达标/基本达标/不达标\n\n"
            f"## 4. 出水指标汇总\n"
            f"- 用表格展示 Eff_TCOD、Eff_SNHx、Eff_TN、Eff_TBOD_5、Eff_SNOx、Eff_SKN、Eff_XTSS 的均值、最小、最大、标准差\n"
            f"- 标注哪些指标接近超标限值（预警）\n\n"
            f"## 5. 运行成本与能耗分析\n"
            f"- 用表格展示 OPEXplant_d、EQI、OCI 的均值、最小、最大\n"
            f"- 能耗构成：AE（曝气）/ PE（泵送）/ ME（搅拌）的均值和占比\n"
            f"- 评价能耗水平\n\n"
            f"## 6. 异常 episode 标注\n"
            f"- 如果有超标 episode，用表格列出：episode 编号、时间、超标指标和值\n"
            f"- 如果没有超标，写'全部 episode 达标'\n\n"
            f"## 7. 运行建议\n"
            f"- 基于数据给出 2-3 条具体可操作的建议\n"
            f"- 例如：如果氨氮达标率低，建议提高 DO 或增加曝气\n"
            f"- 如果 TN 达标率低，建议调整 IMLR 或碳源\n"
            f"- 如果能耗过高，建议优化曝气策略\n\n"
            f"## 8. 输出文件说明\n"
            f"- simulation_results.xlsx：仿真结果表格，包含以下列：\n"
            f"  - Episode：仿真序号\n"
            f"  - Time：时间戳\n"
            f"  - Influent_*：进水参数（Flow/COD/SNHx/TKN）\n"
            f"  - DO/IMLR/Carbon：控制参数设定值\n"
            f"  - Eff_*：出水指标（TCOD/SNHx/TN/TBOD_5/SNOx/SKN/XTSS）\n"
            f"  - CSTR2_SNOx：缺氧池硝态氮（反硝化效果指标）\n"
            f"  - OPEXplant_d：日运行成本\n"
            f"  - EQI：出水质量指数 = (2×XTSS + TCOD + 30×SKN + 10×SNHx + 2×TBOD5) × Qeff / 1000\n"
            f"  - AE/PE/ME：曝气/泵送/搅拌能耗\n"
            f"  - OCI：综合运行成本 = AE + PE + ME + 5×SP\n"
            f"  - Power：总功率 = AE + PE\n"
            f"  - Status/Error：运行状态\n"
            f"- simulation_results.csv：同上，CSV 格式\n"
            f"- analysis_report.md：本分析报告\n"
        ),
        expected_output="Markdown 格式的结构化分析报告，包含上述 8 个章节，以表格为主",
        agent=agent,
    )
