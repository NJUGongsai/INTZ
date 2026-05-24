import os
from pathlib import Path
from dataclasses import dataclass, field
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass
class LLMConfig:
    api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    base_url: str = field(default_factory=lambda: os.getenv("OPENAI_API_BASE", ""))
    model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini"))
    temperature: float = 0.7
    max_tokens: int = 4096


@dataclass
class ComplianceThresholds:
    """出水达标阈值（mg/L）"""
    TCOD_MAX: float = 40.0
    SNHX_MAX: float = 3.0
    TN_MAX: float = 15.0
    SNOX_MIN: float = 1.0


@dataclass
class SumoConfig:
    model_path: str = str(PROJECT_ROOT / "assets" / "model" / "AA'OA'.sumo")
    initial_state: str = str(PROJECT_ROOT / "assets" / "initial_state" / "episode_initial_state.xml")
    input_excel: str = str(PROJECT_ROOT / "data" / "input" / "test data.xlsx")
    runtime_dir: str = str(PROJECT_ROOT / "runtime")
    output_dir: str = str(PROJECT_ROOT / "outputs")
    memory_dir: str = str(PROJECT_ROOT / "memory")
    do_fixed: float = 2.0
    imlr_fixed: float = 34560
    carbon_fixed: float = 0.0
    do_sat: float = 9.458
    v_cstr: float = 750
    v_cstr2: float = 1500
    v_cstr3: float = 3000
    v_cstr4: float = 1500
    compliance: ComplianceThresholds = field(default_factory=ComplianceThresholds)


@dataclass
class Config:
    llm: LLMConfig = field(default_factory=LLMConfig)
    sumo: SumoConfig = field(default_factory=SumoConfig)
    verbose: bool = False


config = Config()
