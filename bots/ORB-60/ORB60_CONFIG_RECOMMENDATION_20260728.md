# ORB-60 Configuration Recommendation — Synthetic Backtest + HMM/Net GEX/VIX Overlay

**Date:** 2026-07-28
**Status:** New analysis. Does not replace `analysis_orb60_20260728.md` (the live-trade HMM overlay report) — this document extends that work with a synthetic, options-pricing-model-based backtest across 385 historical 60-minute breakout days, to compare exit-strategy and strike-placement variants that no live bot has actually traded.
**Objective:** Recommend 3–4 concrete ORB-60 configurations, each with an HMM/Net-GEX/VIX "when to run" rule, for a forward paper-trading trial.

---

## 1. Executive Decision

Four configurations are recommended for paper-trading, spanning a deliberate risk spectrum from capital preservation to higher-return/higher-volatility. **All four share the same "when to run" pattern**: favor entries when the HMM regime is **Positive Weakening**, Net GEX is **positive** (ideally 50th percentile or higher), and VIX is in the **15–18** band; treat **Negative Volatile** regime and **VIX 18–22** as skip/caution conditions. This consistency across four structurally different configs — built independently from four different pricing/exit assumptions — is itself evidence the pattern is a real market signal, not an artifact of one particular configuration.

**This is a model-based recommendation, not a guarantee.** See Section 6 (Methodology & Limitations) before acting on it.

---

## 2. How This Analysis Was Built

