# Model and design

A = GOOGL (Class A, one vote), C = GOOG (Class C, no vote).

## Measures

| | Definition |
|---|---|
| midquote | $m = (a+b)/2$ |
| quoted spread | $s = (a-b)/m$ |
| effective half-spread | $s^e = d\,(p-m)/m$, with $d$ from Lee–Ready |
| Amihud ratio | $I = \lvert r \rvert / \text{dollar volume}$ |
| price impact | $\Delta m = \lambda\, OI + \varepsilon$, depth $= 1/\lambda$, estimated per day from 5-minute bars |
| turnover | shares traded / shares outstanding |

The gap is $g_t = \ln(m^A_t / m^C_t)$. It is built from midquotes to avoid bid–ask bounce, and the 2022 split does not affect it.

## Prediction

Amihud and Mendelson (1986) give a required return of $R^j \approx r + s^j/h$. Since both classes carry the same cash flows, the less liquid class must trade at a lower price. Valuing each class as a perpetuity, $m^j = D/R^j$, gives

$$g \approx -\frac{s^A - s^C}{h\,r} + v,$$

where $v \ge 0$ is the value of the vote. The sign of the spread term is the testable part. Its size depends on the holding period of the marginal investor.

## Regression

$$g_t = \alpha + \beta_s\,\Delta(2s^e)_t + \beta_D\,\Delta\ln(1/\lambda)_t + \beta_T\,\Delta\text{turn}_t + \gamma_1\,\text{post\_split}_t + \gamma_2\,bb_t + \varepsilon_t,$$

where $\Delta x = x^A - x^C$. Expected signs: $\beta_s < 0$, $\beta_D > 0$, $\beta_T > 0$, $\gamma_2 < 0$.

- $bb_t$ is monthly repurchases of C over the market value of C, minus the same for A. Alphabet bought back only Class C from Q4 2015 until an amendment in July 2021 allowed both classes. The data are hand-collected from the repurchase tables in the 10-Q and 10-K filings into `data/buybacks.csv`.
- `post_split` starts on 18 Jul 2022. A one-cent tick is 20 times larger relative to the price after the split.
- Standard errors are Newey–West. Because $g_t$ is persistent, the model is also estimated in first differences.

## Panel of five pairs

Pairs $i$: Alphabet (GOOGL/GOOG), Fox (FOX/FOXA), News Corp (NWS/NWSA), Under Armour (UAA/UA) and Zillow (ZG/Z). The ratio is always voting over non-voting. Sample: Jan 2023 to Nov 2026. One observation is a pair in a 5-minute interval $\tau$:

$$g_{i\tau} = \beta_1\,\Delta s_{i\tau} + \beta_2\,\Delta\ln(1/\lambda)_{i,d(\tau)} + \text{fixed effects} + \varepsilon_{i\tau}$$

$\Delta s$ is the difference in mean quoted spread within the interval. $\lambda$ is estimated once per class and day $d$, so depth takes its daily value.

| Specification | Data | Fixed effects | Errors clustered by |
|---|---|---|---|
| Main | 5-min | pair, interval | day |
| Pair-month | 5-min | pair × month, interval | day |
| Spread only | 5-min | pair, interval | day |
| Lagged liquidity | 5-min | pair, interval | day |
| Effective spread | 5-min | pair, interval | day |
| Pair-month clustering | 5-min | pair, interval | pair × month |
| Daily | daily means | pair, day | day |

Pair effects absorb each pair's average vote value. Interval effects absorb shocks that move all gaps at the same time. Pair × month effects also absorb anything that changes slowly within a pair, including monthly buybacks, so buybacks are not a regressor in the panel. Clustering by pair × month allows for the persistence of the gap and of $\lambda$ across days.

There are about 75,000 intervals, too many for dummy variables. Both sets of effects are removed by alternating within-transformations (subtract group means for one set, then the other, until nothing changes), and OLS is run on the demeaned data. By the Frisch–Waugh–Lovell theorem this gives the same $\beta$ as the regression with dummies. A test checks this on a small sample.

**Depth.** The proposal used the difference in $1/\lambda$. We use the log ratio $\ln(1/\lambda^V) - \ln(1/\lambda^N)$ instead, because $1/\lambda$ is in dollars per unit of return and scales with firm size, so level differences are not comparable across pairs. The log ratio is a percentage difference. Days on which $\lambda \le 0$ for either class have no defined depth and drop out of the depth regressions. `run.py panel` reports how many days this costs per pair, and the spread-only version uses the full sample.

