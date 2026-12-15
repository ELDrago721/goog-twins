# Theory and test design

Notation follows the lecture slides. A = GOOGL (Class A, one vote), C = GOOG (Class C, no vote). Superscript $j \in \{A, C\}$.
⚠️ marks a step that goes beyond the slides.

## 1. Liquidity measures (L1, L3)

| Symbol | Definition | Slide |
|---|---|---|
| $m = (a+b)/2$ | midquote | L1 s.26 |
| $s = (a-b)/m$ | relative quoted spread | L1 s.26, L5 eq. (1) |
| $d \in \{+1,-1\}$ | trade direction, Lee–Ready | L1 s.27 |
| $s^e = d\,(p-m)/m$ | relative effective half-spread (we compare $2s^e$ with $s$) | L1 s.27 |
| $I_t = \lvert r_t \rvert / \$\text{volume}$ | Amihud illiquidity | L1 s.29 |
| $\Delta m_t = \lambda\, OI_t + \varepsilon_t$ | price impact; depth $= 1/\lambda$ | L1 s.29, L3 eq. (1) |
| turnover | shares traded / shares outstanding (≈ $1/h$) | L5 s.10 |

We estimate $\lambda$ once per day and class from 5-minute bars, with $\Delta m$ as the log-midquote change and $OI$ as signed dollar order flow (in $m).

## 2. The gap

$$g_t \equiv \ln\!\left(m^A_t / m^C_t\right).$$

We use midquotes, not trade prices, so that bid–ask bounce (Roll, L2) does not enter $g$. The log ratio is a percentage, and the 2022 split leaves it unchanged.

## 3. Prediction from Amihud–Mendelson (L5)

L5 eq. (4) says the required gross return rises with the spread: $R^j \approx r + s^j/h$. Both classes pay the same cash flows, so the less liquid class must have the lower price.

⚠️ *Our simplification, beyond the slides.* Value each class as a perpetuity with expected payoff $D$ per period, $m^j = D/R^j$. Then

$$g = \ln R^C - \ln R^A \;\approx\; -\frac{s^A - s^C}{h\,r} \qquad (s^j/h \ll r).$$

The sign is the testable part: **a tighter spread on A ⇒ $g > 0$**. The magnitude $1/(hr)$ is not a structural constant. With clienteles (L5 s.10–12, a separating equilibrium) $h$ is the holding period of the *marginal* investor, so the price–spread relation is concave rather than linear.

Adding the vote gives

$$g_t = \underbrace{v_t}_{\text{vote value}\,\ge 0} \;+\; \underbrace{\ell_t}_{\approx -\Delta s_t/(hr)} \;+\; u_t ,$$

where $u_t$ are transient deviations: order-processing and inventory effects (L2) and buyback price pressure (see below). ⚠️ The value of a vote is outside the course. It should be small here, because the founders' Class B shares (10 votes each) carried about 51% of the voting power (2018–19 proxies; see sources).

## 4. Regression (R)

Daily, with $\Delta x_t \equiv x^A_t - x^C_t$:

$$g_t = \alpha + \beta_s\,\Delta(2s^e)_t + \beta_D\,\Delta\ln(1/\lambda)_t + \beta_T\,\Delta\text{turn}_t + \gamma_1\,\text{post\_split}_t + \gamma_2\,bb_t + \varepsilon_t$$

| Hypothesis | Sign | Source |
|---|---|---|
| H1 spread | $\beta_s < 0$ | L5 eq. (4) |
| H1 depth | $\beta_D > 0$ | L3 (depth $1/\lambda$) + L5 |
| H1 turnover | $\beta_T > 0$ | L5 clienteles |
| H2 buybacks | $\gamma_2 < 0$ | L1/L4 price impact of a large one-sided buyer |

$bb_t$ = (monthly \$ repurchases of C / market cap of C) − (same for A). Alphabet bought **only Class C** from Q4 2015 until a July 2021 amendment allowed both classes. That gives a clean regime for the professor's buyback control.

`post_split` is a dummy from 18 Jul 2022. After the split the 1-cent tick is 20× larger relative to price, which changes *relative* spreads of both classes.

The Amihud difference $\Delta I$ is computed but kept out of the main spec, because it measures the same thing as $1/\lambda$ (it is also a robustness alternative).

**Inference.** ⚠️ We use Newey–West (HAC) standard errors. L4 (caveat C3, GMM) motivates errors that are robust to heteroskedasticity and serial correlation. Since $g_t$ is very persistent, a levels regression risks a spurious fit, so we re-estimate (R) in first differences.

## 5. Price discovery (H3)

In the course, price discovery is measured within one market (Kyle pricing error, L3 eq. (8); speed of convergence, L2). ⚠️ For two listings of the same asset we use a simple lead–lag regression of each class's 5-minute return on lags of both. The class whose lags predict the other "leads". Hasbrouck (1995) information shares are deliberately left out as too far beyond the course.

## 6. Threats to identification (say these in the talk)

1. **Little variation.** Both classes are very liquid, so $\Delta s$ and $\Delta\lambda$ are small and noisy.
2. **Vote value moves.** $v_t$ is unobserved, and anything that moves it (control events, index changes) is in $\varepsilon_t$.
3. **Reverse causality.** A wide gap can attract arbitrage trading, which changes liquidity.
4. ⚠️ **Limits to arbitrage.** The gap can persist inside a band set by spreads and borrowing costs.
5. **Settlement year.** From Apr 2014 to Apr 2015 GOOG holders were partly compensated if the average discount exceeded 1% (the adjustment payment, paid May 2015). The main sample therefore starts in May 2015, and that year is only a descriptive benchmark.
