# Session Notes

## 2026-08-17 — Lean 6 Portfolio Analysis & Monitoring Tool

### Active Work

Reconcile the Lean 6 six-scanner backtest (Flat Fly $450, Put Hedge $400, Gold Rush removed) against prior projections, statistically validate the scanner set, analyse the sizing frontier with bootstrap drawdown risk, determine the final live configuration and capital requirement, and build a weekly/monthly monitoring tool for live trade tracking.

### Configuration Decided

- **Scanners (6):** Flat Fly, 1:45 Sandwich, Afternoon Paycheck, Gamma Scalper, 0DTE Put Hedge, Gold Bull 1DTE
- **Gold Rush: dropped** (not separable from Gamma Scalper swap on paired bootstrap; justified on capital saved and per-contract decay, not statistics)
- **Flat Fly allocation: $150** (reverted from $450 — see joint sizing below)
- **Put Hedge allocation: $200** (reverted from $400)
- **Capital: $30,000** ($20,469 in TradeStation + $9,500 reserve)
- **Stop: $10,000 drawdown (33.3% of $30k)**
- **Growth plan:** increase Flat Fly and Put Hedge allocations as account grows, in steps, re-checking admitted-trade quality each time

### Joint Sizing Analysis ($150/$200 on $30k)

10,000 month-block bootstrap resamples. All figures net of fees.

| Config | Net P/L | $/mo | Point DD | 95th-pct DD | 99th-pct DD | P(>14%) | P(>stop) |
|---|---|---|---|---|---|---|---|
| $450/$400 on $25k | $248,906 | $5,657 | -$3,665 (14.7%) | $7,227 (28.9%) | $8,902 (35.6%) | 89.1% | — |
| **$150/$200 on $30k** | **$147,169** | **$3,345** | **-$2,577 (10.3%)** | **$3,543 (11.8%)** | **$4,270 (14.2%)** | **1.2%** | **0.00%** |
| $300/$300 on $30k | $196,204 | $4,459 | -$2,970 (11.9%) | $5,074 (16.9%) | $6,317 (21.1%) | 17.5% | 0.0% |

Key result: **$10,000 stop is never touched in 10,000 resamples.** 99th percentile drawdown is $4,270. The stop has more than double the headroom it needs.

Trade-off: giving up $101,737 of P/L ($5,657→$3,345/mo) to move from 89% breach probability to 1.2%.

### Monitoring Tool Built (`pf_monitor.py`)

Separate from GEX tool. No Flask, no database, no shared dependencies beyond `pf_core.py`.

**Inputs per period:**
- `--live`: OA live position log CSV (scanner names auto-mapped: "Flat Fly scanner" → "Flat Fly", etc.)
- `--backtest`: Updated OA backtest (2023→T-3). Optional, defaults to current file.
- `--balance`: TradeStation closing balance
- `--fees`: TradeStation fees/charges for the period
- `--capital-in/out`: If funds added/withdrawn (only when it happens)

**Output:** Markdown report with 6 sections:
1. Status — flags on pre-committed thresholds only
2. Performance Summary — net P/L, win rate, PF, equity, drawdown, stop headroom
3. Per-Scanner Health — live vs backtest on per-trade basis (not totals)
4. Monthly: Live vs Backtest — only months with live trades
5. Equity Curve — last 10 trades with running drawdown
6. Learnings + Recommendations — data-driven, actions only on pre-committed thresholds

**Pre-committed thresholds (in `DEFAULT_CONFIG`):**
- Stop: $10,000 drawdown → cease trading
- Warning: 14% drawdown → monitor closely
- Per-scanner win rate floors and PF floors (from backtest minus margin)
- Min 10 trades before assessing any scanner

**Live scanner name mapping:**
- "Flat Fly scanner" → Flat Fly
- "1:45pm Sandwich scanner" → 1:45 Sandwich
- "Afternoon Paycheck scanner" → Aft Paycheck
- "Gamma Scalper scanner" → Gamma Scalper
- "0DTE Put Hedge scanner" → Put Hedge
- "Gold Bull 1DTE scanner" → Gold Bull

### Analysis Modules Built

| File | Purpose |
|---|---|
| `pf_core.py` | Shared core: loading, fingerprint-based scanner ID, fee modelling, metrics engine |
| `pf_reconcile.py` | Stage 1: reconcile backtest vs projections, parse fees, collisions, admitted trades |
| `pf_significance.py` | Stage 2: bootstrap CIs, paired bootstrap for subset comparison, split-half stability |
| `pf_sizing.py` | Stage 3: sizing frontier with allocation-based trade admission, bootstrap drawdown risk |
| `pf_joint_sizing.py` | One-off: joint Flat Fly $150 + Put Hedge $200 on $30k with comparison configs |
| `pf_monitor.py` | Weekly/monthly live monitoring tool |

### Key Findings (from Stage 1 & 2)

1. **Six-scanner set is robustly the best** — not one of 41 rival subsets beats it on P/L in >5% of 10,000 resamples. Ranks 1st of 42 in both halves independently.
2. **14% drawdown ceiling was never achievable on $25k at any allocation** — even $150 breaches in 52% of resamples. Point estimates flattered the risk.
3. **RoDD is not a valid ranking metric out of sample** (Spearman −0.378, inverted). The conclusion survives because "more scanners earn more" is robust independent of RoDD.
4. **Gold Rush swap not statistically justified** — Gamma Scalper wins in only 38.2% of resamples. Either choice defensible.
5. **Gamma Scalper is the weakest link** — lowest return on risk (11.4%), highest fee drag (9.3%), 13 wide-spread fills. Retained on P/L grounds only; first out if anything is cut.
6. **Admitted-trade quality degrades with allocation** — trades admitted above $150/contract return 38% vs 101% for the original cohort. Future allocation increases must be tested, not assumed linear.
7. **Returns are decaying** — recent 20 months earn 61% per month of the earlier 24 months. Forward expectations should anchor on recent figures.
8. **Gold Bull exit failure confirmed unfixable** — 30 positions could not be closed for lack of valid mid price. Widening exit buffer would not help.
9. **Fees: $5,592 over 44 months** — never previously modelled. Gamma Scalper worst at 9.3% of P/L.

### Files in `bots/Lean 6 - AI Final/`

All analysis outputs and OA exports consolidated into a single folder.

| File | Contents |
|---|---|
| `reconciliation.md` | Stage 1 report: validation, admitted trades, fees, collisions, Gold Bull exit |
| `stage2_findings.md` | Stage 2 report: significance, sizing frontier, decay, Gamma Scalper weakness |
| `stage1_output.txt`, `phase2_output.txt`, `phase3_output.txt` | Raw console output |
| `significance_subsets.csv` | All 42 subsets with paired-bootstrap win rates |
| `significance_splithalf.csv` | Early vs late rankings |
| `significance_bootstrap_chosen.csv` | 10,000 resamples of chosen portfolio |
| `sizing_flatfly_frontier.csv`, `sizing_puthedge_frontier.csv` | Allocation frontiers with breach probabilities |
| `lean6_per_scanner.csv` | Per-scanner metrics including drawdown duration |
| `flatfly_newly_admitted_trades.csv` | 13 trades admitted by resize to $450 |
| `collisions.csv` | All 61 parsed leg conflicts |
| `monitor-test-report.md` | Test output from pf_monitor.py (sample data) |
| `positions - backtest-2023-lean6.csv` | OA backtest export (2023–present) |
| `Summary-scrape-lean6.csv`, `Summary-scrape2-lean6.csv` | OA summary scrape exports |
| `filtered-backtest-lean6.csv` | OA filtered/collision log |
| `*_scanner_v1.csv` | Per-scanner config exports (6 scanners + Gold Rush) |
| `OA - Diary.gdoc` | OA diary |

### Pending Items

1. **Go live with Lean 6** — 6 scanners, Flat Fly $150, Put Hedge $200, $30k account
2. **Run `pf_monitor.py` monthly** for first 3 months, then consider weekly
3. **Remaining analysis phases (4–8)** — robustness suite, bot health, operational, metrics audit, pre-registration — lower priority now that live trading is starting
4. **Update backtest file** — when OA backtest is refreshed (T-3 days), pass as `--backtest` to monitor

### Next Session

- Evaluate first live monitoring report after 1+ months of live trading
- If account grows, test allocation increase in `pf_joint_sizing.py` before raising
- Remaining phases 4–8 if needed

---

## 2026-08-13

### Active Work

Rebuild the HMM profit-driven feature selection notebook around a two-horizon market model, run it against the new `bots/Lean 7` scanners, deploy the winning `net_gex`-only feature set to production, retrain the HMM, re-enrich all 7 Lean scanner position logs, and evaluate the OptionAlpha native GEX filters for bot entry conditions.

### Two-Horizon Model Architecture

Refined the HMM analysis from a single completed-day label to two causal, time-separated outputs:

