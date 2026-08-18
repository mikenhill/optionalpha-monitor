# Bot Filter Analysis Summary

> Last updated: 2026-07-31

---

# Part A: ORB-60 / Kirk Bots

## 1. ORB-60 Put Spread (Short Put Spread — Bullish)
**Baseline: 59 trades, P/L = +$411, WR = 81.4%**

### By HMM Regime

| Regime | Trades | P/L | Win Rate |
|---|---|---|---|
| Negative Trending | 38 | +$235 | 76.3% |
| Negative Volatile | 2 | -$117 | 50.0% |
| Positive Stable | 1 | +$30 | 100.0% |
| Positive Weakening | 18 | +$263 | 94.4% |

### By GEX Sign

| Sign | Trades | P/L | Win Rate |
|---|---|---|---|
| Positive GEX | 45 | +$530 | 84.4% |
| Negative GEX | 14 | -$119 | 71.4% |

### By GEX Percentile Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| 0-25 | 6 | -$175 | 66.7% |
| 25-50 | 9 | -$39 | 66.7% |
| 50-75 | 19 | +$393 | 84.2% |
| 75-100 | 25 | +$232 | 88.0% |

### By VIX Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| <15 | 1 | +$41 | 100.0% |
| 15-18 | 30 | +$19 | 80.0% |
| 18-22 | 21 | +$334 | 85.7% |
| >=22 | 7 | +$17 | 71.4% |

### Filter Simulations

| Filter | Trades | P/L | Win Rate |
|---|---|---|---|
| **Baseline (no filter)** | 59 | +$411 | 81.4% |
| Skip Negative Volatile | 57 | +$528 | 82.5% |
| Skip Pos Weakening | 41 | +$148 | 75.6% |
| Skip Neg Trending | 21 | +$176 | 90.5% |
| Only Positive GEX | 45 | +$530 | 84.4% |
| Only Negative GEX | 14 | -$119 | 71.4% |
| VIX < 18 | 31 | +$60 | 80.6% |
| VIX < 22 | 52 | +$394 | 82.7% |
| VIX >= 18 | 28 | +$351 | 82.1% |
| GEX pct >= 50 | 44 | +$625 | 86.4% |
| GEX pct >= 25 | 53 | +$586 | 83.0% |
| Skip Neg Vol + Neg GEX | 46 | +$558 | 84.8% |
| Skip Pos Weakening + VIX>=22 | 34 | +$131 | 76.5% |
| Only Neg Trending + Neg GEX | 11 | -$30 | 72.7% |
| Only Pos HMM + Pos GEX | 18 | +$265 | 94.4% |
| VIX 15-18 + Pos GEX | 27 | +$81 | 81.5% |
| VIX >= 15 + Pos GEX | 44 | +$489 | 84.1% |
| Skip Pos Weak + Neg Vol | 39 | +$265 | 76.9% |
| Skip Pos Weak + VIX>=22 + NegVol | 34 | +$131 | 76.5% |
| Only Neg Trending (any GEX) | 38 | +$235 | 76.3% |
| Skip Neg Trending + Neg GEX (col) | 48 | +$441 | 83.3% |
| Skip Neg Volatile (col) | 57 | +$528 | 82.5% |

**Best filter:** `GEX pct >= 50` → +$625 (vs +$411 baseline), removes 15 trades, boosts WR to 86.4%

---

## 2. ORB-60 Call Spread (Short Call Spread — Bearish)
**Baseline: 43 trades, P/L = -$848, WR = 72.1%**

### By HMM Regime

| Regime | Trades | P/L | Win Rate |
|---|---|---|---|
| Negative Trending | 21 | -$316 | 71.4% |
| Negative Volatile | 10 | -$117 | 80.0% |
| Positive Weakening | 12 | -$415 | 66.7% |

### By GEX Sign

| Sign | Trades | P/L | Win Rate |
|---|---|---|---|
| Negative GEX | 30 | -$347 | 76.7% |
| Positive GEX | 13 | -$501 | 61.5% |

### By GEX Percentile Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| 0-25 | 17 | -$468 | 70.6% |
| 25-50 | 14 | +$201 | 85.7% |
| 50-75 | 9 | -$235 | 66.7% |
| 75-100 | 3 | -$346 | 33.3% |

### By VIX Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| 15-18 | 17 | +$35 | 82.4% |
| 18-22 | 16 | -$415 | 75.0% |
| >=22 | 10 | -$468 | 50.0% |

### Filter Simulations