**Sample rules.**

1. On the eight early-close days (3 Jul and the day after Thanksgiving in 2023–2025, and 24 Dec in 2024–2025) the market closes at 13:00. Bars after 13:05 contain only stale quotes and after-hours trades, so they are dropped. The rest of each of these days is kept.
2. The true $\lambda$ is positive. The daily estimate comes from about 77 noisy bars, and for very liquid shares it can fall below zero. Days with $\hat\lambda \le 0$ for either class are dropped from the depth regressions only. The spread-only version keeps them.

Because these are mostly days with a low true $\lambda$, the remaining days overstate the average $\lambda$, and this can bias $\beta_2$.

| Pair | Days | Dropped for $\hat\lambda \le 0$ |
|---|---|---|
| Alphabet | 970 | 233 |
| Fox | 970 | 160 |
| News Corp | 970 | 89 |
| Under Armour | 970 | 36 |
| Zillow | 970 | 187 |

**Checks added after seeing the first results** (22 Dec 2026, not in the original plan; `POST_HOC_SPECS` and `leave_one_out` in `src/panel.py`):

- The spread measured in ticks instead of relative to the price. When the spread is one tick, the relative spread falls mechanically as the price rises.
  The tick difference rarely moves for some pairs, so the check has little power there:

  | Pair | Bars with equal spreads in ticks | SD within pair-month (ticks) |
  |---|---|---|
  | Alphabet | 70% | 0.57 |
  | Fox | 58% | 1.37 |
  | News Corp | 71% | 0.83 |
  | Under Armour | 100% | 0.05 |
  | Zillow | 7% | 1.78 |

  Under Armour has a one-tick spread in both classes almost all the time. All of its relative-spread difference therefore comes from the price gap. With one tick δ in both classes, s_v − s_n ≈ −(δ/m)·g.
- The main and pair-month versions with one pair left out at a time.
- The pair-month version with errors clustered by pair × month.

Price discovery is tested with a lead–lag regression of each class's 5-minute return on lags of both.

## Sample and events

The main sample runs from May 2015 to Dec 2025. Between Apr 2014 and Apr 2015, GOOG holders were partly compensated if GOOG traded below GOOGL by more than 1% on average. This was settled with a stock dividend of 0.0027455 GOOG per share, ex-date 27 Apr 2015. Earlier GOOG prices are adjusted by this factor.

## Limitations

- Both classes are very liquid, so the liquidity differences are small.
- The value of the vote is unobserved and may change over time. It is likely small, because the founders' Class B shares hold about half of the votes.
- Arbitrage can move liquidity, so causality may also run from the gap to liquidity.

## References

- Amihud, Y. (2002). Illiquidity and stock returns. *Journal of Financial Markets*.
- Amihud, Y., & Mendelson, H. (1986). Asset pricing and the bid-ask spread. *Journal of Financial Economics*.
- Amihud, Y., & Mendelson, H. (1991). Liquidity, maturity, and the yields on U.S. Treasury securities. *Journal of Finance*.
- Foucault, T., Pagano, M., & Röell, A. (2013). *Market Liquidity*. Oxford University Press.
- Kyle, A. (1985). Continuous auctions and insider trading. *Econometrica*.
- Lee, C., & Ready, M. (1991). Inferring trade direction from intraday data. *Journal of Finance*.
- Newey, W., & West, K. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica*.

Filings: [DTC notice 0775-15](https://www.dtcc.com/-/media/Files/pdf/2015/4/27/0775-15.pdf) (adjustment payment), [8-K Feb 2022](https://www.sec.gov/Archives/edgar/data/1652044/000165204422000015/goog-20220201.htm) (split), [10-K 2015](https://www.sec.gov/Archives/edgar/data/0001652044/000165204416000012/goog10-k2015.htm) and [10-Q Q3 2021](https://www.sec.gov/Archives/edgar/data/1652044/000165204421000057/goog-20210930.htm) (repurchases), [proxy 2018](https://www.sec.gov/Archives/edgar/data/0001652044/000130817918000222/lgoog2018-def14a.htm) (voting power).
