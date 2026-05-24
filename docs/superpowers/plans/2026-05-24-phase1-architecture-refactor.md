# ZNT2 Phase 1 架构重构 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 重构 ZNT2 基础架构，使代码结构清晰、可测试、可部署，为后续多 Agent 扩展铺路。

**Architecture:** main.py 解耦为 Controller 模式（main.py + controller.py + session.py），SUMO 单例改为惰性工厂，意图识别改为正则优先 + LLM 兜底，配置外置为 config.yaml + 环境变量。

**Tech Stack:** Python 3.10+, CrewAI, langchain-openai, pytest, PyYAML, pydantic, pandas

---

## 文件结构总览

### 新增文件
| 文件 | 职责 |
|------|------|
| `src/session.py` | SessionContext + 参数管理 + 参数校验 |
| `src/controller.py` | 交互循环 + 意图分发 + handler 调用 |
| `config.yaml` | 外置配置文件 |
| `tests/conftest.py` | pytest fixtures |
| `tests/test_config.py` | 配置加载测试 |
| `tests/test_session.py` | Session 测试 |
| `tests/test_intent_parser.py` | 意图解析测试 |
| `tests/test_metrics.py` | 指标计算测试 |
| `tests/test_output_tool.py` | 输出工具测试 |
| `tests/test_controller.py` | Controller 测试 |

### 修改文件
| 文件 | 变更 |
|------|------|
| `src/__init__.py` | 统一 sys.path 管理 |
| `src/config/config.py` | 支持 config.yaml + 环境变量覆盖 |
| `src/intent_parser.py` | 正则优先 + LLM 兜底 |
| `src/orchestrator.py` | 传入 progress_callback |
| `src/tools/sim_tool.py` | `ds.sumo` → `ds.get_sumo()` + progress_callback |
| `dynamita/scheduler.py` | 惰性工厂 `get_sumo()` |
| `main.py` | 精简为入口 |
| `README.md` | 更新 |

---

## Task 1: 测试基础设施 + 路径管理清理

**Files:**
- Modify: `src/__init__.py`
- Create: `tests/conftest.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: 创建 tests 目录和 __init__.py**

```bash
mkdir -p tests
touch tests/__init__.py
```

- [ ] **Step 2: 重写 src/__init__.py 统一路径管理**

```python
"""ZNT2 源码包入口 — 统一 sys.path 管理。"""
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))
```

- [ ] **Step 3: 删除各文件中的 sys.path.insert hack**

从以下文件中删除 `sys.path.insert` 相关代码（3-4 行）：
- `src/intent_parser.py` — 删除 lines 14-16 (`PROJECT_ROOT = ...` + `if str(PROJECT_ROOT) not in sys.path`)
- `src/orchestrator.py` — 删除 lines 20-22
- `src/tools/prep_tool.py` — 删除 lines 7-9 (`_DYNAMITA_DIR` + `if _DYNAMITA_DIR not in sys.path`)
- `src/tools/sim_tool.py` — 删除 lines 12-14 (同上)

每个文件中 `from src.xxx import yyy` 保持不变，因为 `src/__init__.py` 已经把 PROJECT_ROOT 加入了 sys.path。

- [ ] **Step 4: 创建 tests/conftest.py**

```python
"""pytest 公共 fixtures。"""
import sys
from pathlib import Path

# 确保项目根目录在 sys.path 中
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pytest


@pytest.fixture
def project_root():
    return PROJECT_ROOT


@pytest.fixture
def sample_influent_rows():
    """仿真用的样例进水数据行。"""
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
    """仿真用的样例仿真结果。"""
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
```

- [ ] **Step 5: 验证 import 正常**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -c "from src.config.config import config; print('OK')"
```
Expected: `OK`

- [ ] **Step 6: Commit**

```bash
git add src/__init__.py tests/ src/intent_parser.py src/orchestrator.py src/tools/prep_tool.py src/tools/sim_tool.py
git commit -m "refactor: unify sys.path management in src/__init__.py, add test infrastructure"
```

---

## Task 2: 配置外置 — config.yaml + 环境变量覆盖

**Files:**
- Create: `config.yaml`
- Modify: `src/config/config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: 创建 config.yaml**

```yaml
# ZNT2 仿真智能体配置
# 优先级: 环境变量 > config.yaml > 代码默认值

