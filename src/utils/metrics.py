def calculate_metrics(
    Eff_XTSS, Eff_TCOD, Eff_SKN, Eff_SNHx, Eff_TBOD_5,
    Q_Eff, Q_IMLR, Q_RAS, Q_WAS, WAS_XTSS,
    kLa_CSTR, kLa_CSTR2, kLa_CSTR3, kLa_CSTR4,
    DO_sat, V_CSTR, V_CSTR2, V_CSTR3, V_CSTR4,
) -> dict:
    EQI = (2 * Eff_XTSS + Eff_TCOD + 30 * Eff_SKN + 10 * Eff_SNHx + 2 * Eff_TBOD_5) * Q_Eff / 1000
    AE = (DO_sat / (1.8 * 1000)) * (
        V_CSTR * kLa_CSTR + V_CSTR2 * kLa_CSTR2 + V_CSTR3 * kLa_CSTR3 + V_CSTR4 * kLa_CSTR4
    )
    PE = 0.004 * Q_IMLR + 0.008 * Q_RAS + 0.05 * Q_WAS
    Power = PE + AE

    ME_CSTR = 24 * 0.005 * V_CSTR * kLa_CSTR if kLa_CSTR < 20 else 0
    ME_CSTR2 = 24 * 0.005 * V_CSTR2 * kLa_CSTR2 if kLa_CSTR2 < 20 else 0
    ME_CSTR3 = 24 * 0.005 * V_CSTR3 * kLa_CSTR3 if kLa_CSTR3 < 20 else 0
    ME_CSTR4 = 24 * 0.005 * V_CSTR4 * kLa_CSTR4 if kLa_CSTR4 < 20 else 0
    ME = ME_CSTR + ME_CSTR2 + ME_CSTR3 + ME_CSTR4
    SP = (1 / 1000) * WAS_XTSS * Q_WAS
    OCI = AE + PE + ME + 5 * SP

    return {"EQI": EQI, "AE": AE, "PE": PE, "ME": ME, "OCI": OCI, "Power": Power}