| Filter | Trades | P/L | Win Rate |
|---|---|---|---|
| **Baseline (no filter)** | 43 | -$848 | 72.1% |
| Skip Negative Volatile | 33 | -$731 | 69.7% |
| Skip Pos Weakening | 31 | -$433 | 74.2% |
| Skip Neg Trending | 22 | -$532 | 72.7% |
| Only Positive GEX | 13 | -$501 | 61.5% |
| Only Negative GEX | 30 | -$347 | 76.7% |
| VIX < 18 | 17 | +$35 | 82.4% |
| VIX < 22 | 33 | -$380 | 78.8% |
| VIX >= 18 | 26 | -$883 | 65.4% |
| GEX pct >= 50 | 12 | -$581 | 58.3% |
| GEX pct >= 25 | 26 | -$380 | 73.1% |
| Skip Neg Vol + Neg GEX | 18 | -$533 | 66.7% |
| Skip Pos Weakening + VIX>=22 | 22 | +$70 | 86.4% |
| Only Neg Trending + Neg GEX | 15 | -$198 | 73.3% |
| Only Pos HMM + Pos GEX | 7 | -$383 | 57.1% |
| VIX 15-18 + Pos GEX | 7 | -$101 | 71.4% |
| VIX >= 15 + Pos GEX | 13 | -$501 | 61.5% |
| Skip Pos Weak + Neg Vol | 21 | -$316 | 71.4% |
| Skip Pos Weak + VIX>=22 + NegVol | 16 | -$31 | 81.2% |
| Only Neg Trending (any GEX) | 21 | -$316 | 71.4% |
| Skip Neg Trending + Neg GEX (col) | 28 | -$650 | 71.4% |
| Skip Neg Volatile (col) | 33 | -$731 | 69.7% |

**Best filter:** `Skip Pos Weakening + VIX>=22` → +$70 (vs -$848 baseline), keeps 22 trades, WR 86.4%

---

## 3. Kirk SPS (Short Put Spread)
**Baseline: 12 trades, P/L = -$2,068, WR = 66.7%**

### By HMM Regime

| Regime | Trades | P/L | Win Rate |
|---|---|---|---|
| Negative Trending | 10 | -$886 | 70.0% |
| Negative Volatile | 1 | +$143 | 100.0% |
| Positive Weakening | 1 | -$1,325 | 0.0% |

### By GEX Sign

| Sign | Trades | P/L | Win Rate |
|---|---|---|---|
| Negative GEX | 5 | -$1,200 | 60.0% |
| Positive GEX | 7 | -$868 | 71.4% |

### By GEX Percentile Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| 0-25 | 3 | -$952 | 66.7% |
| 25-50 | 2 | -$248 | 50.0% |
| 50-75 | 5 | +$262 | 80.0% |
| 75-100 | 2 | -$1,130 | 50.0% |

### By VIX Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| 15-18 | 2 | -$1,173 | 50.0% |
| 18-22 | 5 | -$1,828 | 40.0% |
| >=22 | 5 | +$933 | 100.0% |

### Filter Simulations

| Filter | Trades | P/L | Win Rate |
|---|---|---|---|
| **Baseline (no filter)** | 12 | -$2,068 | 66.7% |
| Skip Negative Volatile | 11 | -$2,211 | 63.6% |
| Skip Pos Weakening | 11 | -$743 | 72.7% |
| Skip Neg Trending | 2 | -$1,182 | 50.0% |
| Only Positive GEX | 7 | -$868 | 71.4% |
| Only Negative GEX | 5 | -$1,200 | 60.0% |
| VIX < 18 | 2 | -$1,173 | 50.0% |
| VIX < 22 | 7 | -$3,001 | 42.9% |
| VIX >= 18 | 10 | -$895 | 70.0% |
| GEX pct >= 50 | 7 | -$868 | 71.4% |
| GEX pct >= 25 | 9 | -$1,116 | 66.7% |
| Skip Neg Vol + Neg GEX | 7 | -$868 | 71.4% |
| Skip Pos Weakening + VIX>=22 | 6 | -$1,676 | 50.0% |
| Only Neg Trending + Neg GEX | 4 | -$1,343 | 50.0% |
| Only Pos HMM + Pos GEX | 1 | -$1,325 | 0.0% |
| VIX 15-18 + Pos GEX | 2 | -$1,173 | 50.0% |
| VIX >= 15 + Pos GEX | 7 | -$868 | 71.4% |
| Skip Pos Weak + Neg Vol | 10 | -$886 | 70.0% |
| Skip Pos Weak + VIX>=22 + NegVol | 6 | -$1,676 | 50.0% |
| Only Neg Trending (any GEX) | 10 | -$886 | 70.0% |
| Skip Neg Trending + Neg GEX (col) | 8 | -$725 | 75.0% |
| Skip Neg Volatile (col) | 11 | -$2,211 | 63.6% |

