import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from src import analysis, panel
from src.config import TWINS


def simulate(days=30, n=40, beta=-1.0, seed=1):
    """Bars where the gap is pair effect + interval effect + beta * spread difference + noise."""
    rng = np.random.default_rng(seed)
    rows = []
    for d in pd.bdate_range("2024-01-02", periods=days):
        ts = pd.date_range(d + pd.Timedelta("9h35min"), periods=n, freq="5min")
        interval_fx = rng.normal(0, 2e-3, n)
        for k, (v, nv) in enumerate(TWINS.values()):
            s = {v: rng.uniform(1e-4, 5e-3, n), nv: rng.uniform(1e-4, 5e-3, n)}
            g = 0.01 * k + interval_fx + beta * (s[v] - s[nv]) + rng.normal(0, 2e-4, n)
            common = np.cumsum(rng.normal(0, 2e-5, n))
            for sym, lam, shift in ((v, 1e-4, 0), (nv, 2e-4, -g)):
                oi = rng.normal(0, 1, n)
                # price impact accumulates in the voting class only, so the gap stays exact
                impact = lam * np.cumsum(oi) if sym == v else lam * oi
                rows.append(pd.DataFrame({"sym": sym, "ts": ts, "m": 50 * np.exp(common + impact + shift),
                                          "s": s[sym], "dv": 5.0, "oi": oi, "se": s[sym] / 2,
                                          "date": d}))
    return analysis.prep_bars(pd.concat(rows, ignore_index=True))


def test_early_close():
    ts = pd.to_datetime(["2024-12-24 13:05", "2024-12-24 13:10", "2024-12-23 13:10"])
    bars = pd.DataFrame({"ts": ts, "date": ts.normalize()})
    assert panel.drop_after_early_close(bars).ts.tolist() == [ts[0], ts[2]]


def test_demeaning_matches_dummies():
    bars = simulate(days=8)
    p = panel.bar_panel(bars, panel.daily_panel(bars)).dropna(subset=["g", "ds"])
    dummies = smf.ols("g ~ ds + C(pair) + C(ts)", p).fit()
    absorbed = panel.fit(p, "ds", ("pair", "ts"), "day")
    assert np.isclose(dummies.params["ds"], absorbed.params["ds"], atol=1e-8)


def test_panel_recovers_beta():
    bars = simulate()
    p = panel.bar_panel(bars, panel.daily_panel(bars))
    for spec in ("main", "pair_month_fe", "spread_only"):
        _, regressors, fe, cluster = panel.SPECS[spec]
        assert abs(panel.fit(p, regressors, fe, cluster).params["ds"] + 1) < 0.05


def test_results_table():
    bars = simulate(days=10)
    daily = panel.daily_panel(bars)
    res = panel.results(panel.bar_panel(bars, daily), daily)
    assert set(res.spec) == set(panel.SPECS)
    assert np.isfinite(res.coef).all()
    assert set(panel.lambda_losses(daily).index) == set(TWINS)
