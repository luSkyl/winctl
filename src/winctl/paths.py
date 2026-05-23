from __future__ import annotations

from pathlib import Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def runs_dir() -> Path:
    path = project_root() / "runs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def resolve_output_path(value: str | None, default_name: str) -> Path:
    if value:
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path
    else:
        path = runs_dir() / default_name
    path.parent.mkdir(parents=True, exist_ok=True)
    return path