**Best filter:** `Skip Neg Trending + Neg GEX (col)` → -$725 (vs -$2,068 baseline), removes 4 trades, WR 75.0%. Still negative — this bot struggles across all filters.

---

## 4. Kirk SCS (Short Call Spread)
**Baseline: 45 trades, P/L = -$246, WR = 84.4%**

### By HMM Regime

| Regime | Trades | P/L | Win Rate |
|---|---|---|---|
| Negative Trending | 26 | +$1,682 | 88.5% |
| Negative Volatile | 7 | -$345 | 85.7% |
| Positive Weakening | 12 | -$1,583 | 75.0% |

### By GEX Sign

| Sign | Trades | P/L | Win Rate |
|---|---|---|---|
| Negative GEX | 27 | -$280 | 85.2% |
| Positive GEX | 18 | +$34 | 83.3% |

### By GEX Percentile Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| 0-25 | 18 | +$914 | 88.9% |
| 25-50 | 10 | -$906 | 80.0% |
| 50-75 | 10 | -$2 | 80.0% |
| 75-100 | 7 | -$252 | 85.7% |

### By VIX Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| 15-18 | 18 | +$299 | 88.9% |
| 18-22 | 15 | -$1,155 | 73.3% |
| >=22 | 12 | +$610 | 91.7% |

### Filter Simulations

| Filter | Trades | P/L | Win Rate |
|---|---|---|---|
| **Baseline (no filter)** | 45 | -$246 | 84.4% |
| Skip Negative Volatile | 38 | +$99 | 84.2% |
| Skip Pos Weakening | 33 | +$1,337 | 87.9% |
| Skip Neg Trending | 19 | -$1,928 | 78.9% |
| Only Positive GEX | 18 | +$34 | 83.3% |
| Only Negative GEX | 27 | -$280 | 85.2% |
| VIX < 18 | 18 | +$299 | 88.9% |
| VIX < 22 | 33 | -$856 | 81.8% |
| VIX >= 18 | 27 | -$545 | 81.5% |
| GEX pct >= 50 | 17 | -$254 | 82.4% |
| GEX pct >= 25 | 27 | -$1,160 | 81.5% |
| Skip Neg Vol + Neg GEX | 22 | -$890 | 81.8% |
| Skip Pos Weakening + VIX>=22 | 22 | +$832 | 86.4% |
| Only Neg Trending + Neg GEX | 16 | +$989 | 87.5% |
| Only Pos HMM + Pos GEX | 8 | -$659 | 75.0% |
| VIX 15-18 + Pos GEX | 10 | +$628 | 90.0% |
| VIX >= 15 + Pos GEX | 18 | +$34 | 83.3% |
| Skip Pos Weak + Neg Vol | 26 | +$1,682 | 88.5% |
| Skip Pos Weak + VIX>=22 + NegVol | 19 | +$477 | 84.2% |
| Only Neg Trending (any GEX) | 26 | +$1,682 | 88.5% |
| Skip Neg Trending + Neg GEX (col) | 29 | -$1,235 | 82.8% |
| Skip Neg Volatile (col) | 38 | +$99 | 84.2% |

**Best filter:** `Only Neg Trending (any GEX)` / `Skip Pos Weak + Neg Vol` → +$1,682 (vs -$246 baseline), keeps 26 trades, WR 88.5%

---

## ORB / Kirk Cross-Bot Summary

| Bot | Baseline P/L | Best Filter | Filtered P/L | Δ |
|---|---|---|---|---|
| ORB-60 Put | +$411 | GEX pct >= 50 | +$625 | +$214 |
| ORB-60 Call | -$848 | Skip Pos Weak + VIX>=22 | +$70 | +$918 |
| Kirk SPS | -$2,068 | Skip Neg Trend + Neg GEX | -$725 | +$1,343 |
| Kirk SCS | -$246 | Only Neg Trending | +$1,682 | +$1,928 |

---

# Part B: Bocca Bots

## 5. Bocca (Iron Condor)
**Baseline: 22 trades, P/L = +$527**

