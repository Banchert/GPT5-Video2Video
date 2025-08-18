from __future__ import annotations
import os
from rq import Queue
from redis import Redis
from ..config import Config
from ..pipeline import run_pipeline


def get_queue() -> Queue:
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    conn = Redis.from_url(redis_url)
    return Queue("video_jobs", connection=conn)


def worker_run(input_source: str, cfg_dict: dict) -> str:
    cfg = Config.from_jsonable_dict(cfg_dict)
    out = run_pipeline(input_source, cfg, progress_cb=None)
    return str(out) 