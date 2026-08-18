# Lean 6 Monitor — Resume Prompt

Copy and paste the text below into a new Cascade session.

---

## Part A: Get back up to speed

```
I am running the Lean 6 options portfolio on OptionAlpha. Read the following files to get up to speed on the analysis and decisions made:

1. Read `session_notes.md` — scroll to the "2026-08-17" section for the full session summary.
2. Read `bots/Lean 6 - AI Final/reconciliation.md` — Stage 1 reconciliation report.
3. Read `bots/Lean 6 - AI Final/stage2_findings.md` — Stage 2 significance and sizing findings.
4. Read `MASTER_MD_INDEX.md` — section "Lean 6 portfolio analysis and monitoring" for the full file inventory.

My configuration:
- 6 scanners: Flat Fly ($150 alloc), 1:45 Sandwich, Afternoon Paycheck, Gamma Scalper, 0DTE Put Hedge ($200 alloc), Gold Bull 1DTE
- Gold Rush dropped
- $30,000 account ($20,469 TradeStation + $9,500 reserve)
- Stop: $10,000 drawdown (33.3%)
- Monitoring tool: `pf_monitor.py` (separate from GEX app)

Do NOT re-run any analysis. Just read and confirm you understand the current state.
```

## Part B: Evaluate live positions (run after 1+ months of trading)

```
I have live trading data to evaluate. Here are my inputs:

1. OA live position log: [path to exported CSV, e.g. "bots/Lean 6 - AI Final/live-positions-YYYYMMDD.csv"]
2. Updated OA backtest (2023 to T-3): [path to updated backtest CSV, or use default]
3. TradeStation closing balance: $[amount]
4. TradeStation fees/charges this period: $[amount]
5. Capital added/withdrawn (if any): $[amount or 0]

Run the monitoring tool:
python pf_monitor.py --live "[live path]" --backtest "[backtest path]" --balance [amount] --fees [amount] --output "bots/Lean 6 - AI Final/monitor-report-YYYYMMDD.md"

Then read the generated report and:
1. Tell me which scanners are underperforming backtest by >50% on a per-trade basis
2. Tell me where the drawdown sits relative to the $10,000 stop
3. Flag any scanner below its pre-committed win rate or profit factor floor
4. Tell me if it's time to consider raising Flat Fly or Put Hedge allocations (only if account has grown meaningfully)
5. Do NOT give me advice that isn't based on the pre-committed thresholds in the report

If the account has grown and I want to test an allocation increase, run:
python pf_joint_sizing.py
and compare the new account size against the sizing frontier to check admitted-trade quality before raising.
```

## Quick reference

### Run the monitor
```bash
python pf_monitor.py \
  --live "bots/Lean 6 - AI Final/live-positions.csv" \
  --balance 30000 \
  --fees 45.50 \
  --output "bots/Lean 6 - AI Final/monitor-report.md"
```

### Test an allocation increase (after account growth)
```bash
python pf_joint_sizing.py
```
Then check: does the new config still keep P(>stop) at 0%? Does admitted-trade quality hold?

### Key thresholds (pre-committed)
- **$10,000 drawdown** → cease trading
- **14% drawdown** → monitor closely
- **Flat Fly win rate < 20%** (with ≥10 trades) → review
- **Aft Paycheck win rate < 75%** (with ≥10 trades) → review
- **Gamma Scalper PF < 1.0** (with ≥10 trades) → review
- **Min 10 trades** before assessing any scanner

### Files reference
| File | Purpose |
|---|---|
| `pf_monitor.py` | Live monitoring tool |
| `pf_joint_sizing.py` | Allocation sizing with bootstrap drawdown |
| `pf_core.py` | Shared core (loading, fees, metrics) |
| `bots/Lean 6 - AI Final/reconciliation.md` | Stage 1 findings |
| `bots/Lean 6 - AI Final/stage2_findings.md` | Stage 2 findings |
| `session_notes.md` | Full session log (2026-08-17 section) |
