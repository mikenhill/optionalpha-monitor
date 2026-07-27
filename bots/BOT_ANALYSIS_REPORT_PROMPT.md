# Reusable Bot Analysis Prompt

```text
Create a comprehensive Markdown performance and market-regime analysis for an Option Alpha bot.

## Objective

Produce a decision-ready report explaining:

1. Whether the bot should be used.
2. Which scanner(s), trade directions, and market regimes are suitable or unsuitable.
3. What conditions are associated with losses.
4. Whether the evidence supports changing the bot configuration.
5. Clear, conservative operating rules for when to enable, disable, or manually review the bot.

The report must be evidence-led. Do not claim statistical significance from a small sample. Clearly distinguish observed results from hypotheses or recommendations.

## Required Inputs

Use the following files. Confirm their schemas before analysis and report any unavailable or incompatible fields.

- **Bot trade export(s):**
  - `{TRADE_LOG_PATH_1}`
  - `{TRADE_LOG_PATH_2}`

  Expected useful fields where available:
  `botName`, `type`, `description`, `symbol`, `status`, `quantity`,
  `openPrice`, `closePrice`, `premium`, `pnl`, `returnPct`, `risk`,
  `openDate`, `closeDate`, `expiration`, `tags`,
  `underlyingOpen`, `underlyingClose`.

- **Bot configuration export(s):**
  - `{BOT_CONFIG_PATH_1}`
  - `{BOT_CONFIG_PATH_2}`

  These should describe scanner entry criteria, position criteria, underlying,
  strategy, strike selection, DTE/expiration, size, entry pricing, exits,
  filters, schedule, tags, and version/timestamp.

- **SPX / underlying price data:**
  - `{PRICE_DATA_PATH}`

  State clearly whether the data are true intraday bars or daily OHLC rows.
  The standard `spx-5min.csv` export uses **US Central Time** timestamps and
  does not apply daylight-saving time. During US daylight-saving time, add one
  hour before aligning bars to US Eastern market time: for example, `08:35` in
  the CSV is `09:35 ET`. Apply the appropriate Central-to-Eastern conversion
  for the trade date before calculating an opening range, entry-time price,
  breakout, or any other intraday feature. State the conversion used in the
  report. Do not claim to calculate opening-range or intraday breakout features
  if the source has only one row per day.

- **HMM regime source:**
  - `{GEX_DATABASE_PATH}`

  Preferred table/schema:
  `gex_strike_window(ndate, ntime, symbol, source, price, data, hmm_state, hmm_label)`

  Match each trade to the latest same-day regime snapshot at or before the
  trade entry time. Use the stored `hmm_label`.

- **Existing report to supersede, if any:**
  - `{PRIOR_REPORT_PATH_OR_NONE}`

- **Optional supporting data:**
  - `{ECONOMIC_CALENDAR_PATH_OR_NONE}`
  - `{VIX_DATA_PATH_OR_NONE}`
  - `{ADDITIONAL_GEX_FEATURE_DATA_PATH_OR_NONE}`
  - `{BOT_NOTES_OR_STRATEGY_DESCRIPTION}`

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

Use the stored HMM regime at the latest same-day snapshot at or before entry.

For each regime, calculate:

| HMM regime | Trades | Wins | Win rate | Total P&L | Average P&L | Interpretation |
|---|---:|---:|---:|---:|---:|---|

Also break the table down by scanner/strategy/direction:

| HMM regime | Scanner / strategy | Trades | Win rate | Total P&L | Average P&L | Recommendation |
|---|---|---:|---:|---:|---:|---|

Requirements:
- State HMM coverage: matched trades / total trades.
- State the exact snapshot timing rule used.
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
“collect more data” rather than inventing a hard threshold.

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

Create a new Markdown file at:

`{OUTPUT_REPORT_PATH}`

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

The report must explicitly state that it **supersedes** `{PRIOR_REPORT_PATH_OR_NONE}` when a prior report is supplied.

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
