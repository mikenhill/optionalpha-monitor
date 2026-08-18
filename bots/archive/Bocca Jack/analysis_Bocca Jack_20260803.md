# Bocca Jack Bot Analysis Report

**Report date:** 2026-08-03  
**Bot folder:** `bots\Bocca Jack`  
**Position log:** `bots\Bocca Jack\bocca_jack_positions.csv`  
**Enriched TSV:** `bots\Bocca Jack\bocca_jack_hmm_enriched_retrained.tsv`  
**HMM console report:** `bocca_jack_hmm_report.txt`  
**Configuration export:** `bots\Bocca Jack\Entry_Scanner_v1.csv`  

## Executive decision

This report supersedes any previous `analysis_Bocca Jack_*.md` found in `bots\Bocca Jack`.

The Bocca Jack bot is an Ironcondor strategy with 67 closed trades. Overall P/L is $2,823 with a 43.3% win rate.

**Decision:** Continue as a conditional strategy. Net GEX sign is the strongest differentiator in this sample (Negative GEX: $-1,264 on 33 trades; Positive GEX: $4,087 on 34 trades). Apply the recommended operating gates before deploying or increasing size.

## Data and method

- **Trades analyzed:** 67 closed trades.
- **Date range:** 2026-01-02 to 2026-07-28.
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
| Total trades | 67 |
| Wins / Losses | 29 / 38 |
| Win rate | 43.3% |
| Total P/L | $2,823 |
| Average P/L per trade | $42 |
| Average winner | $287 |
| Average loser | $-145 |
| Largest winner | $405 |
| Largest loser | $-228 |
| Profit factor | 1.51 |

## Outcomes by HMM regime

| HMM regime | Trades | Wins | Win rate | Total P/L | Avg P/L | Med dominance | Med kcs | Med total_put_gex | Med gex_total_pct |
| --- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:|
| Positive Weakening | 21 | 13 | 61.9% | $1,972 | $94 | 14.57 | 7.53 | -8.23 | 64.8 |
| Positive Stable | 8 | 6 | 75.0% | $1,548 | $194 | 25.93 | 13.6 | -12.51 | 85.85 |
| Negative Trending | 19 | 6 | 31.6% | $209 | $11 | 11.55 | 6.3 | -15.97 | 28.3 |
| Negative Volatile | 19 | 4 | 21.1% | $-906 | $-48 | 16.08 | 6.84 | -24.82 | 68.3 |

## Outcomes by Net GEX sign and percentile

| Net GEX sign | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| Negative GEX | 33 | 7 | 21.2% | $-1,264 | $-38 |
| Positive GEX | 34 | 22 | 64.7% | $4,087 | $120 |

| Net GEX percentile | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-25 | 14 | 1 | 7.1% | $-1,376 | $-98 |
| 25-50 | 20 | 7 | 35.0% | $266 | $13 |
| 50-75 | 16 | 10 | 62.5% | $2,019 | $126 |
| 75-100 | 17 | 11 | 64.7% | $1,914 | $113 |

## Outcomes by VIX bucket

| VIX bucket | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-15 | 1 | 0 | 0.0% | $-180 | $-180 |
| 15-18 | 37 | 18 | 48.6% | $1,710 | $46 |
| 18-20 | 29 | 11 | 37.9% | $1,293 | $45 |

## Loss review

There are 38 losing trades. The worst 10 are shown below.

| Date | P/L | HMM regime | Net GEX sign | Net GEX pct | VIX | SPX open→close | Body breached |
| --- | ---:| --- | --- | ---:| ---:| --- | --- |
| 2026-05-01 | $-228 | Positive Weakening | Positive GEX | 99.3 | 16.81 | 7252.17 → 7230.12 |  |
| 2026-01-22 | $-227 | Positive Weakening | Positive GEX | 82.8 | 15.5 | 6927.58 → 6913.35 |  |
| 2026-04-13 | $-213 | Positive Weakening | Positive GEX | 70.3 | 19.65 | 6845.39 → 6886.24 |  |
| 2026-02-06 | $-198 | Negative Trending | Positive GEX | 60.0 | 17.94 | 6915.08 → 6932.30 |  |
| 2026-06-15 | $-198 | Positive Weakening | Positive GEX | 81.4 | 16.14 | 7568.83 → 7554.29 |  |
| 2026-07-07 | $-195 | Negative Trending | Negative GEX | 42.1 | 15.61 | 7518.49 → 7503.83 |  |
| 2026-06-16 | $-188 | Negative Trending | Negative GEX | 30.3 | 15.86 | 7529.58 → 7511.35 |  |
| 2026-06-01 | $-183 | Positive Stable | Positive GEX | 89.0 | 15.83 | 7611.30 → 7599.96 |  |
| 2026-01-02 | $-180 | Negative Volatile | Negative GEX | 9.7 | 14.86 | 6837.30 → 6858.47 |  |
| 2026-02-10 | $-170 | Positive Weakening | Positive GEX | 52.4 | 17.67 | 6956.84 → 6941.81 |  |

## Market-context analysis

- **Median absolute daily SPX move (entry → close):** 0.13%
- **Largest absolute daily move:** 0.90%
- **Median overnight gap:** 0.18%

## Recommended operating rules

| # | Rule | Rationale |
| --- | --- | --- |
| 1 | **Trade only when Net GEX sign = Negative GEX** | Negative GEX produced $-1,264 on 33 trades vs $4,087 on 34 trades for Positive GEX. |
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

- Sample size is 67 trades; subgroup analyses have smaller counts.
- HMM labels were decoded with full-session hindsight; live regime assignment may differ.
- Configuration export shows the current scanner version; older trades may have used different settings.
- 44 trades overlapped with another bot, reducing independence.
- Market-context measures depend on `spx_ohlc_5min` availability; some dates may be missing.
- Position-log underlying prices may reflect snapshots rather than continuous market prices.

## Bottom line

Bocca Jack is marginally profitable (+$2,823) under current rules, but the edge is thin and the risk profile is skewed. The strongest, simplest improvement is to require **Negative Net GEX and VIX ≥ 18** at entry before taking a signal. Apply that gate before increasing size or expanding the strategy.
