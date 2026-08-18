# Reusable Bot Analysis Prompt

```text
Create a comprehensive Markdown performance and market-regime analysis for an Option Alpha bot by reading all inputs from the supplied bot directory.

## How to use this prompt

The human provides:

- The path to this prompt file.
- The path to a bot directory containing the inputs below.

Your job: read the directory, identify each file by name, execute the analysis protocol below, and write the final Markdown report.

## Objective

Produce a decision-ready report explaining:

1. Whether the bot should be used.
2. Which scanner(s), trade directions, and market regimes are suitable or unsuitable.
3. What conditions are associated with losses.
4. Whether the evidence supports changing the bot configuration.
5. Clear, conservative operating rules for when to enable, disable, or manually review the bot.

The report must be evidence-led. Do not claim statistical significance from a small sample. Clearly distinguish observed results from hypotheses or recommendations.

## Bot directory contents (read automatically)

Locate the bot directory from the path supplied by the human. Inside it you should find:

1. **Positions / trade log** (required)
   - Typical name: `*positions*.csv` or `* - positions.csv`
   - Expected useful fields where available:
     `botName`, `type`, `description`, `symbol`, `status`, `quantity`,
     `openPrice`, `closePrice`, `premium`, `pnl`, `returnPct`, `risk`,
     `openDate`, `closeDate`, `expiration`, `tags`,
     `underlyingOpen`, `underlyingClose`.

2. **HMM-enriched trade file** (required)
   - Typical name: `*_hmm_enriched_retrained.tsv` (or `*_hmm_enriched.tsv` produced by `analyze_bot_hmm.py` if it has not yet been retrained)
   - Produced by running `python analyze_bot_hmm.py "<bot-folder-name>"` and then `python re_enrich_bots.py`.
   - Shortcut: `python run_bot_analysis.py "<bot-folder-name>"` runs enrichment, re-enrichment, and Markdown report generation in one step.
   - Contains each closed trade matched to the latest same-day HMM regime, Net GEX sign/percentile, and VIX at entry.
   - The retrained version also includes:
     - `hmm_label_new` / `hmm_state_new` / `hmm_version_new` — the current HMM model output
     - `gex_total_pct`, `gex_above_pct`, `gex_above_call_pct`, `gex_profile_combined`, `gex_profile` — the 3-figure GEX profile metric
     - `hmm_dominance`, `hmm_kcs`, `hmm_key_call_vol`, `hmm_key2_call_vol`, `hmm_total_put_gex` — the raw 5 features the HMM is now using

3. **HMM console/text report** (required)
   - Typical name: `*_hmm_report.txt`
   - Contains the aggregated performance tables by HMM regime, Net GEX sign, Net GEX percentile bucket, and VIX bucket.

4. **Bot configuration export(s)** (required)
   - One CSV per scanner, usually named after the scanner (e.g., `*Call_Spread*_v*.csv`, `*Put_Spread*_v*.csv`, `*Bullish*_v*.csv`, `*Bearish*_v*.csv`).
   - These should describe scanner entry criteria, position criteria, underlying,
     strategy, strike selection, DTE/expiration, size, entry pricing, exits,
     filters, schedule, tags, and version/timestamp.

5. **Previous Markdown report** (optional)
   - Typical name: `analysis_*.md` or `analysis_*_YYYYMMDD.md`
   - If present, the new report must explicitly state whether it supersedes this file.

6. **SPX and VIX 5-minute data** (typically one level up, in `bots/spx-5min.csv` and `bots/vix-5min.csv`)
   - These are common data sources shared across all bots.
   - State clearly whether the data are true intraday bars or daily OHLC rows.
   - The standard `spx-5min.csv` export uses **US Central Time** timestamps and
     does not apply daylight-saving time. During US daylight-saving time, add one
     hour before aligning bars to US Eastern market time: for example, `08:35` in
     the CSV is `09:35 ET`. Apply the appropriate Central-to-Eastern conversion
     for the trade date before calculating an opening range, entry-time price,
     breakout, or any other intraday feature. State the conversion used in the
     report. Do not claim to calculate opening-range or intraday breakout features
     if the source has only one row per day.

7. **HMM regime source** (required)
   - `gex.db` in the project root, table `gex_strike_window(ndate, ntime, symbol, source, price, data, hmm_state, hmm_label)`
   - Match each trade to the latest same-day regime snapshot at or before the trade entry time. Use the stored `hmm_label`.

8. **Optional supporting data**
   - Economic calendar, bot notes, or additional GEX features if present.

If any required file is missing, report it clearly in the Data and Method section and do not fabricate data.

## Analysis Rules

### 1. Validate and prepare the data

- Include only closed trades unless explicitly instructed otherwise.
- State the final number of usable trades, date range, and exclusions.
- Parse entry/exit timestamps consistently.
- Identify each strategy/scanner/direction from the trade type, tags,
  description, and configuration files.
- Reconcile configuration versions with trade dates where possible.
- Flag any date/timezone uncertainty.
- Do not silently fill missing data.

### 2. Explain the actual current configuration

From the provided configuration exports, create a concise table per scanner:

| Setting | Scanner A | Scanner B | ... |
|---|---|---|---|

Include:
- Strategy and underlying
- Directional premise
- Entry criteria and exclusions
- Strike-selection rule
- Spread width
- Expiration/DTE
- Contract quantity
- Entry price logic
- Profit target(s)
- Stop loss
- Position criteria
- Tags/version/date

Then explain the strategy in plain English. State what market action the bot
expects after entry and what invalidates that premise.

### 3. Performance analysis

Calculate overall and per-scanner/strategy:

- Trade count
- Wins, losses, breakeven trades
- Win rate
- Total P&L
- Average P&L per trade
- Average win and average loss
- Profit factor, if calculable
- Largest win/loss
- Date range
- Consecutive losses, if supported
- Risk/reward or required breakeven win rate where applicable

Use tables. Do not treat a high win rate as sufficient if losses are much
larger than wins.

### 4. Market-context analysis

Using valid price data, calculate only supported measures:

- Opening gap from prior close
- Daily/intraday range
- Return from open to close
- High/low extensions
- Opening-range width and breakout direction only if true intraday bars exist
- Trend/reversal characteristics only if timestamps support them
- Strike breach depth where the short strike can be extracted reliably

Compare winners vs losses and identify recurring patterns. Include raw loss-day
details in a table.

### 5. HMM regime analysis

Use the stored HMM regime at the latest same-day snapshot at or before entry. If the retrained TSV is available, use `hmm_label_new`; otherwise fall back to `hmm_label` and state the model version.

The current HMM is trained on 5 features: `dominance`, `key2_call_vol`, `key_call_vol`, `kcs`, `total_put_gex` (see `hmm_dominance`, `hmm_key2_call_vol`, `hmm_key_call_vol`, `hmm_kcs`, `hmm_total_put_gex` in the retrained TSV). When interpreting a regime, consider the median or typical values of those 5 raw features for trades in that regime, plus the GEX profile (`gex_total_pct / gex_above_pct A / gex_above_call_pct C`).

For each regime, calculate:

| HMM regime | Trades | Wins | Win rate | Total P&L | Average P/L | Interpretation |
|---|---:|---:|---:|---:|---:|---|

Also break the table down by scanner/strategy/direction:

| HMM regime | Scanner / strategy | Trades | Win rate | Total P&L | Average P/L | Recommendation |
|---|---|---:|---:|---:|---:|---|

Requirements:
- State HMM coverage: matched trades / total trades.
- State the exact snapshot timing rule and `hmm_model_version` / `hmm_version_new` used.
- Flag regimes with insufficient observations.
- If a regime has zero trades, do not infer profitability or safety.
- Explain the potential hindsight limitation where historical HMM labels were
  sequence-decoded/backfilled using a full session.
- Treat the HMM as an additional permission filter, never as a standalone
  trading signal.

### 6. Recommendations

Provide conservative, directly actionable rules:

| Live condition | Scanner A | Scanner B | Action / reason |
|---|---|---|---|

Include:
- Regime-specific enable/disable guidance
- Missing or stale HMM-data guidance
- Event-day guidance
- Any direction-specific differences
- What existing bot rule must remain in place
- Proposed tests or filters, ranked by priority

Do not recommend changing a bot based on one trade. If evidence is weak, state
"collect more data" rather than inventing a hard threshold.

### 7. Limitations

Explicitly list:
- Trade sample size and regime subgroup sizes
- Missing data
- Whether price data were intraday or daily
- HMM hindsight/backfill limitations
- Paper-vs-live execution differences
- Configuration version uncertainty
- Any unverified assumptions

## Required Output

Create a new Markdown file inside the bot directory:

`analysis_<bot_name>_YYYYMMDD.md`

Use the bot directory name for `<bot_name>` and today's date for `YYYYMMDD`.

Use this structure:

1. Title, date, status, and sources
2. Executive decision
3. Data and method
4. Current bot/scanner configuration
5. Overall performance
6. Outcomes by HMM regime
7. Loss review
8. Market-context analysis
9. Recommended operating rules
10. Recommended configuration tests
11. Limitations
12. Bottom line

The report must explicitly state that it **supersedes** the previous report (if one was found in the bot directory).

## Quality Controls

Before finalizing:

- Verify totals in all tables reconcile to the trade log.
- Verify scanner subtotals reconcile to overall totals.
- Verify HMM-regime subtotals reconcile to matched-trade totals.
- Cite exact file paths used.
- Use dates in `YYYY-MM-DD` format.
- Use currency formatting consistently.
- Do not expose credentials, account identifiers, or secrets from any input.
- Keep conclusions factual and concise.
```

## Overarching user prompt (copy/paste this)

```text
Use the analysis protocol in `{PROMPT_FILE_PATH}` to analyze the bot in `{BOT_DIRECTORY_PATH}`. Read all files from that directory and the shared `bots/spx-5min.csv`, `bots/vix-5min.csv`, and project-root `gex.db` as needed, then produce the Markdown report described in the prompt and save it inside `{BOT_DIRECTORY_PATH}`.
```
