# Bocca Jack Bot Analysis Report

**Report date:** 2026-08-03  
**Bot folder:** `bots\Bocca Jack`  
**Position log:** `bots\Bocca Jack\positions - backtest.csv`  
**Enriched TSV:** `bots\Bocca Jack\bocca_jack_hmm_enriched_retrained_v3.tsv`  
**HMM console report:** `bocca_jack_hmm_report.txt`  
**Configuration export:** `bots\Bocca Jack\Entry_Scanner_v1.csv`  

## Executive decision

This report supersedes any previous `analysis_Bocca Jack_*.md` found in `bots\Bocca Jack`.

The Bocca Jack bot is an Ironcondor strategy with 68 closed trades. Overall P/L is $2,673 with a 42.6% win rate.

**Decision:** Continue as a conditional strategy. Net GEX sign is the strongest differentiator in this sample (Negative GEX: $-1,264 on 33 trades; Positive GEX: $3,937 on 35 trades). Positive GEX is the stronger condition. Apply the recommended operating gates before deploying or increasing size.

## Data and method

- **Trades analyzed:** 68 closed trades.
- **Date range:** 2026-01-02 to 2026-07-30.
- **Coverage:** HMM, Net GEX, and VIX matched at or before entry for every trade unless flagged otherwise.
- **Snapshot rule:** latest same-day GEX snapshot at or before the recorded entry time.
- **HMM model version:** `hmm-v3-tod-20260803T164126Z`.
- **Cross-bot overlap:** 44 trades share date/time/strike proximity with another bot folder.
- **Market context:** SPX daily move and overnight gap computed from `spx_ohlc_5min` in `gex.db`; short/long strikes parsed from the `description` column.

## Current bot/scanner configuration

| Setting | Value |
| --- | --- |
| Bot name | 1:45pm Sandwich |
| Scanner | Entry Scanner |
| Symbol | SPX |
| Position Size | 1 contract |
| Entry price | 100% of bid/ask, $.10 from mid price |
| Expiration | exactly 0 days |

## Overall performance

| Metric | Value |
| --- | --- |
| Total trades | 68 |
| Wins / Losses | 29 / 39 |
| Win rate | 42.6% |
| Total P/L | $2,673 |
| Average P/L per trade | $39 |
| Average winner | $287 |
| Average loser | $-145 |
| Largest winner | $405 |
| Largest loser | $-228 |
| Profit factor | 1.47 |

## Outcomes by HMM regime

| HMM regime | Trades | Wins | Win rate | Total P/L | Avg P/L | Med dominance | Med kcs | Med total_put_gex | Med gex_total_pct |
| --- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:|
| Positive Weakening | 21 | 13 | 61.9% | $1,972 | $94 | 14.57 | 7.53 | -8.23 | 64.8 |
| Positive Stable | 8 | 6 | 75.0% | $1,548 | $194 | 25.93 | 13.6 | -12.51 | 85.85 |
| Negative Trending | 20 | 6 | 30.0% | $59 | $3 | 11.89 | 6.34 | -15.81 | 30.35 |
| Negative Volatile | 19 | 4 | 21.1% | $-906 | $-48 | 16.08 | 6.84 | -24.82 | 68.3 |

## Outcomes by Net GEX sign and percentile

| Net GEX sign | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| Negative GEX | 33 | 7 | 21.2% | $-1,264 | $-38 |
| Positive GEX | 35 | 22 | 62.9% | $3,937 | $112 |

| Net GEX percentile | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-25 | 14 | 1 | 7.1% | $-1,376 | $-98 |
| 25-50 | 20 | 7 | 35.0% | $266 | $13 |
| 50-75 | 17 | 10 | 58.8% | $1,864 | $110 |
| 75-100 | 17 | 11 | 64.7% | $1,919 | $113 |

## Outcomes by VIX bucket

| VIX bucket | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-15 | 1 | 0 | 0.0% | $-180 | $-180 |
| 15-18 | 38 | 18 | 47.4% | $1,560 | $41 |
| 18-20 | 29 | 11 | 37.9% | $1,293 | $45 |

