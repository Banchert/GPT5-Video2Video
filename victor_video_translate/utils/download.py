from __future__ import annotations
import os
from pathlib import Path
import shutil
import tempfile
from yt_dlp import YoutubeDL
from .ffmpeg import remux_mp4_faststart, transcode_to_mp4, probe


def is_url(s: str) -> bool:
    return s.startswith("http://") or s.startswith("https://")


def is_facebook_url(url: str) -> bool:
    if not is_url(url):
        return False
    facebook_hosts = (
        "facebook.com",
        "m.facebook.com",
        "fb.com",
        "fb.watch",
        "business.facebook.com",
    )
    return any(host in url for host in facebook_hosts)


def _cookiesfrombrowser_opt():
    raw = os.getenv("YTDLP_COOKIES_FROM_BROWSER", "").strip()
    if not raw:
        return None
    parts = tuple(p for p in raw.split(":") if p)
    return parts if parts else None


def _cookiefile_opt() -> str | None:
    path = os.getenv("YTDLP_COOKIES_FILE", "").strip()
    return path or None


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
    ydl_opts: dict = {
        "outtmpl": outtmpl,
        "format": "bestvideo+bestaudio/best",
        "merge_output_format": "mp4",
        "noprogress": True,
        "quiet": True,
        "retries": 3,
    }
    # Optional cookies for sites like Facebook
    cookiefile = _cookiefile_opt()
    cookiesfrombrowser = _cookiesfrombrowser_opt()
    if cookiefile:
        ydl_opts["cookiefile"] = cookiefile
    elif cookiesfrombrowser:
        ydl_opts["cookiesfrombrowser"] = cookiesfrombrowser

    if is_facebook_url(input_path_or_url):
        ydl_opts.setdefault("http_headers", {})
        ydl_opts["http_headers"].update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
                ),
                "Accept-Language": "en-US,en;q=0.9,th;q=0.8",
                "Referer": "https://www.facebook.com/",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Encoding": "gzip, deflate, br",
                "DNT": "1",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            }
        )
        # Facebook-specific settings
        ydl_opts.update({
            "concurrent_fragment_downloads": 1,
            "retries": 5,
            "fragment_retries": 5,
            "file_access_retries": 3,
            "extractor_retries": 3,
            "merge_output_format": "mp4",
            "prefer_ffmpeg": True,
            "keepvideo": False,
            "writethumbnail": False,
            "writesubtitles": False,
            "writeautomaticsub": False,
            "writedescription": False,
            "writeinfojson": False,
            "writeannotations": False,
        })
    
    # Try download with better error handling
    max_attempts = 3
    for attempt in range(max_attempts):
        try:
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(input_path_or_url, download=True)
                if "requested_downloads" in info:
                    path = Path(info["requested_downloads"][0]["filepath"])  # type: ignore[index]
                else:
                    path = Path(ydl.prepare_filename(info))  # type: ignore[arg-type]
                
                # Validate file exists and has content
                if not path.exists() or path.stat().st_size == 0:
                    raise ValueError(f"Downloaded file is empty or missing: {path}")
                
                # Try to validate with ffprobe
                try:
                    _ = probe(str(path))
                    return path  # Success!
                except Exception as probe_error:
                    print(f"Warning: Downloaded file validation failed: {probe_error}")
                    # Try to fix the file
                    try:
                        fixed = path.with_suffix('.fixed.mp4')
                        remux_mp4_faststart(str(path), str(fixed))
                        if fixed.exists() and fixed.stat().st_size > 0:
                            return fixed
                    except Exception:
                        pass
                    
                    try:
                        safe = path.with_suffix('.safe.mp4')
                        transcode_to_mp4(str(path), str(safe))
                        if safe.exists() and safe.stat().st_size > 0:
                            return safe
                    except Exception:
                        pass
                    
                    # If we can't fix it, but file exists, return it anyway
                    if path.exists() and path.stat().st_size > 0:
                        return path
                    else:
                        raise ValueError("Downloaded file is corrupted and cannot be fixed")
                        
        except Exception as e:
            if attempt < max_attempts - 1:
                print(f"Download attempt {attempt + 1} failed: {e}")
                print(f"Retrying... ({attempt + 2}/{max_attempts})")
                continue
            else:
                raise e
    
    raise RuntimeError("All download attempts failed")