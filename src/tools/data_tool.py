import json
from pathlib import Path
from pydantic import BaseModel, Field
from crewai.tools import BaseTool
import pandas as pd


class ReadInfluentInput(BaseModel):
    path: str = Field(description="Excel 文件路径")


class ReadInfluentDataTool(BaseTool):
    name: str = "read_influent_data"
    description: str = "读取 Excel 进水数据，返回 JSON 格式的数据列表和摘要"
    args_schema: type[BaseModel] = ReadInfluentInput

    def _run(self, path: str) -> str:
        result = self.read(path)
        if isinstance(result, str):
            return result
        return json.dumps(result, ensure_ascii=False, default=str)

    @staticmethod
    def read(path: str) -> dict | str:
        """读取 Excel，返回 {summary, data} dict 或错误字符串。"""
        p = Path(path)
        if not p.exists():
            return f"错误: 文件不存在 {p}"
        df = pd.read_excel(p)
        required = ["Time", "Influent Flow Rate (m3/d)", "Influent COD (mg/L)",
                     "Influent SNHx (mg/L)", "Influent TKN (mg/L)"]
        missing = [c for c in required if c not in df.columns]
        if missing:
            return f"错误: 缺少列 {missing}，实际列: {list(df.columns)}"
        records = df.to_dict(orient="records")
        summary = {
            "total_rows": len(records),
            "columns": list(df.columns),
            "flow_range": f"{df['Influent Flow Rate (m3/d)'].min():.0f} - {df['Influent Flow Rate (m3/d)'].max():.0f}",
            "cod_range": f"{df['Influent COD (mg/L)'].min():.1f} - {df['Influent COD (mg/L)'].max():.1f}",
        }
        return {"summary": summary, "data": records}
