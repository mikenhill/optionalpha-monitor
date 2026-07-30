# Bocca / ORB-60 Position-Log Analysis — Step-by-Step Guide

**Purpose:** produce an up-to-date HMM + Net GEX + VIX overlay analysis of the Bocca and ORB-60 bot position logs, ending in a decision-ready Markdown report per bot.

---

## Step 1 — Update SPX and VIX data

- Export two TradeStation datasets, 5-minute bars:
  - `$SPX.X` → `G:\My Drive\Colab Notebooks\optionalpha-monitor\spx-5min.csv`
  - `$VIX.X` → `G:\My Drive\Colab Notebooks\optionalpha-monitor\vix-5min.csv`
- For a full historical backfill, set **first date = 2026-01-01**; for a routine refresh, export only the last 2 completed trading days plus any available current-day pre-market bars (with overlap — never a partial/incomplete final day).
- In TradeStation: set Timeframe to 5 minutes → Customize/First date → open the Data window → Select max data → Save to the paths above.
- Start the app if not already running:
  ```powershell
  python gex_viewer.py --port 5050
  ```
- Open `/spx` (SPX/VIX tab).
- Load `spx-5min.csv` in the SPX data-management section.
- Load `vix-5min.csv` in the VIX data-management section.
- **Note on overlap/re-imports:** the import is a **date-level replace**, not a naive insert — for every ET date present in the uploaded file, existing rows for that date are deleted and replaced by the file's rows. Re-uploading overlapping days is safe and will not error; just never upload a partial day over a previously complete one.
- Validate: check each section's stats/most-recent-date; confirm no unexpected gaps on dates you care about; confirm VIX/SPX timestamps land on the correct ET time (TradeStation `08:35` → ET `09:35` after the app's automatic +1-hour correction).

## Step 2 — Load historical GEX data

- Open `/gex-admin`.
- Run **Load Missing Historical** to sync any missing GEX snapshots into `gex_strike_window`.
- Note: this step only loads **raw GEX snapshots** — it does **not** compute HMM labels, Net GEX, or percentiles for newly-added dates.

## Step 3 — Check HMM label coverage (no action needed unless gaps are found)

- Confirm every RTH GEX snapshot (`ntime >= 935`) on dates relevant to your position logs already has a non-null `hmm_label`.
- **If coverage is already complete and the HMM model version is unchanged**, skip to Step 4.
- **If gaps exist** (new historical dates were loaded that predate the last HMM label backfill): retrain the HMM from `/gex-admin` (or the equivalent HMM training action). This automatically backfills `hmm_label` for all historical RTH snapshots.
- Do **not** retrain the separate volatility/direction ML models — they are unrelated to this analysis.

## Step 4 — Confirm the position-log cut-off

- Confirm the latest date in `ORB-60-Positions.csv` and `bocca - positions.csv`.
- Decide explicitly whether trades after that date are simply absent (no qualifying signal) or the export is stale — record this decision; do not silently assume either.

## Step 5 — Run the bot enrichment analyses

```powershell
cd "G:\My Drive\Colab Notebooks\optionalpha-monitor"
python analyze_orb60_hmm.py
python analyze_bocca_hmm.py
```

- Each script matches every closed trade to its latest same-day, at-or-before-entry HMM label, direct Net GEX (sign + percentile), and VIX close.
- **Outputs (all persisted to disk, nothing terminal-only):**
  - `bots\ORB-60\orb60_hmm_enriched.csv` / `bots\Bocca\bocca_hmm_enriched.csv` — per-trade enrichment (also the spreadsheet-ready file for Google Sheets).
  - `bots\ORB-60\orb60_hmm_report.txt` / `bots\Bocca\bocca_hmm_report.txt` — the full console output (performance by HMM regime, Net GEX sign, Net GEX percentile bucket, VIX bucket, and all filter simulations), timestamped, overwritten on every run.
- **Interpretation check before proceeding:** confirm no `UNKNOWN` HMM/GEX/VIX values, confirm HMM model version is consistent, and note the `hmm_ntime`/entry-time gap for any trade where it looks unusually large.
- This step is not just a data-quality check — it is the actual computation engine. The two `.txt` report files are the authoritative source for every number quoted in the final Markdown report; do not skip this step even if you don't need the enriched CSV for Sheets.

## Step 6 — Gather remaining report inputs

- Bot configuration exports (from the Option Alpha Bots tab) for each scanner — reconcile version/tag to trade dates.
- Prior report(s) to supersede, if any.
- SPX 5-minute data (`spx_ohlc_5min`) for market-structure checks (gap, opening-range, breach depth) — only for trade dates without prior structural analysis already on record.

## Step 7 — Generate the Markdown report

- Use the reusable prompt template:
  ```text
  G:\My Drive\Colab Notebooks\optionalpha-monitor\bots\BOT_ANALYSIS_REPORT_PROMPT.md
  ```
- Supply only the bot directory path. The prompt instructs the analyzer to locate the position log, HMM-enriched CSV, HMM `.txt` report, scanner configuration files, and any previous report from inside that directory, and to write the new report back into the same directory.
- State the data cut-off explicitly in the report (GEX/HMM/VIX date range vs. position-log date range).
- **Output:** a new dated Markdown file inside the bot directory, e.g.:
  ```text
  bots\ORB-60\analysis_ORB-60_YYYYMMDD.md
  bots\Bocca gap\analysis_Bocca gap_YYYYMMDD.md
  ```
- The report must explicitly state whether/what prior report it supersedes, and flag any input that was unavailable or carried forward unverified (e.g., a missing bot-config export).
