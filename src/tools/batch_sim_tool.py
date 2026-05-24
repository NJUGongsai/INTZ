"""批量仿真工具 — 对多组参数执行仿真并收集结果。"""

from src.tools.sim_tool import RunSimulationTool
from src.tools.data_tool import ReadInfluentDataTool
from src.tools.output_tool import SaveResultsTool
from src.config.config import config


def run_batch_simulation(param_groups: list[dict], limit: int = None) -> list[dict]:
    """对多组参数执行仿真，返回每组的结果摘要。"""
    sc = config.sumo
    data_result = ReadInfluentDataTool.read(sc.input_excel)
    if isinstance(data_result, str):
        raise RuntimeError(data_result)
    records = data_result["data"]
    if limit:
        records = records[:limit]

    results = []
    for i, params in enumerate(param_groups):
        do = params.get("DO", sc.do_fixed)
        imlr = params.get("IMLR", sc.imlr_fixed)
        carbon = params.get("Carbon", sc.carbon_fixed)

        sim_results = RunSimulationTool.run(
            records, sc.runtime_dir,
            do, imlr, carbon,
            sc.do_sat, sc.v_cstr, sc.v_cstr2, sc.v_cstr3, sc.v_cstr4,
        )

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
