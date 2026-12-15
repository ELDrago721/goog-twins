"""Checks on simulated data with known answers. Run: python -m pytest tests  (or python tests/test_pipeline.py)"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import measures as M, analysis as AN
from src.config import A, C


def test_lee_ready():
    p = pd.Series([10.02, 10.00, 10.01, 10.01, 10.00])
    m = pd.Series([10.01, 10.01, 10.01, 10.01, 10.01])
    # above m -> buy, below -> sell, at m after uptick -> buy, at m after zero tick -> last non-zero tick (buy)
    assert M.lee_ready(p, m).tolist() == [1, -1, 1, 1, -1]


def simulate(days=40, n=78, lam={A: 0.02, C: 0.04}, gap=0.003, seed=0):
    """Kyle-style bars: common efficient price + lam * own order flow; C trades at a constant discount."""
    rng = np.random.default_rng(seed)
    rows = []
    for d in pd.bdate_range("2023-01-02", periods=days):
        ts = pd.date_range(d + pd.Timedelta("9h35min"), periods=n, freq="5min")
        common = np.cumsum(rng.normal(0, 5e-4, n))
        for s in (A, C):
            oi = rng.normal(0, 1, n)                                   # signed $m order flow
            logm = np.log(100) + common + lam[s] * np.cumsum(oi) - (gap if s == C else 0)
            rows.append(pd.DataFrame({"sym": s, "ts": ts, "m": np.exp(logm), "s": 1e-4 * (1 + (s == C)),
                                      "dv": np.abs(oi) + 5, "oi": oi, "se": 5e-5, "date": d}))
    return AN.prep_bars(pd.concat(rows, ignore_index=True))


def test_lambda_and_gap():
    bars = simulate()
    lam = M.daily_lambda(bars).groupby(level="sym").mean()
    assert abs(lam[A] - 0.02) < 0.004 and abs(lam[C] - 0.04) < 0.004
    daily = AN.build_daily(bars)
    assert (daily.ds < 0).all() and (daily.ddepth > 0).mean() > 0.9   # A tighter and deeper, by construction
    no_impact = AN.build_daily(simulate(lam={A: 0, C: 0}))
    assert np.allclose(no_impact.g, 0.003)                            # gap recovered exactly


def test_regress_and_leadlag():
    bars = simulate()
    daily = AN.build_daily(bars)
    res = AN.regress(daily, "g", ["ddepth"], lags=5)
    assert np.isfinite(res.params).all()
    assert set(AN.lead_lag(bars, k=2)) == {A, C}


class FakeDB:
    """Stands in for a WRDS connection: two quotes and three trades per class."""
    def raw_sql(self, sql):
        if "nbbo" in sql:   # quotes arrive just before each trade
            rows = [(s, t, 99.99, 100.01) for s in (A, C) for t in ("09:30:30", "09:31:30", "09:39:00")]
            return pd.DataFrame(rows, columns=["sym", "time_m", "bid", "ask"])
        rows = [(s, t, p, 100) for s in (A, C) for t, p in (("09:31:00", 100.01), ("09:32:00", 99.99), ("09:40:00", 100.00))]
        return pd.DataFrame(rows, columns=["sym", "time_m", "price", "size"])


def test_day_bars():
    from src.wrds_data import day_bars
    b = day_bars(FakeDB(), "20230103")
    first = b[(b.sym == A)].iloc[0]                       # bar 09:30-09:35: one buy at 100.01, one sell at 99.99
    assert np.isclose(first.dv, 0.02, atol=1e-6) and np.isclose(first.oi, 2e-6)  # 10001 - 9999 dollars
    assert np.isclose(first.se, 1e-4, atol=1e-6)          # s^e = 0.01/100 for both trades


if __name__ == "__main__":
    for f in (test_lee_ready, test_lambda_and_gap, test_regress_and_leadlag, test_day_bars):
        f(); print("ok", f.__name__)
