# Session Notes

## Markdown files reference

All markdown files in this project are indexed in `@G:\My Drive\Colab Notebooks\optionalpha-monitor\MASTER_MD_INDEX.md`.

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
