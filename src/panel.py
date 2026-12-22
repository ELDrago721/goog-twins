"""Five-pair panel of gaps and liquidity differences, with fixed-effects regressions."""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from . import measures
from .analysis import prep_bars
from .config import HALF_DAY_LAST_BAR, HALF_DAYS, RAW, TWINS

# name: (panel, regressors, fixed effects, cluster variable)
SPECS = {
    "main": ("bars", "ds + ddepth", ("pair", "ts"), "day"),
    "pair_month_fe": ("bars", "ds + ddepth", ("pair_month", "ts"), "day"),
    "spread_only": ("bars", "ds", ("pair", "ts"), "day"),
    "lagged": ("bars", "ds_lag + ddepth_lag", ("pair", "ts"), "day"),
    "effective_spread": ("bars", "dse + ddepth", ("pair", "ts"), "day"),
    "cluster_pair_month": ("bars", "ds + ddepth", ("pair", "ts"), "pair_month"),
    "daily": ("daily", "ds + ddepth", ("pair", "day"), "day"),
}


# added after seeing the first results (22 Dec 2026), not part of the original plan
POST_HOC_SPECS = {
    "main_ticks": ("bars", "dticks + ddepth", ("pair", "ts"), "day"),
    "pair_month_fe_ticks": ("bars", "dticks + ddepth", ("pair_month", "ts"), "day"),
    "pair_month_fe_cluster_pair_month": ("bars", "ds + ddepth", ("pair_month", "ts"), "pair_month"),
}


def load_bars(folder="bars_all"):
    files = sorted((RAW / folder).glob("*.parquet"))
    bars = pd.concat(pd.read_parquet(f) for f in files)
    bars = bars.astype({"sym": str, "m": float, "s": float, "dv": float, "oi": float, "se": float})
    return prep_bars(drop_after_early_close(bars))


def drop_after_early_close(bars):
    late = bars.date.isin(pd.to_datetime(HALF_DAYS)) & (bars.ts.dt.strftime("%H:%M") > HALF_DAY_LAST_BAR)
    return bars[~late]


def _labels(p):
    p["day"] = p.date.dt.strftime("%Y-%m-%d")
    p["pair_month"] = p.pair + "_" + p.date.dt.strftime("%Y-%m")
    return p


def daily_panel(bars):
    """One row per pair and day. Differences are voting minus non-voting."""
    d = (bars.assign(se_dv=bars.se * bars.dv)
             .groupby(["date", "sym"])
             .agg(s=("s", "mean"), dv=("dv", "sum"), se_dv=("se_dv", "sum")))
    d["se"] = d.pop("se_dv") / d.dv
    d["lam"] = measures.daily_lambda(bars)
    rows = []
    for pair, (v, n) in TWINS.items():
        m = bars[bars.sym.isin([v, n])].pivot_table(index=["date", "ts"], columns="sym", values="m")
        dv, dn = d.xs(v, level="sym"), d.xs(n, level="sym")
        ok = (dv.lam > 0) & (dn.lam > 0)
        rows.append(pd.DataFrame({
            "pair": pair,
            "g": np.log(m[v] / m[n]).groupby(level="date").mean(),
            "ds": dv.s - dn.s,
            "dse": 2 * (dv.se - dn.se),
            "ddepth": np.log(dn.lam[ok] / dv.lam[ok]),  # ln(1/lam_v) - ln(1/lam_n)
        }))
    p = pd.concat(rows).rename_axis("date").reset_index().sort_values(["pair", "date"])
    p["ddepth_lag"] = p.groupby("pair").ddepth.shift()
    return _labels(p)


def bar_panel(bars, daily):
    """One row per pair and 5-minute interval. Depth is the daily value of that day."""
    rows = []
    for pair, (v, n) in TWINS.items():
        w = bars[bars.sym.isin([v, n])].pivot_table(index=["date", "ts"], columns="sym",
                                                    values=["m", "s", "se"])
        rows.append(pd.DataFrame({
            "pair": pair,
            "g": np.log(w["m"][v] / w["m"][n]),
            "ds": w["s"][v] - w["s"][n],
            "dse": 2 * (w["se"][v] - w["se"][n]),
            "dticks": (w["s"][v] * w["m"][v] - w["s"][n] * w["m"][n]) / 0.01,  # one tick = $0.01
        }))
    p = pd.concat(rows).reset_index().sort_values(["pair", "ts"])
    p["ds_lag"] = p.groupby(["pair", "date"]).ds.shift()
    p = p.merge(daily[["pair", "date", "ddepth", "ddepth_lag"]], on=["pair", "date"], how="left")
    return _labels(p)


def demean(df, cols, fe1, fe2, tol=1e-12, max_iter=1000):
    """Remove two sets of fixed effects by alternating within-transformations."""
    x = df[cols].astype(float)
    for _ in range(max_iter):
        x_old = x
        x = x - x.groupby(df[fe1]).transform("mean")
        x = x - x.groupby(df[fe2]).transform("mean")
        if (x - x_old).abs().to_numpy().max() < tol:
            break
    return x


def fit(p, regressors, fe, cluster):
    """OLS of the gap on liquidity differences after absorbing two sets of fixed effects."""
    X = regressors.split(" + ")
    data = p.dropna(subset=["g"] + X)
    z = demean(data, ["g"] + X, *fe)
    groups = pd.factorize(data[cluster])[0]
    return sm.OLS(z.g, z[X]).fit(cov_type="cluster", cov_kwds={"groups": groups})


def results(bars_p, daily_p, specs=SPECS):
    panels = {"bars": bars_p, "daily": daily_p}
    rows = []
    for name, (panel, regressors, fe, cluster) in specs.items():
        res = fit(panels[panel], regressors, fe, cluster)
        for x in regressors.split(" + "):
            rows.append({"spec": name, "var": x, "coef": res.params[x], "se": res.bse[x],
                         "t": res.tvalues[x], "n": int(res.nobs)})
    return pd.DataFrame(rows)


def leave_one_out(bars_p, specs=("main", "pair_month_fe")):
    """Post hoc: the main and pair-month versions without one pair at a time."""
    rows = []
    for pair in TWINS:
        sub = {k: SPECS[k] for k in specs}
        res = results(bars_p[bars_p.pair != pair], None, sub)
        rows.append(res.assign(without=pair))
    return pd.concat(rows)


def lambda_losses(daily_p):
    """Days per pair, and days lost because lambda is not positive for one of the classes."""
    return daily_p.groupby("pair").agg(days=("g", "size"), lost=("ddepth", lambda x: x.isna().sum()))