1. **`day_context_1030`** — a classification fixed at/after 10:30 ET using only data available by then. Answers: *"Is this the type of day this scanner tends to work?"*
2. **`intraday_state`** — the ~30-minute HMM state at or before the scanner's entry time. Answers: *"Should this scanner execute now?"*

Completed-day "rising/flat/falling" labels are no longer used for same-day entry decisions (look-ahead leakage prevention). Scanner decision concept: `scanner_conditions_pass AND day_context_is_allowed AND intraday_state_is_allowed`.

### HMM Feature Set Selection (Profit-Driven)

Ran `gex_hmm_profit_selection.ipynb` against the 9 original scanner cases and then the 7 `bots/Lean 7` scanner cases. Greedy forward selection maximized macro-averaged **regime profit spread** on the chronological test split.

| Scanner set | Winning features | Profit spread | Notes |
|---|---:|---:|---|
| 9 original | `['net_gex', 'dist_to_key']` | 187.55 | Day context + intraday combined adds +55.77 spread |
| Lean 7 | `['net_gex', 'oi_ratio', 'kcs']` | 365.70 | Day context hurts when combined (-222.05 vs intraday-only) |

Both runs agreed that `net_gex` is the single most important feature. Because the second and third features differed between scanner sets (sensitive to which scanners are included, a sign of instability/overfitting risk), and because `net_gex` alone is the most robust and hardest to overfit, the production deployment was simplified to `['net_gex']`.

### Production Deployment

1. **Registered `fset-003-net-gex-only` in `hmm_feature_sets.json`** and marked it `active`. fset-001 and fset-002 remain in the registry but are no longer active and carry superseded/warning notes.
2. **Updated `gex_viewer.py`**:
   - `HMM_FEATURES = ["net_gex"]`
   - `_HMM_SCALE = { "net_gex": 1e9 }`
   - `_HMM_ROW_KEYS = ("net_gex",)`
3. **Retrained the HMM** via the GEX Admin "Train HMM" button (force). Result:
   - Model version: `hmm-v3-tod-20260813T123119Z`
   - 5,638 training samples
   - 4 states: Negative Volatile / Positive Weakening / Positive Stable / Negative Trending
   - 5,632 snapshots backfilled with `hmm_label` (0 unlabeled)

### Re-enrichment of Lean 7 Scanners

Filtered each `positions - backtest.csv` to post-2025-01-01 trades (pre-2025 dates have no GEX snapshots), then ran `enrich_backtest_csv.py` for all 7 `bots/Lean 7` scanners. Generated `*_post2025.csv`, `*_post2025_hmm_enriched.tsv`, and `backtest_enrichment_report.txt` in each scanner directory.

Key findings from post-2025 enriched data:

- **Gamma Scalper** is the only scanner where skipping a regime improves P/L: skipping **Negative Trending** improves P/L from $5,679 to $7,209 (+$1,530). Negative Trending has negative expectancy (-$38/trade, 40% WR, avg loss -$214 vs avg win $226).
- **Flat Fly, 145pm Sandwich, Afternoon Paycheck, Gold Rush, 0DTE Put Hedge, Gold Bull 1DTE** have all regimes profitable; skipping any single regime throws away profit.
- **0DTE Put Hedge** is a true hedge: 4.3% overall WR, but average win is $3,998 vs average loss -$151. All profit comes from 2 trades in Negative Trending.
- **Gold Bull 1DTE** and **Gold Rush** do best in negative-gamma regimes (Negative Volatile / Negative Trending), opposite to Gamma Scalper.
- **Afternoon Paycheck** has the highest consistency: 84.3% WR overall, 90.9% WR in Positive Stable.

### OptionAlpha Native GEX Filters

Evaluated the 5 new GEX filters OptionAlpha exposed for backtests/bots (net gex threshold, max abs gex strike threshold, strike equality check, above/below net gex asymmetry, price position above max abs strike). Decision:

- **Do not add them to the HMM.** They are alternative expressions of the same gamma signal already captured by `net_gex`. Adding correlated GEX features increases overfitting risk without improving regime separation.
- **Use them as bot-specific entry filters instead.** They are hard yes/no conditions at trade entry, which is a different use case from the HMM's soft time-varying regime state. A filter simulator can be built if needed to test thresholds per scanner.

### Files Changed

- `gex_hmm_profit_selection.ipynb` — full rebuild with two-horizon model, production/research feature pools, three model comparisons (day-only / intraday-only / combined), and research-only side analysis.
- `hmm_feature_sets.json` — added `fset-003-net-gex-only` as active.
- `gex_viewer.py` — `HMM_FEATURES`, `_HMM_SCALE`, `_HMM_ROW_KEYS` updated to single-feature `net_gex`.
- `hmm_scoring_bots.json` — restructured to point at 7 `bots/Lean 7` cases.
- `bots/Lean 7/*` — generated `*_post2025.csv`, `*_post2025_hmm_enriched.tsv`, and `backtest_enrichment_report.txt` for all 7 scanners.

### Pending Items

1. Wire `gex_viewer.py` to read `HMM_FEATURES` dynamically from `hmm_feature_sets.json` instead of hardcoding them.
2. Rebuild ML labels and retrain ML models now that the HMM is updated, if ML tab analysis depends on HMM labels.
3. Optionally build an OptionAlpha GEX filter simulator for threshold testing.

---


### Active Work

Fix HMM time-of-day median handling for live snapshots, remove broken volume-dependent features from HMM feature selection, and update the profit-driven selection notebook to use bucket-based medians and all 9 bots.

### Root Cause: Missing TOD Medians for Live Snapshots

Live snapshots arrive at arbitrary times (1101, 1137, etc.) but the HMM's time-of-day medians were keyed by exact `ntime`. When a live `ntime` wasn't in the training data (e.g. 1137 had no historical median), `.get(ntime, 0)` returned 0, making the residual equal the raw value — completely un-normalized. This caused unreliable HMM labels for live snapshots.

**Fix:** Introduced 14 time-of-day buckets (`HMM_BUCKET_TIMES = [935, 1000, 1030, 1100, 1130, 1200, 1230, 1300, 1330, 1400, 1430, 1500, 1530, 1555]`) where historical data is concentrated (~396 snapshots per bucket). Both training (`_build_hmm_matrix`) and prediction (`_snap_to_hmm_row`) now snap any `ntime` to the nearest bucket via `_snap_to_bucket()`. This ensures medians are always based on enough data, even when a live snapshot arrives at an unusual time.

### Root Cause: Volume Features Broken for 53% of Training Data

The OptionAlpha API format change on Nov 14, 2025 (documented in the 2026-08-05 entry) means `cvol`/`pvol` fields are absent for all pre-Nov 14, 2025 data. Two of the 6 current HMM features (`key_call_vol`, `key2_call_vol`) are 0 for 53% of training data (3,004 of 5,623 snapshots) but have real values (~20,000) at live prediction time. The HMM effectively trained on 4 features but is fed 6 at prediction time, with the 2 extra features injecting massive un-normalized values.

**Decision: Option A — remove volume features entirely from HMM feature selection.** The 7 volume-dependent features (`key_call_vol`, `key2_call_vol`, `key_put_vol`, `key2_put_vol`, `total_call_vol`, `total_put_vol`, `vol_ratio`) are excluded from the candidate pool. The HMM trains on 24 features with full historical coverage (both API formats). Volume data still exists in the system and is displayed in the GEX UI — it's just not used as HMM inputs.

**Alternative considered (Option B):** Start the GEX dataset from Nov 14, 2025 to keep volume features. Rejected because Bocca Jack has 99 trades from Jan–Nov 2025 (18% of all bot trades) that would be lost, and the PCA importance of volume features measures variance not predictive profit power. The profit notebook will validate whether volume features are truly missed.

### Changes Made

1. **`gex_viewer.py` — bucket-based TOD medians**
   - Added `HMM_BUCKET_TIMES` constant (14 buckets at ~30-minute intervals).
   - Added `_snap_to_bucket(ntime)` function.
   - Updated `_build_hmm_matrix()` to compute medians per bucket (`df.groupby("ntime_bucket")`) instead of per-ntime.
   - Updated `_snap_to_hmm_row()` to always snap to nearest bucket (not just when exact match is missing).

2. **`gex_hmm_profit_selection.ipynb` — volume features excluded, bucket medians, 24 candidate features**
   - Added `VOLUME_DEPENDENT_FEATURES` set (7 features excluded).
   - Reduced `ALL_FEATURES` from 31 to 24 (only features with full historical coverage).
   - Added `HMM_BUCKET_TIMES` and `snap_to_bucket()` for bucket-based medians.
   - Updated `train_hmm()` and `label_all_snapshots()` to use `ntime_bucket` column.
   - Added "fixed baseline" comparison (current features minus broken volume features).
   - Updated title markdown explaining the API format change and volume exclusion.
   - Updated baseline scoring cell to warn about volume features in baseline.

3. **`hmm_feature_sets.json` — warnings added**
   - fset-001 notes updated with warning about `key_call_vol`/`key2_call_vol` being broken.
   - fset-002 notes updated with warning about `key_call_vol`/`vol_ratio` being broken.