### By HMM Regime

| Regime | Trades | P/L | Win Rate |
|---|---|---|---|
| Positive Stable | 10 | +$491 | 70.0% |
| Positive Weakening | 9 | -$111 | 55.6% |
| Negative Volatile | 3 | +$147 | 66.7% |

### By GEX Sign

| Sign | Trades | P/L | Win Rate |
|---|---|---|---|
| Positive GEX | 14 | +$547 | 71.4% |
| Negative GEX | 8 | -$20 | 50.0% |

### By GEX Percentile Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| 0-25 | 1 | -$180 | 0.0% |
| 25-50 | 7 | +$160 | 57.1% |
| 50-75 | 5 | +$453 | 80.0% |
| 75-100 | 9 | +$94 | 66.7% |

### By VIX Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| <15 | 1 | -$180 | 0.0% |
| 15-18 | 21 | +$707 | 66.7% |

### Filter Simulations

| Filter | Trades | P/L |
|---|---|---|
| **Baseline (no filter)** | 22 | +$527 |
| Skip Negative Volatile | 19 | +$380 |
| Skip Neg Trending + Neg GEX | 22 | +$527 |
| Skip VIX >= 22 | 22 | +$527 |
| VIX >= 15 + Positive GEX | 14 | +$547 |

**Best filter:** `VIX >= 15 + Positive GEX` → +$547 (vs +$527 baseline), removes 8 trades, WR 71.4%

---

## 6. Bocca Gap (Iron Condor)
**Baseline: 50 trades, P/L = +$1,059**

### By HMM Regime

| Regime | Trades | P/L | Win Rate |
|---|---|---|---|
| Positive Weakening | 21 | +$1,052 | 71.4% |
| Positive Stable | 21 | +$602 | 61.9% |
| Negative Volatile | 7 | -$470 | 14.3% |
| Negative Trending | 1 | -$125 | 0.0% |

### By GEX Sign

| Sign | Trades | P/L | Win Rate |
|---|---|---|---|
| Positive GEX | 35 | +$1,884 | 74.3% |
| Negative GEX | 15 | -$825 | 20.0% |

### By GEX Percentile Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| 0-25 | 6 | -$385 | 16.7% |
| 25-50 | 10 | -$280 | 30.0% |
| 50-75 | 15 | +$1,510 | 86.7% |
| 75-100 | 19 | +$214 | 63.2% |

### By VIX Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| <15 | 1 | -$180 | 0.0% |
| 15-18 | 26 | +$765 | 65.4% |
| 18-22 | 21 | +$489 | 52.4% |
| >=22 | 2 | -$15 | 50.0% |

### Filter Simulations

| Filter | Trades | P/L |
|---|---|---|
| **Baseline (no filter)** | 50 | +$1,059 |
| Skip Negative Volatile | 43 | +$1,529 |
| Skip Neg Trending + Neg GEX | 49 | +$1,184 |
| Skip VIX >= 22 | 48 | +$1,074 |
| VIX >= 15 + Positive GEX | 35 | +$1,884 |

**Best filter:** `VIX >= 15 + Positive GEX` → +$1,884 (vs +$1,059 baseline), removes 15 trades, WR 74.3%

---

## 7. Bocca Jack (Iron Condor)
**Baseline: 67 trades, P/L = +$2,823**

### By HMM Regime

| Regime | Trades | P/L | Win Rate |
|---|---|---|---|
| Positive Stable | 22 | +$1,920 | 54.5% |
| Positive Weakening | 26 | +$1,722 | 50.0% |
| Negative Volatile | 16 | -$884 | 18.8% |
| Negative Trending | 3 | +$65 | 33.3% |

### By GEX Sign

| Sign | Trades | P/L | Win Rate |
|---|---|---|---|
| Positive GEX | 34 | +$4,087 | 64.7% |
| Negative GEX | 33 | -$1,264 | 21.2% |

### By GEX Percentile Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| 0-25 | 14 | -$1,376 | 7.1% |
| 25-50 | 20 | +$266 | 35.0% |
| 50-75 | 16 | +$2,019 | 62.5% |
| 75-100 | 17 | +$1,914 | 64.7% |

### By VIX Bucket

| Bucket | Trades | P/L | Win Rate |
|---|---|---|---|
| <15 | 1 | -$180 | 0.0% |
| 15-18 | 37 | +$1,710 | 48.6% |
| 18-22 | 29 | +$1,293 | 37.9% |

### Filter Simulations

