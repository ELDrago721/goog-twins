# GOOG vs GOOGL: an illiquidity premium inside one company

Group project, *Market Microstructure – Theory and Applications* (WU Vienna, WS 2026/27).

**Question.** GOOGL (Class A, one vote) and GOOG (Class C, no vote) are claims on identical cash flows. We ask whether the price gap between them moves with the gap in their liquidity, as Amihud–Mendelson's twin securities predict (L5), and which class leads price discovery (L3).

## Design in one line

$$g_t=\ln(m^A_t/m^C_t)=\alpha+\beta_s\,\Delta(2s^e)_t+\beta_D\,\Delta\ln(1/\lambda)_t+\beta_T\,\Delta\text{turn}_t+\gamma'\text{controls}_t+\varepsilon_t$$

Here $\Delta x \equiv x^A - x^C$. The controls are a post-split dummy and the buyback intensity of C minus A. The sample runs daily from May 2015 to Dec 2025, built from 5-minute TAQ bars. The derivation, hypotheses and caveats are in [docs/theory.md](docs/theory.md), and the sources are in [docs/sources.md](docs/sources.md).

| Hypothesis | Prediction | Lecture |
|---|---|---|
| H1 liquidity | tighter, deeper, higher-turnover class trades at a premium | L1, L3, L5 |
| H2 buybacks | buying only C (Q4 2015 – mid 2021) lowers $g$ | L1/L4 price impact |
| H3 price discovery | the more liquid class leads (lead–lag regression) | L2, L3 |

## Repo

```
run.py              pipeline: describe | download | analyse
src/config.py       tickers, sample, verified event dates
src/measures.py     liquidity measures in course notation (L1, L3)
src/wrds_data.py    TAQ trades + NBBO -> 5-min bars (Lee-Ready signed), CRSP shares
src/analysis.py     daily panel, HAC regressions, lead-lag, figures
tests/              checks on simulated data with known answers
data/buybacks.csv   monthly repurchases by class (hand-collected from 10-Q/10-K)
docs/               theory note and sources
```

## Run

```
python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt
python tests/test_pipeline.py              # sanity checks, no data needed
python run.py describe --user <wrds_user>  # once: confirm TAQ/CRSP column names
python run.py download --user <wrds_user>  # ~2,700 days, cached per day in data/raw/
python run.py analyse                      # -> output/results.txt, gap.png, gap_intraday.png
```

Data come from NYSE TAQ (millisecond) and CRSP via WRDS, which WU can access (L4, slide 21). Raw data are not committed. FirstRate (1-minute bars, used in class) has no quotes and ends in Apr 2022, so it cannot give spreads after the split.

## Status
- [x] Design, theory note, verified event dates
- [x] Code, tested on simulated data
- [ ] Check column names on WRDS, then run the full download
- [ ] Hand-collect `data/buybacks.csv`
- [ ] Extension: other twins (FOX/FOXA, NWS/NWSA, UA/UAA, LEN/LEN.B)

⚠️ marks anything beyond the course material. These steps are listed in docs/theory.md and docs/sources.md.
