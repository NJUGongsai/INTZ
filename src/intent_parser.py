"""意图识别模块

使用 LLM 解析用户自然语言输入，识别意图并提取参数。
"""

import json
import re
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config.llm import get_llm


class UserIntent(BaseModel):
    intent: str = "unknown"
    confidence: float = 0.0
    params_to_modify: Dict[str, Any] = Field(default_factory=dict)
    run_limit: Optional[int] = None
    run_start_row: int = 0
    query_text: Optional[str] = None
    response: str = ""


# 参数名标准化映射（中文/别名 → 英文 key）
PARAM_ALIASES = {
    "do": "DO", "DO": "DO", "溶解氧": "DO",
    "imlr": "IMLR", "IMLR": "IMLR", "内循环": "IMLR", "内回流": "IMLR",
    "carbon": "Carbon", "Carbon": "Carbon", "碳源": "Carbon", "甲醇": "Carbon",
    "v_cstr": "V_CSTR", "V_CSTR": "V_CSTR", "cstr": "V_CSTR", "cstr1": "V_CSTR",
    "厌氧池": "V_CSTR", "厌氧": "V_CSTR",
    "v_cstr2": "V_CSTR2", "V_CSTR2": "V_CSTR2", "cstr2": "V_CSTR2",
    "缺氧池": "V_CSTR2", "缺氧": "V_CSTR2",
    "v_cstr3": "V_CSTR3", "V_CSTR3": "V_CSTR3", "cstr3": "V_CSTR3",
    "好氧池": "V_CSTR3", "好氧": "V_CSTR3", "曝气池": "V_CSTR3",
    "v_cstr4": "V_CSTR4", "V_CSTR4": "V_CSTR4", "cstr4": "V_CSTR4",
    "后缺氧池": "V_CSTR4", "后缺氧": "V_CSTR4",
    "do_sat": "DO_sat", "DO_sat": "DO_sat", "do饱和值": "DO_sat", "溶解氧饱和值": "DO_sat",
}


def _normalize_params(raw: dict) -> dict:
    """将 LLM 输出的参数名标准化。"""
    result = {}
    for k, v in raw.items():
        key = PARAM_ALIASES.get(k, PARAM_ALIASES.get(k.lower(), k))
        result[key] = v
    return result


def _extract_json(text: str) -> dict:
    """从 LLM 输出中提取 JSON。"""
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0].strip()
    elif "```" in text:
        text = text.split("```")[1].split("```")[0].strip()
    text = re.sub(r",\s*}", "}", text)
    text = re.sub(r",\s*]", "]", text)
    return json.loads(text.strip())


def parse_intent(
    user_input: str,
    current_params: dict,
    last_stats: Optional[dict] = None,
) -> UserIntent:
    """解析用户输入，返回 UserIntent。"""
    # 快捷匹配：quit
    if user_input.lower() in ("quit", "exit", "q", "退出"):
        return UserIntent(intent="quit", confidence=0.99, response="再见！")

    # 快捷匹配：show_config
    if user_input.lower() in ("config", "参数", "当前参数", "显示参数", "显示配置"):
        return UserIntent(intent="show_config", confidence=0.98,
                          response="以下是当前的仿真参数配置。")

    # 构造 prompt
    params_str = " | ".join(f"{k}={v}" for k, v in current_params.items())
    context_str = ""
    if last_stats:
        context_str = f"\n上次仿真统计摘要：\n{json.dumps(last_stats, ensure_ascii=False, default=str)[:1000]}"

    prompt = f"""你是 SUMO 仿真智能体的意图识别模块。

当前参数：{params_str}
{context_str}

用户输入：{user_input}

请严格按照以下 JSON 格式输出，不要添加任何其他文字：
{{
  "intent": "run|modify|modify_and_run|query|explain|show_config|quit|unknown",
  "confidence": 0.95,
  "params_to_modify": {{}},
  "run_limit": null,
  "run_start_row": 0,
  "query_text": null,
  "response": "对用户的简短回复"
}}

可识别的参数 key：DO, IMLR, Carbon, V_CSTR, V_CSTR2, V_CSTR3, V_CSTR4, DO_sat
intent 类型说明：
- run: 运行仿真（可指定 run_limit 和 run_start_row）
- modify: 修改参数（params_to_modify 非空）
- modify_and_run: 修改参数并立即运行仿真
- query: 查询上次仿真结果（query_text 填用户问题）
- explain: 解释概念或指标（query_text 填用户问题）
- show_config: 显示当前参数
- quit: 退出
- unknown: 无法识别
"""

    llm = get_llm(temperature=0.1, max_tokens=512)
    response = llm.invoke(prompt)
    text = response.content if hasattr(response, "content") else str(response)

    try:
        data = _extract_json(text)
        data["params_to_modify"] = _normalize_params(data.get("params_to_modify", {}))
        return UserIntent(**data)
    except Exception:
        # 回退：关键词匹配
        return _fallback_parse(user_input)


def _fallback_parse(user_input: str) -> UserIntent:
    """LLM 解析失败时的关键词回退。"""
    lower = user_input.lower()

    if any(w in lower for w in ["跑", "运行", "仿真", "run"]):
        # 尝试提取数字
        nums = re.findall(r"(\d+)\s*行", lower)
        limit = int(nums[0]) if nums else None
        return UserIntent(intent="run", confidence=0.6, run_limit=limit,
                          response=f"好的，将运行{'前 '+str(limit)+' 行' if limit else '全部'}仿真。")

    if any(w in lower for w in ["改", "设", "修改", "改成", "设为"]):
        return UserIntent(intent="modify", confidence=0.5,
                          response="请明确要修改的参数和值，例如：DO改成2.5")

    if any(w in lower for w in ["超", "达标", "平均", "多少", "哪些"]):
        return UserIntent(intent="query", confidence=0.5, query_text=user_input,
                          response="让我查看仿真结果。")

    return UserIntent(intent="unknown", confidence=0.1,
                      response="抱歉，我没有理解您的意思。请尝试：'跑仿真'、'DO改成2.5'、'退出'")
