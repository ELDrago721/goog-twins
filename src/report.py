"""Report tables and the figure of the five price gaps."""
import matplotlib.pyplot as plt
import pandas as pd

from .config import ROOT

NAMES = {"alphabet": "Alphabet", "fox": "Fox", "newscorp": "News Corp",
         "underarmour": "Under Armour", "zillow": "Zillow"}
SPREAD = ["ds", "ds_lag", "dse", "dticks"]
DEPTH = ["ddepth", "ddepth_lag"]
SCALE = {"ds": 1, "ds_lag": 1, "dse": 1, "dticks": 1e4, "ddepth": 1e4, "ddepth_lag": 1e4}


def _cell(r):
    return f"{r.coef * SCALE[r['var']]:.2f} ({r.t:.1f})"


def _row(res, label):
    s, d = res[res["var"].isin(SPREAD)], res[res["var"].isin(DEPTH)]
    return {"": label,
            "Spread": _cell(s.iloc[0]) if len(s) else "",
            "Depth": _cell(d.iloc[0]) if len(d) else "",
            "N": f"{res.n.iloc[0]:,}"}


def _markdown(rows):
    df = pd.DataFrame(rows)
    lines = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False)]
    return "\n".join(lines)


def tables(res, post_hoc):
    """Table 1: main and pair-month versions. Table 2: robustness and post-hoc checks."""
    spec = lambda df, name: df[df.spec == name]
    t1 = _markdown([_row(spec(res, "main"), "Pair FE"), _row(spec(res, "pair_month_fe"), "Pair × month FE")])
    labels = {"spread_only": "Spread only, all days", "lagged": "Lagged regressors",
              "effective_spread": "Effective spread", "cluster_pair_month": "Pair FE, clustered by pair × month",
              "daily": "Daily panel"}
    post = {"main_ticks": "Pair FE, spread in ticks", "pair_month_fe_ticks": "Pair × month FE, spread in ticks",
            "pair_month_fe_cluster_pair_month": "Pair × month FE, clustered by pair × month"}
    rows = [_row(spec(res, k), v) for k, v in labels.items()]
    rows += [_row(spec(post_hoc, k), v + " *") for k, v in post.items()]
    loo = post_hoc.dropna(subset=["without"])
    for k, v in [("main", "Pair FE"), ("pair_month_fe", "Pair × month FE")]:
        rows += [_row(g, f"{v}, without {NAMES[p]} *") for p, g in spec(loo, k).groupby("without", sort=False)]
    return t1, _markdown(rows)


def plot_gaps(daily, path):
    fig, axes = plt.subplots(len(NAMES), 1, figsize=(7, 8), sharex=True)
    for ax, (pair, name) in zip(axes, NAMES.items()):
        d = daily[daily.pair == pair]
        ax.plot(d.date, d.g * 1e4, lw=1, color="#2a6fb0")
        ax.axhline(0, color="0.6", lw=0.6)
        ax.set_ylabel("bp")
        ax.set_title(name, loc="left", fontsize=10)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="0.9", lw=0.6)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def write(res, post_hoc, daily, folder=ROOT / "results"):
    folder.mkdir(exist_ok=True)
    t1, t2 = tables(res, post_hoc)
    note = ("Coefficients with t-statistics in parentheses. Gap in log points. Relative spread coefficients "
            "are bp of gap per bp of spread; tick and depth coefficients are bp of gap per tick or per unit "
            "of log depth ratio. Errors clustered by day unless stated. * added after seeing the first results.")
    (folder / "tables.md").write_text(f"## Table 1\n\n{t1}\n\n## Table 2\n\n{t2}\n\n{note}\n", encoding="utf-8")
    plot_gaps(daily, folder / "gaps.png")
