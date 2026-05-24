import os
import time
import json
import threading
from pathlib import Path
from typing import Callable
from pydantic import BaseModel, Field
from crewai.tools import BaseTool

import dynamita.scheduler as ds
import dynamita.tool as dtool
from src.utils.metrics import calculate_metrics

# 用于替代 busy-wait 的事件机制
_sim_done_event = threading.Event()


def _data_callback(job, data):
    jd = ds.get_sumo().getJobData(job)
    for key, sumo_key in [
        ("t", "Sumo__Time"), ("Q_Inf", "Sumo__Plant__Influent__Q"),
        ("Q_Eff", "Sumo__Plant__Effluent__Q"), ("Q_IMLR", "Sumo__Plant__Pipe9__Q"),
        ("Q_RAS", "Sumo__Plant__Pipe12__Q"), ("Q_WAS", "Sumo__Plant__Pipe13__Q"),
        ("Eff_SNHx", "Sumo__Plant__Effluent__SNHx"), ("Eff_TCOD", "Sumo__Plant__Effluent__TCOD"),
        ("Eff_TN", "Sumo__Plant__Effluent__TN"), ("Eff_TBOD_5", "Sumo__Plant__Effluent__TBOD_5"),
        ("Eff_SNOx", "Sumo__Plant__Effluent__SNOx"), ("Eff_SKN", "Sumo__Plant__Effluent__SKN"),
        ("Eff_XTSS", "Sumo__Plant__Effluent__XTSS"), ("CSTR2_SNOx", "Sumo__Plant__CSTR2__SNOx"),
        ("WAS_XTSS", "Sumo__Plant__Pipe13__XTSS"), ("kLa_CSTR", "Sumo__Plant__CSTR__kLaGO2"),
        ("kLa_CSTR2", "Sumo__Plant__CSTR2__kLaGO2"), ("kLa_CSTR3", "Sumo__Plant__CSTR3__kLaGO2"),
        ("kLa_CSTR4", "Sumo__Plant__CSTR4__kLaGO2"), ("OPEXplant_d", "Sumo__Plant__CostCenter__OPEXplant_d"),
    ]:
        val = data[sumo_key]
        if key == "t":
            val = val / dtool.day
        jd[key].append(val)


def _msg_callback(job, msg):
    jd = ds.get_sumo().getJobData(job)
    if ds.get_sumo().isSimFinishedMsg(msg):
        jd["wait_for_save"] = True
        ds.get_sumo().sendCommand(job, "save tmp_state.xml;")
    if jd.get("wait_for_save") and msg.startswith("530045"):
        jd["wait_for_save"] = False
        ds.get_sumo().finish(job)
        _sim_done_event.set()


def _run_one_episode(model, init_file, state_file, Q_inf, COD, TKN, DO, IMLR, Carbon,
                     do_sat, v_cstr, v_cstr2, v_cstr3, v_cstr4):
    keys = ["t", "Q_Inf", "Q_Eff", "Q_WAS", "Q_RAS", "Q_IMLR",
            "CSTR2_SNOx", "Eff_SNHx", "Eff_TCOD", "Eff_TN", "Eff_TBOD_5",
            "Eff_SNOx", "Eff_SKN", "Eff_XTSS", "WAS_XTSS",
            "kLa_CSTR", "kLa_CSTR2", "kLa_CSTR3", "kLa_CSTR4", "OPEXplant_d"]

    _sim_done_event.clear()
    ds.get_sumo().schedule(
        model,
        commands=[
            f"execute {init_file}", f"load {state_file}", "maptoic",
            f"set Sumo__Plant__Influent__param__TCOD {COD}",
            f"set Sumo__Plant__Influent__param__Q {Q_inf}",
            f"set Sumo__Plant__Influent__param__TKN {TKN}",
            f"set Sumo__Plant__Sideflowdivider__param__Qpumped_target {IMLR}",
            f"set Sumo__Plant__CSTR3__param__DOSP {DO}",
            f"set Sumo__Plant__Carbon1__param__Q {Carbon}",
            f"set Sumo__StopTime {15 * dtool.minute}",
            f"set Sumo__DataComm {15 * dtool.minute}",
            "mode dynamic", "start",
        ],
        variables=[
            "Sumo__Time", "Sumo__Plant__Influent__Q", "Sumo__Plant__Effluent__Q",
            "Sumo__Plant__Effluent__TCOD", "Sumo__Plant__Effluent__SNHx",
            "Sumo__Plant__Effluent__TN", "Sumo__Plant__CostCenter__OPEXplant_d",
            "Sumo__Plant__Effluent__TBOD_5", "Sumo__Plant__Effluent__SNOx",
            "Sumo__Plant__Effluent__SKN", "Sumo__Plant__Effluent__XTSS",
            "Sumo__Plant__Pipe9__Q", "Sumo__Plant__Pipe12__Q",
            "Sumo__Plant__Pipe13__Q", "Sumo__Plant__Pipe13__XTSS",
            "Sumo__Plant__CSTR__kLaGO2", "Sumo__Plant__CSTR2__kLaGO2",
            "Sumo__Plant__CSTR2__SNOx", "Sumo__Plant__CSTR3__kLaGO2",
            "Sumo__Plant__CSTR4__kLaGO2",
        ],
        jobData={k: [] for k in keys} | {"wait_for_save": False, ds.get_sumo().persistent: True},
    )
    # 使用 Event 替代 busy-wait，减少 CPU 空转
    _sim_done_event.wait(timeout=300)

    for jd in ds.get_sumo().jobData.values():
        vals = {k: jd[k][-1] for k in keys}
        break

    metrics = calculate_metrics(
        vals["Eff_XTSS"], vals["Eff_TCOD"], vals["Eff_SKN"],
        vals["Eff_SNHx"], vals["Eff_TBOD_5"], vals["Q_Eff"],
        vals["Q_IMLR"], vals["Q_RAS"], vals["Q_WAS"], vals["WAS_XTSS"],
        vals["kLa_CSTR"], vals["kLa_CSTR2"], vals["kLa_CSTR3"], vals["kLa_CSTR4"],
        do_sat, v_cstr, v_cstr2, v_cstr3, v_cstr4,
    )
    ds.get_sumo().cleanup()
    return {**vals, **metrics}


