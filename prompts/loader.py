from pathlib import Path
from typing import Dict, Any
import yaml

PROMPTS_DIR = Path(__file__).parent
AGENTS_DIR = PROMPTS_DIR / "agents"


def load_yaml(path: Path) -> Dict[str, Any]:
    """加载任意 YAML 文件。"""
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_agent_prompt(agent_name: str) -> Dict[str, Any]:
    if not agent_name.endswith("_agent"):
        agent_name = f"{agent_name}_agent"
    path = AGENTS_DIR / f"{agent_name}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Prompt 文件不存在: {path}")
    with open(path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    for field in ["role", "goal", "backstory"]:
        if field not in config:
            raise ValueError(f"{path} 缺少字段: {field}")
    return config
