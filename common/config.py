"""Reads YAML config from the config/ folder (model names, prices, routing rules)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import yaml

from common.settings import ROOT_DIR

CONFIG_DIR = ROOT_DIR / "config"


@lru_cache(maxsize=None)
def load_yaml(name: str) -> dict[str, Any]:
    with open(CONFIG_DIR / name, encoding="utf-8") as f:
        return yaml.safe_load(f)


def models_config() -> dict[str, Any]:
    return load_yaml("models.yaml")


def model_name(role: str) -> str:
    """role is 'small', 'large' or 'embedding'."""
    return models_config()["models"][role]["name"]


def temperature() -> float:
    return float(models_config()["temperature"])
