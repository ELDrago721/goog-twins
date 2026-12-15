"""Liquidity measures. Notation follows the course slides."""
import numpy as np


def midquote(bid, ask):
    return (bid + ask) / 2


def rel_quoted_spread(bid, ask):
    return (ask - bid) / midquote(bid, ask)


def lee_ready(price, mid):
    """Trade sign: quote rule, tick rule for trades at the midquote."""
    d = np.sign(price - mid)
    tick = np.sign(price.diff()).replace(0, np.nan).ffill()
    return d.where(d != 0, tick).fillna(0).astype(int)


def rel_eff_half_spread(price, mid, d):
    return d * (price - mid) / mid


def amihud(ret, dollar_volume):
    """|r| per $1m traded."""
    return ret.abs() / (dollar_volume / 1e6)


def turnover(volume, shares_out):
    return volume / shares_out


def price_impact(dm, oi):
    """Slope of dm = lambda * OI + e, estimated through the origin."""
    ok = dm.notna() & oi.notna()
    x, y = oi[ok].to_numpy(), dm[ok].to_numpy()
    return float(x @ y / (x @ x)) if x @ x > 0 else np.nan


def daily_lambda(bars):
    """Price impact per day and class from intraday bars (columns: date, sym, dm, oi)."""
    return (bars.groupby(["date", "sym"])
                .apply(lambda g: price_impact(g.dm, g.oi), include_groups=False)
                .rename("lam"))