sumo:
  model_path: "assets/model/AA'OA'.sumo"
  initial_state: "assets/initial_state/episode_initial_state.xml"
  input_excel: "data/input/test data.xlsx"
  runtime_dir: "runtime"
  output_dir: "outputs"
  memory_dir: "memory"
  do_fixed: 2.0
  imlr_fixed: 34560
  carbon_fixed: 0.0
  do_sat: 9.458
  v_cstr: 750
  v_cstr2: 1500
  v_cstr3: 3000
  v_cstr4: 1500
  compliance:
    tcod_max: 40.0
    snhx_max: 3.0
    tn_max: 15.0
    snox_min: 1.0

llm:
  model: "gpt-4o-mini"
  temperature: 0.7
  max_tokens: 4096
  timeout: 180
```

- [ ] **Step 2: 写 test_config.py 失败测试**

```python
"""配置加载测试。"""
import os
import pytest
import tempfile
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
    # 环境变量应覆盖 yaml 值
    assert result["sumo"]["do_fixed"] == 5.0
    assert result["llm"]["model"] == "claude-sonnet"


def test_defaults_when_no_yaml(tmp_path):
    """没有 config.yaml 时使用代码默认值。"""
    from src.config.config import _load_yaml_config
    result = _load_yaml_config(tmp_path / "nonexistent.yaml")
    assert result == {}
```

- [ ] **Step 3: 运行测试验证失败**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_config.py -v
```
Expected: FAIL — `_load_yaml_config` 不存在

- [ ] **Step 4: 修改 src/config/config.py 支持 config.yaml**

```python
import os
from pathlib import Path
from dataclasses import dataclass, field
from dotenv import load_dotenv
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _load_yaml_config(yaml_path: Path | None = None) -> dict:
    """加载 config.yaml，返回嵌套 dict。文件不存在返回空 dict。"""
    if yaml_path is None:
        yaml_path = PROJECT_ROOT / "config.yaml"
    if not yaml_path.exists():
        return {}
    with open(yaml_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _env(key: str, default: str = "") -> str:
    """读取环境变量。"""
    return os.getenv(key, default)


def _env_float(key: str, default: float) -> float:
    """读取环境变量并转为 float，不存在或无法转换返回 default。"""
    val = os.getenv(key)
    if val is None:
        return default
    try:
        return float(val)
    except ValueError:
        return default


def _env_int(key: str, default: int) -> int:
    """读取环境变量并转为 int。"""
    val = os.getenv(key)
    if val is None:
        return default
    try:
        return int(val)
    except ValueError:
        return default


# 加载 config.yaml
_yaml = _load_yaml_config()
_sumo_yaml = _yaml.get("sumo", {})
_llm_yaml = _yaml.get("llm", {})
_comp_yaml = _sumo_yaml.get("compliance", {})


@dataclass
class LLMConfig:
    api_key: str = field(default_factory=lambda: _env("OPENAI_API_KEY"))
    base_url: str = field(default_factory=lambda: _env("OPENAI_API_BASE"))
    model: str = field(default_factory=lambda: _env("OPENAI_MODEL_NAME", _llm_yaml.get("model", "gpt-4o-mini")))
    temperature: float = _llm_yaml.get("temperature", 0.7)
    max_tokens: int = _llm_yaml.get("max_tokens", 4096)
    timeout: int = _llm_yaml.get("timeout", 180)


@dataclass
class ComplianceThresholds:
    """出水达标阈值（mg/L）"""
    TCOD_MAX: float = _comp_yaml.get("tcod_max", 40.0)
    SNHX_MAX: float = _comp_yaml.get("snhx_max", 3.0)
    TN_MAX: float = _comp_yaml.get("tn_max", 15.0)
    SNOX_MIN: float = _comp_yaml.get("snox_min", 1.0)


@dataclass
class SumoConfig:
    model_path: str = field(default_factory=lambda: _env("ZNT2_SUMO_MODEL_PATH",
        str(PROJECT_ROOT / _sumo_yaml.get("model_path", "assets/model/AA'OA'.sumo"))))
    initial_state: str = field(default_factory=lambda: str(PROJECT_ROOT / _sumo_yaml.get("initial_state",
        "assets/initial_state/episode_initial_state.xml")))
    input_excel: str = field(default_factory=lambda: _env("ZNT2_SUMO_INPUT_EXCEL",
        str(PROJECT_ROOT / _sumo_yaml.get("input_excel", "data/input/test data.xlsx"))))
    runtime_dir: str = field(default_factory=lambda: str(PROJECT_ROOT / _sumo_yaml.get("runtime_dir", "runtime")))
    output_dir: str = field(default_factory=lambda: str(PROJECT_ROOT / _sumo_yaml.get("output_dir", "outputs")))
    memory_dir: str = field(default_factory=lambda: str(PROJECT_ROOT / _sumo_yaml.get("memory_dir", "memory")))
    do_fixed: float = field(default_factory=lambda: _env_float("ZNT2_SUMO_DO_FIXED", _sumo_yaml.get("do_fixed", 2.0)))
    imlr_fixed: float = field(default_factory=lambda: _env_float("ZNT2_SUMO_IMLR_FIXED", _sumo_yaml.get("imlr_fixed", 34560)))
    carbon_fixed: float = field(default_factory=lambda: _env_float("ZNT2_SUMO_CARBON_FIXED", _sumo_yaml.get("carbon_fixed", 0.0)))
    do_sat: float = field(default_factory=lambda: _env_float("ZNT2_SUMO_DO_SAT", _sumo_yaml.get("do_sat", 9.458)))
    v_cstr: float = field(default_factory=lambda: _env_float("ZNT2_SUMO_V_CSTR", _sumo_yaml.get("v_cstr", 750)))
    v_cstr2: float = field(default_factory=lambda: _env_float("ZNT2_SUMO_V_CSTR2", _sumo_yaml.get("v_cstr2", 1500)))
    v_cstr3: float = field(default_factory=lambda: _env_float("ZNT2_SUMO_V_CSTR3", _sumo_yaml.get("v_cstr3", 3000)))
    v_cstr4: float = field(default_factory=lambda: _env_float("ZNT2_SUMO_V_CSTR4", _sumo_yaml.get("v_cstr4", 1500)))
    compliance: ComplianceThresholds = field(default_factory=ComplianceThresholds)


@dataclass
class Config:
    llm: LLMConfig = field(default_factory=LLMConfig)
    sumo: SumoConfig = field(default_factory=SumoConfig)
    verbose: bool = False


config = Config()
```

