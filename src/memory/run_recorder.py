import os
import json
from pathlib import Path
from datetime import datetime
from typing import Any
from dataclasses import dataclass, field


@dataclass
class RunMetadata:
    run_id: str
    created_at: str
    workflow_type: str = "simulation"
    stages_completed: list[str] = field(default_factory=list)
    final_status: dict[str, Any] = field(default_factory=dict)


class RunRecorder:
    def __init__(self, memory_dir: str, workflow_type: str = "simulation"):
        run_id = f"RUN_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{os.urandom(3).hex()}"
        self.run_dir = Path(memory_dir) / "runs" / run_id
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.metadata = RunMetadata(run_id=run_id, created_at=datetime.now().isoformat(),
                                     workflow_type=workflow_type)
        self._stages: dict[str, dict[str, Any]] = {}

    def save_stage(self, stage_name: str, stage_num: int, output: dict[str, Any],
                   duration_seconds: float = 0):
        self._stages[stage_name] = {
            "stage_num": stage_num,
            "duration_seconds": round(duration_seconds, 2),
            "output": output,
        }
        self.metadata.stages_completed.append(stage_name)

        json_path = self.run_dir / f"{stage_num}_{stage_name}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(self._stages[stage_name], f, ensure_ascii=False, indent=2, default=str)

        md_path = self.run_dir / f"{stage_num}_{stage_name}.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(f"# Stage {stage_num}: {stage_name}\n\n")
            f.write(f"Duration: {duration_seconds:.1f}s\n\n")
            f.write("```json\n")
            f.write(json.dumps(output, ensure_ascii=False, indent=2, default=str)[:8000])
            f.write("\n```\n")

    def set_final_status(self, status: dict[str, Any]):
        self.metadata.final_status = status

    def finalize(self) -> str:
        meta_path = self.run_dir / "run_metadata.json"
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump({
                "run_id": self.metadata.run_id,
                "created_at": self.metadata.created_at,
                "finished_at": datetime.now().isoformat(),
                "workflow_type": self.metadata.workflow_type,
                "stages_completed": self.metadata.stages_completed,
                "final_status": self.metadata.final_status,
            }, f, ensure_ascii=False, indent=2, default=str)

        summary_path = self.run_dir / "SUMMARY.md"
        with open(summary_path, "w", encoding="utf-8") as f:
            f.write(f"# 运行摘要 — {self.metadata.run_id}\n\n")
            f.write(f"- 创建时间: {self.metadata.created_at}\n")
            f.write(f"- 完成时间: {datetime.now().isoformat()}\n")
            f.write(f"- 工作流: {self.metadata.workflow_type}\n")
            f.write(f"- 完成阶段: {', '.join(self.metadata.stages_completed)}\n\n")
            if self.metadata.final_status:
                f.write("## 最终状态\n\n")
                f.write("```json\n")
                f.write(json.dumps(self.metadata.final_status, ensure_ascii=False, indent=2, default=str))
                f.write("\n```\n")

        self._update_index()
        return str(summary_path)

    def _update_index(self):
        index_path = Path(self.run_dir).parent.parent / "RUNS_INDEX.json"
        try:
            entries = []
            if index_path.exists():
                with open(index_path, "r", encoding="utf-8") as f:
                    entries = json.load(f)
            entries.append({
                "run_id": self.metadata.run_id,
                "created_at": self.metadata.created_at,
                "path": str(self.run_dir),
                "stages": self.metadata.stages_completed,
            })
            # 原子写入：先写临时文件再 rename，避免并发写入损坏
            tmp_path = index_path.with_suffix(".tmp")
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(entries, f, ensure_ascii=False, indent=2, default=str)
            tmp_path.replace(index_path)
        except OSError:
            pass  # 并发写入竞争时静默跳过
