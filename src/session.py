"""Session 管理模块 — 仿真参数、上下文状态、参数校验。"""

from src.config.config import config

PARAM_BOUNDS: dict[str, tuple[float, float, str]] = {
    "DO": (0.0, 10.0, "溶解氧 (mg/L)"),
    "IMLR": (0, 200000, "内循环流量 (m3/d)"),
    "Carbon": (0, 100, "碳源投加 (m3/d)"),
    "V_CSTR": (100, 10000, "厌氧池体积 (m3)"),
    "V_CSTR2": (100, 10000, "缺氧池体积 (m3)"),
    "V_CSTR3": (100, 10000, "好氧池体积 (m3)"),
    "V_CSTR4": (100, 10000, "后缺氧池体积 (m3)"),
    "DO_sat": (5, 15, "DO 饱和值 (mg/L)"),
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


class SessionContext:
    """管理仿真会话状态：参数、结果、上下文。"""

    def __init__(self):
        self.last_result = None
        self.last_results_json: str = ""
        self.last_stats: dict = {}
        self.last_input: str = ""
        self.current_params: dict = {
            "DO": config.sumo.do_fixed,
            "IMLR": config.sumo.imlr_fixed,
            "Carbon": config.sumo.carbon_fixed,
            "V_CSTR": config.sumo.v_cstr,
            "V_CSTR2": config.sumo.v_cstr2,
            "V_CSTR3": config.sumo.v_cstr3,
            "V_CSTR4": config.sumo.v_cstr4,
            "DO_sat": config.sumo.do_sat,
        }

    def validate_param(self, key: str, value: float) -> str | None:
        """校验单个参数范围。返回错误信息或 None。"""
        if key not in PARAM_BOUNDS:
            return f"未知参数: {key}"
        lo, hi, desc = PARAM_BOUNDS[key]
        if not (lo <= value <= hi):
            return f"[{key}] {desc} 超出范围 [{lo}, {hi}]，当前值: {value}"
        return None

    def apply_params(self, params: dict) -> list[str]:
        """应用参数修改，返回错误信息列表（空=全部成功）。"""
        errors = []
        for key, value in params.items():
            value = float(value)
            err = self.validate_param(key, value)
            if err:
                errors.append(err)
            else:
                config_key = PARAM_TO_CONFIG.get(key)
                if config_key:
                    setattr(config.sumo, config_key, value)
                self.current_params[key] = value
        return errors

    def get_params_snapshot(self) -> dict:
        return dict(self.current_params)

    def format_params_display(self) -> str:
        parts = [f"{k}={v}" for k, v in self.current_params.items()]
        return " | ".join(parts)