- [ ] **Step 5: 运行测试验证通过**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_config.py -v
```
Expected: 3 passed

- [ ] **Step 6: Commit**

```bash
git add config.yaml src/config/config.py tests/test_config.py
git commit -m "feat: externalize config to config.yaml with env var overrides"
```

---

## Task 3: Session 模块 — 参数管理 + 参数校验

**Files:**
- Create: `src/session.py`
- Create: `tests/test_session.py`

- [ ] **Step 1: 写 test_session.py 失败测试**

```python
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
    assert len(changes) == 2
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
    assert ctx.current_params["DO"] == original_do  # 未被修改


def test_reject_zero_cstr():
    """CSTR 体积不能为 0。"""
    from src.session import SessionContext
    ctx = SessionContext()
    errors = ctx.apply_params({"V_CSTR": 0})
    assert len(errors) == 1
    assert "V_CSTR" in errors[0]


def test_partial_reject():
    """部分参数合法、部分越界时，只应用合法参数。"""
    from src.session import SessionContext
    ctx = SessionContext()
    errors = ctx.apply_params({"DO": 3.0, "V_CSTR3": -100})
    assert len(errors) == 1
    assert ctx.current_params["DO"] == 3.0  # 已应用
    assert ctx.current_params["V_CSTR3"] != -100  # 被拒绝


def test_get_params_snapshot():
    """参数快照返回当前参数的副本。"""
    from src.session import SessionContext
    ctx = SessionContext()
    snapshot = ctx.get_params_snapshot()
    snapshot["DO"] = 999
    assert ctx.current_params["DO"] != 999  # 不影响原值


def test_format_params_display():
    """格式化显示参数。"""
    from src.session import SessionContext
    ctx = SessionContext()
    display = ctx.format_params_display()
    assert "DO=" in display
    assert "|" in display
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_session.py -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'src.session'`

- [ ] **Step 3: 创建 src/session.py**

```python
"""Session 管理模块 — 仿真参数、上下文状态、参数校验。"""

from src.config.config import config

PARAM_BOUNDS: dict[str, tuple[float, float, str]] = {
    "DO": (0.0, 10.0, "溶解氧 (mg/L)"),
    "IMLR": (0, 200000, "内循环流量 (m3/d)"),
    "Carbon": (0, 100, "碳源投加 (m3/d)"),
    "V_CSTR": (100, 10000, "厌氧池体积 (m3)"),
    "V_CSTR2": (100, 10000, "缺氧池体积 (m3)"),
    "V_CSTR3": (100, 10000, "好氧池体积 (m3)"),
    "V_CSTR4": (100, 10000, "后缺氧池体积 (m3)"),
    "DO_sat": (5, 15, "DO 饱和值 (mg/L)"),
}

