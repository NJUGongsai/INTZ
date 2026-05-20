from crewai import Task
from pydantic import BaseModel
from typing import List, Optional


class DataSummary(BaseModel):
    total_rows: int = 0
    columns: List[str] = []
    flow_range: str = ""
    cod_range: str = ""


class DataTaskOutput(BaseModel):
    summary: DataSummary = DataSummary()
    success: bool = True
    error: str = ""


def create_data_task(agent, tool_input: str) -> Task:
    return Task(
        description=(
            f"使用 read_influent_data 工具读取以下路径的 Excel 文件，验证数据完整性：\n{tool_input}"
        ),
        expected_output="数据读取结果 JSON：包含 summary（行数、列名、流量范围、COD范围）和 data 列表",
        agent=agent,
    )
