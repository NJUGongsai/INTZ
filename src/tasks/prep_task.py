from crewai import Task


def create_prep_task(agent, tool_input: str) -> Task:
    return Task(
        description=(
            f"使用 prepare_sumo_environment 工具准备 SUMO 运行环境：\n{tool_input}"
        ),
        expected_output="环境准备结果：DLL/脚本/状态文件是否就绪",
        agent=agent,
    )
