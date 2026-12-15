"""Pipeline entry point.
    python run.py describe --user <wrds_user>   # check TAQ/CRSP column names once
    python run.py download --user <wrds_user>   # TAQ -> 5-min bars (cached), CRSP shares
    python run.py analyse                       # daily panel, regressions, figures -> output/
"""
import argparse
import pandas as pd
from src import analysis as AN
from src.config import START, END, RAW, OUT

X_MAIN = ["dse", "ddepth", "dturn", "post_split", "bb"]   # see docs/theory.md, eq. (R)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["describe", "download", "analyse"])
    p.add_argument("--user")
    a = p.parse_args()

    if a.step in ("describe", "download"):
        from src import wrds_data as W
        db = W.connect(a.user)
        if a.step == "describe":
            day = W.trading_days(db, START, START[:8] + "28")[0]
            for t in (f"ctm_{day}", f"complete_nbbo_{day}"):
                print(t, db.describe_table("taqmsec", t), sep="\n")
            print(db.describe_table("crsp", "dsf"))
        else:
            W.download_bars(db, W.trading_days(db, START, END))
            W.crsp_shares(db, START, END)
        return

    bars = AN.load_bars()
    shares = pd.read_parquet(RAW / "crsp_shares.parquet")
    buybacks = AN.load_buybacks()
    daily = AN.build_daily(bars, shares, buybacks)
    OUT.mkdir(exist_ok=True)
    daily.to_csv(OUT / "daily.csv")
    X = [x for x in X_MAIN if daily[x].notna().any()]
    with open(OUT / "results.txt", "w") as f:
        for name, diff in (("levels", False), ("first differences", True)):
            f.write(f"\n=== {name} ===\n{AN.regress(daily, 'g', X, diff=diff).summary()}\n")
        for sym, res in AN.lead_lag(bars).items():
            f.write(f"\n=== lead-lag: {sym} returns on lagged returns ===\n{res.summary()}\n")
    AN.plot_gap(daily)
    AN.plot_intraday(bars)
    print(f"done -> {OUT}")


if __name__ == "__main__":
    main()
