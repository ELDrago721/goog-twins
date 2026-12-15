"""TAQ and CRSP downloads from WRDS. Each trading day is reduced to 5-minute bars."""
import pandas as pd

from . import measures
from .config import A, C, BAR, CLOSE, OPEN, RAW

SYMS = f"('{A}', '{C}')"


def connect(user):
    import wrds
    return wrds.Connection(wrds_username=user)


def _taq_query(table, cols, day, where=""):
    return (f"select {cols} from taqmsec.{table}_{day} "
            f"where sym_root in {SYMS} and sym_suffix is null "
            f"and time_m between '{OPEN}' and '{CLOSE}' {where}")


def day_bars(db, day):
    """Bars for one day (YYYYMMDD): last midquote, quoted spread, $ volume,
    signed $ order flow and $-weighted effective half-spread."""
    q = db.raw_sql(_taq_query("complete_nbbo", "sym_root as sym, time_m, best_bid as bid, "
                              "best_ask as ask", day, "and best_bid > 0 and best_ask > best_bid"))
    t = db.raw_sql(_taq_query("ctm", "sym_root as sym, time_m, price, size", day,
                              "and tr_corr = '00'"))
    if q.empty or t.empty:
        return pd.DataFrame()

    for df in (q, t):
        df["ts"] = pd.to_datetime(f"{day} " + df.time_m.astype(str))
    q["m"] = measures.midquote(q.bid, q.ask)
    q["s"] = measures.rel_quoted_spread(q.bid, q.ask)

    # each trade is matched to the last quote before it
    t = pd.merge_asof(t.sort_values("ts"), q[["ts", "sym", "m"]].sort_values("ts"),
                      on="ts", by="sym", allow_exact_matches=False)
    t["d"] = (t.groupby("sym", group_keys=False)
               .apply(lambda g: measures.lee_ready(g.price, g.m), include_groups=False))
    t["dv"] = t.price * t["size"] / 1e6
    t["oi"] = t.d * t.dv
    t["se_dv"] = measures.rel_eff_half_spread(t.price, t.m, t.d) * t.dv

    qb = q.set_index("ts").groupby("sym").resample(BAR, label="right", closed="right")
    tb = t.set_index("ts").groupby("sym").resample(BAR, label="right", closed="right")
    bars = pd.concat([qb["m"].last(), qb["s"].mean(), tb[["dv", "oi", "se_dv"]].sum()], axis=1)
    bars = bars.reset_index()
    bars["se"] = bars.se_dv / bars.dv
    return bars.drop(columns="se_dv").assign(date=pd.Timestamp(day))


def download_bars(db, days):
    out = RAW / "bars"
    out.mkdir(parents=True, exist_ok=True)
    for day in days:
        f = out / f"{day}.parquet"
        if not f.exists():
            day_bars(db, day).to_parquet(f)


def trading_days(db, start, end):
    tables = db.list_tables("taqmsec")
    days = sorted(t[4:] for t in tables if t.startswith("ctm_") and t[4:].isdigit())
    return [d for d in days if start.replace("-", "") <= d <= end.replace("-", "")]


def crsp_shares(db, start, end):
    """Daily shares outstanding per class."""
    sql = f"""select a.date, b.ticker as sym, a.shrout * 1000 as shrout
              from crsp.dsf a join crsp.stocknames b
                on a.permno = b.permno and a.date between b.namedt and b.nameenddt
              where b.ticker in {SYMS} and a.date between '{start}' and '{end}'"""
    df = db.raw_sql(sql, date_cols=["date"])
    df.to_parquet(RAW / "crsp_shares.parquet")
    return df
