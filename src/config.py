from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "output"

A, C = "GOOGL", "GOOG"
START, END = "2015-05-01", "2025-12-31"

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