## Loss review

There are 39 losing trades. The worst 10 are shown below.

| Date | P/L | HMM regime | Net GEX sign | Net GEX pct | VIX | SPX open→close | Body breached |
| --- | ---:| --- | --- | ---:| ---:| --- | --- |
| 2026-05-01 | $-228 | Positive Weakening | Positive GEX | 98.6 | 16.81 | 7252.17 → 7230.12 |  |
| 2026-01-22 | $-227 | Positive Weakening | Positive GEX | 82.2 | 15.5 | 6927.58 → 6913.35 |  |
| 2026-04-13 | $-213 | Positive Weakening | Positive GEX | 69.9 | 19.65 | 6845.39 → 6886.24 |  |
| 2026-02-06 | $-198 | Negative Trending | Positive GEX | 59.6 | 17.94 | 6915.08 → 6932.30 |  |
| 2026-06-15 | $-198 | Positive Weakening | Positive GEX | 80.8 | 16.14 | 7568.83 → 7554.29 |  |
| 2026-07-07 | $-195 | Negative Trending | Negative GEX | 41.8 | 15.61 | 7518.49 → 7503.83 |  |
| 2026-06-16 | $-188 | Negative Trending | Negative GEX | 30.1 | 15.86 | 7529.58 → 7511.35 |  |
| 2026-06-01 | $-183 | Positive Stable | Positive GEX | 88.4 | 15.83 | 7611.30 → 7599.96 |  |
| 2026-01-02 | $-180 | Negative Volatile | Negative GEX | 9.6 | 14.86 | 6837.30 → 6858.47 |  |
| 2026-02-10 | $-170 | Positive Weakening | Positive GEX | 52.1 | 17.67 | 6956.84 → 6941.81 |  |

## Market-context analysis

- **Median absolute daily SPX move (entry → close):** 0.14%
- **Largest absolute daily move:** 0.90%
- **Median overnight gap:** 0.08%

## Recommended operating rules

| # | Rule | Rationale |
| --- | --- | --- |
| 1 | **Trade only when Net GEX sign = Positive GEX** | Positive GEX produced $3,937 on 35 trades vs $-1,264 on 33 trades for Negative GEX. |
| 2 | **Prefer VIX in the 15-18 range at entry** | The 15-18 bucket produced $1,560 on 38 trades, the best VIX bucket in this sample. |
| 3 | **Avoid the Negative Volatile HMM regime** | It produced $-906 on 19 trades, the worst performance in this sample. |
| 4 | **Skip when underlying price sits inside the butterfly body at entry with low VIX** | High pinning risk and limited reward. |
| 5 | **Cap daily/account risk** | Low win-rate strategies require conservative sizing to survive streaks. |
| 6 | **Treat cross-bot overlap days as one risk unit** | Overlapping entries are not independent observations. |

## Recommended configuration tests

1. Add a live Net GEX sign filter so the bot skips entries when `net_gex_sign` is Negative GEX.
2. Add a VIX 15-18 gate at the scheduled entry time.
3. Test the adjacent VIX buckets around 15-18 to see if the edge is concentrated in a narrower range.
4. Test dynamic position sizing based on the distance from underlying price to the short strike.
5. Backtest widening the wings when VIX is high.
6. Collect more trades under each HMM regime before trusting small-sample regime results.

## Limitations

- Sample size is 68 trades; subgroup analyses have smaller counts.
- HMM labels were decoded with full-session hindsight; live regime assignment may differ.
- Configuration export shows the current scanner version; older trades may have used different settings.
- 44 trades overlapped with another bot, reducing independence.
- Market-context measures depend on `spx_ohlc_5min` availability; some dates may be missing.
- Position-log underlying prices may reflect snapshots rather than continuous market prices.

## Bottom line

Bocca Jack is marginally profitable (+$2,673) under current rules, but the edge is thin and the risk profile is skewed. The strongest, simplest improvement is to require **Net GEX sign = Positive GEX and prefer VIX in the 15-18 range** at entry before taking a signal. Apply that gate before increasing size or expanding the strategy.
