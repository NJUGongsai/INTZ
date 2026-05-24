"""意图识别模块

使用 LLM 解析用户自然语言输入，识别意图并提取参数。
从 prompts/intent_prompt.yaml 加载 prompt 模板。
"""

import json
import re
from pathlib import Path
from typing import Any, Optional
from pydantic import BaseModel, Field

from src.config.llm import get_llm
from prompts.loader import load_yaml


class UserIntent(BaseModel):
    intent: str = "unknown"
    confidence: float = 0.0
    params_to_modify: dict[str, Any] = Field(default_factory=dict)
    run_limit: Optional[int] = None
    run_start_row: int = 0
    query_text: Optional[str] = None
    response: str = ""


# 参数名标准化映射（中文/别名 → 英文 key），仅保留非冗余条目
PARAM_ALIASES: dict[str, str] = {
    "do": "DO", "溶解氧": "DO",
    "imlr": "IMLR", "内循环": "IMLR", "内回流": "IMLR",
    "carbon": "Carbon", "碳源": "Carbon", "甲醇": "Carbon",
    "v_cstr": "V_CSTR", "cstr": "V_CSTR", "cstr1": "V_CSTR",
    "厌氧池": "V_CSTR", "厌氧": "V_CSTR",
    "v_cstr2": "V_CSTR2", "cstr2": "V_CSTR2",
    "缺氧池": "V_CSTR2", "缺氧": "V_CSTR2",
    "v_cstr3": "V_CSTR3", "cstr3": "V_CSTR3",
    "好氧池": "V_CSTR3", "好氧": "V_CSTR3", "曝气池": "V_CSTR3",
    "v_cstr4": "V_CSTR4", "cstr4": "V_CSTR4",
    "后缺氧池": "V_CSTR4", "后缺氧": "V_CSTR4",
    "do_sat": "DO_sat", "do饱和值": "DO_sat", "溶解氧饱和值": "DO_sat",
}

# 合法参数 key 集合（用于直接匹配）
_VALID_PARAMS = {"DO", "IMLR", "Carbon", "V_CSTR", "V_CSTR2", "V_CSTR3", "V_CSTR4", "DO_sat"}


def _normalize_params(raw: dict) -> dict:
    """将 LLM 输出的参数名标准化。"""
    result = {}
    for k, v in raw.items():
        key = PARAM_ALIASES.get(k) or PARAM_ALIASES.get(k.lower()) or k
        if key in _VALID_PARAMS:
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


def _build_prompt(user_input: str, current_params: dict, last_stats: Optional[dict]) -> str:
    """从 YAML 模板和上下文构造完整 prompt。"""
    yaml_path = Path(__file__).resolve().parent.parent / "prompts" / "intent_prompt.yaml"
    cfg = load_yaml(yaml_path)

    params_str = " | ".join(f"{k}={v}" for k, v in current_params.items())
    context_str = ""
    if last_stats:
        context_str = f"\n上次仿真统计摘要：\n{json.dumps(last_stats, ensure_ascii=False, default=str)[:1000]}"

    return (
        f"{cfg['goal']}\n\n"
        f"当前参数：{params_str}\n{context_str}\n\n"
        f"用户输入：{user_input}\n\n"
        f"{cfg['output_format']}\n\n"
        f"{cfg['parameter_mapping']}\n\n"
        f"{cfg['intent_examples']}"
    )


