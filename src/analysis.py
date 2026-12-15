"""From 5-min bars to the daily panel, the main regression and the figures."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt
from . import measures as M
from .config import A, C, RAW, OUT, EVENTS, ADJ_RATIO, SKIP_FIRST


# ---------- 1. load ----------
def load_bars():
    return prep_bars(pd.concat(pd.read_parquet(f) for f in sorted((RAW / "bars").glob("*.parquet"))))


def prep_bars(bars):
    """Price adjustment, intraday log-midquote changes dm, drop the opening bar."""
    pre = (bars.sym == C) & (bars.date < EVENTS["adj_exdate"])
    bars.loc[pre, "m"] /= 1 + ADJ_RATIO  # remove the 2015 GOOG stock dividend from old prices
    bars = bars.sort_values(["sym", "ts"])
    bars["bar"] = bars.groupby(["sym", "date"]).cumcount()
    bars["dm"] = bars.groupby(["sym", "date"])["m"].transform(lambda m: np.log(m).diff())  # intraday only
    return bars[bars.bar >= SKIP_FIRST]


def load_buybacks():
    """Monthly buyback $ per class, hand-collected from 10-Q/10-K (data/buybacks.csv)."""
    b = pd.read_csv(RAW.parent / "buybacks.csv", comment="#")
    b["month"] = pd.PeriodIndex(b.month.astype(str), freq="M")
    b["usd_a"], b["usd_c"] = b.shares_a * b.avgpx_a, b.shares_c * b.avgpx_c
    return b[["month", "usd_a", "usd_c"]]


# ---------- 2. daily panel ----------
def gap_bars(bars):
    """Synchronous log price ratio per bar: g = ln(m^A / m^C)."""
    w = bars.pivot_table(index=["date", "ts"], columns="sym", values="m")
    return np.log(w[A] / w[C]).rename("g").reset_index()


def daily_class(bars):
    """Daily liquidity per class (rows: date x sym)."""
    d = (bars.assign(se_dv=bars.se * bars.dv)
             .groupby(["date", "sym"]).agg(m=("m", "last"), s=("s", "mean"), dv=("dv", "sum"), se_dv=("se_dv", "sum")))
    d["se"] = d.pop("se_dv") / d.dv                                         # $-weighted effective half-spread
    d["lam"] = M.daily_lambda(bars)
    d = d.reset_index().sort_values(["sym", "date"])
    d["r"] = d.groupby("sym")["m"].transform(lambda m: np.log(m).diff())   # close-to-close midquote return
    d["I"] = M.amihud(d.r, d.dv * 1e6)
    return d


def build_daily(bars, shares=None, buybacks=None):
    """One row per day: gap g, liquidity differences A - C, controls."""
    d = daily_class(bars)
    if shares is not None:
        d = d.merge(shares, on=["date", "sym"], how="left")
        d["turn"] = M.turnover(d.dv * 1e6 / d.m, d.shrout)
        d["mcap"] = d.m * d.shrout
    w = d.pivot(index="date", columns="sym")
    out = pd.DataFrame({"g": gap_bars(bars).groupby("date")["g"].mean()})
    out["ds"] = w["s"][A] - w["s"][C]                         # quoted spread difference
    out["dse"] = 2 * (w["se"][A] - w["se"][C])                # effective spread difference
    out["dI"] = w["I"][A] - w["I"][C]                         # Amihud difference
    lam = w["lam"].where(w["lam"] > 0)                        # days with lam <= 0 carry no depth info
    out["ddepth"] = np.log(lam[C] / lam[A])                   # ln(1/lam^A) - ln(1/lam^C)
    if shares is not None:
        out["dturn"] = w["turn"][A] - w["turn"][C]
    out["post_split"] = (out.index >= EVENTS["split"]).astype(int)
    if buybacks is not None and shares is not None:
        mcap = w["mcap"].groupby(w.index.to_period("M")).last()
        bb = buybacks.set_index("month").reindex(mcap.index)
        bb = (bb.usd_c / mcap[C] - bb.usd_a / mcap[A]).rename("bb")  # C-minus-A buyback intensity
        out["bb"] = bb.reindex(out.index.to_period("M")).to_numpy()
    return out


# ---------- 3. regressions ----------
def regress(df, y, X, lags=10, diff=False):
    """OLS with Newey-West (HAC) standard errors. diff=True: same model in first differences."""
    data = df[[y] + X].dropna()
    if diff:
        data = data.diff().dropna()
    return sm.OLS(data[y], sm.add_constant(data[X])).fit(cov_type="HAC", cov_kwds={"maxlags": lags})


def lead_lag(bars, k=3):
    """Which class leads? Regress each class's bar return on k lags of both (within-day lags only)."""
    w = bars.pivot_table(index=["date", "ts"], columns="sym", values="dm")
    lagged = pd.concat({f"{s}_l{j}": w[s].groupby(level="date").shift(j) for s in (A, C) for j in range(1, k + 1)}, axis=1)
    return {s: regress(pd.concat([w[s].rename("y"), lagged], axis=1), "y", list(lagged.columns)) for s in (A, C)}


# ---------- 4. figures ----------
def plot_gap(daily):
    OUT.mkdir(exist_ok=True)
    ax = (1e4 * daily.g).plot(figsize=(9, 3.5), lw=0.7, title="GOOGL / GOOG gap  g = ln(m^A/m^C)")
    for k, v in EVENTS.items():
        ax.axvline(pd.Timestamp(v), ls="--", c="grey", lw=0.8)
    ax.set_ylabel("basis points")
    plt.tight_layout(); plt.savefig(OUT / "gap.png", dpi=150); plt.close()


def plot_intraday(bars):
    OUT.mkdir(exist_ok=True)
    g = gap_bars(bars)
    prof = 1e4 * g.groupby(g.ts.dt.time)["g"].mean()
    ax = prof.plot(figsize=(7, 3), marker=".", title="Average gap by time of day")
    ax.set_ylabel("basis points")
    plt.tight_layout(); plt.savefig(OUT / "gap_intraday.png", dpi=150); plt.close()
