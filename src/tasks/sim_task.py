from crewai import Task


def create_sim_task(agent, tool_input: str) -> Task:
    return Task(
        description=(
            f"使用 run_simulation 工具执行批量 SUMO 仿真：\n{tool_input}"
        ),
        expected_output="仿真结果 JSON 列表：每个 episode 包含出水指标和性能指标",
        agent=agent,
    )