### Pending Items

1. **Add all 9 bots to the profit notebook** — currently only 5 bots are in `BOT_PATHS`. Missing: Bocca Jack (181 trades, 99 pre-Nov 14), Bocca gap (50), Kirk SCS (45), Kirk SPS (12). Bocca Jack is the largest bot and the only one with pre-Nov 14 trades.
2. **Run the profit notebook** — execute greedy forward selection over 24 features × 9 bots to find the optimal 6-feature set.
3. **Retrain HMM** — after the profit notebook identifies the winning feature set, retrain the HMM via the GEX app admin UI. This will apply both the bucket medians and the new feature set in one pass.
4. **Re-enrich all bots** — run `re_enrich_bots.py` then `run_bot_analysis.py` per bot after HMM retrain.
5. **Backfill bot CSVs** — user to update `positions - backtest.csv` files for the 8 bots that currently start at Jan 2026 to extend back to Jan 2025. No code changes needed — the notebook reads CSVs at run time.
6. **Wire GEX app to read from `hmm_feature_sets.json`** — the refactor to make the app read feature sets from the registry instead of hardcoding them in 6 files.

### Key Findings

- The OptionAlpha API format change on Nov 14, 2025 is documented in the 2026-08-05 entry. Volume fields (`cvol`/`pvol`) are genuinely absent from pre-Nov 14 data — not fixable on our side.
- All 9 bots have 557 total trades: 99 pre-Nov 14 (all Bocca Jack), 458 post-Nov 14.
- Bocca Jack is the only bot with pre-Nov 14 trades (Jan 2025 onward) and is the largest bot by trade count (181).
- The current HMM model (`hmm-v3-tod-20260805T150549Z`) uses per-ntime medians and includes 2 broken volume features. It needs retraining.
- The "fixed baseline" (current 4 working features) already shows improvement: best-skip P/L improvement flipped from -$247.6 to +$49.6.

---

## 2026-08-05

### Active Work

Fix a GEX data discrepancy where `Net GEX` and volume/OI fields showed as zero for 2025 dates (e.g. 2025-11-03) in bot analysis reports, despite the raw OptionAlpha API returning non-zero values. Add admin UI buttons for GEX profile backfill and full percentile rebuild. Determine which post-load rebuild steps are still required after the fix.

### Root Cause

The OptionAlpha API returns **two different JSON formats** depending on the **snapshot date** (not the API call time):

- **Pre-Nov 14, 2025** (NESTED format): Each strike has nested `call`/`put` dict objects with `oi`, `gamma`, `mid`. Top-level fields include `net`, `abs`, `cg`, `pg`, `coi`, `poi`, `cotm`, `potm` — but **no `total`**, **no `cvol`/`pvol`**.
- **Nov 14, 2025 onward** (FLAT format): All fields are top-level: `cg`, `pg`, `abs`, `coi`, `net`, `poi`, `cotm`, `cvol`, `pvol`, `pcmag`, `total`, `strike`.

The transition is **snapshot-date related** (OptionAlpha changed internal storage on Nov 14, 2025), not API-call-time related. Fetching 2025 data in 2026 still returns the old nested format.

**Impact:** `calculate_net_gex()` in `controllers/gex_calculations.py` was reading `r.get("total", 0)`, which returned 0 for all 215 affected dates (3004 snapshots). Volume fields (`cvol`/`pvol`) are genuinely absent from the API for pre-Nov 14, 2025 data — the nested `call`/`put` objects only contain `oi`, `gamma`, `mid`. This is an OptionAlpha data limitation, not fixable on our side.

### Changes Made

1. **Fixed `calculate_net_gex()` in `controllers/gex_calculations.py:76-77`**
   - Now uses `r.get("net", 0) or r.get("total", 0) or 0` to handle both API formats.
   - This is the primary fix — `net` is present in both formats; `total` is only in the new format.

2. **Added normalization in `_fetch_and_store()` in `gex_viewer.py:11511-11513`**
   - New data fetched from the API now gets `total` populated from `net` if missing, ensuring backward compatibility for any downstream code that reads `total`.

3. **Backfilled existing DB data**
   - Ran a one-time script to add `total` field from `net` in all 3004 existing snapshots that were missing it (all 2025 dates through Nov 13).
   - Recalculated `percentile_history` for all 111 time slots.
   - Backfilled `gex_profile_metrics` table (5587 snapshots updated).

4. **Added admin UI buttons to `templates/gex_admin.html`**
   - "GEX Profile Backfill" button → calls `/api/admin/backfill-gex-profile` route.
   - "Backfill Percentiles (recompute all time slots)" button → calls `/api/gex/backfill-percentiles` route.

5. **Added `/api/admin/backfill-gex-profile` API route in `gex_viewer.py`**
   - Exposes the existing `_backfill_gex_profile_table()` function for on-demand backfill.

6. **Refactored `_backfill_gex_profile_table()` in `gex_viewer.py`**
   - Now uses a single `_db()` connection for efficiency instead of opening/closing per row.

### Post-Fix Rebuild Steps

After the data fix, the following rebuild steps are required (in order):

1. **GEX Admin → Train HMM (force)** — HMM features include `net_gex` (was 0 for all 2025 dates). Model must be retrained; this also updates stored `hmm_label`/`hmm_state` in `gex_strike_window`.
2. **ML page → Rebuild All Labels** — Rebuilds `ml_labels` with correct HMM labels + flip levels. Must run after HMM retrain.
3. **ML page → Run Full Workflow (Force ML Retrain checked)** — Retrains classifiers with corrected features/labels. Must run after Rebuild All Labels.
4. **Re-run bot enrichment/analysis per bot** with v4/v5 suffix — Uses all corrected data above.

**Not required:**
- Magnet compute — uses `abs`, `cg`, `pg`, `strike` fields which were always present and correct in both API formats.

### Key Findings

- The OptionAlpha API format transitioned on **Nov 14, 2025** from a nested `call`/`put` object format to a flat top-level format.
- 215 dates (Jan 2 – Nov 13, 2025) were affected, totaling 3004 snapshots.
- `net` field is present in both formats and is the reliable field for Net GEX.
- `total` field is only in the new format; `cvol`/`pvol` are only in the new format.
- Volume-based metrics (`total_call_vol`, `total_put_vol`, `key_call_vol`, `key2_call_vol`) will be 0 for pre-Nov 14, 2025 dates — this is an OptionAlpha data limitation.
- The `--date` flag in `run_bot_analysis.py` only affects the report filename suffix, not the TSV filenames.

### Pending Items

1. Complete the post-fix rebuild steps (HMM retrain → Rebuild Labels → Full Workflow → bot re-analysis).
2. Consider adding a data-format detection warning when fetching historical data that returns the nested format (to alert the user that volume fields will be absent).

---

## 2026-08-04

### Active Work

Verify the v3 time-of-day HMM regime logic in `gex_viewer.py`, confirm the v2 bot enrichment and analysis remains valid, and provide a standalone test harness plus a chronological train/test split tool.

### Changes Made

1. **Created `machine_learning_python/CODE/hmm_test_harness.py`**
   - Standalone script that loads the live trained HMM from `gex.db`, recomputes the 6 HMM features using `controllers.gex_calculations`, and runs the same online prefix Viterbi decode used by `gex_viewer`.
   - `--ndate YYYYMMDD --verbose` prints raw features, residual, scaled row, predicted state, predicted label, and stored `gex_strike_window` label for each snapshot.
   - Full run verified **2122/2122 stored HMM labels (100%)** for `ntime >= 935`.

2. **Created `machine_learning_python/CODE/hmm_train_test_split.py`**
   - Chronological 70/30 train/test split on the 146 RTH days.
   - Retrains a 4-state GaussianHMM from scratch on the train set and decodes the test set.
   - Test set matches stored gex labels at **60.52%** and shows a heavily Negative Volatile / Negative Trending test distribution.

3. **Updated `machine_learning_python/HMM_VERIFICATION_PLAN.md`**
   - Documents the reset from re-using legacy mlp HMM scripts to the standalone harness approach.
   - Records the 100% parity result, the `>=930` vs `>=935` threshold inconsistency, and the user decisions on the 7 design questions.

4. **Removed `machine_learning_python/CODE/1_Unsupervised/hmm_verify_gex_viewer.py`**
   - Discarded the first-pass mlp verification script after switching to the standalone harness for speed and clarity.

### Key Findings

- **HMM logic is valid and reproducible:** the stored labels are exactly reproduced from the stored model and raw strike windows.
- **HMM is not robust out-of-sample:** a model trained on the first 70% of days disagrees with the full-data labels on ~40% of test snapshots. Regime definitions are data-dependent.
- **The `>=930` vs `>=935` ntime mismatch is not a correctness bug.** Training includes the first 5 minutes of RTH; the backfill that writes `hmm_label` starts at 935. The harness uses 935 to match stored labels.
- **v2 bot enrichment and `bot_trading_plan_v2_20260803.md` remain valid** for the current model (`hmm-v3-tod-20260803T164126Z`). No re-run is needed unless the HMM is retrained.

