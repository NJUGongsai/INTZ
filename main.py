#!/usr/bin/env python3
"""SUMO 仿真智能体 — 交互式终端入口"""

import os
import sys
import json
from pathlib import Path

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["CREWAI_TELEMETRY_DISABLED"] = "1"
os.environ["CREWAI_TELEMETRY_ENABLED"] = "false"
os.environ["CREWAI_TELEMETRY_OPT_OUT"] = "true"
os.environ["OTEL_SDK_DISABLED"] = "true"

import warnings
warnings.filterwarnings("ignore")

import logging
logging.getLogger("LiteLLM").setLevel(logging.ERROR)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("crewai.telemetry").setLevel(logging.ERROR)

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

from src.config.config import config
from src.intent_parser import parse_intent, UserIntent
from src.orchestrator import run_simulation_crew


class SessionContext:
    def __init__(self):
        self.last_result = None
        self.last_results_json = ""
        self.last_stats = {}
        self.last_input = ""
        self.current_params = {
            "DO": config.sumo.do_fixed,
            "IMLR": config.sumo.imlr_fixed,
            "Carbon": config.sumo.carbon_fixed,
            "V_CSTR": config.sumo.v_cstr,
            "V_CSTR2": config.sumo.v_cstr2,
            "V_CSTR3": config.sumo.v_cstr3,
            "V_CSTR4": config.sumo.v_cstr4,
            "DO_sat": config.sumo.do_sat,
        }


PARAM_TO_CONFIG = {
    "DO": "do_fixed",
    "IMLR": "imlr_fixed",
    "Carbon": "carbon_fixed",
    "V_CSTR": "v_cstr",
    "V_CSTR2": "v_cstr2",
    "V_CSTR3": "v_cstr3",
    "V_CSTR4": "v_cstr4",
    "DO_sat": "do_sat",
}


def print_banner():
    print("\n" + "=" * 60)
    print("  SUMO 仿真智能体 — AAOA 工艺动态仿真系统")
    print("  基于 CrewAI 多智能体框架")
    print("=" * 60)
    print("\n  支持的功能：")
    print("    • 运行仿真: '跑前10行仿真' / '运行全部'")
    print("    • 修改参数: 'DO改成2.5' / 'CSTR3体积改成4000'")
    print("    • 修改并运行: 'DO改成2.5再跑一次'")
    print("    • 查询结果: '哪些episode超标了' / '平均EQI是多少'")
    print("    • 追问上下文: '@在pH=2条件下达标吗'（@前缀带上下文）")
    print("    • 解释概念: '解释一下EQI指标'")
    print("    • 查看配置: '当前参数是什么'")
    print("    • 退出: 'quit' / '退出'")
    print("-" * 60)


def print_params(params: dict):
    parts = [f"{k}={v}" for k, v in params.items()]
    print(f"  当前参数: {' | '.join(parts)}")


def print_param_changes(old: dict, new: dict):
    for k, v in new.items():
        if k in old and old[k] != v:
            print(f"  ⚙️  参数已更新: {k}: {old[k]} → {v}")


def print_result_summary(result):
    print(f"  ✅ Excel: {result.xlsx_path}")
    print(f"  ✅ CSV:   {result.csv_path}")
    print(f"  ✅ 报告:  {result.analysis_report_path}")
    print(f"  [完成] 耗时 {result.execution_time:.1f}s | "
          f"{result.success_count}/{result.total} 成功")


def print_help():
    print("\n" + "═" * 60)
    print("  可以：")
    print("    • 追问结果: @哪些episode超标了？（@前缀带上下文）")
    print("    • 修改参数: CSTR3体积改成4000，再跑一次")
    print("    • 新任务: 直接输入新请求")
    print("    • 退出: quit")
    print("═" * 60)


def apply_params(params_to_modify: dict, ctx: SessionContext):
    """应用参数修改到 config 和 session context。"""
    for key, value in params_to_modify.items():
        config_key = PARAM_TO_CONFIG.get(key)
        if config_key:
            setattr(config.sumo, config_key, float(value))
            ctx.current_params[key] = float(value)


def extract_stats(save_data: dict) -> dict:
    """从保存结果中提取统计摘要。"""
    return {
        "total": save_data.get("total", 0),
        "success": save_data.get("success", 0),
        "failed": save_data.get("failed", 0),
        "statistics": save_data.get("statistics", {}),
        "compliance": save_data.get("compliance", {}),
    }


