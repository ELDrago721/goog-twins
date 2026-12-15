# GOOG vs GOOGL

Group project for Market Microstructure (WU Vienna, WS 2026/27).

GOOGL (Class A) and GOOG (Class C) have identical cash flows and differ only in voting rights. We test whether the price gap between them moves with their difference in liquidity, as the twin-security argument of Amihud and Mendelson (1991) suggests, and which class leads price discovery. Model and design: [docs/model.md](docs/model.md).

## Data

NYSE TAQ (trades and NBBO quotes) and CRSP via WRDS, May 2015 to Dec 2025. Monthly share repurchases by class are hand-collected from Alphabet's 10-Q and 10-K filings into `data/buybacks.csv`.

## Usage

```
pip install -r requirements.txt
python run.py describe --user <wrds_user>
python run.py download --user <wrds_user>
python run.py analyse
python -m pytest
```

`download` stores one file of 5-minute bars per day in `data/raw/`. `analyse` writes the daily panel, regression output and figures to `output/`.