PARAM_TO_CONFIG = {
    "DO": "do_fixed",
    "IMLR": "imlr_fixed",
    "Carbon": "carbon_fixed",
    "V_CSTR": "v_cstr",
    "V_CSTR2": "v_cstr2",
    "V_CSTR3": "v_cstr3",
    "V_CSTR4": "v_cstr4",
    "DO_sat": "do_sat",
}


class SessionContext:
    """管理仿真会话状态：参数、结果、上下文。"""

    def __init__(self):
        self.last_result = None
        self.last_results_json: str = ""
        self.last_stats: dict = {}
        self.last_input: str = ""
        self.current_params: dict = {
            "DO": config.sumo.do_fixed,
            "IMLR": config.sumo.imlr_fixed,
            "Carbon": config.sumo.carbon_fixed,
            "V_CSTR": config.sumo.v_cstr,
            "V_CSTR2": config.sumo.v_cstr2,
            "V_CSTR3": config.sumo.v_cstr3,
            "V_CSTR4": config.sumo.v_cstr4,
            "DO_sat": config.sumo.do_sat,
        }

    def validate_param(self, key: str, value: float) -> str | None:
        """校验单个参数范围。返回错误信息或 None（合法）。"""
        if key not in PARAM_BOUNDS:
            return f"未知参数: {key}"
        lo, hi, desc = PARAM_BOUNDS[key]
        if not (lo <= value <= hi):
            return f"{desc} 超出范围 [{lo}, {hi}]，当前值: {value}"
        return None

    def apply_params(self, params: dict) -> list[str]:
        """应用参数修改，返回错误信息列表（空列表表示全部成功）。"""
        errors = []
        for key, value in params.items():
            value = float(value)
            err = self.validate_param(key, value)
            if err:
                errors.append(err)
            else:
                config_key = PARAM_TO_CONFIG.get(key)
                if config_key:
                    setattr(config.sumo, config_key, value)
                self.current_params[key] = value
        return errors

    def get_params_snapshot(self) -> dict:
        """返回当前参数的副本。"""
        return dict(self.current_params)

    def format_params_display(self) -> str:
        """格式化显示当前参数。"""
        parts = [f"{k}={v}" for k, v in self.current_params.items()]
        return " | ".join(parts)
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_session.py -v
```
Expected: 7 passed

- [ ] **Step 5: Commit**

```bash
git add src/session.py tests/test_session.py
git commit -m "feat: add SessionContext with parameter validation"
```

---

## Task 4: 意图识别重构 — 正则优先 + LLM 兜底

**Files:**
- Modify: `src/intent_parser.py`
- Create: `tests/test_intent_parser.py`

- [ ] **Step 1: 写 test_intent_parser.py 测试**

```python
"""意图解析测试 — 正则匹配层。"""
import pytest
from src.intent_parser import parse_intent, UserIntent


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

    def test_show_config_english(self):
        intent = parse_intent("config", DEFAULT_PARAMS)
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

    def test_run_with_limit_chinese_number(self):
        intent = parse_intent("运行前5行", DEFAULT_PARAMS)
        assert intent.intent == "run"
        assert intent.run_limit == 5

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


class TestRegexFallback:
    """正则匹配不到时走 LLM，这里 mock LLM 测试 fallback 逻辑。"""
    def test_fallback_unknown(self):
        """无法识别的输入返回 unknown。"""
        # 这个输入正则匹配不到，会尝试 LLM
        # 如果 LLM 也失败，会走 _fallback_parse
        from src.intent_parser import _fallback_parse
        intent = _fallback_parse("乱七八糟的输入")
        assert intent.intent == "unknown"

    def test_fallback_run(self):
        from src.intent_parser import _fallback_parse
        intent = _fallback_parse("帮我跑一下仿真")
        assert intent.intent == "run"

    def test_fallback_query(self):
        from src.intent_parser import _fallback_parse
        intent = _fallback_parse("哪些超标了")
        assert intent.intent == "query"
```

- [ ] **Step 2: 运行测试验证当前状态**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_intent_parser.py -v 2>&1 | head -40
```
Expected: 部分通过（精确匹配和 fallback 已有），正则匹配可能失败（需要添加正则层）

- [ ] **Step 3: 重构 intent_parser.py 添加正则匹配层**

在 `parse_intent()` 函数中，在现有的快捷匹配之后、LLM 调用之前，插入正则匹配层：

