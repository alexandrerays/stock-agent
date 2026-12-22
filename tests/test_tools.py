import pandas as pd
import pytest

from src.agent import tools


class FakeTicker:
    def __init__(self, closes, info):
        self._closes = closes
        self.info = info

    def history(self, period=None, start=None, end=None):
        return pd.DataFrame({"Close": self._closes})


def use_fake_ticker(monkeypatch, closes, info):
    monkeypatch.setattr(tools.yf, "Ticker", lambda ticker: FakeTicker(closes, info))


def test_realtime_price_reports_change_from_previous_close(monkeypatch):
    use_fake_ticker(monkeypatch, [110.0], {"previousClose": 100.0, "currency": "USD"})

    result = tools.retrieve_realtime_stock_price("AMZN")

    assert result["current_price"] == 110.0
    assert result["previous_close"] == 100.0
    assert result["change"] == pytest.approx(10.0)
    assert result["change_percent"] == pytest.approx(10.0)


@pytest.mark.parametrize("info", [{}, {"previousClose": None}, {"previousClose": 0}])
def test_realtime_price_without_previous_close_leaves_change_unknown(monkeypatch, info):
    use_fake_ticker(monkeypatch, [110.0], info)

    result = tools.retrieve_realtime_stock_price("AMZN")

    assert "error" not in result
    assert result["current_price"] == 110.0
    assert result["previous_close"] is None
    assert result["change"] is None
    assert result["change_percent"] is None


def test_realtime_price_with_no_data_returns_error(monkeypatch):
    use_fake_ticker(monkeypatch, [], {})

    result = tools.retrieve_realtime_stock_price("NOPE")

    assert result == {"error": "No data found for ticker NOPE", "ticker": "NOPE"}
