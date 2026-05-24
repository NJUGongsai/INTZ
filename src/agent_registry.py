"""AgentRegistry — Agent 工厂注册表。"""

from typing import Any, Callable


class AgentRegistry:
    """Agent 工厂注册表，支持按名称惰性创建。"""

    def __init__(self):
        self._factories: dict[str, Callable[..., Any]] = {}

    def register(self, name: str, agent_factory: Callable[..., Any]) -> None:
        """注册 Agent 工厂函数。重复注册覆盖。"""
        self._factories[name] = agent_factory

    def get(self, name: str, **kwargs) -> Any:
        """获取 Agent 实例。未注册抛出 KeyError。"""
        if name not in self._factories:
            raise KeyError(f"Agent '{name}' 未注册。可用: {list(self._factories.keys())}")
        return self._factories[name](**kwargs)

    def list_agents(self) -> list[str]:
        """列出所有已注册 Agent 名称。"""
        return list(self._factories.keys())
