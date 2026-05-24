"""批量对比 Task 定义。"""
from crewai import Task


def create_batch_compare_task(agent, compare_input: str) -> Task:
    return Task(
        description=(
            f"你是污水处理仿真对比分析专家。基于以下多组仿真结果，对比分析并推荐最优方案。\n\n"
            f"对比数据：\n{compare_input}\n\n"
            f"请严格按以下 JSON 格式输出：\n"
            f'{{"groups": [{{"params": {{"DO": 2.0}}, "compliance": {{"TCOD": 60}}, "energy": {{"AE": 500}}}}], '
            f'"best_group_index": 0, "comparison_summary": "最优方案说明"}}\n\n'
            f"综合考虑达标率、能耗、成本三个维度。"
        ),
        expected_output="JSON 格式对比结果",
        agent=agent,
    )
