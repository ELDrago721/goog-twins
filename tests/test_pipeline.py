import numpy as np
import pandas as pd

from src import analysis, measures
from src.config import A, C
from src.wrds_data import day_bars


def simulate(days=40, n=78, lam={A: 0.02, C: 0.04}, gap=0.003, seed=0):
    """Bars with a common random walk, price impact lam * order flow and a constant gap."""
    rng = np.random.default_rng(seed)
    rows = []
    for d in pd.bdate_range("2023-01-02", periods=days):
        ts = pd.date_range(d + pd.Timedelta("9h35min"), periods=n, freq="5min")
        common = np.cumsum(rng.normal(0, 5e-4, n))
        for s in (A, C):
            oi = rng.normal(0, 1, n)
            logm = np.log(100) + common + lam[s] * np.cumsum(oi) - (gap if s == C else 0)
            rows.append(pd.DataFrame({"sym": s, "ts": ts, "m": np.exp(logm),
                                      "s": 1e-4 if s == A else 2e-4, "dv": np.abs(oi) + 5,
                                      "oi": oi, "se": 5e-5, "date": d}))
    return analysis.prep_bars(pd.concat(rows, ignore_index=True))


class FakeWRDS:
    def raw_sql(self, sql):
        if "nbbo" in sql:
            rows = [(s, t, 99.99, 100.01) for s in (A, C)
                    for t in ("09:30:30", "09:31:30", "09:39:00")]
            return pd.DataFrame(rows, columns=["sym", "time_m", "bid", "ask"])
        rows = [(s, t, p, 100) for s in (A, C)
                for t, p in (("09:31:00", 100.01), ("09:32:00", 99.99), ("09:40:00", 100.00))]
        return pd.DataFrame(rows, columns=["sym", "time_m", "price", "size"])


def test_lee_ready():
    price = pd.Series([10.02, 10.00, 10.01, 10.01, 10.00])
    mid = pd.Series([10.01] * 5)
    assert measures.lee_ready(price, mid).tolist() == [1, -1, 1, 1, -1]


def test_day_bars():
    bar = day_bars(FakeWRDS(), "20230103").query("sym == @A").iloc[0]
    assert np.isclose(bar.dv, 0.02, atol=1e-6)
    assert np.isclose(bar.oi, 2e-6)
    assert np.isclose(bar.se, 1e-4, atol=1e-6)


def test_lambda():
    lam = measures.daily_lambda(simulate()).groupby(level="sym").mean()
    assert abs(lam[A] - 0.02) < 0.004
    assert abs(lam[C] - 0.04) < 0.004


def test_gap():
    daily = analysis.build_daily(simulate(lam={A: 0, C: 0}))
    assert np.allclose(daily.g, 0.003)


def test_regressions():
    bars = simulate()
    daily = analysis.build_daily(bars)
    assert (daily.ds < 0).all()
    assert np.isfinite(analysis.regress(daily, "g", ["ddepth"], lags=5).params).all()
    assert set(analysis.lead_lag(bars, k=2)) == {A, C}
