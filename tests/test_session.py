"""Session 模块测试 — 参数管理和校验。"""
import pytest


def test_session_init():
    """Session 初始化时从 config 读取默认参数。"""
    from src.session import SessionContext
    ctx = SessionContext()
    assert "DO" in ctx.current_params
    assert "V_CSTR3" in ctx.current_params
    assert ctx.last_result is None


def test_apply_valid_params():
    """合法参数能正常应用。"""
    from src.session import SessionContext
    ctx = SessionContext()
    changes = ctx.apply_params({"DO": 3.0, "V_CSTR3": 4000})
    assert len(changes) == 0  # empty list means no errors
    assert ctx.current_params["DO"] == 3.0
    assert ctx.current_params["V_CSTR3"] == 4000


def test_reject_out_of_bounds():
    """越界参数被拒绝，不修改当前值。"""
    from src.session import SessionContext
    ctx = SessionContext()
    original_do = ctx.current_params["DO"]
    errors = ctx.apply_params({"DO": -1.0})
    assert len(errors) == 1
    assert "DO" in errors[0]
    assert ctx.current_params["DO"] == original_do


def test_reject_zero_cstr():
    """CSTR 体积不能为 0。"""
    from src.session import SessionContext
    ctx = SessionContext()
    errors = ctx.apply_params({"V_CSTR": 0})
    assert len(errors) == 1
    assert "V_CSTR" in errors[0]


def test_partial_reject():
    """部分合法、部分越界时，只应用合法参数。"""
    from src.session import SessionContext
    ctx = SessionContext()
    errors = ctx.apply_params({"DO": 3.0, "V_CSTR3": -100})
    assert len(errors) == 1
    assert ctx.current_params["DO"] == 3.0  # applied
    assert ctx.current_params["V_CSTR3"] != -100  # rejected


def test_get_params_snapshot():
    """参数快照返回副本。"""
    from src.session import SessionContext
    ctx = SessionContext()
    snapshot = ctx.get_params_snapshot()
    snapshot["DO"] = 999
    assert ctx.current_params["DO"] != 999


def test_format_params_display():
    """格式化显示参数。"""
    from src.session import SessionContext
    ctx = SessionContext()
    display = ctx.format_params_display()
    assert "DO=" in display
    assert "|" in display