| Filter | Trades | P/L |
|---|---|---|
| **Baseline (no filter)** | 67 | +$2,823 |
| Skip Negative Volatile | 51 | +$3,707 |
| Skip Neg Trending + Neg GEX | 65 | +$3,108 |
| Skip VIX >= 22 | 67 | +$2,823 |
| VIX >= 15 + Positive GEX | 34 | +$4,087 |

**Best filter:** `VIX >= 15 + Positive GEX` → +$4,087 (vs +$2,823 baseline), removes 33 trades, WR 64.7%

---

## Bocca Cross-Bot Summary

| Bot | Baseline P/L | Best Filter | Filtered P/L | Δ |
|---|---|---|---|---|
| Bocca | +$527 | VIX >= 15 + Pos GEX | +$547 | +$20 |
| Bocca Gap | +$1,059 | VIX >= 15 + Pos GEX | +$1,884 | +$825 |
| Bocca Jack | +$2,823 | VIX >= 15 + Pos GEX | +$4,087 | +$1,264 |

**Key takeaway:** `VIX >= 15 + Positive GEX` is the strongest filter across all three Bocca variants — it roughly doubles P&L by cutting Negative GEX trades (which have very low win rates, 14-21%). `Skip Negative Volatile` is also effective, especially for Bocca Jack and Bocca Gap.

---

# Part C: All-Bot Grand Summary

| Bot | Type | Trades | Baseline P/L | Best Filter | Filtered P/L | Δ |
|---|---|---|---|---|---|---|
| ORB-60 Put | Short Put Spread | 59 | +$411 | GEX pct >= 50 | +$625 | +$214 |
| ORB-60 Call | Short Call Spread | 43 | -$848 | Skip Pos Weak + VIX>=22 | +$70 | +$918 |
| Kirk SPS | Short Put Spread | 12 | -$2,068 | Skip Neg Trend + Neg GEX | -$725 | +$1,343 |
| Kirk SCS | Short Call Spread | 45 | -$246 | Only Neg Trending | +$1,682 | +$1,928 |
| Bocca | Iron Condor | 22 | +$527 | VIX >= 15 + Pos GEX | +$547 | +$20 |
| Bocca Gap | Iron Condor | 50 | +$1,059 | VIX >= 15 + Pos GEX | +$1,884 | +$825 |
| Bocca Jack | Iron Condor | 67 | +$2,823 | VIX >= 15 + Pos GEX | +$4,087 | +$1,264 |

---

# Enriched TSV File Locations

| Bot | TSV Path |
|---|---|
| ORB-60 Put | `bots/ORB-60/ORB-60 Put Spread/positions - backtest_hmm_enriched.tsv` |
| ORB-60 Call | `bots/ORB-60/ORB-60 Call Spread/positions - backtest_hmm_enriched.tsv` |
| Kirk SPS | `bots/ORB-60 Kirk/Kirk SPS/positions - backtest_hmm_enriched.tsv` |
| Kirk SCS | `bots/ORB-60 Kirk/Kirk SCS/positions - backtest_hmm_enriched.tsv` |
| Bocca | `bots/Bocca/positions - backtest_hmm_enriched.tsv` |
| Bocca Gap | `bots/Bocca gap/positions - backtest_hmm_enriched.tsv` |
| Bocca Jack | `bots/Bocca Jack/positions - backtest_hmm_enriched.tsv` |

---

# Google Sheets Replication

In your enriched TSV, use `FILTER()` or `QUERY()` with the column conditions. For example:

- `GEX pct >= 50`: `=QUERY(A1:Z60, "SELECT * WHERE net_gex_pct >= 50")`
- `Skip Pos Weakening`: `=QUERY(A1:Z60, "SELECT * WHERE hmm_label != 'Positive Weakening'")`
- `Only Neg Trending`: `=QUERY(A1:Z60, "SELECT * WHERE hmm_label = 'Negative Trending'")`
- `VIX >= 15 + Pos GEX`: `=QUERY(A1:Z60, "SELECT * WHERE vix >= 15 AND net_gex_sign = 'Positive GEX'")`
- `Skip Neg Volatile`: `=QUERY(A1:Z60, "SELECT * WHERE hmm_label != 'Negative Volatile'")`
- `Skip Neg Trending + Neg GEX`: `=QUERY(A1:Z60, "SELECT * WHERE NOT (hmm_label = 'Negative Trending' AND net_gex_sign = 'Negative GEX')")`

Then sum the `P/L` column of the filtered results.
