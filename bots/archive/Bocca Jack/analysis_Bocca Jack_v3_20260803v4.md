# Bocca Jack Bot Analysis Report

**Report date:** 20260803v4  
**Bot folder:** `bots\Bocca Jack`  
**Position log:** `bots\Bocca Jack\positions - backtest.csv`  
**Enriched TSV:** `bots\Bocca Jack\bocca_jack_hmm_enriched_retrained_v3.tsv`  
**HMM console report:** `bocca_jack_hmm_report.txt`  
**Configuration export:** `bots\Bocca Jack\Entry_Scanner_v1.csv`  

## Executive decision

This report supersedes any previous `analysis_Bocca Jack_*.md` found in `bots\Bocca Jack`.

The Bocca Jack bot is an Ironcondor strategy with 181 closed trades. Overall P/L is $7,015 with a 46.4% win rate.

**Decision:** Continue as a conditional strategy. Net GEX sign is the strongest differentiator in this sample (Negative GEX: $2,257 on 137 trades; Positive GEX: $4,758 on 44 trades). Positive GEX is the stronger condition. Apply the recommended operating gates before deploying or increasing size.

## Data and method

- **Trades analyzed:** 181 closed trades.
- **Date range:** 2025-01-02 to 2026-08-03.
- **Coverage:** HMM, Net GEX, and VIX matched at or before entry for every trade unless flagged otherwise.
- **Snapshot rule:** latest same-day GEX snapshot at or before the recorded entry time.
- **HMM model version:** `hmm-v3-tod-20260805T135938Z`.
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
| Total trades | 181 |
| Wins / Losses | 84 / 97 |
| Win rate | 46.4% |
| Total P/L | $7,015 |
| Average P/L per trade | $39 |
| Average winner | $260 |
| Average loser | $-153 |
| Largest winner | $405 |
| Largest loser | $-238 |
| Profit factor | 1.47 |

## Outcomes by HMM regime

| HMM regime | Trades | Wins | Win rate | Total P/L | Avg P/L | Med dominance | Med kcs | Med total_put_gex | Med gex_total_pct |
| --- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:|
| Positive Weakening | 65 | 33 | 50.8% | $4,399 | $68 | 16.29 | 7.68 | -15.71 | 70.6 |
| Negative Trending | 100 | 48 | 48.0% | $3,717 | $37 | 15.44 | 7.51 | -12.6 | 47.7 |
| Positive Stable | 1 | 0 | 0.0% | $-222 | $-222 | 22.9 | 5.75 | -33.37 | 93.6 |
| Negative Volatile | 15 | 3 | 20.0% | $-879 | $-59 | 11.13 | 6.66 | -16.19 | 32.2 |

## Outcomes by Net GEX sign and percentile

| Net GEX sign | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| Negative GEX | 137 | 57 | 41.6% | $2,257 | $16 |
| Positive GEX | 44 | 27 | 61.4% | $4,758 | $108 |

| Net GEX percentile | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-25 | 38 | 9 | 23.7% | $-1,610 | $-42 |
| 75-100 | 143 | 75 | 52.4% | $8,625 | $60 |

## Outcomes by VIX bucket

| VIX bucket | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-15 | 7 | 4 | 57.1% | $419 | $60 |
| 15-18 | 117 | 57 | 48.7% | $4,776 | $41 |
| 18-20 | 56 | 23 | 41.1% | $1,940 | $35 |
| 20-22 | 1 | 0 | 0.0% | $-120 | $-120 |

## Loss review

There are 97 losing trades. The worst 10 are shown below.

| Date | P/L | HMM regime | Net GEX sign | Net GEX pct | VIX | SPX open→close | Body breached |
| --- | ---:| --- | --- | ---:| ---:| --- | --- |
| 2025-09-29 | $-238 | Negative Trending | Negative GEX | 76.7 | 16.16 | 6651.11 → 6661.21 |  |
| 2025-08-04 | $-234 | Negative Trending | Negative GEX | 76.7 | 17.99 | 6319.01 → 6329.94 |  |
| 2025-08-15 | $-234 | Negative Trending | Negative GEX | 76.7 | 14.85 | 6458.48 → 6449.80 |  |
| 2025-07-15 | $-231 | Negative Trending | Negative GEX | 76.7 | 16.98 | 6261.68 → 6243.76 |  |
| 2026-05-01 | $-228 | Positive Weakening | Positive GEX | 99.0 | 16.81 | 7252.17 → 7230.12 |  |
| 2026-01-22 | $-227 | Positive Weakening | Positive GEX | 92.3 | 15.5 | 6927.58 → 6913.35 |  |
| 2025-08-11 | $-225 | Negative Trending | Negative GEX | 76.7 | 15.84 | 6385.53 → 6373.45 |  |
| 2025-11-03 | $-223 | Negative Trending | Negative GEX | 76.7 | 17.0 | 6862.97 → 6851.97 |  |
| 2025-02-18 | $-222 | Negative Trending | Negative GEX | 76.7 | 15.63 | 6111.04 → 6129.58 |  |
| 2025-08-05 | $-222 | Negative Trending | Negative GEX | 76.7 | 17.46 | 6318.92 → 6299.19 |  |

## Market-context analysis

- **Median absolute daily SPX move (entry → close):** 0.14%
- **Largest absolute daily move:** 1.60%
- **Median overnight gap:** 0.10%

## Recommended operating rules

| # | Rule | Rationale |
| --- | --- | --- |
| 1 | **Trade only when Net GEX sign = Positive GEX** | Positive GEX produced $4,758 on 44 trades vs $2,257 on 137 trades for Negative GEX. |
| 2 | **Prefer VIX in the 15-18 range at entry** | The 15-18 bucket produced $4,776 on 117 trades, the best VIX bucket in this sample. |
| 3 | **Avoid Negative Volatile / Positive Stable HMM regimes** | These produced a combined $-1,101 on 16 trades, the worst-performing regimes in this sample. |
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

- Sample size is 181 trades; subgroup analyses have smaller counts.
- HMM labels were decoded with full-session hindsight; live regime assignment may differ.
- Configuration export shows the current scanner version; older trades may have used different settings.
- 44 trades overlapped with another bot, reducing independence.
- Market-context measures depend on `spx_ohlc_5min` availability; some dates may be missing.
- Position-log underlying prices may reflect snapshots rather than continuous market prices.

## Bottom line

Bocca Jack is marginally profitable (+$7,015) under current rules, but the edge is thin and the risk profile is skewed. The strongest, simplest improvement is to require **Net GEX sign = Positive GEX and prefer VIX in the 15-18 range** at entry before taking a signal. Apply that gate before increasing size or expanding the strategy.