def main():
    if not os.getenv("OPENAI_API_KEY") and not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ 错误: 未设置 API Key")
        print("请在 .env 文件中配置 OPENAI_API_KEY 或 ANTHROPIC_API_KEY")
        sys.exit(1)

    ctx = SessionContext()
    print_banner()
    print_params(ctx.current_params)

    while True:
        try:
            prompt = "\n🔵 请输入请求: "
            user_input = input(prompt).strip()

            if not user_input:
                continue

            # @ 前缀：追问模式，注入上下文
            is_followup = user_input.startswith("@")
            if is_followup:
                if not ctx.last_stats:
                    print("  ⚠️ 暂无仿真结果可追问，请先运行仿真")
                    continue
                followup_text = user_input[1:].strip()
                enhanced = (
                    f"基于上次仿真结果的追问。\n"
                    f"上次仿真统计：{json.dumps(ctx.last_stats, ensure_ascii=False, default=str)[:800]}\n"
                    f"上次输入：{ctx.last_input}\n"
                    f"用户追问：{followup_text}"
                )
                intent = parse_intent(enhanced, ctx.current_params, ctx.last_stats)
            else:
                intent = parse_intent(user_input, ctx.current_params, ctx.last_stats)

            # ── 分发处理 ──

            if intent.intent == "quit":
                print("  👋 再见！")
                break

            if intent.intent == "show_config":
                print_params(ctx.current_params)
                continue

            if intent.intent == "unknown":
                print(f"  ⚠️ {intent.response}")
                continue

            if intent.intent == "explain":
                # 用 LLM 直接回答概念性问题
                from src.config.llm import get_llm
                llm = get_llm()
                resp = llm.invoke(
                    f"你是污水处理仿真专家。用户问：{intent.query_text or user_input}\n"
                    f"请简洁回答（不超过200字）。"
                )
                answer = resp.content if hasattr(resp, "content") else str(resp)
                print(f"\n  {answer}")
                print_help()
                continue

            if intent.intent == "query":
                if not ctx.last_stats:
                    print("  ⚠️ 暂无仿真结果，请先运行仿真")
                    continue
                # 用 LLM 基于统计数据回答
                from src.config.llm import get_llm
                llm = get_llm()
                stats_str = json.dumps(ctx.last_stats, ensure_ascii=False, default=str)
                raw_str = ctx.last_results_json[:3000] if ctx.last_results_json else ""
                resp = llm.invoke(
                    f"你是污水处理仿真数据分析专家。\n\n"
                    f"仿真统计摘要：{stats_str}\n\n"
                    f"仿真原始数据（前3000字符）：{raw_str}\n\n"
                    f"用户问题：{intent.query_text or user_input}\n\n"
                    f"请基于以上数据简洁回答（不超过300字）。如果需要列出具体 episode，请列出。"
                )
                answer = resp.content if hasattr(resp, "content") else str(resp)
                print(f"\n  {answer}")
                print_help()
                continue

            if intent.intent == "modify":
                if not intent.params_to_modify:
                    print(f"  ⚠️ {intent.response}")
                    continue
                print_param_changes(ctx.current_params, intent.params_to_modify)
                apply_params(intent.params_to_modify, ctx)
                print_params(ctx.current_params)
                print_help()
                continue

            if intent.intent in ("run", "modify_and_run"):
                if intent.params_to_modify:
                    print_param_changes(ctx.current_params, intent.params_to_modify)
                    apply_params(intent.params_to_modify, ctx)

                print(f"\n  {intent.response}")
                print()

                result = run_simulation_crew(
                    input_excel=config.sumo.input_excel,
                    limit=intent.run_limit,
                    start_row=intent.run_start_row,
                )

                if result.success:
                    ctx.last_result = result
                    ctx.last_input = user_input

                    # 读取结果 JSON 用于后续查询
                    try:
                        import glob
                        output_dir = Path(result.xlsx_path).parent
                        csv_files = list(output_dir.glob("simulation_results.csv"))
                        if csv_files:
                            import pandas as pd
                            df = pd.read_csv(csv_files[0])
                            ctx.last_results_json = df.to_json(orient="records", force_ascii=False)
                    except Exception:
                        pass

                    # 从 orchestrator 的 save_data 中提取统计
                    try:
                        # 重新读取 output stage 的 JSON
                        import glob as g
                        run_dirs = sorted(Path(config.sumo.memory_dir).runs.glob("RUN_*"), reverse=True)
                        if run_dirs:
                            output_json = run_dirs[0] / "4_output.json"
                            if output_json.exists():
                                with open(output_json, "r", encoding="utf-8") as f:
                                    stage_data = json.load(f)
                                save_result = stage_data.get("output", {}).get("save_result", {})
                                ctx.last_stats = extract_stats(save_result)
                    except Exception:
                        pass

                    print_result_summary(result)
                else:
                    print(f"  ❌ 失败: {result.error_message}")

                print_help()
                continue

            # 未知意图
            print(f"  ⚠️ {intent.response}")

        except KeyboardInterrupt:
            print("\n\n  👋 用户中断，退出程序")
            break
        except Exception as e:
            print(f"\n  ❌ 错误: {e}")


if __name__ == "__main__":
    main()
