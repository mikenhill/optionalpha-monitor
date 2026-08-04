# Kirk SPS Bot Analysis Report

**Report date:** 2026-08-03  
**Bot folder:** `bots\ORB-60 Kirk\Kirk SPS`  
**Position log:** `bots\ORB-60 Kirk\Kirk SPS\positions - backtest.csv`  
**Enriched TSV:** `bots\ORB-60 Kirk\Kirk SPS\orb_60_kirk_kirk_sps_hmm_enriched_retrained.tsv`  
**HMM console report:** `orb_60_kirk_kirk_sps_hmm_report.txt`  
**Configuration export:** `n/a`  

## Executive decision

This report supersedes any previous `analysis_Kirk SPS_*.md` found in `bots\ORB-60 Kirk\Kirk SPS`.

The Kirk SPS bot is a Shortputspread strategy with 12 closed trades. Overall P/L is $-2,068 with a 66.7% win rate.

**Decision:** Continue as a conditional strategy. Net GEX sign is the strongest differentiator in this sample (Negative GEX: $-1,200 on 5 trades; Positive GEX: $-868 on 7 trades). Apply the recommended operating gates before deploying or increasing size.

## Data and method

- **Trades analyzed:** 12 closed trades.
- **Date range:** 2026-03-06 to 2026-06-24.
- **Coverage:** HMM, Net GEX, and VIX matched at or before entry for every trade unless flagged otherwise.
- **Snapshot rule:** latest same-day GEX snapshot at or before the recorded entry time.
- **HMM model version:** `hmm-v3-tod-20260803T164126Z`.
- **Cross-bot overlap:** 3 trades share date/time/strike proximity with another bot folder.
- **Market context:** SPX daily move and overnight gap computed from `spx_ohlc_5min` in `gex.db`; short/long strikes parsed from the `description` column.

## Current bot/scanner configuration

| Setting | Value |
| --- | --- |
| Bot name | Kirk SPS |
| Scanner |  |
| Symbol |  |
| Strategy / type |  |

## Overall performance

| Metric | Value |
| --- | --- |
| Total trades | 12 |
| Wins / Losses | 8 / 4 |
| Win rate | 66.7% |
| Total P/L | $-2,068 |
| Average P/L per trade | $-172 |
| Average winner | $188 |
| Average loser | $-893 |
| Largest winner | $255 |
| Largest loser | $-1,325 |
| Profit factor | 0.42 |

## Outcomes by HMM regime

| HMM regime | Trades | Wins | Win rate | Total P/L | Avg P/L | Med dominance | Med kcs | Med total_put_gex | Med gex_total_pct |
| --- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:|
| Negative Trending | 6 | 4 | 66.7% | $-175 | $-29 | 8.21 | 5.03 | -11.13 | 16.2 |
| Negative Volatile | 3 | 2 | 66.7% | $-943 | $-314 | 11.25 | 5.57 | -22.17 | 64.1 |
| Positive Weakening | 3 | 2 | 66.7% | $-950 | $-317 | 7.49 | 4.75 | -16.06 | 80.7 |

## Outcomes by Net GEX sign and percentile

| Net GEX sign | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| Negative GEX | 5 | 3 | 60.0% | $-1,200 | $-240 |
| Positive GEX | 7 | 5 | 71.4% | $-868 | $-124 |

| Net GEX percentile | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-25 | 3 | 2 | 66.7% | $-952 | $-317 |
| 25-50 | 2 | 1 | 50.0% | $-248 | $-124 |
| 50-75 | 5 | 4 | 80.0% | $262 | $52 |
| 75-100 | 2 | 1 | 50.0% | $-1,130 | $-565 |

## Outcomes by VIX bucket

| VIX bucket | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 15-18 | 2 | 1 | 50.0% | $-1,173 | $-586 |
| 18-20 | 5 | 2 | 40.0% | $-1,828 | $-366 |
| >=22 | 5 | 5 | 100.0% | $933 | $187 |

## Loss review

There are 4 losing trades. The worst 4 are shown below.

| Date | P/L | HMM regime | Net GEX sign | Net GEX pct | VIX | SPX open→close | Body breached |
| --- | ---:| --- | --- | ---:| ---:| --- | --- |
| 2026-05-07 | $-1325 | Positive Weakening | Positive GEX | 92.5 | 17.14 | 7376.44 → 7337.11 |  |
| 2026-06-08 | $-1260 | Negative Volatile | Negative GEX | 13.7 | 18.1 | 7457.90 → 7405.73 |  |
| 2026-06-24 | $-503 | Negative Trending | Negative GEX | 42.5 | 18.5 | 7405.17 → 7358.22 |  |
| 2026-04-23 | $-485 | Negative Trending | Positive GEX | 56.2 | 18.86 | 7137.81 → 7108.40 |  |

## Market-context analysis

- **Median absolute daily SPX move (entry → close):** 0.34%
- **Largest absolute daily move:** 0.70%
- **Median overnight gap:** 0.11%

## Recommended operating rules

| # | Rule | Rationale |
| --- | --- | --- |
| 1 | **Trade only when Net GEX sign = Negative GEX** | Negative GEX produced $-1,200 on 5 trades vs $-868 on 7 trades for Positive GEX. |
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

- Sample size is 12 trades; subgroup analyses have smaller counts.
- HMM labels were decoded with full-session hindsight; live regime assignment may differ.
- Configuration export shows the current scanner version; older trades may have used different settings.
- 3 trades overlapped with another bot, reducing independence.
- Market-context measures depend on `spx_ohlc_5min` availability; some dates may be missing.
- Position-log underlying prices may reflect snapshots rather than continuous market prices.

## Bottom line

Kirk SPS is marginally profitable (+$-2,068) under current rules, but the edge is thin and the risk profile is skewed. The strongest, simplest improvement is to require **Negative Net GEX and VIX ≥ 18** at entry before taking a signal. Apply that gate before increasing size or expanding the strategy.
