from __future__ import annotations
from pathlib import Path
from typing import Optional


def read_env_lines(env_path: Path) -> list[str]:
    if not env_path.exists():
        return []
    return env_path.read_text(encoding="utf-8").splitlines()


def write_env_lines(env_path: Path, lines: list[str]) -> None:
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def set_env_key(env_path: Path, key: str, value: str) -> None:
    lines = read_env_lines(env_path)
    key_eq = key + "="
    updated = False
    out: list[str] = []
    for line in lines:
        if line.strip().startswith("#"):
            out.append(line)
            continue
        if line.startswith(key_eq):
            out.append(f"{key}={value}")
            updated = True
        else:
            out.append(line)
    if not updated:
        out.append(f"{key}={value}")
    write_env_lines(env_path, out)


def get_env_key(env_path: Path, key: str) -> Optional[str]:
    key_eq = key + "="
    for line in read_env_lines(env_path):
        if line.strip().startswith("#"):
            continue
        if line.startswith(key_eq):
            return line[len(key_eq) :]
    return None 