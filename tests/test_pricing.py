import pytest

from common.config import model_name, models_config
from common.pricing import cost_inr, cost_usd


def test_cost_formula_matches_config_prices():
    small = models_config()["models"]["small"]
    expected = (1000 * small["input_per_m"] + 200 * small["output_per_m"]) / 1_000_000
    assert cost_usd(small["name"], 1000, 200) == pytest.approx(expected)


def test_inr_uses_exchange_rate():
    name = model_name("large")
    assert cost_inr(name, 1000, 100) == pytest.approx(
        cost_usd(name, 1000, 100) * models_config()["usd_to_inr"]
    )


def test_zero_tokens_cost_nothing():
    assert cost_usd(model_name("small"), 0, 0) == 0


def test_unknown_model_raises():
    with pytest.raises(KeyError):
        cost_usd("not-a-model", 10, 10)
