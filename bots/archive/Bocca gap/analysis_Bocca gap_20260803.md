# Bocca gap Bot Analysis Report

**Report date:** 2026-08-03  
**Bot folder:** `bots\Bocca gap`  
**Position log:** `bots\Bocca gap\positions - backtest.csv`  
**Enriched TSV:** `bots\Bocca gap\bocca_gap_hmm_enriched_retrained.tsv`  
**HMM console report:** `bocca_gap_hmm_report.txt`  
**Configuration export:** `n/a`  

## Executive decision

This report supersedes any previous `analysis_Bocca gap_*.md` found in `bots\Bocca gap`.

The Bocca gap bot is an Ironcondor strategy with 50 closed trades. Overall P/L is $1,059 with a 58.0% win rate.

**Decision:** Continue as a conditional strategy. Net GEX sign is the strongest differentiator in this sample (Negative GEX: $-825 on 15 trades; Positive GEX: $1,884 on 35 trades). Apply the recommended operating gates before deploying or increasing size.

## Data and method

- **Trades analyzed:** 50 closed trades.
- **Date range:** 2026-01-02 to 2026-07-27.
- **Coverage:** HMM, Net GEX, and VIX matched at or before entry for every trade unless flagged otherwise.
- **Snapshot rule:** latest same-day GEX snapshot at or before the recorded entry time.
- **HMM model version:** `hmm-v3-tod-20260803T164126Z`.
- **Cross-bot overlap:** 31 trades share date/time/strike proximity with another bot folder.
- **Market context:** SPX daily move and overnight gap computed from `spx_ohlc_5min` in `gex.db`; short/long strikes parsed from the `description` column.

## Current bot/scanner configuration

| Setting | Value |
| --- | --- |
| Bot name | Bocca gap |
| Scanner |  |
| Symbol |  |
| Strategy / type |  |

## Overall performance

| Metric | Value |
| --- | --- |
| Total trades | 50 |
| Wins / Losses | 29 / 21 |
| Win rate | 58.0% |
| Total P/L | $1,059 |
| Average P/L per trade | $21 |
| Average winner | $141 |
| Average loser | $-145 |
| Largest winner | $205 |
| Largest loser | $-236 |
| Profit factor | 1.35 |

## Outcomes by HMM regime

| HMM regime | Trades | Wins | Win rate | Total P/L | Avg P/L | Med dominance | Med kcs | Med total_put_gex | Med gex_total_pct |
| --- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:|
| Positive Weakening | 25 | 20 | 80.0% | $1,855 | $74 | 13.01 | 7.76 | -8.63 | 54.5 |
| Positive Stable | 8 | 5 | 62.5% | $85 | $11 | 25.93 | 13.81 | -5.02 | 85.85 |
| Negative Volatile | 4 | 1 | 25.0% | $-225 | $-56 | 15.46 | 7.37 | -25.85 | 59.3 |
| Negative Trending | 13 | 3 | 23.1% | $-656 | $-50 | 11.55 | 6.3 | -15.55 | 24.8 |

## Outcomes by Net GEX sign and percentile

| Net GEX sign | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| Negative GEX | 15 | 3 | 20.0% | $-825 | $-55 |
| Positive GEX | 35 | 26 | 74.3% | $1,884 | $54 |

| Net GEX percentile | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-25 | 6 | 1 | 16.7% | $-385 | $-64 |
| 25-50 | 10 | 3 | 30.0% | $-280 | $-28 |
| 50-75 | 15 | 13 | 86.7% | $1,510 | $101 |
| 75-100 | 19 | 12 | 63.2% | $214 | $11 |

## Outcomes by VIX bucket

| VIX bucket | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-15 | 1 | 0 | 0.0% | $-180 | $-180 |
| 15-18 | 26 | 17 | 65.4% | $765 | $29 |
| 18-20 | 16 | 8 | 50.0% | $197 | $12 |
| 20-22 | 5 | 3 | 60.0% | $292 | $58 |
| >=22 | 2 | 1 | 50.0% | $-15 | $-8 |

