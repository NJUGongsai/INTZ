"""异常诊断 Task 定义。"""
from crewai import Task


def create_diagnosis_task(agent, diagnosis_input: str) -> Task:
    return Task(
        description=(
            f"你是污水处理仿真诊断专家。基于以下仿真数据，诊断出水超标和能耗异常问题。\n\n"
            f"仿真数据：\n{diagnosis_input}\n\n"
            f"请严格按以下 JSON 格式输出诊断结果：\n"
            f'{{"issues": [{{"type": "超标/能耗/参数", "detail": "描述", "severity": "high/medium/low"}}], '
            f'"root_causes": ["原因1"], "suggestions": ["建议1"]}}\n\n'
            f"如果没有异常，issues 为空数组，suggestions 中说明'全部达标，无需优化'。"
        ),
        expected_output="JSON 格式的诊断结果，包含 issues、root_causes、suggestions",
        agent=agent,
    )
