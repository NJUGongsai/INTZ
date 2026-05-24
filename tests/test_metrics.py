"""指标计算测试。"""
import pytest
from src.utils.metrics import calculate_metrics


def test_eqi_calculation():
    """EQI = (2*XTSS + TCOD + 30*SKN + 10*SNHx + 2*TBOD5) * Qeff / 1000"""
    result = calculate_metrics(
        Eff_XTSS=10, Eff_TCOD=30, Eff_SKN=3, Eff_SNHx=2, Eff_TBOD_5=5,
        Q_Eff=1000, Q_IMLR=30000, Q_RAS=5000, Q_WAS=200, WAS_XTSS=5000,
        kLa_CSTR=15, kLa_CSTR2=15, kLa_CSTR3=15, kLa_CSTR4=15,
        DO_sat=9.458, V_CSTR=750, V_CSTR2=1500, V_CSTR3=3000, V_CSTR4=1500,
    )
    expected_eqi = (2*10 + 30 + 30*3 + 10*2 + 2*5) * 1000 / 1000
    assert abs(result["EQI"] - expected_eqi) < 0.01


def test_pe_calculation():
    """PE = 0.004*Q_IMLR + 0.008*Q_RAS + 0.05*Q_WAS"""
    result = calculate_metrics(
        Eff_XTSS=10, Eff_TCOD=30, Eff_SKN=3, Eff_SNHx=2, Eff_TBOD_5=5,
        Q_Eff=1000, Q_IMLR=30000, Q_RAS=5000, Q_WAS=200, WAS_XTSS=5000,
        kLa_CSTR=15, kLa_CSTR2=15, kLa_CSTR3=15, kLa_CSTR4=15,
        DO_sat=9.458, V_CSTR=750, V_CSTR2=1500, V_CSTR3=3000, V_CSTR4=1500,
    )
    expected_pe = 0.004*30000 + 0.008*5000 + 0.05*200
    assert abs(result["PE"] - expected_pe) < 0.01


def test_me_threshold():
    """kLa < 20 时有搅拌能耗，kLa >= 20 时 ME=0。"""
    result_low = calculate_metrics(
        Eff_XTSS=10, Eff_TCOD=30, Eff_SKN=3, Eff_SNHx=2, Eff_TBOD_5=5,
        Q_Eff=1000, Q_IMLR=30000, Q_RAS=5000, Q_WAS=200, WAS_XTSS=5000,
        kLa_CSTR=15, kLa_CSTR2=15, kLa_CSTR3=15, kLa_CSTR4=15,
        DO_sat=9.458, V_CSTR=750, V_CSTR2=1500, V_CSTR3=3000, V_CSTR4=1500,
    )
    assert result_low["ME"] > 0

    result_high = calculate_metrics(
        Eff_XTSS=10, Eff_TCOD=30, Eff_SKN=3, Eff_SNHx=2, Eff_TBOD_5=5,
        Q_Eff=1000, Q_IMLR=30000, Q_RAS=5000, Q_WAS=200, WAS_XTSS=5000,
        kLa_CSTR=25, kLa_CSTR2=25, kLa_CSTR3=25, kLa_CSTR4=25,
        DO_sat=9.458, V_CSTR=750, V_CSTR2=1500, V_CSTR3=3000, V_CSTR4=1500,
    )
    assert result_high["ME"] == 0


def test_power_equals_ae_plus_pe():
    result = calculate_metrics(
        Eff_XTSS=10, Eff_TCOD=30, Eff_SKN=3, Eff_SNHx=2, Eff_TBOD_5=5,
        Q_Eff=1000, Q_IMLR=30000, Q_RAS=5000, Q_WAS=200, WAS_XTSS=5000,
        kLa_CSTR=15, kLa_CSTR2=15, kLa_CSTR3=15, kLa_CSTR4=15,
        DO_sat=9.458, V_CSTR=750, V_CSTR2=1500, V_CSTR3=3000, V_CSTR4=1500,
    )
    assert abs(result["Power"] - (result["AE"] + result["PE"])) < 0.001