```python
import re

# 在 parse_intent() 函数中，现有快捷匹配之后添加：

    # ── 正则匹配层（<10ms）──
    # modify_and_run（必须在 modify 之前匹配）
    m = re.search(r"(DO|IMLR|Carbon|CSTR|CSTR2|CSTR3|CSTR4|DO_sat|溶解氧|内循环|碳源|厌氧池|缺氧池|好氧池|后缺氧池)[改成设]+\s*(\d+\.?\d*).*再跑", lower)
    if m:
        param_key = PARAM_ALIASES.get(m.group(1), m.group(1))
        value = float(m.group(2))
        return UserIntent(intent="modify_and_run", confidence=0.95,
                          params_to_modify={param_key: value},
                          response=f"好的，将 {param_key} 改为 {value}，然后运行仿真。")

    # modify（单参数）
    m = re.search(r"(DO|IMLR|Carbon|CSTR|CSTR2|CSTR3|CSTR4|DO_sat|溶解氧|内循环|碳源|厌氧池|缺氧池|好氧池|后缺氧池)[改成设]+\s*(\d+\.?\d*)", lower)
    if m:
        param_key = PARAM_ALIASES.get(m.group(1), m.group(1))
        value = float(m.group(2))
        return UserIntent(intent="modify", confidence=0.95,
                          params_to_modify={param_key: value},
                          response=f"好的，将 {param_key} 改为 {value}。")

    # query（@ 前缀）
    if user_input.startswith("@"):
        return UserIntent(intent="query", confidence=0.95,
                          query_text=user_input[1:].strip(),
                          response="让我查看仿真结果。")

    # explain
    m = re.search(r"解释(.+)", user_input)
    if m:
        return UserIntent(intent="explain", confidence=0.95,
                          query_text=m.group(1).strip(),
                          response=f"好的，为您解释 {m.group(1).strip()}。")
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_intent_parser.py -v
```
Expected: all passed

- [ ] **Step 5: Commit**

```bash
git add src/intent_parser.py tests/test_intent_parser.py
git commit -m "feat: add regex-first intent matching with LLM fallback"
```

---

## Task 5: 指标计算 + 输出工具测试

**Files:**
- Create: `tests/test_metrics.py`
- Create: `tests/test_output_tool.py`

- [ ] **Step 1: 写 test_metrics.py**

```python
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
    # 全部 kLa < 20
    result_low = calculate_metrics(
        Eff_XTSS=10, Eff_TCOD=30, Eff_SKN=3, Eff_SNHx=2, Eff_TBOD_5=5,
        Q_Eff=1000, Q_IMLR=30000, Q_RAS=5000, Q_WAS=200, WAS_XTSS=5000,
        kLa_CSTR=15, kLa_CSTR2=15, kLa_CSTR3=15, kLa_CSTR4=15,
        DO_sat=9.458, V_CSTR=750, V_CSTR2=1500, V_CSTR3=3000, V_CSTR4=1500,
    )
    assert result_low["ME"] > 0

    # 全部 kLa >= 20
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
```

- [ ] **Step 2: 写 test_output_tool.py**

```python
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
    """标准差使用样本标准差（ddof=1），不是总体标准差。"""
    result = SaveResultsTool.save(sample_sim_results, "/tmp/test_output")
    stats = result["statistics"]
    # 验证 std > 0（有两个不同值）
    assert stats["Eff_TCOD"]["std"] > 0


def test_anomaly_detection(sample_sim_results):
    """超标 episode 被正确检测。"""
    result = SaveResultsTool.save(sample_sim_results, "/tmp/test_output")
    anomalies = result["anomalies"]
    # Episode 2: TCOD=50>40, SNHx=4>3, TN=18>15, SNOx=0.5<=1
    ep2_anomalies = [a for a in anomalies if a["episode"] == 2]
    assert len(ep2_anomalies) == 1
    assert len(ep2_anomalies[0]["issues"]) == 4  # TCOD, SNHx, TN, SNOx


def test_success_count(sample_sim_results):
    """成功/失败计数正确。"""
    result = SaveResultsTool.save(sample_sim_results, "/tmp/test_output")
    assert result["success"] == 2
    assert result["failed"] == 0
    assert result["total"] == 2
```

- [ ] **Step 3: 运行测试**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_metrics.py tests/test_output_tool.py -v
```
Expected: all passed

- [ ] **Step 4: Commit**

```bash
git add tests/test_metrics.py tests/test_output_tool.py
git commit -m "test: add metrics calculation and output tool tests"
```

---

## Task 6: SUMO 惰性工厂 + 进度回调

**Files:**
- Modify: `dynamita/scheduler.py`
- Modify: `src/tools/sim_tool.py`
- Modify: `src/orchestrator.py`

- [ ] **Step 1: 修改 dynamita/scheduler.py — 添加惰性工厂**

在文件末尾，将 `sumo = SumoScheduler()` 替换为：

```python
_sumo_instance = None

