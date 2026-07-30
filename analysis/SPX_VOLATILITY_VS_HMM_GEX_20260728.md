# SPX Intraday Volatility vs. HMM Regime and Direct Net GEX

**Date:** 2026-07-28
**Data:** every historical RTH `gex_strike_window` snapshot with an HMM label (2,035 snapshots across 141 trading days, 2026-01-02 to 2026-07-27), joined to SPX 5-minute bars. Includes snapshots from both historical syncs and manual "Fetch Live Data" clicks — these are **not distinguishable** in the current database schema (both are stored as `source='gex'`) and are not filtered out in this pass.
**Script:** `analyze_gex_hmm_volatility.py` — full detail in `SPX_VOLATILITY_VS_HMM_GEX_REPORT.txt`.

---

## Executive Summary

Both an **intraday** (snapshot-by-snapshot) and an **interday** (day-by-day) lens tell the same consistent story, and it matches the standard options-market theory of dealer gamma hedging:

> **The more positive Net GEX is (and the more "Positive"-labeled the HMM regime is), the smaller SPX's subsequent movement tends to be. The more negative Net GEX is (and the more "Negative"-labeled the regime), the larger the subsequent movement tends to be.**

This holds whether measured as the move to the very next snapshot, the move to the day's close, or the day's total range — and it persists at least one day forward, consistent with well-documented volatility clustering.

---

## Part 1 — Intraday: does regime/GEX at a moment predict what happens next?

### By HMM regime (average forward move, as % of price)

| HMM regime at snapshot | Move to next snapshot | Move to day's close |
|---|---:|---:|
| Positive Stable | 0.095% | **0.126%** |
| Positive Weakening | 0.104% | 0.247% |
| Negative Volatile | 0.150% | 0.344% |
| Negative Trending | 0.176% | **0.432%** |

Positive Stable readings are associated with roughly **3.4x smaller** subsequent moves to the close than Negative Trending readings.

### By direct Net GEX sign

| Net GEX sign | Move to next snapshot | Move to close |
|---|---:|---:|
| Positive GEX | 0.107% | 0.211% |
| Negative GEX | 0.153% | 0.343% |

### By Net GEX percentile bucket — a clean, monotonic gradient

| Percentile bucket | Move to next snapshot | Move to close |
|---|---:|---:|
| 0–25 (most negative) | 0.163% | **0.388%** |
| 25–50 | 0.149% | 0.299% |
| 50–75 | 0.120% | 0.230% |
| 75–100 (most positive) | 0.087% | **0.186%** |

This is a textbook-clean, strictly monotonic gradient across all four buckets — the strongest single piece of evidence in this report.

### Direct correlation (continuous, not bucketed)

- Net GEX percentile vs. move to close: **r = −0.247**
- Net GEX percentile vs. move to next snapshot: **r = −0.230**

Both are modest-but-real negative correlations (n=2,035 / 1,893) — more positive GEX associates with smaller subsequent moves, consistently.

---

## Part 2 — Interday: does the day's overall regime/GEX character predict its own realized range?

### By the day's MODAL HMM regime (most common label across all that day's snapshots)

| Day's modal regime | Days | Day range % | \|Day return\|% |
|---|---:|---:|---:|
| Negative Volatile | 31 | **1.365%** | 0.548% |
| Negative Trending | 12 | 1.137% | 0.490% |
| Positive Stable | 41 | 0.977% | 0.528% |
| Positive Weakening | 57 | **0.888%** | 0.451% |

### By the day's mean Net GEX sign

| Day's mean Net GEX sign | Days | Day range % | \|Day return\|% |
|---|---:|---:|---:|
| Negative GEX | 67 | **1.262%** | 0.587% |
| Positive GEX | 74 | **0.839%** | 0.418% |

Negative-GEX days have, on average, a **50% larger realized range** than positive-GEX days.

### Intraday Net GEX drift vs. that day's range

Correlation(the change in Net GEX from the day's first to last snapshot, day range %): **r = −0.239**

Days where Net GEX drifted more negative over the session tended to have wider ranges. Note this likely runs in **both directions** — a large move can itself push Net GEX more negative (price sliding through dealer strikes), so this is not pure one-way prediction; treat it as confirming the same relationship, not as an independent new signal.

---

## Persistence check — does yesterday's regime/GEX still matter today?

| Yesterday's modal HMM regime | Today's day range % (mean) |
|---|---:|
| Negative Volatile | **1.259%** |
| Positive Weakening | 1.035% |
| Negative Trending | 1.060% |
| Positive Stable | **0.875%** |

| Yesterday's mean Net GEX sign | Today's day range % (mean) |
|---|---:|
| Negative GEX | **1.204%** |
| Positive GEX | 0.894% |

The relationship weakens somewhat (as expected for a one-day-forward lag) but **does not disappear** — a Negative Volatile or Negative-GEX day is still followed by a meaningfully wider day, on average, than a Positive Stable or Positive-GEX day. This is consistent with normal volatility clustering, not a GEX-specific effect on its own, but it does confirm the regime/GEX reading carries at least short-lived forward information.

---

## Limitations

- **HMM hindsight**: all labels come from the current (2026-07-24) model applied retrospectively to the entire history — this is not what a live bot would have seen in real time on earlier dates.
- **Live-fetch snapshots not excluded**: per instruction, manual "Fetch Live Data" clicks are included alongside historically-synced snapshots; the two cannot currently be distinguished in the schema.
- **Correlational, not causal**: especially for the "intraday GEX drift vs. day range" result, causality plausibly runs in both directions (large moves shift GEX; GEX conditions can also amplify/dampen moves).
- **Modal-regime days are unevenly distributed** (12 to 57 days per regime) — the smallest group (Negative Trending, n=12) should be read with more caution than the others.
- This is a market-structure observation, not a trading rule by itself — it does not specify entry/exit logic, only that regime/GEX carries real information about expected movement.
