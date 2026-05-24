"""Controller 测试 — 意图分发逻辑。"""
import sys
from pathlib import Path
from unittest.mock import MagicMock

# Mock heavy transitive deps so we can import controller without langchain/crewai
for mod_name in ("langchain_openai", "langchain_core", "langchain_core.messages",
                 "langchain_core.prompts", "langchain", "crewai", "crewai.tools"):
    sys.modules.setdefault(mod_name, MagicMock())

_root = str(Path(__file__).resolve().parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

import pytest
from src.intent_parser import UserIntent


def test_get_handler_returns_callable():
    """每种 intent 都有对应的 handler。"""
    from src.controller import Controller
    ctrl = Controller()
    for intent_name in ["run", "modify", "modify_and_run", "query", "explain", "show_config", "quit", "unknown"]:
        handler = ctrl._get_handler(intent_name)
        assert callable(handler)


def test_handle_show_config(capsys):
    """show_config handler 打印当前参数。"""
    from src.controller import Controller
    ctrl = Controller()
    intent = UserIntent(intent="show_config", response="以下是当前参数。")
    ctrl._handle_show_config(intent)
    captured = capsys.readouterr()
    assert "DO=" in captured.out


def test_handle_modify():
    """modify handler 调用 session.apply_params。"""
    from src.controller import Controller
    ctrl = Controller()
    intent = UserIntent(intent="modify", params_to_modify={"DO": 3.0})
    ctrl._handle_modify(intent)
    assert ctrl.session.current_params["DO"] == 3.0