def get_sumo() -> SumoScheduler:
    """获取 SUMO 调度器单例，首次调用时加载 DLL。"""
    global _sumo_instance
    if _sumo_instance is None:
        _sumo_instance = SumoScheduler()
    return _sumo_instance
```

- [ ] **Step 2: 修改 sim_tool.py — ds.sumo → ds.get_sumo() + progress_callback**

将 `sim_tool.py` 中所有 `ds.sumo` 替换为 `ds.get_sumo()`。

在 `_run_one_episode` 函数调用前后，添加 progress_callback 支持：

```python
# 在 run() 方法的 for 循环中，仿真完成后添加：
if progress_callback:
    status = "成功" if results[-1]["Status"] == "success" else f"失败: {results[-1].get('Error', '')}"
    progress_callback(i + 1, len(data), status)
```

在方法签名中添加：
```python
from typing import Callable

@staticmethod
def run(data: list[dict], runtime_dir: str,
        do: float = 2.0, imlr: float = 34560, carbon: float = 0.0,
        do_sat: float = 9.458, v_cstr: float = 750,
        v_cstr2: float = 1500, v_cstr3: float = 3000, v_cstr4: float = 1500,
        progress_callback: Callable[[int, int, str], None] | None = None) -> list[dict]:
```

- [ ] **Step 3: 修改 orchestrator.py — 传入 progress_callback**

在 `run_simulation_crew()` 中，调用 `RunSimulationTool.run()` 时传入回调：

```python
def _sim_progress(current: int, total: int, status: str):
    print(f"  [{current}/{total}] {status}")

sim_results = RunSimulationTool.run(
    records, sc.runtime_dir,
    sc.do_fixed, sc.imlr_fixed, sc.carbon_fixed,
    sc.do_sat, sc.v_cstr, sc.v_cstr2, sc.v_cstr3, sc.v_cstr4,
    progress_callback=_sim_progress,
)
```

- [ ] **Step 4: 验证 import 正常**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -c "from dynamita.scheduler import get_sumo; print('get_sumo import OK')"
python3 -c "from src.tools.sim_tool import RunSimulationTool; print('sim_tool import OK')"
```
Expected: 两个 OK

- [ ] **Step 5: Commit**

```bash
git add dynamita/scheduler.py src/tools/sim_tool.py src/orchestrator.py
git commit -m "refactor: SUMO lazy factory + simulation progress callback"
```

---

## Task 7: Controller 模块 — 交互循环解耦

**Files:**
- Create: `src/controller.py`
- Modify: `main.py`
- Create: `tests/test_controller.py`

- [ ] **Step 1: 写 test_controller.py 测试**

```python
"""Controller 测试 — 意图分发逻辑。"""
import pytest
from unittest.mock import MagicMock, patch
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
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_controller.py -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'src.controller'`

- [ ] **Step 3: 创建 src/controller.py**

