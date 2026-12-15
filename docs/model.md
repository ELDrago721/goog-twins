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
