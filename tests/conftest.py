"""pytest 公共 fixtures。"""
import sys
from pathlib import Path
from unittest.mock import MagicMock

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Mock langchain_openai（未安装），使 intent_parser 等模块可导入
for _mod in ("langchain_openai",):
    if _mod not in sys.modules:
        sys.modules[_mod] = MagicMock()

import pytest


@pytest.fixture
def project_root():
    return PROJECT_ROOT


@pytest.fixture
def sample_influent_rows():
    return [
        {
            "Time": "2024-01-01",
            "Influent Flow Rate (m3/d)": 1000,
            "Influent COD (mg/L)": 300,
            "Influent SNHx (mg/L)": 25,
            "Influent TKN (mg/L)": 35,
        },
        {
            "Time": "2024-01-02",
            "Influent Flow Rate (m3/d)": 1200,
            "Influent COD (mg/L)": 350,
            "Influent SNHx (mg/L)": 30,
            "Influent TKN (mg/L)": 40,
        },
    ]


@pytest.fixture
def sample_sim_results():
    return [
        {
            "Episode": 1, "Time": "2024-01-01",
            "Influent_Flow": 1000, "Influent_COD": 300, "Influent_SNHx": 25, "Influent_TKN": 35,
            "DO": 2.0, "IMLR": 34560, "Carbon": 0,
            "Eff_TCOD": 30, "Eff_SNHx": 1.5, "Eff_TN": 10,
            "Eff_TBOD_5": 5, "Eff_SNOx": 2.0, "Eff_SKN": 3, "Eff_XTSS": 8,
            "CSTR2_SNOx": 3.0, "OPEXplant_d": 100,
            "EQI": 200, "AE": 500, "PE": 100, "ME": 50, "OCI": 800, "Power": 600,
            "Status": "success", "Error": "",
        },
        {
            "Episode": 2, "Time": "2024-01-02",
            "Influent_Flow": 1200, "Influent_COD": 350, "Influent_SNHx": 30, "Influent_TKN": 40,
            "DO": 2.0, "IMLR": 34560, "Carbon": 0,
            "Eff_TCOD": 50, "Eff_SNHx": 4.0, "Eff_TN": 18,
            "Eff_TBOD_5": 8, "Eff_SNOx": 0.5, "Eff_SKN": 5, "Eff_XTSS": 15,
            "CSTR2_SNOx": 0.8, "OPEXplant_d": 150,
            "EQI": 300, "AE": 600, "PE": 120, "ME": 60, "OCI": 1000, "Power": 720,
            "Status": "success", "Error": "",
        },
    ]
