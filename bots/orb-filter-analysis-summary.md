# ORB Bot Filter Analysis Summary

## 1. ORB-60 Put Spread (Short Put Spread — Bullish)
**Baseline: 59 trades, P/L = +$411, WR = 81.4%**

| Filter | Trades | P/L | Win Rate |
|---|---|---|---|
| **Baseline (no filter)** | 59 | +$411 | 81.4% |
| Skip Negative Volatile | 57 | +$528 | 82.5% |
| Only Positive GEX | 45 | +$530 | 84.4% |
| GEX pct ≥ 50 | 44 | +$625 | 86.4% |
| Skip Neg Vol + Neg GEX | 46 | +$558 | 84.8% |
| Only Pos HMM + Pos GEX | 18 | +$265 | 94.4% |
| Skip Neg Trending + Neg GEX (col) | 48 | +$441 | 83.3% |

**Best filter:** `GEX pct ≥ 50` → +$625 (vs +$411 baseline), removes 15 trades, boosts WR to 86.4%

---

## 2. ORB-60 Call Spread (Short Call Spread — Bearish)
**Baseline: 43 trades, P/L = -$848, WR = 72.1%**

| Filter | Trades | P/L | Win Rate |
|---|---|---|---|
| **Baseline (no filter)** | 43 | -$848 | 72.1% |
| VIX < 18 | 17 | +$35 | 82.4% |
| Skip Pos Weakening + VIX≥22 | 22 | +$70 | 86.4% |
| Skip Pos Weak + VIX≥22 + NegVol | 16 | -$31 | 81.2% |
| Skip Pos Weakening | 31 | -$433 | 74.2% |
| Skip Neg Volatile | 33 | -$731 | 69.7% |

**Best filter:** `Skip Pos Weakening + VIX≥22` → +$70 (vs -$848 baseline), keeps 22 trades, WR 86.4%

---

## 3. Kirk SPS (Short Put Spread)
**Baseline: 12 trades, P/L = -$2,068, WR = 66.7%**

| Filter | Trades | P/L | Win Rate |
|---|---|---|---|
| **Baseline (no filter)** | 12 | -$2,068 | 66.7% |
| Skip Pos Weakening | 11 | -$743 | 72.7% |
| Skip Neg Trending + Neg GEX (col) | 8 | -$725 | 75.0% |
| Only Positive GEX | 7 | -$868 | 71.4% |
| GEX pct ≥ 50 | 7 | -$868 | 71.4% |
| VIX ≥ 18 | 10 | -$895 | 70.0% |

**Best filter:** `Skip Neg Trending + Neg GEX (col)` → -$725 (vs -$2,068 baseline), removes 4 trades, WR 75.0%. Still negative — this bot struggles across all filters.

---

## 4. Kirk SCS (Short Call Spread)
**Baseline: 45 trades, P/L = -$246, WR = 84.4%**

| Filter | Trades | P/L | Win Rate |
|---|---|---|---|
| **Baseline (no filter)** | 45 | -$246 | 84.4% |
| Skip Pos Weakening | 33 | +$1,337 | 87.9% |
| Only Neg Trending (any GEX) | 26 | +$1,682 | 88.5% |
| Skip Pos Weak + Neg Vol | 26 | +$1,682 | 88.5% |
| Only Neg Trending + Neg GEX | 16 | +$989 | 87.5% |
| Skip Pos Weakening + VIX≥22 | 22 | +$832 | 86.4% |
| VIX < 18 | 18 | +$299 | 88.9% |
| VIX 15-18 + Pos GEX | 10 | +$628 | 90.0% |

**Best filter:** `Only Neg Trending (any GEX)` / `Skip Pos Weak + Neg Vol` → +$1,682 (vs -$246 baseline), keeps 26 trades, WR 88.5%

---

## Cross-Bot Summary

| Bot | Baseline P/L | Best Filter | Filtered P/L | Δ |
|---|---|---|---|---|
| ORB-60 Put | +$411 | GEX pct ≥ 50 | +$625 | +$214 |
| ORB-60 Call | -$848 | Skip Pos Weak + VIX≥22 | +$70 | +$918 |
| Kirk SPS | -$2,068 | Skip Neg Trend + Neg GEX | -$725 | +$1,343 |
| Kirk SCS | -$246 | Only Neg Trending | +$1,682 | +$1,928 |

---

## Google Sheets Replication

In your enriched TSV, use `FILTER()` or `QUERY()` with the column conditions. For example:

- `GEX pct ≥ 50`: `=QUERY(A1:Z60, "SELECT * WHERE net_gex_pct >= 50")`
- `Skip Pos Weakening`: `=QUERY(A1:Z60, "SELECT * WHERE hmm_label != 'Positive Weakening'")`
- `Only Neg Trending`: `=QUERY(A1:Z60, "SELECT * WHERE hmm_label = 'Negative Trending'")`

Then sum the `P/L` column of the filtered results.