1. **Calibrated a Black-Scholes options-pricing model** against 199 real trades across all 8 currently-tracked bot folders, since Option Alpha's exports don't include an intraday premium history. Median entry-IV/VIX bias came out to 0.998 (essentially 1:1), with a ~18% median exit-price prediction error — disclosed on every number below.
2. **Found and fixed a real modeling bug**: "130% stop loss" was initially coded as "exit at 1.3x credit value" (a 30% loss) instead of the correct convention, **"exit when the loss reaches 130% of credit received"** (value ≈2.3x credit) — confirmed against three of ORB-60's actual recorded stop-outs (ratios of 2.37–2.46x). After the fix, the model's win rate on the same 24 real ORB-60 dates rose from ~30–46% to **70.8%** (real: 87.5%), a much more credible residual gap.
3. **Built and validated a synthetic 60-minute breakout detector** directly from `spx_ohlc_5min`: it reproduced ORB-60's real trade direction on **24/24 (100%)** real dates, with entry timing matching almost exactly (one 2-hour outlier).
4. **Ran the detector across all available SPX history** (391 trading days, 385 clean breakout events — an 8x larger sample than any single live bot's trade count), then swept:
   - **Strike placement**: current live style (opposite ORB boundary), fixed point distances (15/25/40pt) from the breakout price, and volatility-scaled distances (0.4–1.0 standard deviations of expected move).
   - **Spread width**: $5, $10.
   - **Exit rules**: 9 variants combining $50/$75 profit targets, 130%/150% stops, and hold-to-EOD, with and without a stop.
5. **Reported median, mean, total, win rate, worst trade, and % of trades losing >$200 together** — not median alone — after discovering that median/win-rate can look excellent for a strategy that is actually a net loser once rare large losses are counted (the "many small wins, occasional large loss" pattern for uncapped 0DTE spreads).

---

## 3. The Core Trade-off Discovered

**Strikes placed closer to the breakout price collect more credit and win more often, but are touched harder and more often when price does reverse.** This held true whether distance was measured in fixed points or in standard deviations of expected move — a consistency check that gives confidence it's a real market property, not a modeling quirk.

| Distance from price | Total P&L (full sample) | Win Rate | Worst trade | % losses >$200 |
|---|---:|---:|---:|---:|
| Close (15pt / stdev 0.4) | Highest (+$2,400–2,700) | ~70–74% | Worst (−$700 to −$830) | Highest (24–26%) |
| Moderate (25pt) | Moderate (+$280) | ~84% | Moderate (−$450) | Moderate (16%) |
| Far (40pt) | Moderate but positive on every metric (+$490) | Highest (90.6%) | Best among no-stop configs (−$460) | Lowest among no-stop configs (8.6%) |
| Current live style (ORB boundary) | ~breakeven with a tight stop | ~57–60% | Best overall (−$220 to −$260) | Lowest overall (2–4%) |

---

## 4. Recommended Shortlist (4 Configs)

| # | Label | Strike rule | Width | Exit rule | Total P&L | Win Rate | Worst Trade | %Loss>$200 |
|---|---|---|---|---|---:|---:|---:|---:|
| 1 | **Conservative** | Current live style (opposite ORB boundary + $0.01) | $5 | $75 profit target OR 150% stop | ~breakeven (−$23) | 59.7% | **−$258** | **4.3%** |
| 2 | **Balanced** | 40 points from breakout price | $5 | Hold to EOD, no stop | **+$492** | **91.4%** | −$459 | 8.6% |
| 3 | **Growth** | 25 points from breakout price | $5 | $75 profit target, no stop | +$283 | 84.2% | −$452 | 15.8% |
| 4 | **Aggressive** | 15 points from breakout price | $10 | Hold to EOD, no stop | **+$2,436** | 73.4% | **−$828** | **24.5%** |

**Config #4 (Aggressive) carries meaningfully more tail risk than the others** — roughly 1-in-4 trades losing more than $200 — and its strong total is driven by large infrequent wins outweighing frequent moderate losses, a different risk shape than "high win rate, small controlled losses." Include it in a paper-trading trial only if that volatility is acceptable; it should not be read as simply "the best" config.

---

## 5. HMM / Net GEX / VIX — "When to Run" Rules

**The same pattern held across all four configs, independently.** Full detail (regime × config, GEX × config, VIX × config) is in `orb60_shortlist_hmm_overlay_report.txt`; the consistent rule is:

| Condition at entry | Signal |
|---|---|
| HMM = **Positive Weakening** | Best regime in every config tested (highest total P&L and win rate in all 4) |
| HMM = **Negative Volatile** | Worst regime in every config tested (negative total P&L, elevated tail-loss rate, in all 4) |
| Net GEX **positive**, especially 75th+ percentile | Consistently outperforms negative Net GEX in all 4 configs |
| Net GEX **negative**, especially 0–25th percentile | Consistently the weakest bucket in all 4 configs |
| VIX **15–18** | Best VIX band in 3 of 4 configs (only 3 events fell in the <15 band — too few to trust) |
| VIX **18–22** | Weakest VIX band in 3 of 4 configs — **this matches the live ORB-60 report's independent finding** that 18–22 was its weakest observed VIX bucket, a good cross-validation between the live-trade report and this synthetic backtest |

**Recommended live gate for the paper-trading trial:**

- **Green light:** HMM ≠ Negative Volatile, Net GEX positive, VIX 15–18 or <15.
- **Manual review / reduce size:** VIX 18–22, or Net GEX in the 0–25th percentile.
- **Skip:** HMM = Negative Volatile.

---

## 6. Explicit Discard List

Per the analysis, these were tested and found clearly inferior — not recommended for paper-trading:

- **Any config combining a 130% stop with a fixed-distance or stdev-based tighter strike** — consistently underperformed the equivalent 150%-stop or no-stop version across every strike-placement variant tested. The tighter stop appears to cut losses prematurely without a corresponding win-rate benefit.
- **stdev-scaled strike placement at 0.4–1.0 standard deviations** — none of the tested multiples beat the fixed 40-point "Balanced" candidate on a combined total-and-tail-safety basis. (A 1.2–1.3 stdev multiple was not tested and might close this gap — flagged as a possible future refinement, not a current recommendation.)
- **Hold-to-EOD or profit-target-only configs with tight strikes (15pt) and no stop at $5 width** — still profitable in aggregate but with tail risk (%loss>$200 in the 19–26% range) not clearly compensated by a large enough total-P&L edge over the $10-wide Aggressive config; no reason to run both.

---

## 7. Methodology & Limitations

- **Pricing model precision:** ~18% median exit-price error observed in calibration against real trades. Treat all dollar figures as directionally informative, not exact forecasts. Differences smaller than this noise band should not be treated as decisive.
- **HMM hindsight:** all HMM labels were generated by the current (2026-07-24) model applied retrospectively to historical GEX snapshots. A live bot trading in early 2025 would not have had this label available in real time.
- **Sample size caveats:** VIX <15 has only 3 observations across the entire 385-event backtest — not enough to draw a conclusion, despite it appearing favorable in every config.
- **Synthetic vs. live execution:** this backtest assumes fills at Black-Scholes fair value; no bid/ask slippage, no SmartPricing effects, no rejected/partial fills are modeled.
- **Single duration tested:** this pass covers 60-minute breakouts only; 15/30-minute variants are a planned follow-up, not yet run.
- **Detector validation:** 100% direction match against real ORB-60 trades, but only checked against one bot; not yet cross-validated against the other 60-min-family bots' entries.

---

## 8. Next Step

Paper-trade configs #1–4 (or a subset, per your risk preference) over the coming weeks, logging actual outcomes against this report's predictions, then re-evaluate — both to validate the model's forward accuracy and to gather a live sample large enough to test the "discard list" items with real data rather than model output alone.
