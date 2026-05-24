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
