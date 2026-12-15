"""Download TAQ (millisecond) and CRSP data from WRDS and reduce each day to 5-minute bars.
WU has TAQ via WRDS (L4, slide 21). Table and column names follow the WRDS TAQ manual:
check them once with `python run.py describe` before the full download."""
import pandas as pd
from . import measures as M
from .config import A, C, RAW, BAR, OPEN, CLOSE

SYMS = f"('{A}', '{C}')"


def connect(user):
    import wrds  # imported here so the analysis runs without the wrds package
    return wrds.Connection(wrds_username=user)


def _sql_day(table, cols, day, extra=""):
    return (f"select {cols} from taqmsec.{table}_{day} "
            f"where sym_root in {SYMS} and sym_suffix is null "
            f"and time_m between '{OPEN}' and '{CLOSE}' {extra}")


def day_bars(db, day):
    """One trading day (YYYYMMDD) -> 5-min bars per class:
    last midquote m, mean quoted spread s, $ volume, signed $ order flow OI, $-weighted s^e."""
    q = db.raw_sql(_sql_day("complete_nbbo", "sym_root as sym, time_m, best_bid as bid, best_ask as ask", day,
                            "and best_bid > 0 and best_ask > best_bid"))
    t = db.raw_sql(_sql_day("ctm", "sym_root as sym, time_m, price, size", day, "and tr_corr = '00'"))
    if q.empty or t.empty:
        return pd.DataFrame()
    stamp = lambda df: pd.to_datetime(f"{day} " + df["time_m"].astype(str))
    q["ts"], t["ts"] = stamp(q), stamp(t)
    q["m"], q["s"] = M.midquote(q.bid, q.ask), M.rel_quoted_spread(q.bid, q.ask)

    # match each trade to the prevailing quote, then sign it (Lee-Ready, L1)
    t = pd.merge_asof(t.sort_values("ts"), q[["ts", "sym", "m"]].sort_values("ts"),
                      on="ts", by="sym", allow_exact_matches=False)
    t["d"] = t.groupby("sym", group_keys=False).apply(lambda g: M.lee_ready(g.price, g.m), include_groups=False)
    t["dv"] = t.price * t["size"] / 1e6                      # $ volume in $m
    t["oi"], t["se_dv"] = t.d * t.dv, M.rel_eff_half_spread(t.price, t.m, t.d) * t.dv

    qb = q.set_index("ts").groupby("sym").resample(BAR, label="right", closed="right")
    tb = t.set_index("ts").groupby("sym").resample(BAR, label="right", closed="right")
    bars = pd.concat([qb["m"].last(), qb["s"].mean(), tb[["dv", "oi", "se_dv"]].sum()], axis=1).reset_index()
    bars["se"] = bars.se_dv / bars.dv
    return bars.drop(columns="se_dv").assign(date=pd.Timestamp(day))


def download_bars(db, days):
    """Loop over days, cache one parquet file per day in data/raw/bars/."""
    out = RAW / "bars"
    out.mkdir(parents=True, exist_ok=True)
    for day in days:
        f = out / f"{day}.parquet"
        if not f.exists():
            day_bars(db, day).to_parquet(f)


def trading_days(db, start, end):
    """Trading days with a TAQ trade file (YYYYMMDD strings)."""
    tabs = db.list_tables("taqmsec")
    days = sorted(t[4:] for t in tabs if t.startswith("ctm_") and t[4:].isdigit())
    return [d for d in days if start.replace("-", "") <= d <= end.replace("-", "")]


def crsp_shares(db, start, end):
    """Daily shares outstanding per class (for turnover). NOTE: the legacy crsp.dsf may stop
    in Dec 2024; if so, switch to crsp.dsf_v2 (check columns with describe)."""
    sql = f"""select a.date, b.ticker as sym, a.shrout * 1000 as shrout
              from crsp.dsf a join crsp.stocknames b
                on a.permno = b.permno and a.date between b.namedt and b.nameenddt
              where b.ticker in {SYMS} and a.date between '{start}' and '{end}'"""
    df = db.raw_sql(sql, date_cols=["date"])
    df.to_parquet(RAW / "crsp_shares.parquet")
    return df
