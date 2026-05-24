"""MemoryStore 测试。"""
import pytest


def test_memory_store_defaults():
    from src.memory_store import MemoryStore
    m = MemoryStore()
    assert m.sim_results == []
    assert m.save_data == {}
    assert m.current_params == {}
    assert m.analysis_report == ""
    assert m.agent_outputs == {}


def test_memory_store_write_read():
    from src.memory_store import MemoryStore
    m = MemoryStore()
    m.sim_results = [{"Episode": 1, "Status": "success"}]
    m.save_data = {"compliance": {"TCOD_达标率": 80.0}}
    m.agent_outputs["diagnosis"] = {"status": "success", "result": "DO 不足"}
    assert m.sim_results[0]["Episode"] == 1
    assert m.save_data["compliance"]["TCOD_达标率"] == 80.0
    assert m.agent_outputs["diagnosis"]["result"] == "DO 不足"


def test_memory_store_from_simulation():
    from src.memory_store import MemoryStore
    m = MemoryStore(
        sim_results=[{"Episode": 1}, {"Episode": 2}],
        current_params={"DO": 2.0, "V_CSTR3": 3000},
        save_data={"total": 2, "success": 2},
    )
    assert len(m.sim_results) == 2
    assert m.current_params["DO"] == 2.0