### V3 Bot File Consistency & Root Cleanup

1. **Renamed all v2 bot analysis artifacts to v3**
   - `bot_trading_plan_v2_20260803.md` -> `bot_trading_plan_v3_20260803.md`
   - `bots/*/analysis_*_v2_20260803.md` -> `bots/*/analysis_*_v3_20260803.md`
   - `bots/*/Excluded-dates-v2.txt` -> `bots/*/Excluded-dates-v3.txt`
   - `bots/Bocca/Bocca_v2.*` -> `bots/Bocca/Bocca_v3.*`
   - `bots/*/*_hmm_enriched_retrained_v2.tsv` -> `bots/*/*_hmm_enriched_retrained_v3.tsv`

2. **Updated the bot pipeline to produce v3 artifacts going forward**
   - `scripts/analysis/analyze_bot_hmm.py` now writes `<slug>_hmm_enriched_v3.tsv`
   - `scripts/analysis/re_enrich_bots.py` writes `<slug>_hmm_enriched_retrained_v3.tsv`
   - `scripts/analysis/generate_bot_report.py` writes `analysis_<folder>_v3_<YYYYMMDD>.md`
   - `run_bot_analysis.py` calls the three scripts from `scripts/analysis/`

3. **Created `scripts/` subfolders and moved valid scripts out of the root**
   - `scripts/analysis/` — `analyze_*.py`, `re_enrich_bots.py`, `generate_bot_report.py`, `orb60_*.py`, `*_analysis.py`, etc.
   - `scripts/backfill/` — `backfill_*.py`, `recalc_*.py`, `populate_*.py`, `fix_*.py`, `remove_*.py`, `create_gex_*.py`, etc.

4. **Removed root temp files**
   - All `_tmp_*`, `_temp_*`, `_debug_*`, `.log`, `.pkl` and `tmp_filter_check.py`

5. **Verified the new v3 pipeline end-to-end on `Gex scalper`**
   - `python run_bot_analysis.py "Gex scalper"` produced:
     - `gex_scalper_hmm_enriched_v3.tsv`
     - `gex_scalper_hmm_enriched_retrained_v3.tsv`
     - `analysis_Gex scalper_v3_20260804.md`

### Pending Items

1. Decide whether to align `_build_hmm_matrix` and `_backfill_hmm_labels_for_snapshot` to the same `ntime` threshold.
2. Add `--show-aux` to `hmm_test_harness.py` to display SPX/VIX alongside each snapshot if desired.
3. Add `--write-csv` to `hmm_test_harness.py` to save the per-snapshot comparison table.

### Next Session

- Decide whether the 60% out-of-sample agreement is acceptable for live trading, or whether to stabilise the HMM (e.g. longer look-back, fixed medians, or rolling retrain).

## Markdown files reference

All markdown files in this project are indexed in `@G:\My Drive\Colab Notebooks\optionalpha-monitor\MASTER_MD_INDEX.md`.

## 2026-07-29

### Active Work

Close out the pending Key Strike shift study, resolve the 2026-07-28 GEX snapshot gap, make the bot-analysis prompts directory-based, run the updated workflow on the original Bocca bot, onboard and analyze a new `Bocca Jack` bot, and answer an ad-hoc GEX tab question about the 7450 Key Strike and the put volume at 7350.

### Changes Made

1. **Key Strike 15:00 → EOD shift report finalized** (`KEY_STRIKE_SHIFT_VS_HMM_REPORT.txt`)
   - Positive Stable at 15:00 has the highest hold-into-close rate (38.6% unchanged, mean |shift| 0.136%); Negative Volatile at 15:00 produces the largest end-of-day shifts (mean |shift| 0.261%, max ±1.27%).

2. **Backfilled 2026-07-28 GEX snapshots** (`gex.db` / `gex_strike_window`)
   - Investigated a transient `502 Bad Gateway` from `https://app.optionalpha.com/api/request`; the API recovered.
   - Fetched all 14 missing RTH slots with `gex_viewer.py` → `sync_historical_gex`, writing HMM labels (the day printed `Negative Trending` across 09:35-15:55).

3. **Made bot-analysis prompts directory-based**
   - Updated `bots/BOT_ANALYSIS_REPORT_PROMPT.md` and `bots/BOT_POSITION_LOG_ANALYSIS_GUIDE.md` so the LLM only needs a bot folder path and the prompt path; it now reads `*positions*.csv`, `*_hmm_enriched.csv`, `*_hmm_report.txt`, scanner configs, and prior `analysis_*.md` automatically.

4. **Re-ran the updated Bocca workflow**
   - Produced `bots/Bocca/analysis_bocca_20260729.md`, superseding `bots/Bocca gap/analysis_bocca_gap_20260728.md`.
   - 52 trades, +$1,395, 51.9% win rate. Negative Volatile 0-for-8 (−$1,030); Positive Stable 16/23. Net GEX positive = 64.9% win rate. All 25 losses breached a short strike.

5. **Onboarded `bots/Bocca Jack/`**
   - Converted the non-standard `positions.csv` export to the canonical `bocca_jack_positions.csv` (2026+ only, 66 trades) via `convert_bocca_jack_positions.py`.
   - Ran `python analyze_bot_hmm.py "Bocca Jack"` and produced `bocca_jack_hmm_enriched.csv`, `bocca_jack_hmm_report.txt`.
   - Wrote `bots/Bocca Jack/analysis_bocca_jack_20260729.md`.

6. **Ad-hoc GEX tab interpretation** (2026-07-29 09:48 snapshot)
   - Confirmed Key Strike = 7450 because that strike carries the largest absolute GEX (≈2.13B) and is closest to spot (SPX 7416.43). The large put volume at 7350 (15,488) does not enter the Key Strike formula and therefore has no bearing on the 7450 result.

### Key Findings

- `analyze_bocca_hmm.py` is hard-wired to `bots/Bocca/`; the generalized `analyze_bot_hmm.py` (with `bot_analysis_common.py`) is the correct entry point for any new bot folder.
- 39 of 66 Bocca Jack trades overlap with the original Bocca on date/strikes/entry; Bocca Jack is best understood as a hold-to-expiration variant of the same 0DTE signal, not an independent strategy.
- Bocca Jack P&L: +$2,473, 42.4% win rate, profit factor ~1.45. Strongest overlay is Net GEX sign (positive Net GEX = 63.6% win, −$1,264 on negative). Worst HMM regime = Negative Volatile (3/16, −$884). Exit design difference: no configured exit (hold to expiry) vs. Bocca’s 40% profit / 90% stop.
- The 2026-07-29 09:48 GEX snapshot shows 7450 as the dominant GEX node and 7350 as a lower put-activity level, but volume is not part of the Key Strike calculation.

### Pending Items

1. Refresh and verify the current Bocca and Bocca Jack configuration exports from the Bots tab (the existing ones were carried forward).
2. Decide whether to add a `gex.db`-size / binary commit policy to `.gitignore` or continue tracking it intentionally.
3. Build a forward-paper-trading sample for `analyze_bot_hmm.py` output before considering hard HMM/Net-GEX/VIX gating rules.

### Next Session

- Begin ORB-15 / ORB-30 / ORB-60 Gap bot analyses with the directory-based pipeline, or extend the synthetic options backtest with the newly calibrated model.

## 2026-07-28

### Active Work

Objective 1: build a repeatable, documented workflow for analysing the Bocca and ORB-60 position logs with the HMM + Net GEX + VIX overlay, then produce updated decision-ready Markdown reports for both bots.

### Changes Made

1. **Persisted the bot-overlay console output** (`analyze_orb60_hmm.py`, `analyze_bocca_hmm.py`)
   - Added a `_Tee` stdout wrapper so every run writes its full console output (HMM/Net GEX/VIX performance tables and all filter simulations) to a companion `.txt` file next to the enriched CSV, in addition to printing to the terminal.
   - New outputs: `bots/ORB-60/v33/orb60_hmm_report.txt`, `bots/Bocca/bocca_hmm_report.txt`. Each is timestamped and overwritten on every run.
   - Rationale: the filter-simulation results (e.g. `Positive GEX + HMM Positive`, `VIX >= 15, skip NegTrend+NegGEX`) were previously terminal-only and were being lost/only partially transcribed into reports.

2. **Added `bots/BOT_POSITION_LOG_ANALYSIS_GUIDE.md`**
   - Single-source, 7-step guide: update SPX/VIX → load historical GEX → check HMM label coverage → confirm position-log cut-off → run the enrichment scripts → gather remaining report inputs (bot config exports, prior reports) → generate the Markdown report via `BOT_ANALYSIS_REPORT_PROMPT.md`.
   - Written so the Google Doc daily-routine notes can reference this single file instead of duplicating steps.

