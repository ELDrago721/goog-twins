"""Usage:
    python run.py describe --user <wrds_user>
    python run.py download --user <wrds_user>
    python run.py analyse
"""
import argparse

import pandas as pd

from src import analysis
from src.config import END, OUT, RAW, START

REGRESSORS = ["dse", "ddepth", "dturn", "post_split", "bb"]


def describe(db):
    from src.wrds_data import trading_days
    day = trading_days(db, START, END)[0]
    for table in (f"ctm_{day}", f"complete_nbbo_{day}"):
        print(db.describe_table("taqmsec", table))
    print(db.describe_table("crsp", "dsf"))


def download(db):
    from src.wrds_data import crsp_shares, download_bars, trading_days
    download_bars(db, trading_days(db, START, END))
    crsp_shares(db, START, END)


def analyse():
    bars = analysis.load_bars()
    shares = pd.read_parquet(RAW / "crsp_shares.parquet")
    daily = analysis.build_daily(bars, shares, analysis.load_buybacks())
    X = [x for x in REGRESSORS if daily[x].notna().any()]

    OUT.mkdir(exist_ok=True)
    daily.to_csv(OUT / "daily.csv")
    with open(OUT / "results.txt", "w") as f:
        f.write(f"Levels\n{analysis.regress(daily, 'g', X).summary()}\n\n")
        f.write(f"First differences\n{analysis.regress(daily, 'g', X, diff=True).summary()}\n\n")
        for sym, res in analysis.lead_lag(bars).items():
            f.write(f"Lead-lag, {sym}\n{res.summary()}\n\n")
    analysis.plot_gap(daily)
    analysis.plot_intraday(bars)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["describe", "download", "analyse"])
    p.add_argument("--user")
    args = p.parse_args()

    if args.step == "analyse":
        analyse()
    else:
        from src.wrds_data import connect
        db = connect(args.user)
        describe(db) if args.step == "describe" else download(db)
