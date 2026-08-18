# Gex scalper Bot Analysis Report

**Report date:** 2026-08-03  
**Bot folder:** `bots\Gex scalper`  
**Position log:** `bots\Gex scalper\positions - backtest.csv`  
**Enriched TSV:** `bots\Gex scalper\gex_scalper_hmm_enriched_retrained_v3.tsv`  
**HMM console report:** `gex_scalper_hmm_report.txt`  
**Configuration export:** `bots\Gex scalper\Entry_Scanner_v1 (1).csv`  

## Executive decision

This report supersedes any previous `analysis_Gex scalper_*.md` found in `bots\Gex scalper`.

The Gex scalper bot is an Iron Butterfly strategy with 75 closed trades. Overall P/L is $2,538 with a 54.7% win rate.

**Decision:** Continue as a conditional strategy. Net GEX sign is the strongest differentiator in this sample (Negative GEX: $-198 on 35 trades; Positive GEX: $2,736 on 40 trades). Positive GEX is the stronger condition. Apply the recommended operating gates before deploying or increasing size.

## Data and method

- **Trades analyzed:** 75 closed trades.
- **Date range:** 2026-01-02 to 2026-07-27.
- **Coverage:** HMM, Net GEX, and VIX matched at or before entry for every trade unless flagged otherwise.
- **Snapshot rule:** latest same-day GEX snapshot at or before the recorded entry time.
- **HMM model version:** `hmm-v3-tod-20260803T164126Z`.
- **Cross-bot overlap:** 0 trades share date/time/strike proximity with another bot folder.
- **Market context:** SPX daily move and overnight gap computed from `spx_ohlc_5min` in `gex.db`; short/long strikes parsed from the `description` column.

## Current bot/scanner configuration

| Setting | Value |
| --- | --- |
| Bot name | Gex scalper |
| Scanner | Entry Scanner |
| Symbol | SPX |
| Position Size | 1 contract |
| Entry price | 100% of bid/ask |
| Expiration | exactly 1 market day |

## Overall performance

| Metric | Value |
| --- | --- |
| Total trades | 75 |
| Wins / Losses | 41 / 34 |
| Win rate | 54.7% |
| Total P/L | $2,538 |
| Average P/L per trade | $34 |
| Average winner | $270 |
| Average loser | $-250 |
| Largest winner | $575 |
| Largest loser | $-639 |
| Profit factor | 1.30 |

## Outcomes by HMM regime

| HMM regime | Trades | Wins | Win rate | Total P/L | Avg P/L | Med dominance | Med kcs | Med total_put_gex | Med gex_total_pct |
| --- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:|
| Positive Weakening | 28 | 18 | 64.3% | $2,786 | $100 | 15.21 | 7.99 | -7.46 | 65.5 |
| Negative Trending | 17 | 9 | 52.9% | $614 | $36 | 11.44 | 6.3 | -16.19 | 17.9 |
| Positive Stable | 11 | 6 | 54.5% | $604 | $55 | 25.55 | 14.22 | -9.09 | 82.8 |
| Negative Volatile | 19 | 8 | 42.1% | $-1,466 | $-77 | 13.11 | 6.84 | -24.82 | 58.6 |

## Outcomes by Net GEX sign and percentile

| Net GEX sign | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| Negative GEX | 35 | 17 | 48.6% | $-198 | $-6 |
| Positive GEX | 40 | 24 | 60.0% | $2,736 | $68 |

| Net GEX percentile | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-25 | 17 | 10 | 58.8% | $351 | $21 |
| 25-50 | 19 | 7 | 36.8% | $-771 | $-41 |
| 50-75 | 18 | 8 | 44.4% | $-1,388 | $-77 |
| 75-100 | 21 | 16 | 76.2% | $4,346 | $207 |

## Outcomes by VIX bucket

| VIX bucket | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| 0-15 | 2 | 1 | 50.0% | $-208 | $-104 |
| 15-18 | 39 | 22 | 56.4% | $1,192 | $31 |
| 18-20 | 19 | 10 | 52.6% | $319 | $17 |
| 20-22 | 11 | 7 | 63.6% | $1,175 | $107 |
| >=22 | 4 | 1 | 25.0% | $60 | $15 |

## Loss review

There are 34 losing trades. The worst 10 are shown below.

| Date | P/L | HMM regime | Net GEX sign | Net GEX pct | VIX | SPX open→close | Body breached |
| --- | ---:| --- | --- | ---:| ---:| --- | --- |
| 2026-01-16 | $-639 | Negative Volatile | Positive GEX | 53.4 | 15.5 | 6954.11 → 6843.14 |  |
| 2026-07-22 | $-618 | Positive Weakening | Positive GEX | 63.7 | 16.8 | 7516.10 → 7419.86 |  |
| 2026-04-13 | $-588 | Positive Weakening | Positive GEX | 69.9 | 19.61 | 6848.97 → 6907.82 |  |
| 2026-01-02 | $-555 | Negative Volatile | Negative GEX | 9.6 | 14.81 | 6835.93 → 6901.52 |  |
| 2026-01-21 | $-540 | Negative Trending | Negative GEX | 26.0 | 18.78 | 6828.73 → 6924.49 |  |
| 2026-01-14 | $-536 | Negative Volatile | Negative GEX | 3.4 | 17.51 | 6900.49 → 6970.09 |  |
| 2026-06-04 | $-510 | Negative Volatile | Positive GEX | 58.9 | 15.4 | 7585.69 → 7540.13 |  |
| 2026-06-22 | $-495 | Positive Stable | Negative GEX | 39.0 | 17.23 | 7475.81 → 7361.53 |  |
| 2026-07-07 | $-445 | Negative Trending | Negative GEX | 41.8 | 15.66 | 7515.87 → 7463.61 |  |
| 2026-04-30 | $-430 | Positive Weakening | Positive GEX | 74.7 | 17.37 | 7181.24 → 7240.03 |  |

## Market-context analysis

- **Median absolute daily SPX move (entry → close):** 0.40%
- **Largest absolute daily move:** 100.00%
- **Median overnight gap:** 0.06%

## Recommended operating rules

| # | Rule | Rationale |
| --- | --- | --- |
| 1 | **Trade only when Net GEX sign = Positive GEX** | Positive GEX produced $2,736 on 40 trades vs $-198 on 35 trades for Negative GEX. |
| 2 | **Prefer VIX in the 15-18 range at entry** | The 15-18 bucket produced $1,192 on 39 trades, the best VIX bucket in this sample. |
| 3 | **Avoid the Negative Volatile HMM regime** | It produced $-1,466 on 19 trades, the worst performance in this sample. |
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

- Sample size is 75 trades; subgroup analyses have smaller counts.
- HMM labels were decoded with full-session hindsight; live regime assignment may differ.
- Configuration export shows the current scanner version; older trades may have used different settings.
- 0 trades overlapped with another bot, reducing independence.
- Market-context measures depend on `spx_ohlc_5min` availability; some dates may be missing.
- Position-log underlying prices may reflect snapshots rather than continuous market prices.

## Bottom line

Gex scalper is marginally profitable (+$2,538) under current rules, but the edge is thin and the risk profile is skewed. The strongest, simplest improvement is to require **Net GEX sign = Positive GEX and prefer VIX in the 15-18 range** at entry before taking a signal. Apply that gate before increasing size or expanding the strategy.
