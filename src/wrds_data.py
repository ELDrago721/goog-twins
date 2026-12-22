"""Downloads from WRDS: CRSP, Intraday Indicators, Compustat, and TAQ reduced to 5-minute bars."""
import bisect

import pandas as pd

from . import measures
from .config import BAR, CLOSE, DAILY_START, EVENTS, INTRADAY, OPEN, PAIRS, RAW, TAQ_SYMS


def connect(user):
    import wrds
    return wrds.Connection(wrds_username=user)


def taq_syms(day):
    """(root, suffix) of the intraday pairs' shares listed on day (YYYYMMDD)."""
    ps = {p for name in INTRADAY for p in PAIRS[name]}
    d = f"{day[:4]}-{day[4:6]}-{day[6:]}"
    return sorted({(root, sfx) for p, root, sfx, first, last in TAQ_SYMS
                   if p in ps and first <= d and (last is None or d <= last)}, key=str)


def _taq_query(table, cols, day, where=""):
    # TAQ splits tickers into root and suffix, e.g. GOOGL is root GOOG with suffix L
    syms = taq_syms(day)
    roots = sorted({r for r, _ in syms})
    match = " or ".join(f"(sym_root = '{r}' and " + ("sym_suffix is null)" if s is None else f"sym_suffix = '{s}')")
                        for r, s in syms)
    return (f"select sym_root || coalesce(sym_suffix, '') as sym, {cols} "
            f"from taqmsec.{table}_{day} "
            f"where sym_root in {_in(roots)} and ({match}) "
            f"and time_m between '{OPEN}' and '{CLOSE}' {where}")


def day_bars(db, day):
    """Bars for one day (YYYYMMDD): last midquote, quoted spread, $ volume,
    signed $ order flow and $-weighted effective half-spread."""
    q = db.raw_sql(_taq_query("complete_nbbo", "time_m, best_bid as bid, best_ask as ask", day,
                              "and best_bid > 0 and best_ask > best_bid"))
    t = db.raw_sql(_taq_query("ctm", "time_m, price, size", day, "and tr_corr = '00'"))
    if q.empty or t.empty:
        return pd.DataFrame()

    for df in (q, t):
        df["ts"] = pd.Timestamp(day) + pd.to_timedelta(df.time_m.astype(str))
    q["m"] = measures.midquote(q.bid, q.ask)
    q["s"] = measures.rel_quoted_spread(q.bid, q.ask)

    # each trade is matched to the last quote before it
    t = pd.merge_asof(t.sort_values("ts"), q[["ts", "sym", "m"]].sort_values("ts"),
                      on="ts", by="sym", allow_exact_matches=False)
    t["d"] = pd.concat([measures.lee_ready(g.price, g.m) for _, g in t.groupby("sym")])
    t["dv"] = t.price * t["size"] / 1e6
    t["oi"] = t.d * t.dv
    t["se_dv"] = measures.rel_eff_half_spread(t.price, t.m, t.d) * t.dv

    qb = q.set_index("ts").groupby("sym").resample(BAR, label="right", closed="right")
    tb = t.set_index("ts").groupby("sym").resample(BAR, label="right", closed="right")
    bars = pd.concat([qb["m"].last(), qb["s"].mean(), tb[["dv", "oi", "se_dv"]].sum()], axis=1)
    bars = bars.reset_index()
    bars["se"] = bars.se_dv / bars.dv
    return bars.drop(columns="se_dv").assign(date=pd.Timestamp(day))


def download_bars(db, days, folder="bars"):
    out = RAW / folder
    out.mkdir(parents=True, exist_ok=True)
    for day in days:
        f = out / f"{day}.parquet"
        if not f.exists():
            day_bars(db, day).to_parquet(f)


def trading_days(db, start, end):
    tables = db.list_tables("taqmsec")
    days = sorted(t[4:] for t in tables if t.startswith("ctm_") and len(t) == 12 and t[4:].isdigit())
    return [d for d in days if start.replace("-", "") <= d <= end.replace("-", "")]


def _in(xs):
    return "(" + ", ".join(f"'{x}'" if isinstance(x, str) else str(x) for x in xs) + ")"


def permnos():
    return [p for pair in PAIRS.values() for p in pair]


def crsp_daily(db, start, end):
    """CRSP daily file (CIZ format) for all pairs."""
    sql = f"""select permno, dlycaldt as date, ticker, dlyprc as prc, dlyret as ret, dlyretx as retx,
                     dlyvol as vol, dlyprcvol as dvol, shrout, dlycumfacpr as cfacpr,
                     dlycumfacshr as cfacshr, dlybid as bid, dlyask as ask, dlyopen as open,
                     dlyhigh as high, dlylow as low, dlynumtrd as numtrd
              from crsp.dsf_v2 where permno in {_in(permnos())}
                and dlycaldt between '{start}' and '{end}' order by permno, dlycaldt"""
    return db.raw_sql(sql, date_cols=["date"])


def _attach_permno(df):
    """Map TAQ symbol and date to PERMNO."""
    parts = []
    for permno, root, suffix, first, last in TAQ_SYMS:
        ok = (df.sym_root == root) & (df.sym_suffix.isna() if suffix is None else df.sym_suffix == suffix)
        ok &= df.date >= pd.Timestamp(first)
        if last:
            ok &= df.date <= pd.Timestamp(last)
        parts.append(df[ok].assign(permno=permno))
    return pd.concat(parts).sort_values(["permno", "date"])


def iid(db, start, end):
    """WRDS Intraday Indicators (daily, from millisecond TAQ) for all pairs."""
    roots = sorted({s[1] for s in TAQ_SYMS})
    frames = []
    for year in range(int(start[:4]), int(end[:4]) + 1):
        sql = f"""select * from taqmsec.wrds_iid_{year}
                  where sym_root in {_in(roots)} and date between '{start}' and '{end}'"""
        frames.append(db.raw_sql(sql, date_cols=["date"]))
    return _attach_permno(pd.concat(frames, ignore_index=True))


def compustat_buybacks(db):
    """Quarterly repurchase items for the pairs' firms."""
    sql = f"""select distinct b.lpermno as permno, a.gvkey, a.datadate, a.fyearq, a.fqtr, a.rdq,
                     a.prstkcy, a.cshopq, a.prcraq, a.cshoq, a.tstkq, a.sstky
              from comp.fundq a join crsp.ccmxpf_lnkhist b
                on a.gvkey = b.gvkey and b.linktype in ('LC', 'LU') and b.linkprim in ('P', 'C', 'J')
               and a.datadate between b.linkdt and coalesce(b.linkenddt, '9999-12-31')
              where b.lpermno in {_in(permnos())} and a.datadate >= '{DAILY_START}'
                and a.indfmt = 'INDL' and a.datafmt = 'STD' and a.consol = 'C' and a.popsrc = 'D'
              order by permno, a.datadate"""
    return db.raw_sql(sql, date_cols=["datadate", "rdq"])


def sample_days(days, every=5, window=10):
    """Every k-th trading day, plus all days within `window` days of an event."""
    keep = set(days[::every])
    for date in EVENTS.values():
        i = bisect.bisect_left(days, date.replace("-", ""))
        keep |= set(days[max(i - window, 0):i + window])
    return sorted(keep)
