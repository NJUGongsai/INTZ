"""SUMO 仿真智能体 Orchestrator

4 阶段流水线：
  Stage 1: 读取进水数据（工具直接调用）
  Stage 2: 准备 SUMO 环境（工具直接调用）
  Stage 3: 执行批量仿真（工具直接调用）
  Stage 4: 保存结果 + LLM 分析报告（Crew）

确定性阶段直接调用工具，仅分析报告阶段使用 LLM Agent。
"""

import time
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

from src.config.config import config
from src.tools.data_tool import ReadInfluentDataTool
from src.tools.prep_tool import PrepareSumoEnvTool
from src.tools.sim_tool import RunSimulationTool
from src.tools.output_tool import SaveResultsTool
from src.memory.run_recorder import RunRecorder
from src.memory_store import MemoryStore
from src.agent_registry import AgentRegistry
from src.pipeline_executor import PipelineExecutor
from src.agents.output_agent import OutputAgent


@dataclass
class OrchestratorResult:
    success: bool = True
    xlsx_path: str = ""
    csv_path: str = ""
    analysis_report_path: str = ""
    summary_path: str = ""
    total: int = 0
    success_count: int = 0
    failed_count: int = 0
    error_message: str = ""
    execution_time: float = 0.0


def run_simulation_crew(
    input_excel: Optional[str] = None,
    limit: Optional[int] = None,
    start_row: int = 0,
    verbose: bool = False,
) -> OrchestratorResult:
    start_time = time.time()
    sc = config.sumo

    excel_path = input_excel or sc.input_excel
    recorder = RunRecorder(memory_dir=sc.memory_dir, workflow_type="simulation")

    print("[SUMO 仿真智能体] 开始运行")

    try:
        # ── Stage 1: 读取进水数据 ──
        print("[Stage 1/4] 读取进水数据...")
        t0 = time.time()
        data_result = ReadInfluentDataTool.read(excel_path)
        if isinstance(data_result, str):
            raise RuntimeError(data_result)
        data_json = data_result
        records = data_json["data"]
        if limit:
            records = records[start_row:start_row + limit]
        elif start_row > 0:
            records = records[start_row:]
        data_json["data"] = records
        data_json["summary"]["simulated_rows"] = len(records)
        recorder.save_stage("data", 1, data_json, time.time() - t0)
        print(f"  读取完成: {len(records)} 行数据")

        # ── Stage 2: 准备 SUMO 环境 ──
        print("[Stage 2/4] 准备 SUMO 环境...")
        t0 = time.time()
        prep_err = PrepareSumoEnvTool.prepare(sc.model_path, sc.initial_state, sc.runtime_dir)
        if prep_err:
            raise RuntimeError(prep_err)
        recorder.save_stage("prep", 2, {"result": "环境就绪"}, time.time() - t0)
        print("  环境就绪")

        # ── Stage 3: 执行仿真 ──
        print(f"[Stage 3/4] 执行批量仿真 ({len(records)} episodes)...")
        t0 = time.time()
        def _sim_progress(current: int, total: int, status: str):
            print(f"  [{current}/{total}] {status}")

        sim_results = RunSimulationTool.run(
            records, sc.runtime_dir,
            sc.do_fixed, sc.imlr_fixed, sc.carbon_fixed,
            sc.do_sat, sc.v_cstr, sc.v_cstr2, sc.v_cstr3, sc.v_cstr4,
            progress_callback=_sim_progress,
        )
        recorder.save_stage("simulation", 3, {"episodes": sim_results}, time.time() - t0)
        success = sum(1 for r in sim_results if r.get("Status") == "success")
        print(f"  仿真完成: {success}/{len(sim_results)} 成功")

        # ── Stage 4: 保存结果 + LLM 分析 ──
        print("[Stage 4/4] 保存结果并生成分析报告...")
        t0 = time.time()

        # 4a. 保存 Excel/CSV（直接调用工具，确保文件生成）
        save_data = SaveResultsTool.save(sim_results, sc.output_dir)

        # 4b. LLM 生成分析报告（MemoryStore + PipelineExecutor）
        memory = MemoryStore(
            sim_results=sim_results,
            save_data=save_data,
            current_params={
                "do_fixed": sc.do_fixed,
                "imlr_fixed": sc.imlr_fixed,
                "carbon_fixed": sc.carbon_fixed,
                "do_sat": sc.do_sat,
                "v_cstr": sc.v_cstr,
                "v_cstr2": sc.v_cstr2,
                "v_cstr3": sc.v_cstr3,
                "v_cstr4": sc.v_cstr4,
            },
        )
        registry = AgentRegistry()
        registry.register("report", OutputAgent)
        from src.agents.diagnosis_agent import DiagnosisAgent
        registry.register("diagnosis", DiagnosisAgent)
        executor = PipelineExecutor(registry, memory)
        exec_result = executor.execute(["report", "diagnosis"])

        analysis_text = memory.agent_outputs.get("report", {}).get("output", "")
        if not analysis_text:
            analysis_text = "# 分析报告生成失败\n\nAgent 执行未返回结果。"

        # 保存分析报告
        report_path = Path(save_data["folder"]) / "analysis_report.md"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(analysis_text)

        recorder.save_stage("output", 4, {
            "save_result": save_data,
            "analysis_report_path": str(report_path),
        }, time.time() - t0)

        print(f"  Excel: {save_data['xlsx_path']}")
        print(f"  CSV:   {save_data['csv_path']}")
        print(f"  分析报告: {report_path}")

        # ── 完成 ──
        recorder.set_final_status({
            "total": save_data["total"],
            "success": save_data["success"],
            "failed": save_data["failed"],
        })
        summary_path = recorder.finalize()

        elapsed = time.time() - start_time
        print(f"[完成] 耗时 {elapsed:.1f}s | {save_data['success']}/{save_data['total']} 成功")

        return OrchestratorResult(
            success=True,
            xlsx_path=save_data["xlsx_path"],
            csv_path=save_data["csv_path"],
            analysis_report_path=str(report_path),
            summary_path=summary_path,
            total=save_data["total"],
            success_count=save_data["success"],
            failed_count=save_data["failed"],
            execution_time=elapsed,
        )

    except Exception as e:
        elapsed = time.time() - start_time
        print(f"[错误] {e}")
        recorder.set_final_status({"error": str(e)})
        recorder.finalize()
        return OrchestratorResult(
            success=False, error_message=str(e), execution_time=elapsed,
        )
