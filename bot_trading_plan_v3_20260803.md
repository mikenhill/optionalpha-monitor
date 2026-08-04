# Bot Trading Plan v3 — 2026-08-03

**HMM model:** `hmm-v3-tod-20260803T164126Z`  
**Enriched files:** `*_hmm_enriched_retrained_v3.tsv` and `analysis_*_v3_20260803.md` in each bot folder.

---

## 1. Bocca Jack — Iron Condor

Baseline: 67 trades, +$2,823, 43.3% win rate.

**If:**
- **HMM** is `Positive Weakening` or `Positive Stable`, and
- **Net GEX sign** is `Positive GEX`, and
- **Net GEX percentile** is ≥ 50, and
- **VIX** is 15–20

**Then:** Take the signal.

**Avoid:** `Negative Volatile` regime and `Negative GEX` entries. Do **not** use `Excluded-dates.txt` or `Excluded-dates-v3.txt` as the primary gate — the conditional rule above is the live, generalisable filter.

Evidence:
- v3 conditional rule applied: **27 trades, 63.0% win, +$3,021**, avg +$112/trade
- Positive Weakening: 21 trades, 61.9% win, +$1,972
- Positive Stable: 8 trades, 75.0% win, +$1,548
- Positive GEX: 34 trades, 64.7% win, +$4,087 vs Negative GEX -$1,264
- Net GEX pct 50–75: +$2,019; 75–100: +$1,914
- VIX 15–18: +$1,710; 18–20: +$1,293

Trade-off: the v1 date-exclusion list produced a higher backtest P/L (34 trades, +$4,087), but it is sample-dependent. The v3 conditional rule is preferred for live use because it is structural and not tied to specific historical dates.

---

## 2. flat fly — Iron Butterfly

Baseline: 93 trades, +$1,101, 17.2% win rate.

**If:**
- **HMM** is `Negative Volatile` or `Negative Trending`, and
- **Net GEX sign** is `Negative GEX`, and
- **Net GEX percentile** is < 50, and
- **VIX** is ≥ 18

**Then:** Take the signal.

**Avoid:** `Positive Weakening` and `Positive Stable` regimes, `Positive GEX`, and VIX < 18. Also respect `excluded-dates.txt` in `bots/flat fly/`.

Evidence:
- Negative Volatile: 10 trades, 30.0% win, +$1,224
- Negative GEX: 36 trades, 27.8% win, +$2,788 vs Positive GEX -$1,687
- Net GEX pct 0–25: +$2,142
- VIX 18–20: +$1,187; ≥22: +$336
- Combined `Negative GEX AND VIX ≥ 18` (Gemini summary): 25 trades, 32% win, +$2,691

---

## 3. Gex scalper — Iron Butterfly

Baseline: 75 trades, +$2,538, 54.7% win rate.

**If:**
- **HMM** is `Positive Weakening`, `Positive Stable`, or `Negative Trending` (avoid `Negative Volatile`), and
- **Net GEX sign** is `Positive GEX`, and
- **Net GEX percentile** is ≥ 75, and
- **VIX** is 15–22

**Then:** Take the signal.

**Avoid:** `Negative Volatile` at all costs. Also respect `excluded-dates.txt` in `bots/Gex scalper/`.

Evidence:
- Positive Weakening: 28 trades, 64.3% win, +$2,786
- Positive Stable: 11 trades, 54.5% win, +$604
- Negative Volatile: 19 trades, 42.1% win, -$1,466
- Positive GEX: 40 trades, 60.0% win, +$2,736 vs Negative GEX -$198
- Net GEX pct 75–100: 22 trades, 72.7% win, +$3,916
- VIX 15–18: +$1,192; 20–22: +$1,175

---

## Cross-bot notes

- All three bots now share a 48-column retrained TSV with the same headers (`*_hmm_enriched_retrained_v3.tsv`).
- HMM labels were assigned with full-session hindsight; live labels may differ from the historical snapshot used here.
- Overlapping trades across bots are common, especially in the Bocca family — treat same-day/shared-strike clusters as one risk unit.