```python
"""Controller 模块 — 交互循环 + 意图分发。"""

import json
from typing import Callable

from src.session import SessionContext
from src.intent_parser import parse_intent, UserIntent
from src.orchestrator import run_simulation_crew
from src.config.config import config


class Controller:
    """交互式仿真控制器。管理对话循环和意图分发。"""

    def __init__(self):
        self.session = SessionContext()

    def run(self):
        """主交互循环。"""
        self._print_banner()
        print(f"  当前参数: {self.session.format_params_display()}")

        while True:
            try:
                user_input = input("\n🔵 请输入请求: ").strip()
                if not user_input:
                    continue

                intent = self._parse(user_input)
                handler = self._get_handler(intent.intent)
                handler(intent)

            except KeyboardInterrupt:
                print("\n\n  👋 用户中断，退出程序")
                break
            except Exception as e:
                print(f"\n  ❌ 错误: {e}")

    def _parse(self, user_input: str) -> UserIntent:
        """解析用户输入。@ 前缀自动注入上下文。"""
        if user_input.startswith("@") and self.session.last_stats:
            enhanced = (
                f"基于上次仿真结果的追问。\n"
                f"上次仿真统计：{json.dumps(self.session.last_stats, ensure_ascii=False, default=str)[:800]}\n"
                f"上次输入：{self.session.last_input}\n"
                f"用户追问：{user_input[1:].strip()}"
            )
            return parse_intent(enhanced, self.session.current_params, self.session.last_stats)
        return parse_intent(user_input, self.session.current_params, self.session.last_stats)

    def _get_handler(self, intent: str) -> Callable:
        """根据 intent 返回对应 handler。"""
        handlers = {
            "quit": self._handle_quit,
            "show_config": self._handle_show_config,
            "unknown": self._handle_unknown,
            "explain": self._handle_explain,
            "query": self._handle_query,
            "modify": self._handle_modify,
            "run": self._handle_run,
            "modify_and_run": self._handle_run,
        }
        return handlers.get(intent, self._handle_unknown)

    def _handle_quit(self, intent: UserIntent):
        print("  👋 再见！")
        raise SystemExit(0)

    def _handle_show_config(self, intent: UserIntent):
        print(f"  当前参数: {self.session.format_params_display()}")

    def _handle_unknown(self, intent: UserIntent):
        print(f"  ⚠️ {intent.response}")

    def _handle_explain(self, intent: UserIntent):
        from src.config.llm import get_llm
        llm = get_llm()
        resp = llm.invoke(
            f"你是污水处理仿真专家。用户问：{intent.query_text}\n"
            f"请简洁回答（不超过200字）。"
        )
        answer = resp.content if hasattr(resp, "content") else str(resp)
        print(f"\n  {answer}")

    def _handle_query(self, intent: UserIntent):
        if not self.session.last_stats:
            print("  ⚠️ 暂无仿真结果，请先运行仿真")
            return
        from src.config.llm import get_llm
        llm = get_llm()
        stats_str = json.dumps(self.session.last_stats, ensure_ascii=False, default=str)
        raw_str = self.session.last_results_json[:3000]
        resp = llm.invoke(
            f"你是污水处理仿真数据分析专家。\n\n"
            f"仿真统计摘要：{stats_str}\n\n"
            f"仿真原始数据（前3000字符）：{raw_str}\n\n"
            f"用户问题：{intent.query_text}\n\n"
            f"请基于以上数据简洁回答（不超过300字）。"
        )
        answer = resp.content if hasattr(resp, "content") else str(resp)
        print(f"\n  {answer}")

    def _handle_modify(self, intent: UserIntent):
        if not intent.params_to_modify:
            print(f"  ⚠️ {intent.response}")
            return
        old_params = self.session.get_params_snapshot()
        errors = self.session.apply_params(intent.params_to_modify)
        if errors:
            for err in errors:
                print(f"  ❌ {err}")
            return
        for k, v in intent.params_to_modify.items():
            if k in old_params and old_params[k] != v:
                print(f"  ⚙️  参数已更新: {k}: {old_params[k]} → {v}")
        print(f"  当前参数: {self.session.format_params_display()}")

    def _handle_run(self, intent: UserIntent):
        if intent.params_to_modify:
            errors = self.session.apply_params(intent.params_to_modify)
            if errors:
                for err in errors:
                    print(f"  ❌ {err}")
                return
            for k, v in intent.params_to_modify.items():
                print(f"  ⚙️  参数已更新: {k} → {v}")

        print(f"\n  {intent.response}")
        print()

        result = run_simulation_crew(
            input_excel=config.sumo.input_excel,
            limit=intent.run_limit,
            start_row=intent.run_start_row,
        )

        if result.success:
            self.session.last_result = result
            self.session.last_input = intent.response

            # 读取结果用于后续查询
            try:
                import pandas as pd
                from pathlib import Path
                csv_files = list(Path(result.csv_path).parent.glob("simulation_results.csv"))
                if csv_files:
                    df = pd.read_csv(csv_files[0])
                    self.session.last_results_json = df.to_json(orient="records", force_ascii=False)
            except Exception:
                pass

            # 提取统计
            try:
                from pathlib import Path
                import glob
                run_dirs = sorted(Path(config.sumo.memory_dir).joinpath("runs").glob("RUN_*"), reverse=True)
                if run_dirs:
                    output_json = run_dirs[0] / "4_output.json"
                    if output_json.exists():
                        with open(output_json, "r", encoding="utf-8") as f:
                            stage_data = json.load(f)
                        save_result = stage_data.get("output", {}).get("save_result", {})
                        self.session.last_stats = {
                            "total": save_result.get("total", 0),
                            "success": save_result.get("success", 0),
                            "failed": save_result.get("failed", 0),
                            "statistics": save_result.get("statistics", {}),
                            "compliance": save_result.get("compliance", {}),
                        }
            except Exception:
                pass

            print(f"  ✅ Excel: {result.xlsx_path}")
            print(f"  ✅ CSV:   {result.csv_path}")
            print(f"  ✅ 报告:  {result.analysis_report_path}")
            print(f"  [完成] 耗时 {result.execution_time:.1f}s | {result.success_count}/{result.total} 成功")
        else:
            print(f"  ❌ 失败: {result.error_message}")

    @staticmethod
    def _print_banner():
        print("\n" + "=" * 60)
        print("  SUMO 仿真智能体 — AAOA 工艺动态仿真系统")
        print("  基于 CrewAI 多智能体框架")
        print("=" * 60)
        print("\n  支持的功能：")
        print("    • 运行仿真: '跑前10行仿真' / '运行全部'")
        print("    • 修改参数: 'DO改成2.5' / 'CSTR3体积改成4000'")
        print("    • 修改并运行: 'DO改成2.5再跑一次'")
        print("    • 查询结果: '哪些episode超标了' / '平均EQI是多少'")
        print("    • 追问上下文: '@在pH=2条件下达标吗'（@前缀带上下文）")
        print("    • 解释概念: '解释一下EQI指标'")
        print("    • 查看配置: '当前参数是什么'")
        print("    • 退出: 'quit' / '退出'")
        print("-" * 60)
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/test_controller.py -v
```
Expected: 3 passed

