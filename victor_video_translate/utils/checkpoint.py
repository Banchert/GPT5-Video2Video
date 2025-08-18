from __future__ import annotations
import json
import time
from pathlib import Path
from typing import Any, Dict, List


class CheckpointManager:
    """Lightweight JSON checkpoint manager per job.

    Stores progress for chunked processing and supports pause/resume/cancel controls via files.
    """

    def __init__(self, work_dir: Path, job_id: str | None = None) -> None:
        self.work_dir = Path(work_dir)
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.file = self.work_dir / "checkpoint.json"
        self.pause_flag = self.work_dir / "PAUSED"
        self.cancel_flag = self.work_dir / "CANCELLED"
        self.reset_flag = self.work_dir / "RESET"
        self.job_id = job_id or ""

    def load(self) -> Dict[str, Any]:
        if self.file.exists():
            try:
                return json.loads(self.file.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {
            "job_id": self.job_id,
            "status": "running",
            "tts_chunks_total": 0,
            "tts_chunks_done": [],
            "current_tts_chunk": 0,
        }

    def save(self, data: Dict[str, Any]) -> None:
        try:
            self.file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def mark_tts_plan(self, total_chunks: int) -> None:
        d = self.load()
        d["tts_chunks_total"] = int(total_chunks)
        self.save(d)

    def mark_tts_chunk_done(self, idx: int) -> None:
        d = self.load()
        done: List[int] = list(d.get("tts_chunks_done", []))
        if idx not in done:
            done.append(idx)
        d["tts_chunks_done"] = sorted(set(done))
        d["current_tts_chunk"] = int(idx) + 1
        self.save(d)

    def set_status(self, status: str) -> None:
        d = self.load()
        d["status"] = status
        self.save(d)

    def should_pause(self) -> bool:
        return self.pause_flag.exists()

    def is_cancelled(self) -> bool:
        return self.cancel_flag.exists()

    def is_reset(self) -> bool:
        return self.reset_flag.exists()

    def wait_if_paused(self, sleep_seconds: float = 1.0) -> None:
        while self.should_pause():
            time.sleep(max(0.2, float(sleep_seconds)))


