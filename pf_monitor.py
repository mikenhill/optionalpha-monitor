"""Weekly/monthly monitoring tool for the Lean 6 live portfolio.

Separate from the GEX tool. Reads OA live position logs, updated backtests,
and TradeStation balance/fees to produce a concise markdown summary comparing
live performance against backtest predictions, tracking drawdown against the
pre-committed $10k stop on $30k capital, and flagging only on pre-committed
thresholds.

Usage:
    python pf_monitor.py --live "bots/Lean 6 - AI Final/live-positions.csv"
                         --backtest "bots/Lean 6 - AI Final/positions - backtest-2023-lean6.csv"
                         --balance 30000 --fees 45.50
                         [--capital-in 0] [--capital-out 0]
                         [--config "bots/Lean 6 - AI Final/monitor-config.json"]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime

import numpy as np
import pandas as pd

import pf_core as C

# ─── live scanner name mapping ───────────────────────────────────────────────

LIVE_NAME_MAP = {
    "flat fly scanner": "Flat Fly",
    "1:45pm sandwich scanner": "1:45 Sandwich",
    "afternoon paycheck scanner": "Aft Paycheck",
    "gamma scalper scanner": "Gamma Scalper",
    "0dte put hedge scanner": "Put Hedge",
    "gold bull 1dte scanner": "Gold Bull",
}

# ─── config ──────────────────────────────────────────────────────────────────

DEFAULT_CONFIG = {
    "account": 30000.0,
    "stop": 10000.0,
    "stop_pct": 33.3,
    "ff_alloc": 150.0,
    "ph_alloc": 200.0,
    "dd_warn_pct": 14.0,       # pre-committed warning threshold
    "dd_stop_pct": 33.3,       # pre-committed stop threshold
    "min_trades_flag": 10,     # flag if any scanner has < this trades
    "win_rate_warn": {         # pre-committed per-scanner win rate floors
        "Flat Fly": 20.0,
        "1:45 Sandwich": 45.0,
        "Aft Paycheck": 75.0,
        "Gamma Scalper": 45.0,
        "Put Hedge": 3.0,
        "Gold Bull": 45.0,
    },
    "pf_warn": {               # pre-committed profit factor floors
        "Flat Fly": 1.5,
        "1:45 Sandwich": 1.2,
        "Aft Paycheck": 1.5,
        "Gamma Scalper": 1.0,
        "Put Hedge": 0.8,
        "Gold Bull": 2.0,
    },
}


def load_config(path: str | None) -> dict:
    if path and os.path.exists(path):
        with open(path) as f:
            cfg = DEFAULT_CONFIG.copy()
            cfg.update(json.load(f))
            return cfg
    return DEFAULT_CONFIG.copy()


def save_config(path: str, cfg: dict) -> None:
    with open(path, "w") as f:
        json.dump(cfg, f, indent=2)


# ─── live position loading ───────────────────────────────────────────────────

def load_live(path: str) -> pd.DataFrame:
    """Load OA live position export and map scanner names."""
    if not os.path.exists(path):
        sys.exit(f"FATAL: missing live positions file: {path}")
    d = pd.read_csv(path)
    d["bot"] = d["botName"].str.strip().str.lower().map(LIVE_NAME_MAP)
    unmapped = d[d["bot"].isna()]
    if len(unmapped):
        names = sorted(unmapped["botName"].dropna().unique())
        print(f"  WARNING: {len(unmapped)} trades with unmapped botName: {names}")
        d = d[d["bot"].notna()].copy()
    d["opened"] = pd.to_datetime(d["openDate"], errors="coerce")
    d["closed"] = pd.to_datetime(d["closeDate"], errors="coerce")
    d["expiration"] = pd.to_datetime(d["expiration"], errors="coerce")
    d["dte"] = (d["expiration"] - d["opened"].dt.normalize()).dt.days
    d["month"] = d["opened"].dt.to_period("M")
    d["pnl"] = pd.to_numeric(d["pnl"], errors="coerce")
    d["risk"] = pd.to_numeric(d["risk"], errors="coerce")
    d["quantity"] = pd.to_numeric(d["quantity"], errors="coerce")
    d["premium"] = pd.to_numeric(d["premium"], errors="coerce")
    d["ror"] = pd.to_numeric(d["ror"], errors="coerce")
    return d.sort_values("opened").reset_index(drop=True)


# ─── backtest prediction (sized to match live config) ────────────────────────

def sized_backtest(d: pd.DataFrame, ff_alloc: float, ph_alloc: float,
                   rates: dict[str, float]) -> pd.DataFrame:
    """Apply allocation-based sizing to backtest for apples-to-apples comparison."""
    other = d[~d.bot.isin(["Flat Fly", "Put Hedge"])]
    ff = d[d.bot == "Flat Fly"].copy()
    ff = ff[ff.risk_ct <= ff_alloc].copy()
    q = np.floor(ff_alloc / ff.risk_ct).clip(lower=1)
    ff["Quantity"] = q; ff["Risk"] = ff.risk_ct * q; ff[C.PL] = ff.pl_ct * q
    ph = d[d.bot == "Put Hedge"].copy()
    ph = ph[ph.risk_ct <= ph_alloc].copy()
    q2 = np.floor(ph_alloc / ph.risk_ct).clip(lower=1)
    ph["Quantity"] = q2; ph["Risk"] = ph.risk_ct * q2; ph[C.PL] = ph.pl_ct * q2
    out = pd.concat([other, ff, ph]).sort_values("opened").reset_index(drop=True)
    out["fee"] = out["bot"].map(rates).fillna(0.0) * out["Quantity"]
    out["pl_net"] = out[C.PL] - out["fee"]
    return out


# ─── metrics for live data ───────────────────────────────────────────────────

def live_metrics(d: pd.DataFrame, fees: float = 0.0) -> dict:
    """Compute aggregate metrics from live trades."""
    if not len(d):
        return {"n": 0}
    pl = float(d["pnl"].sum()) - fees
    wins = (d["pnl"] > 0).sum()
    n = len(d)
    eq = d.sort_values("opened")["pnl"].cumsum()
    dd = float((eq - eq.cummax()).min()) if len(eq) else 0.0
    gross_w = d.loc[d["pnl"] > 0, "pnl"].sum()
    gross_l = abs(d.loc[d["pnl"] <= 0, "pnl"].sum())
    pf = float(gross_w / gross_l) if gross_l else float("inf")
    return {
        "n": n,
        "pl_gross": float(d["pnl"].sum()),
        "fees": fees,
        "pl_net": pl,
        "win_rate": 100.0 * wins / n if n else 0.0,
        "profit_factor": pf,
        "max_dd": dd,
        "risk_total": float(d["risk"].sum()),
        "first_trade": d["opened"].min(),
        "last_trade": d["closed"].max(),
    }


def per_scanner_live(d: pd.DataFrame) -> pd.DataFrame:
    """Per-scanner summary from live trades."""
    rows = []
    for bot in C.LEAN6:
        g = d[d["bot"] == bot]
        if not len(g):
            rows.append({"scanner": bot, "n": 0, "pl": 0, "win_rate": 0,
                        "pf": 0, "avg_risk": 0, "ror": 0})
            continue
        w = (g["pnl"] > 0).sum()
        gw = g.loc[g["pnl"] > 0, "pnl"].sum()
        gl = abs(g.loc[g["pnl"] <= 0, "pnl"].sum())
        rows.append({
            "scanner": bot,
            "n": len(g),
            "pl": float(g["pnl"].sum()),
            "win_rate": 100.0 * w / len(g),
            "pf": float(gw / gl) if gl else float("inf"),
            "avg_risk": float(g["risk"].mean()),
            "ror": float(g["ror"].mean()) if g["ror"].notna().any() else 0.0,
        })
    return pd.DataFrame(rows)


def per_scanner_backtest(d: pd.DataFrame, col: str = "pl_net") -> pd.DataFrame:
    """Per-scanner summary from sized backtest."""
    rows = []
    for bot in C.LEAN6:
        g = d[d["bot"] == bot]
        if not len(g):
            rows.append({"scanner": bot, "n": 0, "pl_net": 0, "win_rate": 0, "pf": 0})
            continue
        w = (g[col] > 0).sum()
        gw = g.loc[g[col] > 0, col].sum()
        gl = abs(g.loc[g[col] <= 0, col].sum())
        rows.append({
            "scanner": bot,
            "n": len(g),
            "pl_net": float(g[col].sum()),
            "win_rate": 100.0 * w / len(g),
            "pf": float(gw / gl) if gl else float("inf"),
        })
    return pd.DataFrame(rows)


# ─── monthly comparison ──────────────────────────────────────────────────────

def monthly_comparison(live: pd.DataFrame, bt: pd.DataFrame,
                       col: str = "pl_net") -> pd.DataFrame:
    """Side-by-side monthly P/L: live vs backtest prediction.

    Only shows months where live trades exist — comparing against 44 months
    of backtest with no live data is noise.
    """
    live_mo = live.groupby("month")["pnl"].sum()
    bt_mo = bt.groupby("month")[col].sum()
    idx = sorted(live_mo.index)
    rows = []
    for m in idx:
        l = float(live_mo.get(m, 0.0))
        b = float(bt_mo.get(m, 0.0))
        rows.append({"month": str(m), "live": l, "backtest": b, "diff": l - b})
    return pd.DataFrame(rows)


# ─── equity curve & drawdown tracking ─────────────────────────────────────────

def equity_curve(live: pd.DataFrame, cfg: dict, start_balance: float,
                 capital_in: float = 0.0, capital_out: float = 0.0) -> pd.DataFrame:
    """Build equity curve from live trades + starting balance."""
    s = live.sort_values("opened").copy()
    s["cum_pl"] = s["pnl"].cumsum()
    s["equity"] = start_balance + capital_in - capital_out + s["cum_pl"]
    s["peak"] = s["equity"].cummax()
    s["drawdown"] = s["equity"] - s["peak"]
    s["dd_pct"] = s["drawdown"] / s["peak"] * 100
    return s[["opened", "closed", "bot", "pnl", "cum_pl", "equity",
              "peak", "drawdown", "dd_pct"]]


# ─── threshold checks ─────────────────────────────────────────────────────────

def check_thresholds(live_m: dict, per_sc: pd.DataFrame, eq: pd.DataFrame,
                     cfg: dict) -> list[str]:
    """Check pre-committed thresholds. Returns list of flags (empty = all clear)."""
    flags = []
    if live_m["n"] == 0:
        flags.append("NO TRADES: No live trades found in the provided data.")
        return flags

    # Drawdown check
    max_dd = float(eq["drawdown"].min()) if len(eq) else 0.0
    max_dd_pct = float(eq["dd_pct"].min()) if len(eq) else 0.0
    if abs(max_dd) >= cfg["stop"]:
        flags.append(
            f"STOP BREACHED: Drawdown ${max_dd:,.0f} ({max_dd_pct:.1f}%) "
            f"exceeds stop ${cfg['stop']:,.0f}."
        )
    elif abs(max_dd_pct) >= cfg["dd_warn_pct"]:
        flags.append(
            f"DD WARNING: Drawdown ${max_dd:,.0f} ({max_dd_pct:.1f}%) "
            f"exceeds {cfg['dd_warn_pct']:.0f}% warning threshold."
        )

    # Per-scanner checks
    for _, r in per_sc.iterrows():
        bot = r["scanner"]
        if r["n"] == 0:
            continue
        if r["n"] < cfg["min_trades_flag"]:
            flags.append(
                f"LOW TRADE COUNT: {bot} has only {r['n']} trades "
                f"(min {cfg['min_trades_flag']}). Too few to assess."
            )
        wr_floor = cfg["win_rate_warn"].get(bot, 0)
        if r["win_rate"] < wr_floor and r["n"] >= cfg["min_trades_flag"]:
            flags.append(
                f"WIN RATE BELOW FLOOR: {bot} win rate {r['win_rate']:.1f}% "
                f"< {wr_floor:.0f}% floor ({r['n']} trades)."
            )
        pf_floor = cfg["pf_warn"].get(bot, 0)
        if r["pf"] < pf_floor and r["n"] >= cfg["min_trades_flag"]:
            flags.append(
                f"PROFIT FACTOR BELOW FLOOR: {bot} PF {r['pf']:.2f} "
                f"< {pf_floor:.1f} floor ({r['n']} trades)."
            )

    return flags


# ─── report generation ───────────────────────────────────────────────────────

def generate_report(live: pd.DataFrame, bt_sized: pd.DataFrame, bt_raw: pd.DataFrame,
                    cfg: dict, balance: float, fees: float,
                    capital_in: float, capital_out: float) -> str:
    """Generate the markdown summary report."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    live_m = live_metrics(live, fees)
    per_sc = per_scanner_live(live)
    per_sc_bt = per_scanner_backtest(bt_sized)
    monthly_cmp = monthly_comparison(live, bt_sized)
    eq = equity_curve(live, cfg, balance, capital_in, capital_out)
    flags = check_thresholds(live_m, per_sc, eq, cfg)

    lines = []
    lines.append(f"# Lean 6 Monitor — {now}")
    lines.append("")
    lines.append(f"**Account:** ${balance:,.0f} | "
                 f"**Stop:** ${cfg['stop']:,.0f} ({cfg['stop_pct']:.1f}%) | "
                 f"**Flat Fly alloc:** ${cfg['ff_alloc']:.0f} | "
                 f"**Put Hedge alloc:** ${cfg['ph_alloc']:.0f}")
    lines.append("")

    # Flags
    lines.append("## Status")
    if not flags:
        lines.append("✅ **ALL CLEAR** — no pre-committed thresholds breached.")
    else:
        for f in flags:
            lines.append(f"🚩 {f}")
    lines.append("")

    # Summary
    if live_m["n"] > 0:
        max_dd = float(eq["drawdown"].min())
        max_dd_pct = float(eq["dd_pct"].min())
        cur_eq = float(eq["equity"].iloc[-1]) if len(eq) else balance
        lines.append("## Performance Summary")
        lines.append(f"| Metric | Value |")
        lines.append(f"|---|---|")
        lines.append(f"| Trades | {live_m['n']} |")
        lines.append(f"| Gross P/L | ${live_m['pl_gross']:,.0f} |")
        lines.append(f"| Fees | ${fees:,.0f} |")
        lines.append(f"| Net P/L | ${live_m['pl_net']:,.0f} |")
        lines.append(f"| Win rate | {live_m['win_rate']:.1f}% |")
        lines.append(f"| Profit factor | {live_m['profit_factor']:.2f} |")
        lines.append(f"| Current equity | ${cur_eq:,.0f} |")
        lines.append(f"| Max drawdown | ${max_dd:,.0f} ({max_dd_pct:.1f}%) |")
        lines.append(f"| Stop headroom | ${cfg['stop'] + max_dd:,.0f} "
                     f"({(1 - abs(max_dd)/cfg['stop'])*100:.0f}% of stop remaining) |")
        lines.append(f"| Period | {live_m['first_trade']:%Y-%m-%d} → "
                     f"{live_m['last_trade']:%Y-%m-%d} |")
        lines.append("")

    # Per-scanner — compare on per-trade average, not total (live has far fewer trades)
    lines.append("## Per-Scanner Health")
    lines.append("| Scanner | Live n | Live P/L | Live $/trade | Live WR | Live PF | "
                 "BT $/trade | BT WR | BT PF | Δ $/trade |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for _, r in per_sc.iterrows():
        bt_row = per_sc_bt[per_sc_bt["scanner"] == r["scanner"]].iloc[0]
        live_per = r["pl"] / r["n"] if r["n"] > 0 else 0.0
        bt_per = bt_row["pl_net"] / bt_row["n"] if bt_row["n"] > 0 else 0.0
        delta = live_per - bt_per if r["n"] > 0 else 0.0
        lines.append(
            f"| {r['scanner']} | {r['n']} | ${r['pl']:,.0f} | "
            f"${live_per:,.0f} | {r['win_rate']:.1f}% | {r['pf']:.2f} | "
            f"${bt_per:,.0f} | {bt_row['win_rate']:.1f}% | {bt_row['pf']:.2f} | "
            f"${delta:+,.0f} |"
        )
    lines.append("")

    # Monthly comparison
    if len(monthly_cmp):
        lines.append("## Monthly: Live vs Backtest Prediction")
        lines.append("| Month | Live P/L | Backtest P/L | Diff |")
        lines.append("|---|---|---|---|")
        for _, r in monthly_cmp.iterrows():
            lines.append(
                f"| {r['month']} | ${r['live']:,.0f} | "
                f"${r['backtest']:,.0f} | ${r['diff']:+,.0f} |"
            )
        lines.append("")

    # Equity curve snapshot
    if len(eq):
        lines.append("## Equity Curve (last 10 trades)")
        lines.append("| Opened | Scanner | P/L | Equity | Drawdown | DD% |")
        lines.append("|---|---|---|---|---|---|")
        for _, r in eq.tail(10).iterrows():
            lines.append(
                f"| {r['opened']:%Y-%m-%d} | {r['bot']} | "
                f"${r['pnl']:+,.0f} | ${r['equity']:,.0f} | "
                f"${r['drawdown']:,.0f} | {r['dd_pct']:.1f}% |"
            )
        lines.append("")

    # Learnings (data-driven only, compare on per-trade rate not totals)
    lines.append("## Learnings")
    if live_m["n"] > 0:
        learnings_added = False
        for _, r in per_sc.iterrows():
            if r["n"] < 5:
                continue
            bt_row = per_sc_bt[per_sc_bt["scanner"] == r["scanner"]].iloc[0]
            live_per = r["pl"] / r["n"]
            bt_per = bt_row["pl_net"] / bt_row["n"] if bt_row["n"] else 0
            if bt_per != 0:
                ratio = live_per / bt_per
                if ratio < 0.5 or ratio > 2.0:
                    direction = "outperforming" if ratio > 1 else "underperforming"
                    lines.append(
                        f"- **{r['scanner']}** is {direction} backtest per-trade average "
                        f"(${live_per:,.0f} vs ${bt_per:,.0f}, {ratio:.1f}x)."
                    )
                    learnings_added = True
            # Win rate comparison
            wr_delta = r["win_rate"] - bt_row["win_rate"]
            if abs(wr_delta) > 15 and r["n"] >= 5:
                direction = "higher" if wr_delta > 0 else "lower"
                lines.append(
                    f"- **{r['scanner']}** win rate is {direction} than backtest "
                    f"({r['win_rate']:.1f}% vs {bt_row['win_rate']:.1f}%)."
                )
                learnings_added = True
        # Drawdown context
        max_dd = float(eq["drawdown"].min())
        if abs(max_dd) > 0:
            lines.append(
                f"- Current max drawdown is ${max_dd:,.0f}, "
                f"using {abs(max_dd)/cfg['stop']*100:.1f}% of your stop."
            )
            learnings_added = True
        if not learnings_added:
            lines.append("- Live performance is within expected range of backtest "
                         "predictions across all scanners with sufficient trades.")
    else:
        lines.append("- No live trades to analyse yet.")
    lines.append("")

    # Recommendations (only on pre-committed thresholds)
    lines.append("## Recommendations")
    if not flags:
        lines.append("- No action required. All scanners within pre-committed thresholds.")
    else:
        for f in flags:
            if "STOP BREACHED" in f:
                lines.append("- **Stop triggered.** Cease trading and review.")
            elif "DD WARNING" in f:
                lines.append("- Drawdown warning. Monitor closely; no action required yet.")
            elif "WIN RATE" in f:
                bot = f.split(":")[1].split("win rate")[0].strip()
                lines.append(f"- {bot}: win rate below floor. "
                             "Review scanner settings or consider pausing.")
            elif "PROFIT FACTOR" in f:
                bot = f.split(":")[1].split("PF")[0].strip()
                lines.append(f"- {bot}: profit factor below floor. "
                             "Review scanner settings or consider pausing.")
            elif "LOW TRADE COUNT" in f:
                lines.append("- Insufficient trades for reliable assessment. Continue monitoring.")
    lines.append("")
    lines.append("---")
    lines.append(f"*Generated by pf_monitor.py at {now}*")

    return "\n".join(lines)


# ─── main ────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description="Lean 6 weekly/monthly monitor")
    ap.add_argument("--live", required=True, help="Path to OA live positions CSV")
    ap.add_argument("--backtest", default=C.LEAN6_POS,
                    help="Path to updated backtest positions CSV")
    ap.add_argument("--balance", type=float, default=30000.0,
                    help="TradeStation closing balance")
    ap.add_argument("--fees", type=float, default=0.0,
                    help="TradeStation fees/charges for the period")
    ap.add_argument("--capital-in", type=float, default=0.0,
                    help="Capital added to account during period")
    ap.add_argument("--capital-out", type=float, default=0.0,
                    help="Capital withdrawn from account during period")
    ap.add_argument("--config", default=None, help="Path to monitor config JSON")
    ap.add_argument("--output", default=None, help="Output markdown file path")
    args = ap.parse_args()

    cfg = load_config(args.config)

    # Load backtest and size to match live config
    print("Loading backtest...")
    bt_raw = C.load_lean6(quiet=False)
    rates = C.fee_rates(bt_raw)
    bt_sized = sized_backtest(bt_raw, cfg["ff_alloc"], cfg["ph_alloc"], rates)
    months = C.all_months(bt_sized)
    bt_m = C.metrics(bt_sized, "pl_net", months)

    # Load live
    print("\nLoading live positions...")
    live = load_live(args.live)
    if not len(live):
        print("  WARNING: No live trades found after mapping.")
    else:
        print(f"  {len(live)} trades, {live['bot'].nunique()} scanners")
        for bot in sorted(live["bot"].unique()):
            g = live[live["bot"] == bot]
            print(f"    {bot:<16} {len(g):>4} trades  P/L ${g['pnl'].sum():>10,.0f}")

    # Generate report
    report = generate_report(live, bt_sized, bt_raw, cfg, args.balance,
                             args.fees, args.capital_in, args.capital_out)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"\nReport written to {args.output}")
    else:
        print()
        print(report)


if __name__ == "__main__":
    main()
