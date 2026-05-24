"""参数优化 Task 定义。"""
from crewai import Task


def create_optimizer_task(agent, optimizer_input: str) -> Task:
    return Task(
        description=(
            f"你是污水处理工艺参数优化专家。基于以下仿真数据和当前参数，推荐优化方案。\n\n"
            f"数据：\n{optimizer_input}\n\n"
            f"请严格按以下 JSON 格式输出：\n"
            f'{{"recommendations": [{{"params": {{"DO": 2.5}}, "reason": "理由", '
            f'"expected_improvement": "预期效果"}}], '
            f'"current_score": 60, "expected_score": 85}}\n\n'
            f"推荐 1-2 组方案，每组只修改 1-2 个参数（不要同时改太多）。"
        ),
        expected_output="JSON 格式的优化方案，包含 recommendations、current_score、expected_score",
        agent=agent,
    )