3. **Confirmed the SPX/VIX CSV importer is a date-level replace, not append-only**
   - For every ET date present in an uploaded file, `/api/market-data/load-csv` deletes existing rows for that date and inserts the file's rows (`gex_viewer.py` lines ~8415-8424). Re-uploading overlapping days (e.g. the last 2 trading days every morning) is therefore safe and will not raise a primary-key conflict — but uploading a partial/incomplete day will overwrite a previously complete one.

4. **Verified data coverage before generating reports**
   - GEX RTH data: 2026-01-02 → 2026-07-27 (141 dates), 0 RTH snapshots missing `hmm_label`.
   - VIX: 2026-01-02 → 2026-07-27 (full coverage, no longer sparse).
   - Single HMM model version in use throughout: `hmm-v2-20260724T145111Z` — no mixed-model risk in this dataset.
   - Position logs (both bots) end 2026-07-24; **not confirmed** whether the bots had no qualifying trade on 2026-07-27 (a trading Monday) or the exports are stale — flagged as an open item.

5. **Reconciled the ORB-60 v29/v33 "config version" question (previously an open item)**
   - `ORB-60 Put Spread – high/low price` (routine v33, tag `test a`) and `ORB-60 Call Spread – high/low price` (routine v29, tag `test b`) are **two permanently separate scanners**, not sequential versions of one bot. Every trade's `tags` field maps 1:1 to its scanner. No version-drift ambiguity in this dataset.

6. **Generated two updated, decision-ready Markdown reports** (`bots/BOT_ANALYSIS_REPORT_PROMPT.md` template)
   - `bots/analysis_orb60_20260728.md` — supersedes `bots/analysis_orb60.md` (2026-07-17). Key findings: all 3 historical losses occurred in the **Negative Trending** HMM regime; VIX 18–22 (5 trades) accounts for almost all of the book's drag; the new 2026-07-24 loss repeats the previously identified narrow-ORB/fake-breakout/reversal pattern, mirrored onto the call side. No configuration change recommended; all findings framed as manual-review flags pending a larger forward sample.
   - `bots/Bocca gap/analysis_bocca_gap_20260728.md` — supersedes `bots/Bocca gap/analysis_bocca_gap.md` (2026-07-26). Trade set/HMM/Net-GEX findings unchanged (same 50 trades); the material update is **full VIX coverage** (50/50, up from 2/50), which **retires** the earlier "VIX<18 → 88.2% win rate" claim (clean-data comparable bucket is 68.8%) and confirms VIX adds no independent signal beyond the HMM/Net-GEX regime for this bot.

### Key Findings

- **ORB-60:** Negative Trending HMM regime = 100% of historical losses (3/3); VIX 18–22 bucket = -$435 across 5 trades vs. +$515 for the 15–18 bucket; risk/reward remains fragile (avg loss ≈4.7x avg win on an 87.5% win rate).
- **Bocca:** Negative Volatile HMM regime remains 0-for-8 (-$1,030), the strongest single gate found; VIX is confirmed redundant with HMM/Net-GEX (the `VIX<=17` subset is identical to `VIX<=17 + Positive HMM + Positive GEX`).
- **Data-quality note:** running the enrichment scripts is not merely a check — it is the source computation for every number in the Markdown reports; the new `.txt` report files are now the authoritative record of that output.

### Pending Items

1. **Confirm position-log currency**: verify with Option Alpha whether ORB-60/Bocca genuinely had no trade on 2026-07-27, or refresh the position exports.
2. **Obtain a current Bocca bot configuration export** from the Bots tab — still missing from the repo; the 2026-07-28 report's config table is carried forward unverified from the prior report.
3. Continue logging HMM/VIX-flagged candidate trades (traded and rejected) to build a forward sample before considering any hard configuration gate for either bot.
4. `gex.db` is currently staged/tracked in git (binary, grew from ~31.6MB to ~33.8MB this session) — confirm this is intentional before the next commit; consider `.gitignore` if not.

### Next Session

Objective 2: extend this analysis to a wider set of position logs (ORB-15, ORB-30, etc.) and use SPX price data to evaluate which exit strategy (take-profit / stop-loss / hold-to-EOD), combined with HMM and Net GEX, would have been most profitable historically.

---

## Objective 2 (same day, 2026-07-28): synthetic ORB-60 backtest + config recommendation

### Active Work

Extend beyond live-trade logs: gather a wider set of bot folders, discover that most trade the same underlying signal, then build a synthetic options-pricing-model backtest to compare exit-strategy and strike-placement variants no live bot has actually run, and recommend 3–4 configs (with HMM/Net-GEX/VIX "when to run" rules) for a forward paper-trading trial.

### Changes Made

1. **Restructured bot folder layout to a consistent one-subfolder-per-bot convention**
   - `bots/ORB-60/v33/*` → `bots/ORB-60/*` (dropped the version subfolder).
   - `spx-5min.csv` / `vix-5min.csv` moved to `bots/` (shared across all bots, per user convention).
   - `analysis_orb60_20260728.md` and `analysis_bocca_gap_20260728.md` moved into their respective bot subfolders (`bots/ORB-60/`, `bots/Bocca/`).
   - Removed a stray duplicate/older ORB-60 position export (`bots/BOTA2AaSt8al...csv`).
   - **Correction to a prior report**: `analysis_orb60_20260728.md` originally claimed to supersede `analysis_orb60.md` (2026-07-17); discovered during the restructure that `analysis_orb60_20260724.md` (dated 2026-07-26) was the actual most recent prior report and was missed in the original search. Fixed the supersession chain and flagged an unresolved posture divergence (that report recommended a hard regime-based disable rule; the new report treated the same evidence as manual-review only) for the user to decide.

2. **Discovered 5 additional bot folders already gathered** (ORB-15, ORB-30, ORB-30.5-Kirk, ORB-60-Alexis-10 Wide, ORB-60.5-Kirk, ORB-60 Gap) and generalized the enrichment tooling to handle them:
   - Added `bot_analysis_common.py` (shared DB lookups, auto-detection of position-log/config CSVs by column signature, generic position parsing, cross-bot overlap detection) and `analyze_bot_hmm.py` (bot-agnostic HMM/Net-GEX/VIX enrichment for any `bots/<name>/` folder).
   - **Found and fixed a Google-Drive-sync-related reliability bug**: per-line `Tee` writes to the report `.txt` file (on a Google Drive–synced path) caused non-deterministic cross-bot overlap results and an intermittent `OSError` on write. Fixed by buffering full output in memory and writing it in a single call with retry. Applied the same fix to `analyze_orb60_hmm.py` and `analyze_bocca_hmm.py`.
   - **Confirmed pervasive cross-bot overlap**: 26–100% of trades per bot share the same date/near-identical entry time/overlapping strikes with another bot folder — most "different bots" are the same underlying ORB-15/30/60 signal traded through different configs (owner, width, exit style), not independent strategies. This invalidates naively pooling trades across bots for statistics.

3. **Built a Black-Scholes options-pricing approximation** (`options_pricing.py`) and calibrated it (`calibrate_options_model.py`) against all 199 real trades across all 8 bots, since Option Alpha's exports have no intraday premium history.
   - Result: median entry-IV/VIX bias 0.998 (~1:1, reassuring), but wide trade-to-trade variance (stdev 0.33) and ~18% median exit-price prediction error — disclosed as a standing caveat on all model-based output going forward.
   - Report: `bots/OPTIONS_MODEL_CALIBRATION_REPORT.txt`.

