import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any
from dotenv import load_dotenv
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env")


# ---------------------------------------------------------------------------
# Env-var helpers
# ---------------------------------------------------------------------------

def _env(key: str, default: str = "") -> str:
    return os.getenv(key, default)


def _env_float(key: str, default: float = 0.0) -> float:
    val = os.getenv(key)
    return float(val) if val is not None else default


def _env_int(key: str, default: int = 0) -> int:
    val = os.getenv(key)
    return int(val) if val is not None else default


# ---------------------------------------------------------------------------
# YAML + env-var override mapping
# ---------------------------------------------------------------------------

# (env_var_name, nested_dict_path, cast_type)
_ENV_OVERRIDES: list[tuple[str, tuple[str, ...], type]] = [
    # LLM
    ("OPENAI_API_KEY",              ("llm", "api_key"),                          str),
    ("OPENAI_API_BASE",             ("llm", "base_url"),                         str),
    ("OPENAI_MODEL_NAME",           ("llm", "model"),                            str),
    ("ZNT2_LLM_TIMEOUT",            ("llm", "timeout"),                          int),
    # SUMO paths & params
    ("ZNT2_SUMO_MODEL_PATH",        ("sumo", "model_path"),                      str),
    ("ZNT2_SUMO_INITIAL_STATE",     ("sumo", "initial_state"),                   str),
    ("ZNT2_SUMO_INPUT_EXCEL",       ("sumo", "input_excel"),                     str),
    ("ZNT2_SUMO_RUNTIME_DIR",       ("sumo", "runtime_dir"),                     str),
    ("ZNT2_SUMO_OUTPUT_DIR",        ("sumo", "output_dir"),                      str),
    ("ZNT2_SUMO_MEMORY_DIR",        ("sumo", "memory_dir"),                      str),
    ("ZNT2_SUMO_DO_FIXED",          ("sumo", "do_fixed"),                        float),
    ("ZNT2_SUMO_IMLR_FIXED",        ("sumo", "imlr_fixed"),                      float),
    ("ZNT2_SUMO_CARBON_FIXED",      ("sumo", "carbon_fixed"),                    float),
    ("ZNT2_SUMO_DO_SAT",            ("sumo", "do_sat"),                          float),
    ("ZNT2_SUMO_V_CSTR",            ("sumo", "v_cstr"),                          float),
    ("ZNT2_SUMO_V_CSTR2",           ("sumo", "v_cstr2"),                         float),
    ("ZNT2_SUMO_V_CSTR3",           ("sumo", "v_cstr3"),                         float),
    ("ZNT2_SUMO_V_CSTR4",           ("sumo", "v_cstr4"),                         float),
    # Compliance thresholds
    ("ZNT2_COMPLIANCE_TCOD_MAX",    ("sumo", "compliance", "tcod_max"),          float),
    ("ZNT2_COMPLIANCE_SNHX_MAX",    ("sumo", "compliance", "snhx_max"),          float),
    ("ZNT2_COMPLIANCE_TN_MAX",      ("sumo", "compliance", "tn_max"),            float),
    ("ZNT2_COMPLIANCE_SNOX_MIN",    ("sumo", "compliance", "snox_min"),          float),
]


def _load_yaml_config(yaml_path: Path) -> dict:
    """Load a YAML config file and apply environment variable overrides.

    Returns an empty dict when the file does not exist or is empty.
    Priority: env vars > yaml values.
    """
    data: dict = {}
    if yaml_path.is_file():
        with open(yaml_path, "r", encoding="utf-8") as f:
            loaded = yaml.safe_load(f)
            if isinstance(loaded, dict):
                data = loaded

    # Apply env var overrides
    for env_key, path, cast in _ENV_OVERRIDES:
        val = os.getenv(env_key)
        if val is None:
            continue
        d = data
        for key in path[:-1]:
            d = d.setdefault(key, {})
        d[path[-1]] = cast(val)

    return data


# ---------------------------------------------------------------------------
# Module-level YAML load
# ---------------------------------------------------------------------------

_yaml = _load_yaml_config(PROJECT_ROOT / "config.yaml")
_yaml_sumo: dict = _yaml.get("sumo", {})
_yaml_compliance: dict = _yaml_sumo.get("compliance", {})
_yaml_llm: dict = _yaml.get("llm", {})


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------

