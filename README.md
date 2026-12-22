# GOOG vs GOOGL

Group project for Market Microstructure (WU Vienna, WS 2026/27).

GOOGL (Class A) and GOOG (Class C) have identical cash flows and differ only in voting rights. We test whether the price gap between them moves with their difference in liquidity, as the twin-security argument of Amihud and Mendelson (1991) suggests, and which class leads price discovery. Model and design: [docs/model.md](docs/model.md).

## Data

From WRDS, Jan 2007 to Dec 2025: CRSP daily stock file, WRDS Intraday Indicators (daily spreads, depth, price impact and signed volume from millisecond TAQ) and Compustat quarterly repurchases, for Alphabet and five other dual-class pairs (News Corp / 21st Century Fox, News Corp, Fox, Under Armour, Lennar). Before April 2014 Alphabet has only Class A, traded as GOOG. PERMNOs and TAQ symbols are in `src/config.py`.

NYSE TAQ trades and NBBO quotes for GOOGL and GOOG are reduced to 5-minute bars on WRDS for every fifth trading day from April 2014 and for all days within ten trading days of each event date. The five-pair panel uses 5-minute bars for all ten shares on every trading day from 3 January 2023 to 16 November 2026 (970 days).

Monthly share repurchases by class are hand-collected from Alphabet's 10-Q and 10-K filings into `data/buybacks.csv` (pre-split shares and prices before July 2022). WRDS data stay in `data/raw/`, which is not tracked.

## Usage

```
pip install -r requirements.txt
pip install wrds        # only for describe and download
python run.py describe --user <wrds_user>
python run.py download --user <wrds_user>
python run.py analyse
python run.py panel
python -m pytest
```

`download` stores the daily files and one file of 5-minute bars per sampled day in `data/raw/`. It takes several hours from a laptop; running it on the WRDS JupyterHub is faster. `analyse` writes the Alphabet regressions and figures to `output/`. `panel` reads the five-pair bars from `data/raw/bars_all/` and writes the panel and its fixed-effects regressions. The report tables and the figure of the five gaps go to [results/](results/).
