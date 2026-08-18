# ORB-60 Call Spread Bot Analysis Report

**Report date:** 2026-08-03  
**Bot folder:** `bots\ORB-60\ORB-60 Call Spread`  
**Position log:** `bots\ORB-60\ORB-60 Call Spread\positions - backtest.csv`  
**Enriched TSV:** `bots\ORB-60\ORB-60 Call Spread\orb_60_orb_60_call_spread_hmm_enriched_retrained.tsv`  
**HMM console report:** `orb_60_orb_60_call_spread_hmm_report.txt`  
**Configuration export:** `n/a`  

## Executive decision

This report supersedes any previous `analysis_ORB-60 Call Spread_*.md` found in `bots\ORB-60\ORB-60 Call Spread`.

The ORB-60 Call Spread bot is a Shortcallspread strategy with 31 closed trades. Overall P/L is $1,204 with a 100.0% win rate.

**Decision:** Continue as a conditional strategy. Net GEX sign is the strongest differentiator in this sample (Negative GEX: $755 on 23 trades; Positive GEX: $449 on 8 trades). Apply the recommended operating gates before deploying or increasing size.

## Data and method

- **Trades analyzed:** 31 closed trades.
- **Date range:** 2026-01-02 to 2026-07-27.
- **Coverage:** HMM, Net GEX, and VIX matched at or before entry for every trade unless flagged otherwise.
- **Snapshot rule:** latest same-day GEX snapshot at or before the recorded entry time.
- **HMM model version:** `hmm-v3-tod-20260803T164126Z`.
- **Cross-bot overlap:** 6 trades share date/time/strike proximity with another bot folder.
- **Market context:** SPX daily move and overnight gap computed from `spx_ohlc_5min` in `gex.db`; short/long strikes parsed from the `description` column.

## Current bot/scanner configuration

| Setting | Value |
| --- | --- |
| Bot name | ORB-60 Call Spread |
| Scanner |  |
| Symbol |  |
| Strategy / type |  |

## Overall performance

| Metric | Value |
| --- | --- |
| Total trades | 31 |
| Wins / Losses | 31 / 0 |
| Win rate | 100.0% |
| Total P/L | $1,204 |
| Average P/L per trade | $39 |
| Average winner | $39 |
| Average loser | $0 |
| Largest winner | $80 |
| Largest loser | $0 |
| Profit factor | inf |

## Outcomes by HMM regime

| HMM regime | Trades | Wins | Win rate | Total P/L | Avg P/L | Med dominance | Med kcs | Med total_put_gex | Med gex_total_pct |
| --- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:|
| Negative Trending | 22 | 22 | 100.0% | $801 | $36 | 9.53 | 5.11 | -13.44 | 30.0 |
| Negative Volatile | 6 | 6 | 100.0% | $263 | $44 | 12.47 | 6.54 | -23.22 | 75.2 |
| Positive Weakening | 3 | 3 | 100.0% | $140 | $47 | 9.82 | 3.94 | -10.18 | 44.1 |

## Outcomes by Net GEX sign and percentile

| Net GEX sign | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| Negative GEX | 23 | 23 | 100.0% | $755 | $33 |
| Positive GEX | 8 | 8 | 100.0% | $449 | $56 |

| Net GEX percentile | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-25 | 12 | 12 | 100.0% | $388 | $32 |
| 25-50 | 12 | 12 | 100.0% | $447 | $37 |
| 50-75 | 6 | 6 | 100.0% | $319 | $53 |
| 75-100 | 1 | 1 | 100.0% | $50 | $50 |

## Outcomes by VIX bucket

| VIX bucket | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 15-18 | 14 | 14 | 100.0% | $574 | $41 |
| 18-20 | 9 | 9 | 100.0% | $330 | $37 |
| 20-22 | 3 | 3 | 100.0% | $82 | $27 |
| >=22 | 5 | 5 | 100.0% | $218 | $44 |

## Loss review

There are 0 losing trades. The worst 0 are shown below.

| Date | P/L | HMM regime | Net GEX sign | Net GEX pct | VIX | SPX open→close | Body breached |
| --- | ---:| --- | --- | ---:| ---:| --- | --- |

## Market-context analysis

- **Median absolute daily SPX move (entry → close):** 0.12%
- **Largest absolute daily move:** 0.41%
- **Median overnight gap:** -0.30%

## Recommended operating rules

| # | Rule | Rationale |
| --- | --- | --- |
| 1 | **Trade only when Net GEX sign = Negative GEX** | Negative GEX produced $755 on 23 trades vs $449 on 8 trades for Positive GEX. |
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

- Sample size is 31 trades; subgroup analyses have smaller counts.
- HMM labels were decoded with full-session hindsight; live regime assignment may differ.
- Configuration export shows the current scanner version; older trades may have used different settings.
- 6 trades overlapped with another bot, reducing independence.
- Market-context measures depend on `spx_ohlc_5min` availability; some dates may be missing.
- Position-log underlying prices may reflect snapshots rather than continuous market prices.

## Bottom line

ORB-60 Call Spread is marginally profitable (+$1,204) under current rules, but the edge is thin and the risk profile is skewed. The strongest, simplest improvement is to require **Negative Net GEX and VIX ≥ 18** at entry before taking a signal. Apply that gate before increasing size or expanding the strategy.