4. **Built and validated a synthetic 60-minute ORB breakout detector + backtest engine** (`orb_backtest_engine.py`)
   - Detector logic mirrors the live bots' documented entry criteria, applied directly to `spx_ohlc_5min`. Validated at **100% direction match** against ORB-60's 24 real trades (entry timing matched almost exactly, one 2-hour outlier).
   - Ran across all 391 days of SPX history (385 clean breakout events — ~16x ORB-60's own live sample).

5. **Found and fixed a real stop-loss convention bug during model validation**
   - Initially coded "130% stop loss" as "exit when value reaches 1.3x credit" (a 30% loss). Confirmed against three of ORB-60's real recorded stop-outs (closePrice/openPrice ratios of 2.37–2.46x) that the correct convention is **"loss = 130% of credit received"** (value ≈2.3x credit).
   - After the fix, model win-rate accuracy against the same 24 real ORB-60 dates rose from ~30–46% to **70.8%** (real: 87.5%) — a much more credible residual gap, attributable to the disclosed ~18% pricing noise rather than a logic error.

6. **Swept strike placement, width, and 9 exit-rule variants across the full 385-event history** (`run_orb60_config_grid.py`, `run_orb60_full_grid.py`, `run_orb60_stdev_grid.py`, `orb60_investigation.py`)
   - Strike placement tested: current live style (opposite ORB boundary), fixed point distances (15/25/40pt from breakout price), and volatility-scaled distances (0.4–1.0 standard deviations of expected move).
   - **Key methodology finding**: median/win-rate alone hides fat-tail risk. Some "no-stop" configs looked best by median/win-rate but had deeply negative total P&L and near-max-loss worst trades — the classic uncapped-0DTE-credit-spread "steamroller" pattern. Fixed by always reporting median, mean, total, win rate, worst trade, and %-of-trades-losing->$200 together.
   - **Strike-distance finding**: closer strikes (whether measured in fixed points or standard deviations) consistently raise win rate and credit collected, but also consistently raise tail risk — a real, consistent market property, not a modeling artifact.

7. **Produced the final recommendation**: `bots/ORB-60/ORB60_CONFIG_RECOMMENDATION_20260728.md`
   - 4 shortlisted configs (Conservative / Balanced / Growth / Aggressive) spanning the risk spectrum.
   - **Consistent HMM/Net-GEX/VIX "when to run" pattern held independently across all 4 configs**: favor Positive Weakening HMM + positive Net GEX + VIX 15–18; avoid Negative Volatile HMM and VIX 18–22 (the VIX 18–22 finding independently matches the live-trade ORB-60 report — a good cross-validation between two different methods).
   - Explicit discard list included (130%-stop + tight-strike combos; the tested stdev multiples, none of which beat the fixed-40pt candidate; tight-strike-no-stop at $5 width).

### Pending Items

1. Test 1.2–1.3 standard-deviation strike multiples to directly bridge the gap against the fixed-40pt "Balanced" candidate (flagged as a possible refinement, not yet run).
2. Extend the backtest engine to 15-minute and 30-minute breakout durations (this pass covered 60-minute only).
3. Cross-validate the breakout detector against the other 60-min-family bots' entries (only checked against ORB-60 so far).
4. Begin the forward paper-trading trial for the 4 shortlisted configs, then re-evaluate against this report's predictions.
5. `gex.db` remains staged/tracked in git — still unconfirmed whether this is intentional (carried over from the prior pending item).

## 2026-07-27

### Active Work

Resolve a Net GEX percentile display discrepancy between `/gex` and `/gex-distribution`, clarify which GEX metric was used in the bot overlays, produce trading-log CSVs for Google Sheets, and prepare a VIX 5-minute backfill.

### Changes Made

1. **Fixed double billion-scaling in the GEX Distribution chart title**
   - File: `@G:\My Drive\Colab Notebooks\optionalpha-monitor\templates\gex_distribution.html`
   - Problem: the selected snapshot value was divided by `1e9` once to compute the percentile and again inside `formatValue()`, so 546.41M rendered as `0.00B`.
   - Fix: the title now formats the raw value via `formatValue(selectedSnapshot[metric], metric)` so scaling happens once.
   - Server restarted on port 5050 to pick up the template change.

### Key Findings

**Percentile discrepancy `/gex` (38.8th pct) vs `/gex-distribution` (40.9%) is expected, not a bug**

| Page | Snapshot | Comparison population | Samples |
|---|---|---|---:|
| `/gex-distribution` | 04:41 | Pre-market regime only (`ntime` 0–934) | 22 |
| `/gex` | 04:41 | Nearest RTH slot (09:35) from `percentile_history` | large |

- `/gex` snaps `ntime=441` to the nearest entry in `TIMES = [935, 1000, ... 1555]`, i.e. 09:35, so its pre-market percentile is an RTH approximation.
- `/gex-distribution` computes the percentile live against the selected time regime, so it is the more representative figure for pre-market.
- **Decision:** left as-is. A dedicated pre-market percentile cache would be needed to make `/gex` agree for `ntime < 935`.

**GEX metric used in the bot overlays**

- Both `analyze_orb60_hmm.py` and `analyze_bocca_hmm.py` use **Net GEX** only, via `calculate_net_gex(strikes)`, plus its sign and its `percentile_history` percentile (`metric_name='net_gex'`).
- The choice was **not** driven by PCA or ML feature ranking. It was chosen because Net GEX is the app's headline GEX metric, the four HMM regimes are themselves ranked by Net GEX, and it has direct dealer-positioning interpretation.
- Not used in the overlays: `kcs`, `gex_ratio`, `dominance`, `sentiment_pct`, `total_put_vol`, `total_call_gex`, `total_put_gex`.

**VIX source data received**

- File: `vix-5min.csv` (TradeStation `$VIX.X` export).
- Format: `"Date","Time","Open","High","Low","Close","Up","Down","Volume"`, date as `MM/DD/YYYY`.
- **Timestamps are standard time, not daylight time** — the export's `08:35` corresponds to an ET trade time of `09:35`, so a **+1 hour shift** is required on load.
- Loaded into SQLite via the app (see below); `vix_5min` previously held only two dates, which is why the Bocca `vix` column had been empty.

### Generated Artifacts

- `bots/ORB-60/v33/orb60_hmm_enriched.csv` — ORB-60 trading log for Google Sheets (date, entry time, type, description, pnl, returnPct, HMM label, Net GEX $B, Net GEX percentile, Net GEX sign, VIX, underlying open/close)
- `bots/Bocca/bocca_hmm_enriched.csv` — same columns for Bocca

### VIX Ingestion — built into the app

**Decision:** the GEX app is the *single ingestion point* for SPX and VIX 5-min data. No standalone loader script. Everything downstream reads SQLite only.

1. **Generalised the SPX CSV import into symbol-aware market-data endpoints** (`gex_viewer.py`)
   - Added `MARKET_DATA_SYMBOLS` config: `SPX → spx_ohlc_5min (rth_only=True)`, `VIX → vix_5min (rth_only=False)`.
   - Extracted `_parse_market_data_csv()` so the `mm/dd/yyyy` parse and the **+60 minute Central→ET** correction exist in exactly one place.
   - New endpoints: `/api/market-data/load-csv`, `/stats`, `/dates`, `/clear`, `/chart`, all taking `?symbol=SPX|VIX`.
   - `/api/magnet/load-spx-csv` kept as a backwards-compatible alias.
   - **VIX keeps all bars including pre-market**; SPX stays RTH-only because the intraday and magnet charts assume it.

2. **Reworked the SPX page into SPX/VIX** (`templates/spx.html`)
   - Two independent sections: **SPX** and **VIX**, each with a daily EOD close chart and a 5-min intraday line chart.
   - Each section has its own date selector defaulting to today and falling back to the most recent available date.
   - Replaced the SPX intraday **candlestick** with a line chart matching the VIX one.
   - Added `/api/market-data/eod?symbol=SPX|VIX` to feed the daily close charts.
   - Days holding only a single 16:00 row are called out explicitly as "end-of-day close only, no intraday data".
   - Separate SPX and VIX data-management cards, each with load/clear/stats and a format hint documenting the +1h correction.
   - Nav label changed from "SPX Prices" to "SPX/VIX" across all 13 templates. Route stays `/spx`.

**SPX data refresh:** A fresh `$SPX.X` TradeStation export was re-uploaded by the user on 2026-07-27. The pre-upload `spx_ohlc_5min` table had 139 days holding only a 16:00 close and 2026-07-24 had only 8 bars; the new upload should be verified via the SPX/VIX tab to confirm full intraday coverage for recent dates.

3. **Added VIX to `analyze_orb60_hmm.py`**
   - New `get_vix_at_entry()`, a `vix` column, breakout-oriented buckets (`<15 / 15-18 / 18-22 / >=22`), and VIX × HMM × Net GEX filter simulations.

4. **Both enriched CSVs now write next to their positions file** rather than the repo root, removing the duplicate copies.

### VIX Findings

`vix_5min` now holds **27,193 bars across 141 dates** (2026-01-02 → 2026-07-27), spanning 03:19–16:15 ET. Verified the +1h shift landed correctly.

**ORB-60 — VIX is the strongest single filter found so far**

| VIX at entry | Trades | Win Rate | Total P/L |
|---|---:|---:|---:|
| 15–18 | 18 | 88.9% | **+$515** |
| 18–22 | 5 | 60.0% | **-$435** |
| >=22 | 1 | 100.0% | +$60 |

- The **18–22 bucket contains essentially all the damage**. Total book is +$140; removing that bucket leaves +$575.
- Best combined rule found: **VIX >= 15, skip Negative Trending + Negative GEX** → 18 trades, **+$655**.
- Caveat: 5 trades in the 18–22 bucket. Suggestive, not conclusive.

**Bocca — the earlier VIX finding did NOT reproduce**

| VIX at entry | Trades | Win Rate | Total P/L |
|---|---:|---:|---:|
| <=17 | 16 | 68.8% | +$534 |
| 17–20 | 33 | 45.5% | +$851 |
| >20 | 1 | 0.0% | -$40 |

- The previously recorded **"VIX < 18 → 88.2% win rate"** claim is **not reproduced** on clean data — the comparable bucket is 68.8%. That figure came from a 37-trade sample with a sparse VIX table and should be treated as retired.
- **VIX <=17 has the better win rate but lower total P&L** than the 17–20 bucket, so it is not a straightforward gate.
- `VIX <=17 + Positive HMM + Positive GEX` selects the **same 16 trades** as `VIX <=17` alone — every low-VIX Bocca entry was already in a positive regime with positive GEX. VIX adds no independent information here.
- For Bocca the HMM/Net GEX filters remain far stronger: skip Negative Volatile → +$2,375; Positive regimes only → +$2,540.

### Pending Items

1. **Update `bots/analysis_orb60_20260724.md`** with the VIX breakdown and the `VIX >= 15, skip NegTrend+NegGEX` rule.
2. **Update `bots/Bocca gap/analysis_bocca_gap.md`** — retire the 88.2% VIX claim and record that VIX is redundant with the regime filters for Bocca.
3. **Export the Bocca bot config** from the Bots tab. Needed for report sections 4 and 10; not needed for the overlays.
4. **Reconcile ORB-60 config versions to trade dates** (`v29` call spread vs `v33` put spread) — the -$410 loss is ~2.5x the other three and may be a config artefact rather than a regime effect.

## 2026-07-26

### Active Work

Overlay HMM regimes and direct Net GEX sign/percentile on the ORB-60 and Bocca paper-traded bots to identify regime/GEX filters that would have improved performance.

### Data Used

- ORB-60 live/paper trades: `bots/ORB-60/v33/ORB-60-Positions.csv` (24 closed trades through 2026-07-24)
- Bocca live/paper trades: `bots/Bocca/bocca - positions.csv` (50 closed trades through 2026-07-24)
- ORB-60 backtests: `bots/ORB-60/v33/ORB-60-SCS-Bscktest.csv` and `bots/ORB-60/v33/ORB-60-SPS-Backtest.csv`
- HMM labels and raw GEX snapshots: `gex.db` / `gex_strike_window`
- Pre-computed percentiles: `gex.db` / `percentile_history`
- VIX 5-min: `gex.db` / `vix_5min` (sparse — only two dates populated)
- Model version: `hmm-v2-20260724T145111Z` (day-bounded sequence decoding)

### Changes Made

1. **Created `analyze_orb60_hmm.py`**
   - Loads live ORB-60 positions, fetches the closest same-day HMM snapshot and raw GEX data at or before each trade entry, computes Net GEX from strikes, and joins the pre-computed Net GEX percentile.
   - Prints detailed trade-level table and aggregated performance summaries by HMM regime, Net GEX sign, Net GEX percentile bucket, and combined filter simulations.
   - Exports enriched trade data to `orb60_hmm_enriched.csv`.

2. **Created `analyze_hmm_by_hour.py`**
   - Computes HMM state distribution by hour of day across all snapshots since 2026-01-01.
   - Also breaks down the live ORB-60 trades by entry hour.
   - Output saved to `hmm_by_hour.csv`.

3. **Created `tmp_filter_check.py` (throwaway verification)**
   - Verified the proposed practical ORB-60 filter: trade 10:00–11:00 ET and skip Negative Trending entries unless Net GEX is Positive.

4. **Updated `bots/analysis_orb60_20260724.md`**
   - Replaced prior 23-trade / old-HMM analysis with the new 24-trade results and the new HMM model labels.
   - Added sections:
     - Outcomes by HMM Regime (new model)
     - Outcomes by Direct Net GEX Condition
     - Net GEX percentile bucket analysis
     - Combined HMM + Net GEX Filter Simulations
     - Updated loss review showing all 4 losses occurred in Negative Trending
     - Updated operating rules and bottom-line workflow

5. **Created `analyze_bocca_hmm.py`**
   - Mirrors the ORB-60 overlay for the Bocca iron condor bot.
   - Also fetches VIX at entry from `vix_5min` (largely unavailable in current DB).
   - Exports enriched trade data to `bocca_hmm_enriched.csv`.

6. **Updated `bots/Bocca gap/analysis_bocca_gap.md`**
   - Refreshed performance summary to 50 trades, +$1,345, 52.0% win rate.
   - Replaced the old 4-state HMM section with the new HMM + Net GEX overlay results.
   - Added Net GEX sign, percentile bucket, and combined filter simulation tables.
   - Added VIX data caveat and promoted HMM/Net GEX gating to the top recommendation.

### Key Findings

**ORB-60**

| Filter | Trades | Win Rate | Total P/L |
|---|---:|---:|---:|
| Live bot (no filter) | 24 | 83.3% | +$140 |
| Skip HMM Negative Trending | 12 | 91.7%* | +$545 |
| Trade only Positive GEX | 13 | 92.3% | +$460 |
| **Proposed: 10–11 ET, skip Neg Trending + Neg GEX** | **13** | **92.3%** | **+$450** |

\* Approximate from kept subset.

- All 4 losses occurred in the **Negative Trending** HMM regime.
- **Negative Trending + Negative GEX** produced nearly all the damage (~-$450); **Negative Trending + Positive GEX** was roughly flat to slightly positive.
- **First hour (09:30–10:30 ET)** is ~88% Negative Trending, so a strict regime gate would eliminate almost all ORB-60 setups.
- HMM state distribution shifts through the day: Negative Trending early, Positive Weakening mid-day, Positive Stable afternoon.
- Best practical ORB-60 rule: keep the 10:00–11:00 entry window and use Net GEX as a sub-filter inside Negative Trending rather than avoiding the regime entirely.

**Bocca Gap**

| Filter | Trades | Win Rate | Total P/L |
|---|---:|---:|---:|
| Live bot (no filter) | 50 | 52.0% | +$1,345 |
| Skip Negative Volatile | 42 | 61.9%* | **+$2,375** |
| Keep only Positive HMM regimes | 41 | 63.4%* | +$2,540 |
| Trade only Positive GEX | 36 | 63.9% | +$1,935 |

\* Win rates for kept subsets computed from regime-level rates.

- **Negative Volatile regime is the dominant loss driver:** 8 trades, 0 wins, -$1,030.
- **Positive Stable is the best regime:** 23 trades, 69.6% win rate, +$1,976.
- **Positive GEX strongly outperforms Negative GEX:** +$1,935 vs -$590.
- VIX-at-entry analysis could not be rerun because `vix_5min` is only populated for two dates in the current DB.

### Generated Artifacts

- `orb60_hmm_enriched.csv` — ORB-60 trade-level HMM label, Net GEX ($B), percentile, and P&L
- `bocca_hmm_enriched.csv` — Bocca trade-level HMM label, Net GEX ($B), percentile, VIX, and P&L
- `first_hour_hmm_histogram.csv` — per-day HMM state counts in 09:30–10:30 ET
- `hmm_by_hour.csv` — HMM state distribution by hour of day
- `tmp_filter_check.py` — verification of the proposed ORB-60 filter (can be deleted)

### Pending Items

- Continue paper trading with the proposed HMM + Net GEX filter to gather more observations per regime/GEX combination.
- Re-evaluate once 20+ additional trades have been collected, especially in Positive Stable and Negative Volatile puts.
- Backfill `vix_5min` so the Bocca VIX-at-entry analysis can be re-run and reconciled with the earlier VIX < 18 finding.

## 2026-07-23

### Active Work
Fix `/analysis` page errors, clarify narrative wording around missing gamma flip, improve historical-sync diagnostics, and clarify PCA / HMM feature dimensions.

### Changes Made

1. **Fixed `/api/analysis` 500 error and obsolete `snapshot` table references**
   - File: `@G:\My Drive\Colab Notebooks\optionalpha-monitor\gex_viewer.py`
   - Problem: `generate_thesis`, `load_gex_snapshot`, `get_spx_ohlc_from_db`, `_generate_daily_narrative`, and related helpers still queried the removed `snapshot` table, causing `sqlite3.OperationalError: no such table: snapshot`.
   - Fix: Rewrote them to use `gex_strike_window` for GEX data and `spx_ohlc_5min` for SPX OHLC. `load_gex_snapshot`/`load_live_snapshot` now derive all GEX metrics from the raw JSON and compute `flip` from strikes when the DB value is NULL.

2. **Fixed Trading Narrative regenerate/load error**
   - File: `@G:\My Drive\Colab Notebooks\optionalpha-monitor\gex_viewer.py`
   - Problem: `_generate_daily_narrative` queried the obsolete `snapshot` table, so regenerating the narrative returned an HTML error page that the frontend could not parse.
   - Fix: Updated the function to query `gex_strike_window` and call the updated `load_gex_snapshot` path.

3. **Improved narrative wording when `flip` is missing**
   - File: `@G:\My Drive\Colab Notebooks\optionalpha-monitor\gex_viewer.py`
   - The morning setup now displays `**Flip:** N/A (no sign change in window)` instead of `Flip: None`.
   - The thesis text is now conditional: when no flip exists it says "No clear gamma flip — fading strong directional moves until a flip develops." instead of referencing a missing flip point.

4. **Fixed `/api/dates` date picker endpoint**
   - File: `@G:\My Drive\Colab Notebooks\optionalpha-monitor\gex_viewer.py:8726-8746`
   - Problem: `api_dates()` called `DatesController.get_dates()`, but `DatesController` does not exist.
   - Fix: Replaced it with a direct SQLite query against `gex_strike_window` returning a sorted array of ISO date strings.

5. **Improved Load Missing Historical diagnostics**
   - File: `@G:\My Drive\Colab Notebooks\optionalpha-monitor\templates\gex_admin.html`
   - The admin page now renders a **Failed snapshots** table under the status line, showing the date/time and returned error for each failed item from `/api/sync-historical`.

6. **Clarified PCA / HMM Feature Dimensions**
   - File: `@G:\My Drive\Colab Notebooks\optionalpha-monitor\templates\ml.html`
   - Updated the PCA help popup text from "27 GEX features" to "47 GEX/feedback features" and from `PC4-PC27` to `PC4-PC47`, matching the current `_compute_pca` feature set.

7. **Investigated ORB-60 bot configuration**
   - Compared `bots/ORB-60_Put_Spread_-_high_low_price_v33 (1).csv` and `bots/ORB-60_Put_Spread_-_high_low_price_v34.csv`.
   - Only material change in v34 is the bot name (`ORB-60 40-Percent-Profit`) and removal of the extra `$50` profit exit in the Exit Options field.
   - Confirmed that Option Alpha's "50% of bid/ask" price setting is the SmartPricing **Final Price** set to 50% of the bid/ask spread, which prices the order at the midpoint.

### Server Status
- Flask app edits are saved but the running process must be restarted to load them.
- Hard restart command (run from `G:\My Drive\Colab Notebooks\optionalpha-monitor`):
  ```powershell
  Stop-Process -Name python -Force -ErrorAction SilentlyContinue; python gex_viewer.py --port 5050
  ```

### Pending Items
- Restart the Flask server and verify the `/analysis` narrative for `2026-07-17` regenerates without `Flip: None`.

## 2026-07-18

### Active Work
Update legacy machine-learning notebooks to use OptionAlpha SPX/GEX data and current library versions.

### Changes Made

1. **Created standalone `.py` adaptations of the ML notebooks**
   - All scripts live under `machine_learning_python\CODE\*_optionalpha.py` and read from `gex.db` (`spx_ohlc_5min` and `gex_strike_window`).
   - Verified end-to-end runs for data preprocessing, HMM regimes, HMM-in-practice, and XGBoost feature selection/binary classification.
   - Key finding: GEX attributes rank below volatility and moving-average features for direction prediction, confirming GEX is more useful for volatility/regime than directional price forecasting.

2. **Added `ML_Scripts_User_Guide.md`**
   - Location: `@G:\My Drive\Colab Notebooks\machine_learning_python\ML_Scripts_User_Guide.md`
   - Contains run instructions, package list, script walk-through, result interpretation, and application recommendations for the GEX viewer.

3. **Created `MASTER_MD_INDEX.md`**
   - Location: `@G:\My Drive\Colab Notebooks\optionalpha-monitor\MASTER_MD_INDEX.md`
   - Master index listing every markdown file in the project with its purpose, including design docs, session logs, bot analyses, auto-generated daily reports, and the ML scripts guide.

4. **Discovered existing ML integration in `gex_viewer.py`**
   - `gex_viewer.py` already trains `vol_regime` (WIDE/TIGHT) and `direction` models, stores them in `ml_models`, and exposes `/api/ml/*` endpoints.
   - Current model accuracy: `vol_regime` ~73.4%, `direction` ~52.6% (as of 2026-07-17).
   - This means the "first integration" of a volatility-regime signal is already implemented; the next step is to improve or expose it.

5. **Exposed ML signal on the `/analysis` page**
   - Added an ML signal card to `templates/analysis.html` that fetches `/api/ml/latest-signal` for the selected date.
   - Displays the current `vol_regime`, `direction`, `trade`, `confidence`, and historical viability rate alongside the existing EOD analysis.

6. **Fixed broken `/api/dates` endpoint**
   - `@G:\My Drive\Colab Notebooks\optionalpha-monitor\gex_viewer.py:8726-8746` was calling `DatesController.get_dates()`, but `DatesController` does not exist in the project.
   - Replaced it with a direct SQLite query against `gex_strike_window` returning sorted ISO date strings, which the `/analysis` and `/gex` pages expect as a plain array.
   - Also updated `templates/gex_viewer_simple.html` to accept either a plain array or the legacy `{dates: [...]}` object.

### Server Status
- Flask app not running on port 5050 during this session (no live data updates were performed).

### Pending Items
- Verify K-Means, PCA, deep-learning, and PPO scripts end-to-end when the database is not busy.
- Improve the existing GEX viewer `vol_regime` model:
  - Replace RandomForest with XGBoost for the vol_regime classifier and compare accuracy.
  - Add daily SPX/GEX features from the standalone scripts (MA_5, MA_20, Volatility_20, total_abs_gex, put_call_gex_ratio, total OI/volume) to the per-snapshot feature set.
  - Add feature-importance and model-diagnostics endpoints (`/api/ml/importance`, `/api/ml/shap`) so the ML tab can show what drives each prediction.
- Add an ML model retraining endpoint and schedule that rebuilds models automatically when `ml_labels` grows by ~5+ days.

## 2026-07-17

### Active Work
Bot analysis and Magnet Days tab bug fixes; documenting NEG_GAMMA signal source.

### Changes Made

1. **Fixed Magnet Days tab table synchronization in `templates/magnet.html`**
   - `clearAverages()` now also clears and re-renders the 12:00 Screen table (Table 2).
   - `computeAverages()` now calls `loadRows1200()` after `loadRows()` so both tables populate after a compute.

2. **Added standalone ML bot analysis scripts and reports**
   - `bocca_gap_analysis.py` / `analysis_bocca_gap.md` — Bocca Gap 0DTE iron condor (48 trades, 52.1% WR). Key finding: `range_expansion` (PM range / AM range) is the dominant loss predictor.
   - `analysis_orb60.md` — ORB-60 put/call spread bot (20 trades, 85% WR). Key finding: losses on narrow-ORB, gap-down, false-breakout days.

3. **Documented `NEG_GAMMA` trade signal rationale source**
   - Located in `gex_viewer.py` lines 412-421 (`setup_type == "NEG_GAMMA"` branch).
   - Rationale string is built from `net_gex` value, `flip` level, and static caution text.

### Server Status
- Flask app running at `http://127.0.0.1:5050`
- Start command (run from `G:\My Drive\Colab Notebooks\optionalpha-monitor`):
  ```powershell
  python gex_viewer.py --port 5050
  ```

### Pending Items
- Review bot analysis recommendations and update OptionAlpha scanner filters if desired.
- Decide whether to implement VIX <= 18 / AM return filters in Bocca Gap config.
- Consider widening Bocca Gap IC wings or reducing stop loss from 90% to 60-70%.

## 2026-07-10

### Active Work
Fixing Flip display and related historical-sync issues on the `/gex` page.

### Changes Made

1. **Fixed historical sync crash for RTH snapshots**
   - File: `gex_viewer.py` (line ~9960)
   - Problem: `calculate_key_strike_stats(window_strikes)` was missing the required `uprice` argument, causing `sync_historical_gex` to fail for every RTH time slot.
   - Fix: `calculate_key_strike_stats(window_strikes, uprice)`

2. **Added `flip` to `/api/gex/snapshots` response**
   - File: `controllers/gex_controller.py`
   - `GexController.get_gex_snapshots()` now computes `flip` on-the-fly via `calculate_flip_level(strikes)` and includes it in the JSON response.

3. **Made `/api/snapshots/summary` compute `flip` on-the-fly**
   - File: `gex_viewer.py` (route `/api/snapshots/summary`)
   - Removed dependency on the stored `flip` column; calculates it from strike data instead.

4. **Reverted `calculate_flip_level` extrapolation**
   - File: `controllers/gex_calculations.py`
   - Decision: keep the original semantics — flip only exists when cumulative net GEX crosses zero inside the 40-strike window. One-sided windows show `--` in the Flip column.

5. **Re-fetched 2026-07-08 15:55 record**
   - Deleted the partial record and re-ran `/api/sync-historical?mode=datetime&date=2026-07-08&time=1555`.
   - Verified it now appears in `/api/gex/snapshots?date=2026-07-08` with 16 rows and HMM label `Negative Trending`.

### Server Status
- Flask app running at `http://127.0.0.1:5050`
- Start command (run from `G:\My Drive\Colab Notebooks\optionalpha-monitor`):
  ```powershell
  python gex_viewer.py --port 5050
  ```

### Pending Item
- Compare current commit `15ea8d993c3bcac913562341cb28b0283b41a3d4` with branched ML work at `a10051f5da23f62c899060597191e73ff202606b` and identify functionality in the latter needed in the former.
  - Outstanding command (run from `G:\My Drive\Colab Notebooks\optionalpha-monitor`):
    ```powershell
    git log --oneline a10051f5da23f62c899060597191e73ff202606b ^15ea8d993c3bcac913562341cb28b0283b41a3d4
    ```
