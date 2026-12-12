"""Environment settings loaded from .env (secrets + per-machine values only)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]

load_dotenv(ROOT_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    as_of_date: date
    chroma_path: Path
    log_level: str


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    chroma = Path(os.getenv("CHROMA_PATH", ".chroma"))
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        as_of_date=date.fromisoformat(os.getenv("AS_OF_DATE", "2026-12-01")),
        chroma_path=chroma if chroma.is_absolute() else ROOT_DIR / chroma,
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )
