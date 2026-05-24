"""SUMO 仿真出水指标计算。

基于 Dynamita SUMO 仿真输出，计算 EQI / AE / PE / ME / OCI / Power 等运行指标。
"""


def calculate_metrics(
    Eff_XTSS: float, Eff_TCOD: float, Eff_SKN: float,
    Eff_SNHx: float, Eff_TBOD_5: float,
    Q_Eff: float, Q_IMLR: float, Q_RAS: float, Q_WAS: float, WAS_XTSS: float,
    kLa_CSTR: float, kLa_CSTR2: float, kLa_CSTR3: float, kLa_CSTR4: float,
    DO_sat: float, V_CSTR: float, V_CSTR2: float, V_CSTR3: float, V_CSTR4: float,
) -> dict:
    """计算仿真运行指标。

    Returns:
        dict with keys: EQI, AE, PE, ME, OCI, Power
    """
    # EQI: 出水质量指数 (mg/L * m3/d / 1000)
    EQI = (2 * Eff_XTSS + Eff_TCOD + 30 * Eff_SKN + 10 * Eff_SNHx + 2 * Eff_TBOD_5) * Q_Eff / 1000

    # AE: 曝气能耗 (kWh/d)，系数 1.8 为氧转移效率常数
    AE = (DO_sat / (1.8 * 1000)) * (
        V_CSTR * kLa_CSTR + V_CSTR2 * kLa_CSTR2 + V_CSTR3 * kLa_CSTR3 + V_CSTR4 * kLa_CSTR4
    )

    # PE: 泵送能耗 (kWh/d)，系数 0.004/0.008/0.05 为各泵能耗因子
    PE = 0.004 * Q_IMLR + 0.008 * Q_RAS + 0.05 * Q_WAS
    Power = PE + AE

    # ME: 搅拌能耗 (kWh/d)，kLa < 20 时启用搅拌，系数 0.005 为搅拌能耗因子
    ME_THRESHOLD = 20.0
    ME_FACTOR = 0.005
    ME = sum(
        24 * ME_FACTOR * vol * kla if kla < ME_THRESHOLD else 0
        for vol, kla in [
            (V_CSTR, kLa_CSTR), (V_CSTR2, kLa_CSTR2),
            (V_CSTR3, kLa_CSTR3), (V_CSTR4, kLa_CSTR4),
        ]
    )

    # SP: 剩余污泥产率，OCI: 综合运行成本
    SP = (1 / 1000) * WAS_XTSS * Q_WAS
    OCI = AE + PE + ME + 5 * SP

    return {"EQI": EQI, "AE": AE, "PE": PE, "ME": ME, "OCI": OCI, "Power": Power}