- [ ] **Step 5: 精简 main.py**

```python
#!/usr/bin/env python3
"""SUMO 仿真智能体 — 交互式终端入口"""

import os
import sys
from pathlib import Path

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["CREWAI_TELEMETRY_DISABLED"] = "1"
os.environ["CREWAI_TELEMETRY_ENABLED"] = "false"
os.environ["CREWAI_TELEMETRY_OPT_OUT"] = "true"
os.environ["OTEL_SDK_DISABLED"] = "true"

import warnings
warnings.filterwarnings("ignore")

import logging
logging.getLogger("LiteLLM").setLevel(logging.ERROR)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("crewai.telemetry").setLevel(logging.ERROR)

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")


def main():
    from src.config.config import config
    if not config.llm.api_key:
        print("❌ 错误: 未设置 API Key")
        print("请在 .env 文件中配置 OPENAI_API_KEY")
        sys.exit(1)

    from src.controller import Controller
    controller = Controller()
    controller.run()


if __name__ == "__main__":
    main()
```

- [ ] **Step 6: 运行全部测试**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/ -v
```
Expected: all passed

- [ ] **Step 7: Commit**

```bash
git add src/controller.py main.py tests/test_controller.py
git commit -m "refactor: extract Controller module, slim down main.py to 40 lines"
```

---

## Task 8: README 更新

**Files:**
- Modify: `README.md`

- [ ] **Step 1: 更新 README.md**

更新以下章节：
1. **项目结构** — 反映 controller.py、session.py、config.yaml
2. **Agent 说明** — 当前 1 个（OutputAgent），规划 5 个
3. **新增"开发指南"** — 测试命令、配置说明
4. **新增"路线图"** — Phase 1/2/3 概述

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: update README with new architecture, dev guide, and roadmap"
```

---

## Task 9: 集成验证

- [ ] **Step 1: 运行全部测试**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -m pytest tests/ -v --tb=short
```
Expected: all passed

- [ ] **Step 2: 验证 config.yaml 生效**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -c "
from src.config.config import config
print(f'Model: {config.llm.model}')
print(f'DO: {config.sumo.do_fixed}')
print(f'TCOD_MAX: {config.sumo.compliance.TCOD_MAX}')
"
```
Expected: 从 config.yaml 读取的值

- [ ] **Step 3: 验证 SUMO 惰性工厂**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -c "from dynamita.scheduler import get_sumo; print('Import OK, no DLL crash')"
```
Expected: `Import OK, no DLL crash`

- [ ] **Step 4: 验证参数校验**

```bash
cd /Users/frank_gong/文档/搬砖/2026/05/JWQ/ZNT2
python3 -c "
from src.session import SessionContext
ctx = SessionContext()
errors = ctx.apply_params({'DO': -1.0, 'V_CSTR3': 5000})
print(f'Errors: {errors}')
print(f'DO: {ctx.current_params[\"DO\"]}')
print(f'V_CSTR3: {ctx.current_params[\"V_CSTR3\"]}')
"
```
Expected: DO 被拒绝，V_CSTR3 被应用

- [ ] **Step 5: Final commit**

```bash
git add -A
git commit -m "chore: Phase 1 architecture refactor complete"
```
