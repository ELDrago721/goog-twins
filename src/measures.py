"""Liquidity measures in the notation of the lecture slides (L1 = Intro, L3 = Kyle, L5 = AP & CF)."""
import numpy as np
import pandas as pd


def midquote(bid, ask):
    """m = (a + b) / 2   (L1, slide 26)."""
    return (bid + ask) / 2


def rel_quoted_spread(bid, ask):
    """s = (a - b) / m   (L1, slide 26). Same s as in L5, eq. (1)."""
    return (ask - bid) / midquote(bid, ask)


def lee_ready(price, mid):
    """Trade direction d in {+1, -1} (L1, slide 27).
    1. Quote rule: buy if p > m, sell if p < m.
    2. At the midquote: tick rule, i.e. sign of the last non-zero price change."""
    d = np.sign(price - mid)
    tick = np.sign(price.diff()).replace(0, np.nan).ffill()
    return d.where(d != 0, tick).fillna(0).astype(int)


def rel_eff_half_spread(price, mid, d):
    """s^e = d (p - m) / m   (L1, slide 27). Compare 2*s^e with the full spread s."""
    return d * (price - mid) / mid


def amihud(ret, dollar_volume):
    """I_t = |r_t| / $ volume   (L1, slide 29). Scale: per $1m traded."""
    return ret.abs() / (dollar_volume / 1e6)


def turnover(volume, shares_out):
    """Shares traded / shares outstanding (proxy for 1/h, the holding period in L5)."""
    return volume / shares_out


def price_impact(dm, oi):
    """lambda from  dm_t = lambda * OI_t + e_t   (L1 slide 29; L3: depth = 1/lambda).
    dm: log-midquote change per bar, oi: signed $ order flow per bar (in $m).
    OLS through the origin, as on the slide."""
    ok = dm.notna() & oi.notna()
    x, y = oi[ok].to_numpy(), dm[ok].to_numpy()
    return float(x @ y / (x @ x)) if (x @ x) > 0 else np.nan


def daily_lambda(bars):
    """lambda per (day, class) from intraday bars with columns date, sym, dm, oi."""
    return (bars.groupby(["date", "sym"])
                .apply(lambda g: price_impact(g["dm"], g["oi"]), include_groups=False)
                .rename("lam"))
