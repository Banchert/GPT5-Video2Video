from __future__ import annotations
from pathlib import Path
import shutil
import tempfile
from yt_dlp import YoutubeDL


def is_url(s: str) -> bool:
    return s.startswith("http://") or s.startswith("https://")


def load_input(input_path_or_url: str, work_dir: Path) -> Path:
    work_dir.mkdir(parents=True, exist_ok=True)
    if not is_url(input_path_or_url):
        src = Path(input_path_or_url)
        if not src.exists():
            raise FileNotFoundError(str(src))
        dst = work_dir / src.name
        if str(src.resolve()) != str(dst.resolve()):
            shutil.copyfile(src, dst)
        return dst

    outtmpl = str(work_dir / "%(title)s.%(ext)s")
    ydl_opts = {
        "outtmpl": outtmpl,
        "format": "bestvideo+bestaudio/best",
        "merge_output_format": "mp4",
        "noprogress": True,
        "quiet": True,
    }
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(input_path_or_url, download=True)
        if "requested_downloads" in info:
            path = Path(info["requested_downloads"][0]["filepath"])  # type: ignore[index]
        else:
            path = Path(ydl.prepare_filename(info))  # type: ignore[arg-type]
    return path 