@dataclass
class LLMConfig:
    api_key: str = field(
        default_factory=lambda: _env("OPENAI_API_KEY", _yaml_llm.get("api_key", ""))
    )
    base_url: str = field(
        default_factory=lambda: _env("OPENAI_API_BASE", _yaml_llm.get("base_url", ""))
    )
    model: str = field(
        default_factory=lambda: _env("OPENAI_MODEL_NAME", _yaml_llm.get("model", "gpt-4o-mini"))
    )
    temperature: float = field(
        default_factory=lambda: float(_yaml_llm.get("temperature", 0.7))
    )
    max_tokens: int = field(
        default_factory=lambda: int(_yaml_llm.get("max_tokens", 4096))
    )
    timeout: int = field(
        default_factory=lambda: int(_yaml_llm.get("timeout", 180))
    )


@dataclass
class ComplianceThresholds:
    """出水达标阈值（mg/L）"""
    TCOD_MAX: float = field(
        default_factory=lambda: float(_yaml_compliance.get("tcod_max", 40.0))
    )
    SNHX_MAX: float = field(
        default_factory=lambda: float(_yaml_compliance.get("snhx_max", 3.0))
    )
    TN_MAX: float = field(
        default_factory=lambda: float(_yaml_compliance.get("tn_max", 15.0))
    )
    SNOX_MIN: float = field(
        default_factory=lambda: float(_yaml_compliance.get("snox_min", 1.0))
    )


@dataclass
class SumoConfig:
    model_path: str = field(
        default_factory=lambda: _yaml_sumo.get(
            "model_path", str(PROJECT_ROOT / "assets" / "model" / "AA'OA'.sumo")
        )
    )
    initial_state: str = field(
        default_factory=lambda: _yaml_sumo.get(
            "initial_state", str(PROJECT_ROOT / "assets" / "initial_state" / "episode_initial_state.xml")
        )
    )
    input_excel: str = field(
        default_factory=lambda: _yaml_sumo.get(
            "input_excel", str(PROJECT_ROOT / "data" / "input" / "test data.xlsx")
        )
    )
    runtime_dir: str = field(
        default_factory=lambda: _yaml_sumo.get("runtime_dir", str(PROJECT_ROOT / "runtime"))
    )
    output_dir: str = field(
        default_factory=lambda: _yaml_sumo.get("output_dir", str(PROJECT_ROOT / "outputs"))
    )
    memory_dir: str = field(
        default_factory=lambda: _yaml_sumo.get("memory_dir", str(PROJECT_ROOT / "memory"))
    )
    do_fixed: float = field(
        default_factory=lambda: _env_float("ZNT2_SUMO_DO_FIXED", float(_yaml_sumo.get("do_fixed", 2.0)))
    )
    imlr_fixed: float = field(
        default_factory=lambda: _env_float("ZNT2_SUMO_IMLR_FIXED", float(_yaml_sumo.get("imlr_fixed", 34560)))
    )
    carbon_fixed: float = field(
        default_factory=lambda: _env_float("ZNT2_SUMO_CARBON_FIXED", float(_yaml_sumo.get("carbon_fixed", 0.0)))
    )
    do_sat: float = field(
        default_factory=lambda: _env_float("ZNT2_SUMO_DO_SAT", float(_yaml_sumo.get("do_sat", 9.458)))
    )
    v_cstr: float = field(
        default_factory=lambda: _env_float("ZNT2_SUMO_V_CSTR", float(_yaml_sumo.get("v_cstr", 750)))
    )
    v_cstr2: float = field(
        default_factory=lambda: _env_float("ZNT2_SUMO_V_CSTR2", float(_yaml_sumo.get("v_cstr2", 1500)))
    )
    v_cstr3: float = field(
        default_factory=lambda: _env_float("ZNT2_SUMO_V_CSTR3", float(_yaml_sumo.get("v_cstr3", 3000)))
    )
    v_cstr4: float = field(
        default_factory=lambda: _env_float("ZNT2_SUMO_V_CSTR4", float(_yaml_sumo.get("v_cstr4", 1500)))
    )
    compliance: ComplianceThresholds = field(default_factory=ComplianceThresholds)


@dataclass
class Config:
    llm: LLMConfig = field(default_factory=LLMConfig)
    sumo: SumoConfig = field(default_factory=SumoConfig)
    verbose: bool = False


config = Config()
