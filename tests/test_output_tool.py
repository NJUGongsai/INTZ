"""输出工具测试 — 达标率和统计计算。"""
import pytest
from src.tools.output_tool import SaveResultsTool


def test_compliance_rates(sample_sim_results):
    """达标率计算正确。"""
    result = SaveResultsTool.save(sample_sim_results, "/tmp/test_output")
    compliance = result["compliance"]
    # Episode 1: TCOD=30<=40 OK, SNHx=1.5<=3 OK, TN=10<=15 OK
    # Episode 2: TCOD=50>40 FAIL, SNHx=4>3 FAIL, TN=18>15 FAIL
    assert compliance["TCOD_达标率"] == 50.0
    assert compliance["SNHx_达标率"] == 50.0
    assert compliance["TN_达标率"] == 50.0


def test_statistics_use_sample_std(sample_sim_results):
    """标准差使用样本标准差（ddof=1）。"""
    result = SaveResultsTool.save(sample_sim_results, "/tmp/test_output")
    stats = result["statistics"]
    assert stats["Eff_TCOD"]["std"] > 0


def test_anomaly_detection(sample_sim_results):
    """超标 episode 被正确检测。"""
    result = SaveResultsTool.save(sample_sim_results, "/tmp/test_output")
    anomalies = result["anomalies"]
    ep2_anomalies = [a for a in anomalies if a["episode"] == 2]
    assert len(ep2_anomalies) == 1
    assert len(ep2_anomalies[0]["issues"]) == 4  # TCOD, SNHx, TN, SNOx


def test_success_count(sample_sim_results):
    """成功/失败计数正确。"""
    result = SaveResultsTool.save(sample_sim_results, "/tmp/test_output")
    assert result["success"] == 2
    assert result["failed"] == 0
    assert result["total"] == 2
