# Sources

## Course (primary source for concepts and notation)
- Fattinger, *Market Microstructure*, WU WS 2026/27, slides L1 (liquidity measures), L2 (Roll, inventory, intraday patterns), L3 (Kyle, price discovery), L4 (price impact regressions, TAQ via WRDS), L5 (illiquidity premium, twin T-bills, clienteles).
- Foucault, Pagano & Röell (2013/2023), *Market Liquidity*, OUP: the course textbook.
- Amihud & Mendelson (1986), *J. Financial Economics*; (1991), *J. Finance*: twin securities (L5).
- Amihud (2002), *J. Financial Markets*: illiquidity ratio (L1).
- Lee & Ready (1991), *J. Finance*: trade classification (L1).

## Facts used in the code (verified against primary documents)
| Fact | Value | Source |
|---|---|---|
| Class C adjustment payment | $522m, 0.0027455 GOOG per GOOG; record 2 Apr 2015, ex 27 Apr 2015, paid 4 May 2015 | [DTC notice 0775-15](https://www.dtcc.com/-/media/Files/pdf/2015/4/27/0775-15.pdf); [Google 10-Q Q1 2015](https://www.sec.gov/Archives/edgar/data/0001288776/000128877615000023/goog10-qq12015.htm) |
| 20-for-1 split | holders of record 1 Jul 2022, 19 extra shares paid after close 15 Jul 2022 | [Alphabet 8-K, Feb 2022](https://www.sec.gov/Archives/edgar/data/1652044/000165204422000015/goog-20220201.htm) |
| Buybacks Class C only | Oct 2015 authorization ($5.1bn, Class C), later ones Class C only | [Alphabet 10-K 2015](https://www.sec.gov/Archives/edgar/data/0001652044/000165204416000012/goog10-k2015.htm); [10-Q Q3 2019](https://www.sec.gov/Archives/edgar/data/1652044/000165204419000032/goog10-qq32019.htm) |
| Buybacks of both classes | July 2021 amendment of the April 2021 authorization | [Alphabet 10-Q Q3 2021](https://www.sec.gov/Archives/edgar/data/1652044/000165204421000057/goog-20210930.htm) |
| Buyback choice depends on "relative trading prices and volumes" of A and C | — | [Alphabet 10-K 2023](https://www.sec.gov/Archives/edgar/data/1652044/000165204424000022/goog-20231231.htm) |
| Founders' voting power | Page ≈ 25.9%, Brin ≈ 25.1% (2018) | [Alphabet proxy 2018](https://www.sec.gov/Archives/edgar/data/0001652044/000130817918000222/lgoog2018-def14a.htm) |

**Still to check in the data:** the first split-adjusted session (expected Mon 18 Jul 2022), and the TAQ/CRSP column names (`python run.py describe`).

## Beyond the course (flagged ⚠️ in theory.md)
- Newey & West (1987), *Econometrica*: HAC standard errors.
- Zingales (1995), *Quarterly J. Economics*: the value of corporate votes (background only).
- Hasbrouck (1995), *J. Finance*: information shares (mentioned, not used).
