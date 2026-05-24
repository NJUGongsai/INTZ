"""配置加载测试。"""
import os
import pytest
from pathlib import Path


def test_config_yaml_loads(project_root, tmp_path):
    """config.yaml 能被正确加载。"""
    yaml_content = """
sumo:
  do_fixed: 3.0
  imlr_fixed: 50000
llm:
  model: "gpt-4o"
"""
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(yaml_content)

    from src.config.config import _load_yaml_config
    result = _load_yaml_config(cfg_file)
    assert result["sumo"]["do_fixed"] == 3.0
    assert result["sumo"]["imlr_fixed"] == 50000
    assert result["llm"]["model"] == "gpt-4o"


def test_env_var_overrides_yaml(tmp_path, monkeypatch):
    """环境变量覆盖 config.yaml 值。"""
    yaml_content = """
sumo:
  do_fixed: 2.0
llm:
  model: "gpt-4o-mini"
"""
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(yaml_content)

    monkeypatch.setenv("ZNT2_SUMO_DO_FIXED", "5.0")
    monkeypatch.setenv("OPENAI_MODEL_NAME", "claude-sonnet")

    from src.config.config import _load_yaml_config
    result = _load_yaml_config(cfg_file)
    assert result["sumo"]["do_fixed"] == 5.0
    assert result["llm"]["model"] == "claude-sonnet"


def test_defaults_when_no_yaml(tmp_path):
    """没有 config.yaml 时使用代码默认值。"""
    from src.config.config import _load_yaml_config
    result = _load_yaml_config(tmp_path / "nonexistent.yaml")
    assert result == {}
