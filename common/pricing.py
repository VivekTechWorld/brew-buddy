"""Cost formula. The ONLY place cost is calculated.

cost_usd = (input_tokens * input_price_per_M + output_tokens * output_price_per_M) / 1_000_000
cost_inr = cost_usd * usd_to_inr
"""

from __future__ import annotations

from common.config import models_config


def _price_for(model: str) -> dict:
    for entry in models_config()["models"].values():
        if entry["name"] == model:
            return entry
    raise KeyError(f"No price for model '{model}' in config/models.yaml")


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    p = _price_for(model)
    return (input_tokens * p["input_per_m"] + output_tokens * p["output_per_m"]) / 1_000_000


def cost_inr(model: str, input_tokens: int, output_tokens: int) -> float:
    return cost_usd(model, input_tokens, output_tokens) * models_config()["usd_to_inr"]
