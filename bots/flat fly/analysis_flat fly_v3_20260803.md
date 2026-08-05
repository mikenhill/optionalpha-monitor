# flat fly Bot Analysis Report

**Report date:** 2026-08-03  
**Bot folder:** `bots\flat fly`  
**Position log:** `bots\flat fly\positions - backtest.csv`  
**Enriched TSV:** `bots\flat fly\flat_fly_hmm_enriched_retrained_v3.tsv`  
**HMM console report:** `flat_fly_hmm_report.txt`  
**Configuration export:** `bots\flat fly\Entry_Scanner_v1 (1).csv`  

## Executive decision

This report supersedes any previous `analysis_flat fly_*.md` found in `bots\flat fly`.

The flat fly bot is an Iron Butterfly strategy with 93 closed trades. Overall P/L is $1,101 with a 17.2% win rate.

**Decision:** Continue as a conditional strategy. Net GEX sign is the strongest differentiator in this sample (Negative GEX: $2,788 on 36 trades; Positive GEX: $-1,687 on 57 trades). Negative GEX is the stronger condition. Apply the recommended operating gates before deploying or increasing size.

## Data and method

- **Trades analyzed:** 93 closed trades.
- **Date range:** 2026-01-02 to 2026-07-29.
- **Coverage:** HMM, Net GEX, and VIX matched at or before entry for every trade unless flagged otherwise.
- **Snapshot rule:** latest same-day GEX snapshot at or before the recorded entry time.
- **HMM model version:** `hmm-v3-tod-20260803T164126Z`.
- **Cross-bot overlap:** 6 trades share date/time/strike proximity with another bot folder.
- **Market context:** SPX daily move and overnight gap computed from `spx_ohlc_5min` in `gex.db`; short/long strikes parsed from the `description` column.

## Current bot/scanner configuration

| Setting | Value |
| --- | --- |
| Bot name | Flat Fly 2026 |
| Scanner | Entry Scanner |
| Symbol | SPX |
| Position Size | 1 contract |
| Entry price | 100% of bid/ask |
| Expiration | exactly 0 days |
| Max price | 9.65 |
| Bid/ask filter | 2 |
| Market condition | SPX change as std dev is greater than or equal to -1.1; SPX change as std dev is less than or equal to 1.1 |

## Overall performance

| Metric | Value |
| --- | --- |
| Total trades | 93 |
| Wins / Losses | 16 / 77 |
| Win rate | 17.2% |
| Total P/L | $1,101 |
| Average P/L per trade | $12 |
| Average winner | $507 |
| Average loser | $-91 |
| Largest winner | $839 |
| Largest loser | $-195 |
| Profit factor | 1.16 |

## Outcomes by HMM regime

| HMM regime | Trades | Wins | Win rate | Total P/L | Avg P/L | Med dominance | Med kcs | Med total_put_gex | Med gex_total_pct |
| --- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:|
| Negative Volatile | 10 | 3 | 30.0% | $1,224 | $122 | 11.59 | 6.5 | -22.89 | 74.85 |
| Positive Stable | 3 | 1 | 33.3% | $145 | $48 | 22.57 | 12.01 | -9.27 | 27.6 |
| Negative Trending | 58 | 9 | 15.5% | $140 | $2 | 8.84 | 4.81 | -12.18 | 36.2 |
| Positive Weakening | 22 | 3 | 13.6% | $-408 | $-19 | 10.95 | 5.36 | -9.62 | 79.65 |

## Outcomes by Net GEX sign and percentile

| Net GEX sign | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| Negative GEX | 36 | 10 | 27.8% | $2,788 | $77 |
| Positive GEX | 57 | 6 | 10.5% | $-1,687 | $-30 |

| Net GEX percentile | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-25 | 18 | 5 | 27.8% | $2,142 | $119 |
| 25-50 | 25 | 6 | 24.0% | $338 | $14 |
| 50-75 | 28 | 3 | 10.7% | $-385 | $-14 |
| 75-100 | 22 | 2 | 9.1% | $-994 | $-45 |

## Outcomes by VIX bucket

