"""智能调度 Task 定义。"""
from crewai import Task


def create_scheduler_task(agent, scheduler_input: str) -> Task:
    return Task(
        description=(
            f"你是污水处理仿真调度专家。基于以下进水数据特征，推荐仿真配置。\n\n"
            f"数据：\n{scheduler_input}\n\n"
            f"请严格按以下 JSON 格式输出：\n"
            f'{{"data_profile": {{"rows": 297, "flow_range": "500-2000"}}, '
            f'"recommendations": {{"sim_rows": 50, "param_ranges": {{"DO": [1.5, 2.0, 2.5]}}}}}}'
        ),
        expected_output="JSON 格式仿真配置推荐",
        agent=agent,
    )