class RunSimulationTool(BaseTool):
    name: str = "run_simulation"
    description: str = "执行 SUMO 批量仿真，返回所有 episode 的结果 JSON"
    args_schema: type[BaseModel] = BaseModel

    def _run(self, influent_data_json: str, runtime_dir: str,
             do: float = 2.0, imlr: float = 34560, carbon: float = 0.0,
             do_sat: float = 9.458, v_cstr: float = 750,
             v_cstr2: float = 1500, v_cstr3: float = 3000, v_cstr4: float = 1500) -> str:
        data = json.loads(influent_data_json)
        return json.dumps(
            self.run(data, runtime_dir, do, imlr, carbon, do_sat, v_cstr, v_cstr2, v_cstr3, v_cstr4),
            ensure_ascii=False, default=str,
        )

    @staticmethod
    def run(data: list[dict], runtime_dir: str,
            do: float = 2.0, imlr: float = 34560, carbon: float = 0.0,
            do_sat: float = 9.458, v_cstr: float = 750,
            v_cstr2: float = 1500, v_cstr3: float = 3000, v_cstr4: float = 1500,
            progress_callback: Callable[[int, int, str], None] | None = None) -> list[dict]:
        """执行仿真，返回结果 list[dict]。可被 orchestrator 直接调用。"""
        ds.get_sumo().setParallelJobs(1)
        ds.get_sumo().message_callback = _msg_callback
        ds.get_sumo().datacomm_callback = _data_callback

        original_cwd = os.getcwd()
        os.chdir(runtime_dir)
        try:
            results = []
            for i, row in enumerate(data):
                Q = row["Influent Flow Rate (m3/d)"]
                COD = row["Influent COD (mg/L)"]
                TKN = row["Influent TKN (mg/L)"]
                ts = row["Time"]
                try:
                    sim = _run_one_episode(
                        "sim.dll", "init.scs", "episode_initial_state.xml",
                        Q, COD, TKN, do, imlr, carbon,
                        do_sat, v_cstr, v_cstr2, v_cstr3, v_cstr4,
                    )
                    results.append({
                        "Episode": i + 1, "Time": ts,
                        "Influent_Flow": Q, "Influent_COD": COD,
                        "Influent_SNHx": row["Influent SNHx (mg/L)"], "Influent_TKN": TKN,
                        "DO": do, "IMLR": imlr, "Carbon": carbon,
                        "Q_Eff": sim["Q_Eff"], "Eff_TCOD": sim["Eff_TCOD"],
                        "Eff_SNHx": sim["Eff_SNHx"], "Eff_TN": sim["Eff_TN"],
                        "Eff_TBOD_5": sim["Eff_TBOD_5"], "Eff_SNOx": sim["Eff_SNOx"],
                        "Eff_SKN": sim["Eff_SKN"], "Eff_XTSS": sim["Eff_XTSS"],
                        "CSTR2_SNOx": sim["CSTR2_SNOx"], "OPEXplant_d": sim["OPEXplant_d"],
                        "EQI": sim["EQI"], "AE": sim["AE"], "PE": sim["PE"],
                        "ME": sim["ME"], "OCI": sim["OCI"], "Power": sim["Power"],
                        "Status": "success", "Error": "",
                    })
                except Exception as e:
                    results.append({
                        "Episode": i + 1, "Time": ts,
                        "Influent_Flow": Q, "Influent_COD": COD,
                        "Influent_SNHx": row["Influent SNHx (mg/L)"], "Influent_TKN": TKN,
                        "DO": do, "IMLR": imlr, "Carbon": carbon,
                        "Status": "failed", "Error": str(e),
                    })

                if os.path.exists("tmp_state.xml"):
                    os.replace("tmp_state.xml", "episode_initial_state.xml")

                if progress_callback:
                    status = "成功" if results[-1]["Status"] == "success" else f"失败: {results[-1].get('Error', '')}"
                    progress_callback(i + 1, len(data), status)

            return results
        finally:
            os.chdir(original_cwd)
