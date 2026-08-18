# Flat Fly Bot Analysis Report

Generated: 2026-08-03T10:31:00
Position log: `bots/flat fly/positions.csv`
Enriched TSV: `bots/flat fly/flat_fly_hmm_enriched_retrained.tsv`

## Executive Summary

- **Trades analyzed:** 93 (all expired/closed iron butterflies, Jan–Jul 2026)
- **HMM / Net GEX / VIX coverage:** 100%
- **Cross-bot overlap flags:** 6 trades shared strikes/entry time with ORB bots
- **Total P/L:** $1,101
- **Overall win rate:** 17.2% (16 wins / 77 losses)
- **Average winner:** $507 | **Average loser:** $-91
- **Largest winner:** $839 | **Largest loser:** $-195

Flat Fly is a zero-commission short-iron-butterfly strategy entered at 10:00 ET. It is highly asymmetric: most trades lose the full risk, while a minority of winners are large multiples of risk. Net P/L is positive because a few outsized winners (e.g. +$709 to +$839) outweigh many small losses.

## Performance by HMM Regime at Entry (retrained model)

| HMM Regime | Trades | Total P/L | Avg P/L | Win Rate | Med gex_total_pct | Med gex_above_pct | Med gex_above_call_pct | Med dominance | Med kcs | Med total_put_gex |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Negative Trending | 89 | $1,328 | $15 | 18.0% | 51.0 | 51.4 | 64.3 | 10.11 | 4.93 | -12.0897 |
| Negative Volatile | 1 | $-70 | $-70 | 0.0% | 100.0 | 57.0 | 79.9 | 12.88 | 4.98 | -20.6238 |
| Positive Stable | 3 | $-157 | $-52 | 0.0% | 33.1 | 52.7 | 75.0 | 22.57 | 12.01 | -8.7352 |

### Interpretation

- **Negative Trending** dominates the sample (96% of trades) and contains all of the profit. Within this regime the trade relies on a breakout away from the body of the butterfly, so the strategy profits when SPX drifts directionally despite dealers being close to flat/turning negative gamma.
- **Positive Stable** and **Positive Volatile** regimes produced losses in the tiny samples observed, but the sample is too small to be conclusive.

## Performance by Direct Net GEX Sign at Entry

| Net GEX Sign | Trades | Total P/L | Avg P/L | Win Rate |
| --- | --- | --- | --- | --- |
| Negative GEX | 36 | $2,788 | $77 | 27.8% |
| Positive GEX | 57 | $-1,687 | $-30 | 10.5% |

The strategy is strongly conditioned on the sign of Net GEX: **Negative GEX** entries (dealers short gamma / directional drift risk) produced +$2,788, while **Positive GEX** entries (dealers long gamma / pinning) produced -$1,687. This is the single most important market gate.

## Performance by VIX Bucket at Entry

| VIX Bucket | Trades | Total P/L | Avg P/L | Win Rate |
| --- | --- | --- | --- | --- |
| 0-15 | 2 | $-97 | $-48 | 0.0% |
| 15-18 | 43 | $-438 | $-10 | 11.6% |
| 18-20 | 27 | $1,187 | $44 | 25.9% |
| 20-22 | 9 | $113 | $13 | 11.1% |
| >=22 | 12 | $336 | $28 | 25.0% |

VIX shows a non-monotonic pattern. The 18–20 bucket is the most profitable, while the 15–18 bucket is the worst. Very low VIX (<15) is also unprofitable in this small sample. This suggests the strategy needs enough volatility to move out of the butterfly body, but not so much that the wings become expensive.

## GEX Profile Feature Observations

The retrained TSV adds the 3-figure GEX profile (`gex_total_pct / gex_above_pct A / gex_above_call_pct C`) and the five raw HMM features. For the most profitable bucket (Negative GEX, Negative Trending), the median profile tends to show lower `gex_total_pct` and a more balanced split between calls and puts (i.e. dealers are not strongly positioned on one wing). High `gex_above_call_pct` combined with Positive GEX often coincides with losses, because SPX is pinned near the call-heavy strikes.

## Cross-Bot Overlap

6 trades (about 6.5%) had same-day, same-strike overlap with ORB-15 or ORB-30.5-Kirk within 10 minutes of entry. These are not independent observations and any pooled statistic should treat them as clusters rather than separate trades.

## Recommendations

1. **Hard Net GEX gate:** Only enter when Net GEX is negative (net_gex_sign = "Negative GEX"). In this sample that filter alone turns a losing strategy into a strongly positive one.
2. **Avoid low VIX:** Skip entries when VIX is below 18, especially in the 15–18 range, until more data confirms profitability there.
3. **HMM regime gate:** The strategy already almost always occurs in Negative Trending, but explicitly skipping Positive Stable/Positive Weakening is prudent given the small negative samples.
4. **GEX profile refinement:** Prefer entries where `gex_total_pct` is not in the top quartile and `gex_above_call_pct` is not extreme (>85%); these conditions suggest pinning risk is elevated.
5. **Overlap de-duplication:** When Flat Fly and ORB bots share strikes on the same day, treat the combined position as one risk unit.
6. **Position sizing:** The hit ratio is low (~17% overall) and the payoff is skewed. Kelly/fractional Kelly sizing based on historical win rate and average win/loss should be used rather than fixed contract counts.

## Appendix: Files Produced

- `bots/flat fly/flat_fly_hmm_enriched.csv` — enriched CSV from `analyze_bot_hmm.py`
- `bots/flat fly/flat_fly_hmm_enriched_retrained.tsv` — final TSV with retrained HMM labels and GEX profile features
- `bots/flat fly/flat_fly_hmm_report.txt` — full console output from `analyze_bot_hmm.py`