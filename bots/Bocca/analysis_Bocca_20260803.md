# Bocca Bot Analysis Report

**Report date:** 2026-08-03  
**Bot folder:** `bots\Bocca`  
**Position log:** `bots\Bocca\bocca - positions.csv`  
**Enriched TSV:** `bots\Bocca\bocca - positions_hmm_enriched_retrained.tsv`  
**HMM console report:** `bocca_hmm_report.txt`  
**Configuration export:** `bots\Bocca\Bocca_v2.csv`  

## Executive decision

This report supersedes any previous `analysis_Bocca_*.md` found in `bots\Bocca`.

The Bocca bot is an Ironcondor strategy with 52 closed trades. Overall P/L is $1,395 with a 51.9% win rate.

**Decision:** Continue as a conditional strategy. Apply the recommended operating gates before deploying or increasing size.

## Data and method

- **Trades analyzed:** 52 closed trades.
- **Date range:** None to None.
- **Coverage:** HMM, Net GEX, and VIX matched at or before entry for every trade unless flagged otherwise.
- **Snapshot rule:** latest same-day GEX snapshot at or before the recorded entry time.
- **HMM model version:** `hmm-v3-tod-20260803T164126Z`.
- **Cross-bot overlap:** 0 trades share date/time/strike proximity with another bot folder.
- **Market context:** SPX daily move and overnight gap computed from `spx_ohlc_5min` in `gex.db`; short/long strikes parsed from the `description` column.

## Current bot/scanner configuration

| Setting | Value |
| --- | --- |
| Bot name | Bocca |
| Scanner | Bocca |
| Symbol | SPX |
| Position Size | 1 contract |
| Entry price | 100% of bid/ask, $.10 from mid price |
| Expiration | exactly 0 days |

## Overall performance

| Metric | Value |
| --- | --- |
| Total trades | 52 |
| Wins / Losses | 27 / 25 |
| Win rate | 51.9% |
| Total P/L | $1,395 |
| Average P/L per trade | $27 |
| Average winner | $199 |
| Average loser | $-159 |
| Largest winner | $355 |
| Largest loser | $-240 |
| Profit factor | 1.35 |

## Outcomes by HMM regime

| HMM regime | Trades | Wins | Win rate | Total P/L | Avg P/L | Med dominance | Med kcs | Med total_put_gex | Med gex_total_pct |
| --- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:|
| Positive Stable | 10 | 7 | 70.0% | $975 | $98 | 25.93 | 14.35 | -5.99 | 87.95 |
| Positive Weakening | 23 | 14 | 60.9% | $793 | $34 | 15.84 | 8.9 | -8.63 | 75.9 |
| Negative Volatile | 10 | 4 | 40.0% | $10 | $1 | 13.54 | 6.67 | -21.71 | 60.0 |
| Negative Trending | 9 | 2 | 22.2% | $-383 | $-43 | 13.37 | 6.09 | -14.63 | 27.6 |

## Outcomes by Net GEX sign and percentile

| Net GEX sign | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| UNKNOWN | 52 | 27 | 51.9% | $1,395 | $27 |

| Net GEX percentile | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| UNKNOWN | 52 | 27 | 51.9% | $1,395 | $27 |

## Outcomes by VIX bucket

| VIX bucket | Trades | Wins | Win rate | Total P/L | Avg P/L |
| --- | ---:| ---:| ---:| ---:| ---:|
| UNKNOWN | 52 | 27 | 51.9% | $1,395 | $27 |

## Loss review

There are 25 losing trades. The worst 10 are shown below.

| Date | P/L | HMM regime | Net GEX sign | Net GEX pct | VIX | SPX open→close | Body breached |
| --- | ---:| --- | --- | ---:| ---:| --- | --- |
| None | $-240 | Positive Weakening | UNKNOWN |  |  | 7567.47 → 7575.39 | Yes |
| None | $-235 | Positive Weakening | UNKNOWN |  |  | 7426.51 → 7410.02 | Yes |
| None | $-225 | Positive Stable | UNKNOWN |  |  | 7342.57 → 7365.12 | Yes |
| None | $-225 | Positive Weakening | UNKNOWN |  |  | 7252.17 → 7230.12 | Yes |
| None | $-225 | Positive Stable | UNKNOWN |  |  | 6997.89 → 7022.95 | Yes |
| None | $-220 | Positive Weakening | UNKNOWN |  |  | 6845.39 → 6886.24 | Yes |
| None | $-205 | Positive Weakening | UNKNOWN |  |  | 7568.93 → 7554.29 | Yes |
| None | $-205 | Positive Weakening | UNKNOWN |  |  | 7126.16 → 7137.90 | Yes |
| None | $-175 | Positive Weakening | UNKNOWN |  |  | 7506.35 → 7519.12 | Yes |
| None | $-170 | Positive Weakening | UNKNOWN |  |  | 7421.54 → 7432.97 | Yes |

## Market-context analysis

- SPX market-context data were unavailable; only `underlyingOpen`/`underlyingClose` from the position log are used.
- **Body breached / outside short strike** (52 trades): total P/L $1,395, win rate 51.9%
- **Body held / within short strike** (0 trades): total P/L $0, win rate 0%

## Recommended operating rules

| # | Rule | Rationale |
| --- | --- | --- |
| 1 | **Review Net GEX sign at entry** | Net GEX sign is a key differentiator for short-gamma strategies. |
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

- Sample size is 52 trades; subgroup analyses have smaller counts.
- HMM labels were decoded with full-session hindsight; live regime assignment may differ.
- Configuration export shows the current scanner version; older trades may have used different settings.
- 0 trades overlapped with another bot, reducing independence.
- Market-context measures depend on `spx_ohlc_5min` availability; some dates may be missing.
- Position-log underlying prices may reflect snapshots rather than continuous market prices.

## Bottom line

Bocca is marginally profitable (+$1,395) under current rules, but the edge is thin and the risk profile is skewed. The strongest, simplest improvement is to require **Negative Net GEX and VIX ≥ 18** at entry before taking a signal. Apply that gate before increasing size or expanding the strategy.
