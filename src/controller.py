"""Controller 模块 — 交互循环 + 意图分发。

Agent 框架组件由 orchestrator.py 内部使用：
  - MemoryStore   (src/memory_store.py)   — Agent 间共享数据存储
  - AgentRegistry (src/agent_registry.py)  — Agent 工厂注册与发现
  - PipelineExecutor (src/pipeline_executor.py) — 动态编排执行（重试+跳过）
"""

import json
from typing import Callable

from src.session import SessionContext
from src.intent_parser import parse_intent, UserIntent
from src.orchestrator import run_simulation_crew
from src.config.config import config


class Controller:
    """交互式仿真控制器。"""

    def __init__(self):
        self.session = SessionContext()

    def run(self):
        """主交互循环。"""
        self._print_banner()
        print(f"  当前参数: {self.session.format_params_display()}")

        while True:
            try:
                user_input = input("\n🔵 请输入请求: ").strip()
                if not user_input:
                    continue

                intent = self._parse(user_input)
                handler = self._get_handler(intent.intent)
                handler(intent)

            except KeyboardInterrupt:
                print("\n\n  👋 用户中断，退出程序")
                break
            except SystemExit:
                break
            except Exception as e:
                print(f"\n  ❌ 错误: {e}")

    def _parse(self, user_input: str) -> UserIntent:
        """解析用户输入。@ 前缀自动注入上下文。"""
        if user_input.startswith("@") and self.session.last_stats:
            enhanced = (
                f"基于上次仿真结果的追问。\n"
                f"上次仿真统计：{json.dumps(self.session.last_stats, ensure_ascii=False, default=str)[:800]}\n"
                f"上次输入：{self.session.last_input}\n"
                f"用户追问：{user_input[1:].strip()}"
            )
            return parse_intent(enhanced, self.session.current_params, self.session.last_stats)
        return parse_intent(user_input, self.session.current_params, self.session.last_stats)

    def _get_handler(self, intent: str) -> Callable:
        handlers = {
            "quit": self._handle_quit,
            "show_config": self._handle_show_config,
            "unknown": self._handle_unknown,
            "explain": self._handle_explain,
            "query": self._handle_query,
            "modify": self._handle_modify,
            "run": self._handle_run,
            "modify_and_run": self._handle_run,
            "optimize": self._handle_optimize,
            "batch_compare": self._handle_batch_compare,
            "scheduler": self._handle_scheduler,
        }
        return handlers.get(intent, self._handle_unknown)

    def _handle_quit(self, intent: UserIntent):
        print("  👋 再见！")
        raise SystemExit(0)

    def _handle_show_config(self, intent: UserIntent):
        print(f"  当前参数: {self.session.format_params_display()}")

    def _handle_unknown(self, intent: UserIntent):
        print(f"  ⚠️ {intent.response}")

    def _handle_explain(self, intent: UserIntent):
        from src.config.llm import get_llm
        llm = get_llm()
        resp = llm.invoke(
            f"你是污水处理仿真专家。用户问：{intent.query_text}\n"
            f"请简洁回答（不超过200字）。"
        )
        answer = resp.content if hasattr(resp, "content") else str(resp)
        print(f"\n  {answer}")

    def _handle_query(self, intent: UserIntent):
        if not self.session.last_stats:
            print("  ⚠️ 暂无仿真结果，请先运行仿真")
            return
        from src.config.llm import get_llm
        llm = get_llm()
        stats_str = json.dumps(self.session.last_stats, ensure_ascii=False, default=str)
        raw_str = self.session.last_results_json[:3000]
        resp = llm.invoke(
            f"你是污水处理仿真数据分析专家。\n\n"
            f"仿真统计摘要：{stats_str}\n\n"
            f"仿真原始数据（前3000字符）：{raw_str}\n\n"
            f"用户问题：{intent.query_text}\n\n"
            f"请基于以上数据简洁回答（不超过300字）。"
        )
        answer = resp.content if hasattr(resp, "content") else str(resp)
        print(f"\n  {answer}")

    def _handle_modify(self, intent: UserIntent):
        if not intent.params_to_modify:
            print(f"  ⚠️ {intent.response}")
            return
        old_params = self.session.get_params_snapshot()
        errors = self.session.apply_params(intent.params_to_modify)
        if errors:
            for err in errors:
                print(f"  ❌ {err}")
            return
        for k, v in intent.params_to_modify.items():
            if k in old_params and old_params[k] != v:
                print(f"  ⚙️  参数已更新: {k}: {old_params[k]} → {v}")
        print(f"  当前参数: {self.session.format_params_display()}")

    def _handle_run(self, intent: UserIntent):
        if intent.params_to_modify:
            errors = self.session.apply_params(intent.params_to_modify)
            if errors:
                for err in errors:
                    print(f"  ❌ {err}")
                return
            for k, v in intent.params_to_modify.items():
                print(f"  ⚙️  参数已更新: {k} → {v}")

        print(f"\n  {intent.response}")
        print()

        result = run_simulation_crew(
            input_excel=config.sumo.input_excel,
            limit=intent.run_limit,
            start_row=intent.run_start_row,
        )

        if result.success:
            self.session.last_result = result
            self.session.last_input = intent.response

            try:
                import pandas as pd
                from pathlib import Path
                csv_files = list(Path(result.csv_path).parent.glob("simulation_results.csv"))
                if csv_files:
                    df = pd.read_csv(csv_files[0])
                    self.session.last_results_json = df.to_json(orient="records", force_ascii=False)
            except Exception:
                pass

            try:
                from pathlib import Path
                run_dirs = sorted(Path(config.sumo.memory_dir).joinpath("runs").glob("RUN_*"), reverse=True)
                if run_dirs:
                    output_json = run_dirs[0] / "4_output.json"
                    if output_json.exists():
                        with open(output_json, "r", encoding="utf-8") as f:
                            stage_data = json.load(f)
                        save_result = stage_data.get("output", {}).get("save_result", {})
                        self.session.last_stats = {
                            "total": save_result.get("total", 0),
                            "success": save_result.get("success", 0),
                            "failed": save_result.get("failed", 0),
                            "statistics": save_result.get("statistics", {}),
                            "compliance": save_result.get("compliance", {}),
                        }
            except Exception:
                pass

            print(f"  ✅ Excel: {result.xlsx_path}")
            print(f"  ✅ CSV:   {result.csv_path}")
            print(f"  ✅ 报告:  {result.analysis_report_path}")
            print(f"  [完成] 耗时 {result.execution_time:.1f}s | {result.success_count}/{result.total} 成功")
        else:
            print(f"  ❌ 失败: {result.error_message}")

    def _handle_optimize(self, intent: UserIntent):
        if not self.session.last_stats:
            print("  ⚠️ 暂无仿真结果，请先运行仿真")
            return

        from src.memory_store import MemoryStore
        from src.agent_registry import AgentRegistry
        from src.pipeline_executor import PipelineExecutor
        from src.agents.optimizer_agent import OptimizerAgent

        memory = MemoryStore(
            sim_results=[],
            save_data=self.session.last_stats,
            current_params=self.session.get_params_snapshot(),
        )
        registry = AgentRegistry()
        registry.register("optimizer", OptimizerAgent)
        executor = PipelineExecutor(registry, memory)
        exec_result = executor.execute(["optimizer"])

        output = memory.agent_outputs.get("optimizer", {})
        if output.get("status") == "success":
            import json
            try:
                result = json.loads(output["output"])
                recs = result.get("recommendations", [])
                if not recs:
                    print("  当前参数已是最优，无需调整。")
                    return
                print(f"\n  [参数优化 Agent] 推荐方案：")
                for i, rec in enumerate(recs):
                    params_str = ", ".join(f"{k}={v}" for k, v in rec["params"].items())
                    print(f"    方案 {i+1}: {params_str}（{rec.get('reason', '')}）")

                confirm = input("  🔵 是否应用方案 1？(y/n): ").strip().lower()
                if confirm == "y":
                    errors = self.session.apply_params(recs[0]["params"])
                    if errors:
                        for err in errors:
                            print(f"  ❌ {err}")
                    else:
                        print(f"  ✅ 参数已应用: {self.session.format_params_display()}")
            except (json.JSONDecodeError, KeyError):
                print(f"  ⚠️ 优化结果解析失败: {output.get('output', '')[:200]}")
        else:
            print(f"  ❌ 参数优化失败: {output.get('error', '未知错误')}")

    def _handle_batch_compare(self, intent: UserIntent):
        """批量对比：执行多组参数仿真并生成对比报告。"""
        from src.memory_store import MemoryStore
        from src.agent_registry import AgentRegistry
        from src.pipeline_executor import PipelineExecutor
        from src.agents.batch_compare_agent import BatchCompareAgent
        from src.tools.batch_sim_tool import run_batch_simulation

        print("  [批量对比] 执行中...")
        try:
            param_groups = [
                {"DO": max(0.5, self.session.current_params["DO"] - 0.5)},
                {"DO": self.session.current_params["DO"]},
                {"DO": min(6.0, self.session.current_params["DO"] + 0.5)},
            ]
            batch_results = run_batch_simulation(param_groups, limit=10)

            memory = MemoryStore(
                save_data={"batch_results": batch_results},
                current_params=self.session.get_params_snapshot(),
            )
            registry = AgentRegistry()
            registry.register("batch_compare", BatchCompareAgent)
            executor = PipelineExecutor(registry, memory)
            exec_result = executor.execute(["batch_compare"])

            output = memory.agent_outputs.get("batch_compare", {})
            if output.get("status") == "success":
                print("  ✅ 对比完成，最优方案已记录")
            else:
                print(f"  ❌ 对比失败: {output.get('error', '未知')}")
        except Exception as e:
            print(f"  ❌ 批量对比失败: {e}")

    def _handle_scheduler(self, intent: UserIntent):
        """智能调度：分析数据推荐仿真配置。"""
        from src.memory_store import MemoryStore
        from src.agent_registry import AgentRegistry
        from src.pipeline_executor import PipelineExecutor
        from src.agents.scheduler_agent import SchedulerAgent

        print("  [智能调度] 分析进水数据...")
        memory = MemoryStore(
            current_params=self.session.get_params_snapshot(),
        )
        registry = AgentRegistry()
        registry.register("scheduler", SchedulerAgent)
        executor = PipelineExecutor(registry, memory)
        exec_result = executor.execute(["scheduler"])

        output = memory.agent_outputs.get("scheduler", {})
        if output.get("status") == "success":
            import json
            try:
                result = json.loads(output["output"])
                recs = result.get("recommendations", {})
                sim_rows = recs.get("sim_rows", "全部")
                print(f"  推荐: 先跑前 {sim_rows} 行")
                confirm = input("  🔵 是否按推荐配置运行？(y/n): ").strip().lower()
                if confirm == "y":
                    intent.run_limit = sim_rows
                    self._handle_run(intent)
            except (json.JSONDecodeError, KeyError):
                print("  ⚠️ 结果解析失败")
        else:
            print(f"  ❌ 调度失败: {output.get('error', '未知')}")

    @staticmethod
    def _print_banner():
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
