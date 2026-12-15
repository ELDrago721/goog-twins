"""Project constants: tickers, sample, event dates, paths. Sources for every date: docs/sources.md."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "output"

A, C = "GOOGL", "GOOG"                   # Class A (1 vote) and Class C (no vote) since 2014-04-03
START, END = "2015-05-01", "2025-12-31"  # main sample: starts after the 2015 adjustment payment

EVENTS = {
    "c_listing":    "2014-04-03",  # first trading day of Class C (GOOG)
    "lookback_end": "2015-04-02",  # end of the settlement look-back year
    "adj_exdate":   "2015-04-27",  # ex-date of the 0.0027455 GOOG stock dividend (adjustment payment)
    "split":        "2022-07-18",  # first session after the 20-for-1 split (paid after close 2022-07-15)
}
ADJ_RATIO = 0.0027455  # GOOG prices before adj_exdate must be divided by (1 + ADJ_RATIO)

BAR = "5min"                        # intraday bar length
OPEN, CLOSE = "09:30:00", "16:00:00"  # regular trading hours
SKIP_FIRST = 1                        # drop the first bar of each day (opening auction noise)