## Loss review

There are 21 losing trades. The worst 10 are shown below.

| Date | P/L | HMM regime | Net GEX sign | Net GEX pct | VIX | SPX open→close | Body breached |
| --- | ---:| --- | --- | ---:| ---:| --- | --- |
| 2026-05-06 | $-236 | Positive Stable | Positive GEX | 100.0 | 17.03 | 7342.23 → 7365.12 |  |
| 2026-01-22 | $-227 | Positive Weakening | Positive GEX | 82.8 | 15.5 | 6927.58 → 6913.35 |  |
| 2026-04-15 | $-223 | Positive Stable | Positive GEX | 96.6 | 18.18 | 6997.91 → 7022.95 |  |
| 2026-02-06 | $-198 | Negative Trending | Positive GEX | 60.0 | 17.94 | 6915.08 → 6932.30 |  |
| 2026-06-15 | $-198 | Positive Weakening | Positive GEX | 81.4 | 16.14 | 7568.83 → 7554.29 |  |
| 2026-01-02 | $-180 | Negative Volatile | Negative GEX | 9.7 | 14.86 | 6837.30 → 6858.47 |  |
| 2026-05-26 | $-170 | Positive Weakening | Positive GEX | 67.6 | 17.08 | 7506.35 → 7519.12 |  |
| 2026-05-22 | $-160 | Positive Stable | Positive GEX | 92.4 | 16.58 | 7497.70 → 7473.47 |  |
| 2026-04-01 | $-155 | Positive Weakening | Positive GEX | 76.6 | 23.65 | 6603.28 → 6575.32 |  |
| 2026-04-30 | $-155 | Positive Weakening | Positive GEX | 75.2 | 17.25 | 7186.95 → 7209.01 |  |

## Market-context analysis

- **Median absolute daily SPX move (entry → close):** 0.08%
- **Largest absolute daily move:** 1.11%
- **Median overnight gap:** 0.46%

## Recommended operating rules

| # | Rule | Rationale |
| --- | --- | --- |
| 1 | **Trade only when Net GEX sign = Negative GEX** | Negative GEX produced $-825 on 15 trades vs $1,884 on 35 trades for Positive GEX. |
| 2 | **Require VIX ≥ 18 at entry** | Higher VIX buckets historically improved win rate and P/L for this bot. |
| 3 | **Avoid Positive Stable / Positive Weakening HMM regimes** | Positive regimes indicate dealer long-gamma / pinning conditions, adverse for short butterfly. |
| 4 | **Skip when underlying price sits inside the butterfly body at entry with low VIX** | High pinning risk and limited reward. |
| 5 | **Cap daily/account risk** | Low win-rate strategies require conservative sizing to survive streaks. |
| 6 | **Treat cross-bot overlap days as one risk unit** | Overlapping entries are not independent observations. |

## Recommended configuration tests

1. Add a live Net GEX sign filter so the bot skips entries when `net_gex_sign` is Positive GEX.
2. Add a VIX ≥ 18 gate at the scheduled entry time.
3. Test a tighter VIX 18–20 bucket versus VIX ≥ 18.
4. Test dynamic position sizing based on the distance from underlying price to the short strike.
5. Backtest widening the wings when VIX is high.
6. Collect more trades under each HMM regime before trusting small-sample regime results.

## Limitations

- Sample size is 50 trades; subgroup analyses have smaller counts.
- HMM labels were decoded with full-session hindsight; live regime assignment may differ.
- Configuration export shows the current scanner version; older trades may have used different settings.
- 31 trades overlapped with another bot, reducing independence.
- Market-context measures depend on `spx_ohlc_5min` availability; some dates may be missing.
- Position-log underlying prices may reflect snapshots rather than continuous market prices.

## Bottom line

Bocca gap is marginally profitable (+$1,059) under current rules, but the edge is thin and the risk profile is skewed. The strongest, simplest improvement is to require **Negative Net GEX and VIX ≥ 18** at entry before taking a signal. Apply that gate before increasing size or expanding the strategy.