def parse_intent(
    user_input: str,
    current_params: dict,
    last_stats: Optional[dict] = None,
) -> UserIntent:
    """解析用户输入，返回 UserIntent。"""
    lower = user_input.lower().strip()

    # 快捷匹配：quit
    if lower in ("quit", "exit", "q", "退出"):
        return UserIntent(intent="quit", confidence=0.99, response="再见！")

    # 快捷匹配：show_config
    if lower in ("config", "参数", "当前参数", "显示参数", "显示配置"):
        return UserIntent(intent="show_config", confidence=0.98,
                          response="以下是当前的仿真参数配置。")

    # 快捷匹配：简单 run（无参数修改）
    if lower in ("跑仿真", "运行仿真", "运行全部", "跑全部", "run"):
        return UserIntent(intent="run", confidence=0.95,
                          response="好的，将使用当前参数运行全部仿真。")

    # 快捷匹配：run with limit
    nums = re.findall(r"(\d+)\s*行", lower)
    if nums and any(w in lower for w in ["跑", "运行", "仿真", "run"]):
        limit = int(nums[0])
        return UserIntent(intent="run", confidence=0.95, run_limit=limit,
                          response=f"好的，将运行前 {limit} 行仿真。")

    # 快捷匹配：optimize
    if lower in ("优化参数", "推荐参数", "参数优化"):
        return UserIntent(intent="optimize", confidence=0.95,
                          response="好的，将分析仿真结果并推荐优化参数。")

    if lower in ("批量对比", "多组对比", "参数对比"):
        return UserIntent(intent="batch_compare", confidence=0.95,
                          response="好的，将执行多组参数仿真对比。")

    if lower in ("推荐配置", "帮我选参数", "智能调度"):
        return UserIntent(intent="scheduler", confidence=0.95,
                          response="好的，将分析数据并推荐仿真配置。")

    # ── 正则匹配层（<10ms）──
    # modify_and_run（必须在 modify 之前匹配）
    m = re.search(r"(DO_sat|IMLR|CSTR4|CSTR3|CSTR2|Carbon|CSTR|DO|溶解氧|内循环|碳源|后缺氧池|厌氧池|缺氧池|好氧池).*?[改成设]+\s*(\d+\.?\d*).*再跑", lower, re.IGNORECASE)
    if m:
        param_key = PARAM_ALIASES.get(m.group(1), m.group(1))
        value = float(m.group(2))
        return UserIntent(intent="modify_and_run", confidence=0.95,
                          params_to_modify={param_key: value},
                          response=f"好的，将 {param_key} 改为 {value}，然后运行仿真。")

    # modify（单参数）
    m = re.search(r"(DO_sat|IMLR|CSTR4|CSTR3|CSTR2|Carbon|CSTR|DO|溶解氧|内循环|碳源|后缺氧池|厌氧池|缺氧池|好氧池).*?[改成设]+\s*(\d+\.?\d*)", lower, re.IGNORECASE)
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

    # optimize（参数优化）
    m = re.search(r"(优化|推荐|改进).*(参数|方案)", lower)
    if m:
        return UserIntent(intent="optimize", confidence=0.95,
                          response="好的，将分析仿真结果并推荐优化参数。")

    m = re.search(r"(对比|批量).*(参数|仿真)", lower)
    if m:
        return UserIntent(intent="batch_compare", confidence=0.95,
                          response="好的，将执行多组参数仿真对比。")

    m = re.search(r"(推荐|选择).*(配置|参数|仿真行)", lower)
    if m:
        return UserIntent(intent="scheduler", confidence=0.95,
                          response="好的，将分析数据并推荐仿真配置。")

    # LLM 解析
    prompt = _build_prompt(user_input, current_params, last_stats)
    llm = get_llm(temperature=0.1, max_tokens=512)
    response = llm.invoke(prompt)
    text = response.content if hasattr(response, "content") else str(response)

    try:
        data = _extract_json(text)
        data["params_to_modify"] = _normalize_params(data.get("params_to_modify", {}))
        return UserIntent(**data)
    except Exception:
        return _fallback_parse(user_input)


def _fallback_parse(user_input: str) -> UserIntent:
    """LLM 解析失败时的关键词回退。"""
    lower = user_input.lower()

    if any(w in lower for w in ["跑", "运行", "仿真", "run"]):
        nums = re.findall(r"(\d+)\s*行", lower)
        limit = int(nums[0]) if nums else None
        return UserIntent(intent="run", confidence=0.6, run_limit=limit,
                          response=f"好的，将运行{'前 ' + str(limit) + ' 行' if limit else '全部'}仿真。")

    if any(w in lower for w in ["改", "设", "修改", "改成", "设为"]):
        return UserIntent(intent="modify", confidence=0.5,
                          response="请明确要修改的参数和值，例如：DO改成2.5")

    if any(w in lower for w in ["超", "达标", "平均", "多少", "哪些"]):
        return UserIntent(intent="query", confidence=0.5, query_text=user_input,
                          response="让我查看仿真结果。")

    return UserIntent(intent="unknown", confidence=0.1,
                      response="抱歉，我没有理解您的意思。请尝试：'跑仿真'、'DO改成2.5'、'退出'")
