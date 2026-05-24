import json
import datetime
import statistics
from pathlib import Path
from pydantic import BaseModel, Field
from crewai.tools import BaseTool
import pandas as pd

from src.config.config import config


class SaveResultsInput(BaseModel):
    results_json: str = Field(description="仿真结果 JSON 字符串")
    output_dir: str = Field(description="输出目录路径")


class SaveResultsTool(BaseTool):
    name: str = "save_results"
    description: str = "将仿真结果保存为 Excel 和 CSV 表格，返回保存路径和完整统计摘要 JSON"
    args_schema: type[BaseModel] = SaveResultsInput

    def _run(self, results_json: str, output_dir: str) -> str:
        results = json.loads(results_json)
        return json.dumps(self.save(results, output_dir), ensure_ascii=False, default=str)

    @staticmethod
    def save(results: list[dict], output_dir: str) -> dict:
        """保存仿真结果，返回统计摘要 dict。可被 orchestrator 直接调用。"""
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        folder = out / f"sim_{timestamp}"
        folder.mkdir(parents=True, exist_ok=True)

        df = pd.DataFrame(results)
        skip = {"Episode", "Time", "Status", "Error"}
        numeric_cols = [c for c in df.columns if c not in skip]
        avg = {col: df[col].mean() for col in numeric_cols if col in df}
        avg["Episode"] = "Average"
        summary_df = pd.concat([df, pd.DataFrame([avg])], ignore_index=True)

        xlsx = folder / "simulation_results.xlsx"
        csv = folder / "simulation_results.csv"
        with pd.ExcelWriter(xlsx) as writer:
            summary_df.to_excel(writer, sheet_name="Summary", index=False)
        summary_df.to_csv(csv, index=False)

        success_rows = [r for r in results if r.get("Status") == "success"]
        failed_rows = [r for r in results if r.get("Status") != "success"]
        n = len(success_rows) or 1

        th = config.sumo.compliance

        # 达标率
        tcod_ok = sum(1 for r in success_rows if r.get("Eff_TCOD") is not None and r["Eff_TCOD"] <= th.TCOD_MAX)
        snhx_ok = sum(1 for r in success_rows if r.get("Eff_SNHx") is not None and r["Eff_SNHx"] <= th.SNHX_MAX)
        tn_ok = sum(1 for r in success_rows if r.get("Eff_TN") is not None and r["Eff_TN"] <= th.TN_MAX)
        snox_ok = sum(1 for r in success_rows if r.get("CSTR2_SNOx") is not None and r["CSTR2_SNOx"] > th.SNOX_MIN)
        all_ok = sum(1 for r in success_rows
                     if r.get("Eff_TCOD") is not None and r["Eff_TCOD"] <= th.TCOD_MAX
                     and r.get("Eff_SNHx") is not None and r["Eff_SNHx"] <= th.SNHX_MAX
                     and r.get("Eff_TN") is not None and r["Eff_TN"] <= th.TN_MAX)

        compliance = {
            "TCOD_达标率": round(tcod_ok / n * 100, 1),
            "SNHx_达标率": round(snhx_ok / n * 100, 1),
            "TN_达标率": round(tn_ok / n * 100, 1),
            "CSTR2_SNOx_达标率": round(snox_ok / n * 100, 1),
            "综合达标率": round(all_ok / n * 100, 1),
        }

        # 关键指标统计
        stat_cols = [
            "Eff_TCOD", "Eff_SNHx", "Eff_TN", "Eff_TBOD_5", "Eff_SNOx", "Eff_SKN", "Eff_XTSS",
            "CSTR2_SNOx", "OPEXplant_d", "EQI", "AE", "PE", "ME", "OCI", "Power",
        ]
        statistics_map = {}
        for col in stat_cols:
            vals = [r[col] for r in success_rows if r.get(col) is not None]
            if vals:
                mean_val = sum(vals) / len(vals)
                statistics_map[col] = {
                    "mean": round(mean_val, 4),
                    "min": round(min(vals), 4),
                    "max": round(max(vals), 4),
                    "std": round(statistics.stdev(vals), 4) if len(vals) >= 2 else 0.0,
                }

        # 进水数据统计
        influent_stats = {}
        for col in ["Influent_Flow", "Influent_COD", "Influent_SNHx", "Influent_TKN"]:
            vals = [r[col] for r in success_rows if r.get(col) is not None]
            if vals:
                influent_stats[col] = {
                    "mean": round(sum(vals) / len(vals), 2),
                    "min": round(min(vals), 2),
                    "max": round(max(vals), 2),
                }

        # 控制参数
        control_params = {}
        if success_rows:
            r0 = success_rows[0]
            for col in ["DO", "IMLR", "Carbon"]:
                if col in r0:
                    control_params[col] = r0[col]

        # 异常 episode 列表
        anomalies = []
        for r in success_rows:
            issues = []
            if r.get("Eff_TCOD") is not None and r["Eff_TCOD"] > th.TCOD_MAX:
                issues.append(f"TCOD={r['Eff_TCOD']:.1f}>{th.TCOD_MAX}")
            if r.get("Eff_SNHx") is not None and r["Eff_SNHx"] > th.SNHX_MAX:
                issues.append(f"SNHx={r['Eff_SNHx']:.2f}>{th.SNHX_MAX}")
            if r.get("Eff_TN") is not None and r["Eff_TN"] > th.TN_MAX:
                issues.append(f"TN={r['Eff_TN']:.1f}>{th.TN_MAX}")
            if r.get("CSTR2_SNOx") is not None and r["CSTR2_SNOx"] <= th.SNOX_MIN:
                issues.append(f"SNOx={r['CSTR2_SNOx']:.2f}≤{th.SNOX_MIN}")
            if issues:
                anomalies.append({
                    "episode": r.get("Episode"),
                    "time": r.get("Time"),
                    "issues": issues,
                })

        # 能耗构成占比
        energy_breakdown = {}
        if statistics_map.get("AE") and statistics_map.get("PE") and statistics_map.get("ME"):
            ae_mean = statistics_map["AE"]["mean"]
            pe_mean = statistics_map["PE"]["mean"]
            me_mean = statistics_map["ME"]["mean"]
            total = ae_mean + pe_mean + me_mean
            if total > 0:
                energy_breakdown = {
                    "AE_占比": round(ae_mean / total * 100, 1),
                    "PE_占比": round(pe_mean / total * 100, 1),
                    "ME_占比": round(me_mean / total * 100, 1),
                    "AE_均值": round(ae_mean, 4),
                    "PE_均值": round(pe_mean, 4),
                    "ME_均值": round(me_mean, 4),
                }

        return {
            "xlsx_path": str(xlsx),
            "csv_path": str(csv),
            "folder": str(folder),
            "total": len(results),
            "success": len(success_rows),
            "failed": len(failed_rows),
            "compliance": compliance,
            "statistics": statistics_map,
            "influent_stats": influent_stats,
            "control_params": control_params,
            "energy_breakdown": energy_breakdown,
            "anomalies": anomalies,
            "episode_count": len(success_rows),
        }
