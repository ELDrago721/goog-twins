from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "output"

A, C = "GOOGL", "GOOG"
START, END = "2015-05-01", "2025-12-31"
DAILY_START = "2007-01-01"  # Class A alone before 2014

# CRSP PERMNOs of each dual-class pair: (more votes, fewer votes)
PAIRS = {
    "alphabet": (90319, 14542),  # A / C
    "newscorp_21cf": (90442, 90441),  # B / A; News Corp until Jun 2013, then 21st Century Fox
    "newscorp": (13964, 13963),  # B / A
    "fox": (18421, 18420),  # B / A
    "underarmour": (90979, 15980),  # A / C
    "lennar": (89731, 52708),  # B / A
}

# TAQ symbol of each PERMNO over time: permno, sym_root, sym_suffix, first day, last day
TAQ_SYMS = [
    (90319, "GOOG", None, "2007-01-01", "2014-04-02"),
    (90319, "GOOG", "L", "2014-04-03", None),
    (14542, "GOOG", None, "2014-04-03", None),
    (90442, "NWS", None, "2007-01-01", "2013-06-28"),
    (90442, "FOX", None, "2013-07-01", "2019-03-18"),
    (90441, "NWS", "A", "2007-01-01", "2008-12-26"),
    (90441, "NWSA", None, "2008-12-29", "2013-06-28"),
    (90441, "FOXA", None, "2013-07-01", "2019-03-18"),
    (13964, "NWS", None, "2013-07-01", None),
    (13963, "NWSA", None, "2013-07-01", None),
    (18421, "FOX", None, "2019-03-19", None),
    (18420, "FOXA", None, "2019-03-19", None),
    (90979, "UA", None, "2007-01-01", "2016-12-06"),
    (90979, "UAA", None, "2016-12-07", None),
    (15980, "UA", "C", "2016-04-08", "2016-12-06"),
    (15980, "UA", None, "2016-12-07", None),
    (52708, "LEN", None, "2007-01-01", None),
    (89731, "LEN", "B", "2007-01-01", None),
]

EVENTS = {
    "c_listing": "2014-04-03",     # Class C starts trading
    "lookback_end": "2015-04-02",  # end of the settlement look-back year
    "adj_exdate": "2015-04-27",    # ex-date of the Class C adjustment payment
    "split": "2022-07-18",         # first session after the 20-for-1 split
}
ADJ_RATIO = 0.0027455  # GOOG shares paid per GOOG share in the adjustment payment

BAR = "5min"
OPEN, CLOSE = "09:30:00", "16:00:00"
SKIP_FIRST = 1  # bars dropped at the open
