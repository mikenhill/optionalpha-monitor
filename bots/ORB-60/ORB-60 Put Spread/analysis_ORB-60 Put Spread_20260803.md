# ORB-60 Put Spread Bot Analysis Report

**Report date:** 2026-08-03  
**Bot folder:** `bots\ORB-60\ORB-60 Put Spread`  
**Position log:** `bots\ORB-60\ORB-60 Put Spread\positions - backtest.csv`  
**Enriched TSV:** `bots\ORB-60\ORB-60 Put Spread\orb_60_orb_60_put_spread_hmm_enriched_retrained.tsv`  
**HMM console report:** `orb_60_orb_60_put_spread_hmm_report.txt`  
**Configuration export:** `n/a`  

## Executive decision

This report supersedes any previous `analysis_ORB-60 Put Spread_*.md` found in `bots\ORB-60\ORB-60 Put Spread`.

The ORB-60 Put Spread bot is a Shortputspread strategy with 48 closed trades. Overall P/L is $1,632 with a 100.0% win rate.

**Decision:** Continue as a conditional strategy. Net GEX sign is the strongest differentiator in this sample (Negative GEX: $381 on 10 trades; Positive GEX: $1,251 on 38 trades). Apply the recommended operating gates before deploying or increasing size.

## Data and method

- **Trades analyzed:** 48 closed trades.
- **Date range:** 2026-01-05 to 2026-07-28.
- **Coverage:** HMM, Net GEX, and VIX matched at or before entry for every trade unless flagged otherwise.
- **Snapshot rule:** latest same-day GEX snapshot at or before the recorded entry time.
- **HMM model version:** `hmm-v3-tod-20260803T164126Z`.
- **Cross-bot overlap:** 6 trades share date/time/strike proximity with another bot folder.
- **Market context:** SPX daily move and overnight gap computed from `spx_ohlc_5min` in `gex.db`; short/long strikes parsed from the `description` column.

## Current bot/scanner configuration

| Setting | Value |
| --- | --- |
| Bot name | ORB-60 Put Spread |
| Scanner |  |
| Symbol |  |
| Strategy / type |  |

## Overall performance

| Metric | Value |
| --- | --- |
| Total trades | 48 |
| Wins / Losses | 48 / 0 |
| Win rate | 100.0% |
| Total P/L | $1,632 |
| Average P/L per trade | $34 |
| Average winner | $34 |
| Average loser | $0 |
| Largest winner | $60 |
| Largest loser | $0 |
| Profit factor | inf |

## Outcomes by HMM regime

| HMM regime | Trades | Wins | Win rate | Total P/L | Avg P/L | Med dominance | Med kcs | Med total_put_gex | Med gex_total_pct |
| --- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:|
| Negative Trending | 23 | 23 | 100.0% | $761 | $33 | 9.02 | 5.17 | -11.44 | 49.7 |
| Positive Weakening | 15 | 15 | 100.0% | $524 | $35 | 11.82 | 6.38 | -7.91 | 77.9 |
| Negative Volatile | 5 | 5 | 100.0% | $207 | $41 | 10.16 | 5.73 | -21.95 | 77.2 |
| Positive Stable | 5 | 5 | 100.0% | $140 | $28 | 22.63 | 8.46 | -8.76 | 86.9 |

## Outcomes by Net GEX sign and percentile

| Net GEX sign | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| Negative GEX | 10 | 10 | 100.0% | $381 | $38 |
| Positive GEX | 38 | 38 | 100.0% | $1,251 | $33 |

| Net GEX percentile | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-25 | 4 | 4 | 100.0% | $147 | $37 |
| 25-50 | 6 | 6 | 100.0% | $209 | $35 |
| 50-75 | 16 | 16 | 100.0% | $564 | $35 |
| 75-100 | 22 | 22 | 100.0% | $712 | $32 |

## Outcomes by VIX bucket

| VIX bucket | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-15 | 1 | 1 | 100.0% | $41 | $41 |
| 15-18 | 24 | 24 | 100.0% | $721 | $30 |
| 18-20 | 16 | 16 | 100.0% | $578 | $36 |
| 20-22 | 2 | 2 | 100.0% | $74 | $37 |
| >=22 | 5 | 5 | 100.0% | $218 | $44 |

## Loss review

There are 0 losing trades. The worst 0 are shown below.

| Date | P/L | HMM regime | Net GEX sign | Net GEX pct | VIX | SPX open→close | Body breached |
| --- | ---:| --- | --- | ---:| ---:| --- | --- |

## Market-context analysis

- **Median absolute daily SPX move (entry → close):** 0.09%
- **Largest absolute daily move:** 0.36%
- **Median overnight gap:** 0.39%

## Recommended operating rules

| # | Rule | Rationale |
| --- | --- | --- |
| 1 | **Trade only when Net GEX sign = Negative GEX** | Negative GEX produced $381 on 10 trades vs $1,251 on 38 trades for Positive GEX. |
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

- Sample size is 48 trades; subgroup analyses have smaller counts.
- HMM labels were decoded with full-session hindsight; live regime assignment may differ.
- Configuration export shows the current scanner version; older trades may have used different settings.
- 6 trades overlapped with another bot, reducing independence.
- Market-context measures depend on `spx_ohlc_5min` availability; some dates may be missing.
- Position-log underlying prices may reflect snapshots rather than continuous market prices.

## Bottom line

ORB-60 Put Spread is marginally profitable (+$1,632) under current rules, but the edge is thin and the risk profile is skewed. The strongest, simplest improvement is to require **Negative Net GEX and VIX ≥ 18** at entry before taking a signal. Apply that gate before increasing size or expanding the strategy.
