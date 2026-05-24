"""意图解析测试 — 正则匹配层。"""
import sys
from types import ModuleType
from unittest.mock import MagicMock

# Mock heavy transitive deps so we can import intent_parser without langchain
for mod_name in ("langchain_openai", "langchain_core", "langchain_core.messages",
                 "langchain_core.prompts", "langchain"):
    sys.modules.setdefault(mod_name, MagicMock())

# Ensure project root on path (conftest does this too, but be safe)
from pathlib import Path
_root = str(Path(__file__).resolve().parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

import pytest
from src.intent_parser import parse_intent, _fallback_parse


DEFAULT_PARAMS = {
    "DO": 2.0, "IMLR": 34560, "Carbon": 0,
    "V_CSTR": 750, "V_CSTR2": 1500, "V_CSTR3": 3000, "V_CSTR4": 1500, "DO_sat": 9.458,
}


class TestExactMatch:
    def test_quit_english(self):
        intent = parse_intent("quit", DEFAULT_PARAMS)
        assert intent.intent == "quit"
        assert intent.confidence > 0.9

    def test_quit_chinese(self):
        intent = parse_intent("退出", DEFAULT_PARAMS)
        assert intent.intent == "quit"

    def test_show_config(self):
        intent = parse_intent("当前参数", DEFAULT_PARAMS)
        assert intent.intent == "show_config"


class TestRegexRun:
    def test_run_simple(self):
        intent = parse_intent("跑仿真", DEFAULT_PARAMS)
        assert intent.intent == "run"
        assert intent.run_limit is None

    def test_run_with_limit(self):
        intent = parse_intent("跑前10行仿真", DEFAULT_PARAMS)
        assert intent.intent == "run"
        assert intent.run_limit == 10

    def test_run_all(self):
        intent = parse_intent("运行全部", DEFAULT_PARAMS)
        assert intent.intent == "run"


class TestRegexModify:
    def test_modify_do(self):
        intent = parse_intent("DO改成2.5", DEFAULT_PARAMS)
        assert intent.intent == "modify"
        assert intent.params_to_modify.get("DO") == 2.5

    def test_modify_cstr3(self):
        intent = parse_intent("CSTR3体积改成4000", DEFAULT_PARAMS)
        assert intent.intent == "modify"
        assert intent.params_to_modify.get("V_CSTR3") == 4000

    def test_modify_chinese_name(self):
        intent = parse_intent("好氧池改成3500", DEFAULT_PARAMS)
        assert intent.intent == "modify"
        assert intent.params_to_modify.get("V_CSTR3") == 3500

    def test_modify_and_run(self):
        intent = parse_intent("DO改成2.5再跑一次", DEFAULT_PARAMS)
        assert intent.intent == "modify_and_run"
        assert intent.params_to_modify.get("DO") == 2.5


class TestRegexQuery:
    def test_query_with_at(self):
        intent = parse_intent("@平均出水氨氮是多少", DEFAULT_PARAMS)
        assert intent.intent == "query"
        assert intent.query_text == "平均出水氨氮是多少"

    def test_explain(self):
        intent = parse_intent("解释EQI指标", DEFAULT_PARAMS)
        assert intent.intent == "explain"


class TestFallback:
    def test_fallback_unknown(self):
        intent = _fallback_parse("乱七八糟的输入")
        assert intent.intent == "unknown"

    def test_fallback_run(self):
        intent = _fallback_parse("帮我跑一下仿真")
        assert intent.intent == "run"

    def test_fallback_query(self):
        intent = _fallback_parse("哪些超标了")
        assert intent.intent == "query"
