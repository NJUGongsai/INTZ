import shutil
from pathlib import Path
from pydantic import BaseModel, Field
from crewai.tools import BaseTool

import dynamita.tool as dtool


class PrepareEnvInput(BaseModel):
    model_path: str = Field(description=".sumo 模型文件路径")
    initial_state: str = Field(description="初始状态 XML 路径")
    runtime_dir: str = Field(description="runtime 目录路径")


class PrepareSumoEnvTool(BaseTool):
    name: str = "prepare_sumo_environment"
    description: str = "从 .sumo 解压 DLL、生成 init.scs、复制初始状态到 runtime 目录"
    args_schema: type[BaseModel] = PrepareEnvInput

    def _run(self, model_path: str, initial_state: str, runtime_dir: str) -> str:
        result = self.prepare(model_path, initial_state, runtime_dir)
        if result is None:
            return "环境就绪"
        return result

    @staticmethod
    def prepare(model_path: str, initial_state: str, runtime_dir: str) -> str | None:
        """准备 SUMO 环境，返回错误字符串或 None（成功）。"""
        runtime = Path(runtime_dir)
        runtime.mkdir(parents=True, exist_ok=True)
        model = Path(model_path)
        state = Path(initial_state)
        if not model.exists():
            return f"错误: 模型文件不存在 {model}"
        if not state.exists():
            return f"错误: 初始状态不存在 {state}"

        dll_path = runtime / "sim.dll"
        dtool.extract_dll_from_project(str(model), str(dll_path))
        init_path = runtime / "init.scs"
        dtool.extract_parameters_from_project(str(model), str(runtime), str(init_path), "")
        runtime_state = runtime / "episode_initial_state.xml"
        shutil.copyfile(str(state), str(runtime_state))
        return None
