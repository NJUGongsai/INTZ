import os
from typing import Optional
from langchain_openai import ChatOpenAI

from .config import config


def _attach_crewai_timeout(llm: ChatOpenAI, seconds: int) -> ChatOpenAI:
    object.__setattr__(llm, "timeout", float(seconds))
    return llm


def get_llm(
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
) -> ChatOpenAI:
    cfg = config.llm
    model_name = model or cfg.model

    kwargs = dict(
        model=model_name,
        temperature=temperature if temperature is not None else cfg.temperature,
        max_tokens=max_tokens or cfg.max_tokens,
        request_timeout=180,
        max_retries=3,
    )

    if cfg.api_key:
        kwargs["api_key"] = cfg.api_key
    if cfg.base_url:
        kwargs["base_url"] = cfg.base_url

    llm = ChatOpenAI(**kwargs)
    return _attach_crewai_timeout(llm, 180)
