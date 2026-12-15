"""Daily panel, regressions and figures."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

from . import measures
from .config import A, C, ADJ_RATIO, EVENTS, OUT, PAIRS, RAW, SKIP_FIRST


def load_bars():
    files = sorted((RAW / "bars").glob("*.parquet"))
    return prep_bars(pd.concat(pd.read_parquet(f) for f in files))


def prep_bars(bars):
    """Adjust GOOG for the 2015 stock dividend, add intraday log returns, drop the opening bar."""
    pre = (bars.sym == C) & (bars.date < EVENTS["adj_exdate"])
    bars.loc[pre, "m"] /= 1 + ADJ_RATIO
    bars = bars.sort_values(["sym", "ts"])
    by_day = bars.groupby(["sym", "date"])
    bars["bar"] = by_day.cumcount()
    bars["dm"] = by_day["m"].transform(lambda m: np.log(m).diff())
    return bars[bars.bar >= SKIP_FIRST]


def load_shares():
    """Daily shares outstanding per class, from CRSP."""
    a, c = PAIRS["alphabet"]
    d = pd.read_parquet(RAW / "crsp_daily.parquet").query("permno in (@a, @c)")
    return pd.DataFrame({"date": d.date, "sym": d.permno.map({a: A, c: C}),
                         "shrout": d.shrout * 1000})


def load_buybacks():
    b = pd.read_csv(RAW.parent / "buybacks.csv")
    b["month"] = pd.PeriodIndex(b.month.astype(str), freq="M")
    b["usd_a"] = b.shares_a * b.avgpx_a
    b["usd_c"] = b.shares_c * b.avgpx_c
    return b[["month", "usd_a", "usd_c"]]


def gap(bars):
    """Log price ratio ln(m_A / m_C) per bar."""
    w = bars.pivot_table(index=["date", "ts"], columns="sym", values="m")
    return np.log(w[A] / w[C]).rename("g").reset_index()


def daily_liquidity(bars):
    d = (bars.assign(se_dv=bars.se * bars.dv)
             .groupby(["date", "sym"])
             .agg(m=("m", "last"), s=("s", "mean"), dv=("dv", "sum"), se_dv=("se_dv", "sum")))
    d["se"] = d.pop("se_dv") / d.dv
    d["lam"] = measures.daily_lambda(bars)
    d = d.reset_index().sort_values(["sym", "date"])
    d["r"] = d.groupby("sym")["m"].transform(lambda m: np.log(m).diff())
    d["I"] = measures.amihud(d.r, d.dv * 1e6)
    return d


def build_daily(bars, shares=None, buybacks=None):
    """One row per day: the gap, liquidity differences (A minus C) and controls."""
    d = daily_liquidity(bars)
    if shares is not None:
        d = d.merge(shares, on=["date", "sym"], how="left")
        d["turn"] = measures.turnover(d.dv * 1e6 / d.m, d.shrout)
        d["mcap"] = d.m * d.shrout
    w = d.pivot(index="date", columns="sym")
    lam = w["lam"].where(w["lam"] > 0)

    out = pd.DataFrame({"g": gap(bars).groupby("date")["g"].mean()})
    out["ds"] = w["s"][A] - w["s"][C]
    out["dse"] = 2 * (w["se"][A] - w["se"][C])
    out["dI"] = w["I"][A] - w["I"][C]
    out["ddepth"] = np.log(lam[C] / lam[A])
    out["post_split"] = (out.index >= EVENTS["split"]).astype(int)
    if shares is not None:
        out["dturn"] = w["turn"][A] - w["turn"][C]
    if shares is not None and buybacks is not None:
        mcap = w["mcap"].groupby(w.index.to_period("M")).last()
        bb = buybacks.set_index("month").reindex(mcap.index)
        bb = bb.usd_c / mcap[C] - bb.usd_a / mcap[A]
        out["bb"] = bb.reindex(out.index.to_period("M")).to_numpy()
    return out


def regress(df, y, X, lags=10, diff=False):
    """OLS with Newey-West standard errors, optionally in first differences."""
    data = df[[y] + X].dropna()
    if diff:
        data = data.diff().dropna()
    model = sm.OLS(data[y], sm.add_constant(data[X]))
    return model.fit(cov_type="HAC", cov_kwds={"maxlags": lags})


def lead_lag(bars, k=3):
    """Regress each class's bar return on k within-day lags of both classes."""
    w = bars.pivot_table(index=["date", "ts"], columns="sym", values="dm")
    lags = pd.concat({f"{s}_l{j}": w[s].groupby(level="date").shift(j)
                      for s in (A, C) for j in range(1, k + 1)}, axis=1)
    return {s: regress(pd.concat([w[s].rename("y"), lags], axis=1), "y", list(lags.columns))
            for s in (A, C)}


def plot_gap(daily):
    OUT.mkdir(exist_ok=True)
    ax = (1e4 * daily.g).plot(figsize=(9, 3.5), lw=0.7)
    for date in EVENTS.values():
        ax.axvline(pd.Timestamp(date), ls="--", c="grey", lw=0.8)
    ax.set(ylabel="bp", xlabel="", title="ln(GOOGL / GOOG)")
    plt.tight_layout()
    plt.savefig(OUT / "gap.png", dpi=150)
    plt.close()


def plot_intraday(bars):
    OUT.mkdir(exist_ok=True)
    g = gap(bars)
    ax = (1e4 * g.groupby(g.ts.dt.time)["g"].mean()).plot(figsize=(7, 3), marker=".")
    ax.set(ylabel="bp", xlabel="", title="Average gap by time of day")
    plt.tight_layout()
    plt.savefig(OUT / "gap_intraday.png", dpi=150)
    plt.close()
