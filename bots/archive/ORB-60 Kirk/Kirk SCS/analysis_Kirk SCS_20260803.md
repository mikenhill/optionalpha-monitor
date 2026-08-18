# Kirk SCS Bot Analysis Report

**Report date:** 2026-08-03  
**Bot folder:** `bots\ORB-60 Kirk\Kirk SCS`  
**Position log:** `bots\ORB-60 Kirk\Kirk SCS\positions - backtest.csv`  
**Enriched TSV:** `bots\ORB-60 Kirk\Kirk SCS\orb_60_kirk_kirk_scs_hmm_enriched_retrained.tsv`  
**HMM console report:** `orb_60_kirk_kirk_scs_hmm_report.txt`  
**Configuration export:** `n/a`  

## Executive decision

This report supersedes any previous `analysis_Kirk SCS_*.md` found in `bots\ORB-60 Kirk\Kirk SCS`.

The Kirk SCS bot is a Shortcallspread strategy with 45 closed trades. Overall P/L is $-246 with a 84.4% win rate.

**Decision:** Continue as a conditional strategy. Net GEX sign is the strongest differentiator in this sample (Negative GEX: $-280 on 27 trades; Positive GEX: $34 on 18 trades). Apply the recommended operating gates before deploying or increasing size.

## Data and method

- **Trades analyzed:** 45 closed trades.
- **Date range:** 2026-01-07 to 2026-07-29.
- **Coverage:** HMM, Net GEX, and VIX matched at or before entry for every trade unless flagged otherwise.
- **Snapshot rule:** latest same-day GEX snapshot at or before the recorded entry time.
- **HMM model version:** `hmm-v3-tod-20260803T164126Z`.
- **Cross-bot overlap:** 10 trades share date/time/strike proximity with another bot folder.
- **Market context:** SPX daily move and overnight gap computed from `spx_ohlc_5min` in `gex.db`; short/long strikes parsed from the `description` column.

## Current bot/scanner configuration

| Setting | Value |
| --- | --- |
| Bot name | Kirk SCS |
| Scanner |  |
| Symbol |  |
| Strategy / type |  |

## Overall performance

| Metric | Value |
| --- | --- |
| Total trades | 45 |
| Wins / Losses | 38 / 7 |
| Win rate | 84.4% |
| Total P/L | $-246 |
| Average P/L per trade | $-5 |
| Average winner | $174 |
| Average loser | $-980 |
| Largest winner | $425 |
| Largest loser | $-1,329 |
| Profit factor | 0.96 |

## Outcomes by HMM regime

| HMM regime | Trades | Wins | Win rate | Total P/L | Avg P/L | Med dominance | Med kcs | Med total_put_gex | Med gex_total_pct |
| --- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:|
| Negative Volatile | 9 | 9 | 100.0% | $1,620 | $180 | 11.7 | 6.37 | -25.07 | 71.7 |
| Negative Trending | 25 | 21 | 84.0% | $-368 | $-15 | 7.51 | 4.44 | -13.33 | 25.5 |
| Positive Weakening | 11 | 8 | 72.7% | $-1,498 | $-136 | 13.51 | 6.09 | -11.37 | 80.7 |

## Outcomes by Net GEX sign and percentile

| Net GEX sign | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| Negative GEX | 27 | 23 | 85.2% | $-280 | $-10 |
| Positive GEX | 18 | 15 | 83.3% | $34 | $2 |

| Net GEX percentile | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-25 | 18 | 16 | 88.9% | $914 | $51 |
| 25-50 | 10 | 8 | 80.0% | $-906 | $-91 |
| 50-75 | 10 | 8 | 80.0% | $-2 | $0 |
| 75-100 | 7 | 6 | 85.7% | $-252 | $-36 |

## Outcomes by VIX bucket

| VIX bucket | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 15-18 | 18 | 16 | 88.9% | $299 | $17 |
| 18-20 | 11 | 9 | 81.8% | $1,108 | $101 |
| 20-22 | 4 | 2 | 50.0% | $-2,263 | $-566 |
| >=22 | 12 | 11 | 91.7% | $610 | $51 |

## Loss review

There are 7 losing trades. The worst 7 are shown below.

| Date | P/L | HMM regime | Net GEX sign | Net GEX pct | VIX | SPX open→close | Body breached |
| --- | ---:| --- | --- | ---:| ---:| --- | --- |
| 2026-07-10 | $-1329 | Positive Weakening | Positive GEX | 100.0 | 15.53 | 7522.53 → 7574.87 |  |
| 2026-04-09 | $-1280 | Positive Weakening | Positive GEX | 74.7 | 21.11 | 6762.60 → 6824.66 |  |
| 2026-06-11 | $-1250 | Negative Trending | Negative GEX | 23.3 | 21.84 | 7275.90 → 7394.30 |  |
| 2026-05-21 | $-1248 | Negative Trending | Negative GEX | 41.4 | 17.48 | 7390.96 → 7445.72 |  |
| 2026-04-07 | $-1098 | Negative Trending | Negative GEX | 33.8 | 26.75 | 0.00 → 6616.85 |  |
| 2026-05-12 | $-433 | Negative Trending | Negative GEX | 19.9 | 18.75 | 7363.40 → 7400.96 |  |
| 2026-04-27 | $-221 | Positive Weakening | Positive GEX | 70.3 | 18.77 | 0.00 → 7173.91 |  |

## Market-context analysis

- **Median absolute daily SPX move (entry → close):** 0.28%
- **Largest absolute daily move:** 1.63%
- **Median overnight gap:** -0.28%

## Recommended operating rules

| # | Rule | Rationale |
| --- | --- | --- |
| 1 | **Trade only when Net GEX sign = Negative GEX** | Negative GEX produced $-280 on 27 trades vs $34 on 18 trades for Positive GEX. |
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

- Sample size is 45 trades; subgroup analyses have smaller counts.
- HMM labels were decoded with full-session hindsight; live regime assignment may differ.
- Configuration export shows the current scanner version; older trades may have used different settings.
- 10 trades overlapped with another bot, reducing independence.
- Market-context measures depend on `spx_ohlc_5min` availability; some dates may be missing.
- Position-log underlying prices may reflect snapshots rather than continuous market prices.

## Bottom line

Kirk SCS is marginally profitable (+$-246) under current rules, but the edge is thin and the risk profile is skewed. The strongest, simplest improvement is to require **Negative Net GEX and VIX ≥ 18** at entry before taking a signal. Apply that gate before increasing size or expanding the strategy.