| VIX bucket | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-15 | 2 | 0 | 0.0% | $-97 | $-48 |
| 15-18 | 43 | 5 | 11.6% | $-438 | $-10 |
| 18-20 | 27 | 7 | 25.9% | $1,187 | $44 |
| 20-22 | 9 | 1 | 11.1% | $113 | $13 |
| >=22 | 12 | 3 | 25.0% | $336 | $28 |

## Loss review

There are 77 losing trades. The worst 10 are shown below.

| Date | P/L | HMM regime | Net GEX sign | Net GEX pct | VIX | SPX open→close | Body breached |
| --- | ---:| --- | --- | ---:| ---:| --- | --- |
| 2026-01-12 | $-195 | Negative Trending | Positive GEX | 61.0 | 15.42 | 6962.56 → 6977.27 |  |
| 2026-07-13 | $-163 | Negative Trending | Positive GEX | 50.7 | 16.06 | 7561.39 → 7515.18 |  |
| 2026-01-07 | $-160 | Positive Weakening | Positive GEX | 93.2 | 15.07 | 6951.22 → 6920.93 |  |
| 2026-05-04 | $-155 | Negative Trending | Negative GEX | 39.7 | 17.43 | 7230.96 → 7200.75 |  |
| 2026-01-13 | $-150 | Negative Trending | Positive GEX | 60.3 | 15.45 | 6967.16 → 6963.74 |  |
| 2026-04-09 | $-150 | Positive Weakening | Positive GEX | 84.2 | 20.94 | 6777.03 → 6824.66 |  |
| 2026-06-16 | $-150 | Negative Trending | Positive GEX | 66.4 | 15.97 | 7550.99 → 7511.35 |  |
| 2026-06-02 | $-148 | Negative Volatile | Positive GEX | 43.8 | 16.07 | 7593.70 → 7609.78 |  |
| 2026-05-07 | $-145 | Positive Weakening | Positive GEX | 85.6 | 17.24 | 7364.54 → 7337.11 |  |
| 2026-04-20 | $-140 | Negative Trending | Positive GEX | 55.5 | 18.83 | 7121.55 → 7109.14 |  |

## Market-context analysis

- **Median absolute daily SPX move (entry → close):** 0.37%
- **Largest absolute daily move:** 1.68%
- **Median overnight gap:** 0.12%

## Recommended operating rules

| # | Rule | Rationale |
| --- | --- | --- |
| 1 | **Trade only when Net GEX sign = Negative GEX** | Negative GEX produced $2,788 on 36 trades vs $-1,687 on 57 trades for Positive GEX. |
| 2 | **Prefer VIX in the 18-20 range at entry** | The 18-20 bucket produced $1,187 on 27 trades, the best VIX bucket in this sample. |
| 3 | **Avoid the Positive Weakening HMM regime** | It produced $-408 on 22 trades, the worst performance in this sample. |
| 4 | **Skip when underlying price sits inside the butterfly body at entry with low VIX** | High pinning risk and limited reward. |
| 5 | **Cap daily/account risk** | Low win-rate strategies require conservative sizing to survive streaks. |
| 6 | **Treat cross-bot overlap days as one risk unit** | Overlapping entries are not independent observations. |

## Recommended configuration tests

1. Add a live Net GEX sign filter so the bot skips entries when `net_gex_sign` is Positive GEX.
2. Add a VIX 18-20 gate at the scheduled entry time.
3. Test the adjacent VIX buckets around 18-20 to see if the edge is concentrated in a narrower range.
4. Test dynamic position sizing based on the distance from underlying price to the short strike.
5. Backtest widening the wings when VIX is high.
6. Collect more trades under each HMM regime before trusting small-sample regime results.

## Limitations

- Sample size is 93 trades; subgroup analyses have smaller counts.
- HMM labels were decoded with full-session hindsight; live regime assignment may differ.
- Configuration export shows the current scanner version; older trades may have used different settings.
- 6 trades overlapped with another bot, reducing independence.
- Market-context measures depend on `spx_ohlc_5min` availability; some dates may be missing.
- Position-log underlying prices may reflect snapshots rather than continuous market prices.

## Bottom line

flat fly is marginally profitable (+$1,101) under current rules, but the edge is thin and the risk profile is skewed. The strongest, simplest improvement is to require **Net GEX sign = Negative GEX and prefer VIX in the 18-20 range** at entry before taking a signal. Apply that gate before increasing size or expanding the strategy.
