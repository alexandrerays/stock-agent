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


class RecordingTicker:
    def __init__(self, calls):
        self._calls = calls

    def history(self, **kwargs):
        self._calls.append(kwargs)
        dates = pd.to_datetime(["2025-01-02", "2025-01-03"])
        return pd.DataFrame(
            {
                "Open": [100.0, 101.0],
                "High": [102.0, 103.0],
                "Low": [99.0, 100.0],
                "Close": [101.0, 102.0],
                "Volume": [1000, 2000],
            },
            index=dates,
        )


def use_recording_ticker(monkeypatch):
    calls = []
    monkeypatch.setattr(tools.yf, "Ticker", lambda ticker: RecordingTicker(calls))
    return calls


def test_historical_price_with_only_start_date_uses_it(monkeypatch):
    calls = use_recording_ticker(monkeypatch)

    result = tools.retrieve_historical_stock_price("AMZN", start_date="2025-01-01")

    assert calls == [{"start": "2025-01-01", "end": None}]
    assert result["period"] == "2025-01-01 to today"


def test_historical_price_with_date_range(monkeypatch):
    calls = use_recording_ticker(monkeypatch)

    result = tools.retrieve_historical_stock_price(
        "AMZN", start_date="2025-01-01", end_date="2025-02-01"
    )

    assert calls == [{"start": "2025-01-01", "end": "2025-02-01"}]
    assert result["period"] == "2025-01-01 to 2025-02-01"
    assert result["data_points"] == 2
    assert result["price_change"] == pytest.approx(1.0)


def test_historical_price_without_dates_uses_period(monkeypatch):
    calls = use_recording_ticker(monkeypatch)

    result = tools.retrieve_historical_stock_price("AMZN", period="1mo")

    assert calls == [{"period": "1mo"}]
    assert result["period"] == "1mo"
