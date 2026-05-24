"""MemoryStore — Agent 间共享的上下文数据存储。"""

from dataclasses import dataclass, field


@dataclass
class MemoryStore:
    """所有 Agent 共享的上下文数据。"""

    sim_results: list[dict] = field(default_factory=list)
    save_data: dict = field(default_factory=dict)
    current_params: dict = field(default_factory=dict)
    analysis_report: str = ""
    agent_outputs: dict[str, dict] = field(default_factory=dict)
