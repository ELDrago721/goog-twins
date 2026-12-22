"""Usage:
    python run.py describe --user <wrds_user>
    python run.py download --user <wrds_user>
    python run.py analyse
"""
import argparse

from src import analysis
from src.config import DAILY_START, END, EVENTS, OUT, RAW, START

REGRESSORS = ["dse", "ddepth", "dturn", "post_split", "bb"]


def describe(db):
    from src.wrds_data import trading_days
    day = trading_days(db, START, END)[0]
    for table in (f"ctm_{day}", f"complete_nbbo_{day}"):
        print(db.describe_table("taqmsec", table))
    print(db.describe_table("crsp", "dsf_v2"))


def download(db):
    from src import wrds_data as wd
    RAW.mkdir(parents=True, exist_ok=True)
    wd.crsp_daily(db, DAILY_START, END).to_parquet(RAW / "crsp_daily.parquet")
    wd.iid(db, DAILY_START, END).to_parquet(RAW / "iid.parquet")
    wd.compustat_buybacks(db).to_parquet(RAW / "compustat_buybacks.parquet")
    days = wd.trading_days(db, EVENTS["c_listing"], END)
    wd.download_bars(db, wd.sample_days(days))


def analyse():
    bars = analysis.load_bars()
    daily = analysis.build_daily(bars, analysis.load_shares(), analysis.load_buybacks())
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


def panel():
    import pandas as pd
    from src import panel as pn, report
    bars = pn.load_bars()
    daily = pn.daily_panel(bars)
    bp = pn.bar_panel(bars, daily)
    res = pn.results(bp, daily)
    post_hoc = pd.concat([pn.results(bp, daily, pn.POST_HOC_SPECS), pn.leave_one_out(bp)])
    OUT.mkdir(exist_ok=True)
    daily.to_csv(OUT / "panel_daily.csv", index=False)
    res.to_csv(OUT / "panel_results.csv", index=False)
    post_hoc.to_csv(OUT / "panel_results_post_hoc.csv", index=False)
    report.write(res, post_hoc, daily)
    for table in (pn.lambda_losses(daily), res, post_hoc):
        print(table.round(4).to_string(), end="\n\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["describe", "download", "analyse", "panel"])
    p.add_argument("--user")
    args = p.parse_args()

    if args.step == "analyse":
        analyse()
    elif args.step == "panel":
        panel()
    else:
        from src.wrds_data import connect
        db = connect(args.user)
        describe(db) if args.step == "describe" else download(db)
