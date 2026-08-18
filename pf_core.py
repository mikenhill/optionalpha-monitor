"""Shared core for the Lean 6 portfolio analysis suite.

Loading, fingerprint-based scanner identification, fee modelling and the metrics
engine used by every pf_* module. Read-only with respect to the OA exports.

Scanners are NEVER identified by OA's test letters: OA reassigns them whenever a
scanner is added or removed. Identification is by structural fingerprint and fails
hard on ambiguity.
"""

from __future__ import annotations

import os
import re
import sys

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------- paths

BOTS_DIR = os.path.join("bots", "Lean 6 - AI Final")
OUT_DIR = os.path.join("bots", "Lean 6 - AI Final")

LEAN6_POS = os.path.join(BOTS_DIR, "positions - backtest-2023-lean6.csv")
LEAN6_SUM = os.path.join(BOTS_DIR, "Summary-scrape-lean6.csv")
LEAN6_NOTES = os.path.join(BOTS_DIR, "Summary-scrape2-lean6.csv")
LEAN6_FILT = os.path.join(BOTS_DIR, "filtered-backtest-lean6.csv")
LEAN7_POS = os.path.join(BOTS_DIR, "positions - backtest-2023-lean7.csv")

PL = "P/L"
MONTHS = 44
ACCOUNT = 25_000.0
DD_CEILING_PCT = 14.0

# ------------------------------------------------------------------- fingerprints

# (symbol, structure, dte_low, dte_high, canonical name)
FINGERPRINTS = [
    ("SPX", "ironbutterfly", 0, 0, "Flat Fly"),
    ("SPX", "ironcondor", 0, 0, "1:45 Sandwich"),
    ("SPX", "shortputspread", 0, 0, "Aft Paycheck"),
    ("SPX", "ironbutterfly", 1, 3, "Gamma Scalper"),
    ("SPX", "longputspread", 0, 0, "Put Hedge"),
    ("GLD", "longcallspread", 0, 3, "Gold Bull"),
    ("GLD", "longcallspread", 10, 40, "Gold Rush"),
]

LEAN6 = ["Flat Fly", "1:45 Sandwich", "Aft Paycheck",
         "Gamma Scalper", "Put Hedge", "Gold Bull"]

# OA scanner titles, for reporting only. Never used for identification.
OA_TITLES = {
    "Flat Fly": "Flat Fly - $10 wide - .35% EM - M/W/F",
    "1:45 Sandwich": "1:45pm sandwich / $10 wide / No Wed / EMA 1 - 2x 0",
    "Aft Paycheck": "Afternoon Paycheck - M/Tu/F",
    "Gamma Scalper": "Overnight GEX Scalper - 15%/300 PT - 180% RR - 30 touch",
    "Put Hedge": "0DTE Put Hedge - W/T .10",
    "Gold Bull": "Gold Bull - 1DTE - 2x",
    "Gold Rush": "Gold Rush - 20DTE - 2x",
}

# Allocation-based scanners: quantity = floor(allocation / risk_per_contract).
# Everything else is fixed-contract. Raising an allocation also ADMITS trades that
# were previously filtered out for costing more than the allocation, so sizing is
# NOT pure leverage -- see pf_sizing.py.
ALLOCATION_BASED = {"Flat Fly": 450.0, "Put Hedge": 400.0}

# Estimated fees from Summary-scrape2-lean6.csv. Absent from the positions export,
# so they must be applied explicitly.
FEES_LEAN6 = {
    "Flat Fly": 2455.32,
    "1:45 Sandwich": 1001.72,
    "Aft Paycheck": 328.64,
    "Gamma Scalper": 1447.28,
    "Put Hedge": 548.26,
    "Gold Bull": 25.92,
}
FEES_COMBINED = 5592.26


# ------------------------------------------------------------------------ loading

def load_positions(path: str) -> pd.DataFrame:
    """Load an OA positions export and derive typed columns."""
    if not os.path.exists(path):
        sys.exit(f"FATAL: missing {path}")
    d = pd.read_csv(path)
    for c in (PL, "Risk", "Quantity", "Premium", "Open Price", "Close Price",
              "Price at Open", "Price at Close", "Max Loss", "Max Profit", "ROR"):
        if c in d.columns:
            d[c] = pd.to_numeric(d[c], errors="coerce")
    d["opened"] = pd.to_datetime(d["Opened"], format="%b %d, %Y %I:%M%p", errors="coerce")
    d["closed"] = pd.to_datetime(d["Closed"], format="%b %d, %Y %I:%M%p", errors="coerce")
    d["expiry"] = pd.to_datetime(d["Exp"], format="%b %d, %Y", errors="coerce")
    if d["opened"].isna().any():
        sys.exit(f"FATAL: unparseable Opened timestamps in {path}")
    d["dte"] = (d["expiry"] - d["opened"].dt.normalize()).dt.days
    d["month"] = d["opened"].dt.to_period("M")
    d["year"] = d["opened"].dt.year
    d["risk_ct"] = d["Risk"] / d["Quantity"]
    d["pl_ct"] = d[PL] / d["Quantity"]
    return d.sort_values("opened").reset_index(drop=True)


def identify(d: pd.DataFrame, expected: list[str] | None = None,
             quiet: bool = True) -> pd.DataFrame:
    """Attach canonical scanner names by structural fingerprint."""
    mapping: dict[str, str] = {}
    for letter, g in d.groupby("Test"):
        sym, typ = g["Symbol"].mode()[0], g["Type"].mode()[0]
        dte = float(g["dte"].median())
        hits = [n for (s, t, lo, hi, n) in FINGERPRINTS
                if s == sym and t == typ and lo <= dte <= hi]
        if len(hits) != 1:
            sys.exit(f"FATAL: Test {letter} ({sym}/{typ}/DTE {dte:.0f}) -> {hits}")
        mapping[letter] = hits[0]
    if len(set(mapping.values())) != len(mapping):
        sys.exit(f"FATAL: duplicate identification {mapping}")
    if expected is not None and set(mapping.values()) != set(expected):
        sys.exit(f"FATAL: scanner set mismatch. got {sorted(set(mapping.values()))}, "
                 f"expected {sorted(expected)}")
    d = d.copy()
    d["bot"] = d["Test"].map(mapping)
    if not quiet:
        print(f"  {'letter':<8}{'canonical':<17}{'symbol':<7}{'structure':<17}"
              f"{'DTE':>5}{'qty':>8}{'n':>6}")
        for lt, nm in sorted(mapping.items()):
            g = d[d["Test"] == lt]
            print(f"  {lt:<8}{nm:<17}{g.Symbol.mode()[0]:<7}{g.Type.mode()[0]:<17}"
                  f"{g.dte.median():>5.0f}"
                  f"{f'{int(g.Quantity.min())}-{int(g.Quantity.max())}':>8}{len(g):>6}")
    return d


def load_lean6(quiet: bool = True) -> pd.DataFrame:
    """Load and identify the six-scanner book, the canonical dataset."""
    return identify(load_positions(LEAN6_POS), expected=LEAN6, quiet=quiet)


# --------------------------------------------------------------------------- fees

def fee_rates(d: pd.DataFrame) -> dict[str, float]:
    """Empirical fee per contract per scanner.

    Derived rather than theorised because fee load depends on whether positions are
    closed or allowed to expire, which differs sharply between scanners.
    """
    out = {}
    for bot, f in FEES_LEAN6.items():
        g = d[d["bot"] == bot]
        ct = float(g["Quantity"].sum())
        out[bot] = f / ct if ct else 0.0
    return out


def apply_fees(d: pd.DataFrame, rates: dict[str, float] | None = None) -> pd.DataFrame:
    """Add per-trade fee and net P/L columns."""
    rates = rates or fee_rates(d)
    d = d.copy()
    d["fee"] = d["bot"].map(rates).fillna(0.0) * d["Quantity"]
    d["pl_net"] = d[PL] - d["fee"]
    return d


# ------------------------------------------------------------------------ metrics

def all_months(d: pd.DataFrame) -> pd.PeriodIndex:
    return pd.period_range(d["month"].min(), d["month"].max(), freq="M")


def monthly(x: pd.DataFrame, col: str = PL,
            index: pd.PeriodIndex | None = None) -> pd.Series:
    s = x.groupby("month")[col].sum()
    return s.reindex(index, fill_value=0.0) if index is not None else s


def max_dd(x: pd.DataFrame, col: str = PL) -> float:
    eq = x.sort_values("opened")[col].cumsum()
    return float((eq - eq.cummax()).min()) if len(eq) else 0.0


def peak_risk(x: pd.DataFrame) -> float:
    """Peak concurrent capital at risk, by interval sweep."""
    ev: list[tuple[pd.Timestamp, float]] = []
    for o, c, r in zip(x["opened"], x["closed"], x["Risk"]):
        if pd.notna(o) and pd.notna(c) and pd.notna(r):
            ev.append((o, float(r)))
            ev.append((c, -float(r)))
    cur = mx = 0.0
    for _, v in sorted(ev, key=lambda t: t[0]):
        cur += v
        mx = max(mx, cur)
    return mx


def dd_duration(x: pd.DataFrame, col: str = PL) -> tuple[int, int]:
    """Longest drawdown in days and the number lasting 30+ days."""
    s = x.sort_values("opened")
    if not len(s):
        return 0, 0
    eq = s[col].cumsum().to_numpy()
    dates = s["opened"].to_numpy()
    peak, start, longest, over30 = -np.inf, None, 0, 0
    for i, v in enumerate(eq):
        if v >= peak:
            if start is not None:
                days = int((dates[i] - dates[start]) / np.timedelta64(1, "D"))
                longest = max(longest, days)
                over30 += days >= 30
                start = None
            peak = v
        elif start is None:
            start = i
    if start is not None:
        days = int((dates[-1] - dates[start]) / np.timedelta64(1, "D"))
        longest = max(longest, days)
        over30 += days >= 30
    return longest, int(over30)


def profit_factor(x: pd.DataFrame, col: str = PL) -> float:
    w = x.loc[x[col] > 0, col].sum()
    l = abs(x.loc[x[col] <= 0, col].sum())
    return float(w / l) if l else float("inf")


def drop_top_n(x: pd.DataFrame, n: int, col: str = PL) -> float:
    if n >= len(x):
        return 0.0
    return float(x.nsmallest(len(x) - n, col)[col].sum())


def metrics(x: pd.DataFrame, col: str = PL,
            index: pd.PeriodIndex | None = None) -> dict:
    """Full metric set for a book or subset."""
    if not len(x):
        return {}
    mo = monthly(x, col, index)
    neg = mo[mo < 0]
    tot = float(x[col].sum())
    dd = max_dd(x, col)
    lg, o30 = dd_duration(x, col)
    cum_risk = float(x["Risk"].sum())
    return dict(
        n=len(x),
        pl=tot,
        pl_per_month=tot / len(mo) if len(mo) else np.nan,
        win_rate=100.0 * float((x[col] > 0).mean()),
        profit_factor=profit_factor(x, col),
        max_dd=dd,
        dd_pct_account=abs(dd) / ACCOUNT * 100.0,
        rodd=tot / abs(dd) * 100.0 if dd else np.nan,
        cum_risk=cum_risk,
        ror=tot / cum_risk * 100.0 if cum_risk else np.nan,
        peak_capital=peak_risk(x),
        pl_per_peak=tot / peak_risk(x) if peak_risk(x) else np.nan,
        losing_months=int((mo < 0).sum()),
        worst_month=float(mo.min()),
        best_month=float(mo.max()),
        sharpe=float(mo.mean() / mo.std() * np.sqrt(12)) if mo.std() else np.nan,
        # Sortino is retained for continuity but is unreliable at these sample
        # sizes: see pf_metrics_audit.py. Do not rank on it.
        sortino=float(mo.mean() / neg.std() * np.sqrt(12)) if len(neg) > 1 else np.nan,
        longest_dd_days=lg,
        dds_over_30d=o30,
        drop_top3=drop_top_n(x, 3, col),
        drop_top3_pct=drop_top_n(x, 3, col) / tot * 100.0 if tot else np.nan,
    )


# ------------------------------------------------------------------- OA summaries

SUMMARY_LABELS = {
    "Total P/L", "Max Drawdown", "Return on DD", "Max Risk", "Return on Risk",
    "High P/L", "Low P/L", "Profit Factor", "Count", "Win Rate", "Win/Loss",
    "Best Win", "Worst Loss", "Filtered", "Expired",
}


def parse_summary(path: str) -> dict[str, list[str]]:
    if not os.path.exists(path):
        return {}
    out: dict[str, list[str]] = {}
    cur = None
    for ln in open(path, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if not ln:
            continue
        if ln in SUMMARY_LABELS:
            cur = ln
            out[cur] = []
        elif ln in ("Stats", "Positions", "Averages", "Exits"):
            cur = None
        elif cur is not None:
            if re.match(r"^-?\$?[\d,.]+%?$|^-$|^\d+W / \d+L$", ln):
                out[cur].append(ln)
            else:
                cur = None
    return out


def to_num(s: str) -> float:
    s = str(s).replace("$", "").replace(",", "").replace("%", "").strip()
    return float("nan") if s in ("-", "") else float(s)


def parse_notes(path: str) -> tuple[dict[str, float], dict[str, list[str]]]:
    """Estimated fees and warning notes keyed by OA letter (or 'Combined')."""
    if not os.path.exists(path):
        return {}, {}
    fees: dict[str, float] = {}
    notes: dict[str, list[str]] = {}
    cur = None
    for ln in open(path, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if not ln:
            continue
        if re.fullmatch(r"[A-G]|Combined", ln):
            cur = ln
            notes[cur] = []
            continue
        if cur is None:
            continue
        m = re.search(r"Estimated fees:\s*\$([\d,.]+)", ln)
        if m:
            fees[cur] = float(m.group(1).replace(",", ""))
        else:
            notes[cur].append(re.sub(r"\[[^\]]*\]", "", ln).strip())
    return fees, notes


def parse_collisions(path: str = LEAN6_FILT,
                     d: pd.DataFrame | None = None) -> pd.DataFrame:
    """Leg conflicts parsed from the filtered export, mapped to canonical names."""
    if not os.path.exists(path):
        return pd.DataFrame(columns=["dropped", "against"])
    txt = open(path, encoding="utf-8", errors="replace").read()
    pairs = re.findall(
        r"Test ([A-G]) position .*? conflicted with existing Test ([A-G]) position", txt)
    cm = pd.DataFrame(pairs, columns=["dropped", "against"])
    if d is not None and len(cm):
        m = dict(zip(d["Test"], d["bot"]))
        cm["dropped"] = cm["dropped"].map(m).fillna(cm["dropped"])
        cm["against"] = cm["against"].map(m).fillna(cm["against"])
    return cm


# ------------------------------------------------------------------------- output

def rule(title: str = "", ch: str = "=", width: int = 100) -> None:
    print(ch * width)
    if title:
        print(title)
        print(ch * width)


def ensure_out() -> str:
    os.makedirs(OUT_DIR, exist_ok=True)
    return OUT_DIR


def self_check(d: pd.DataFrame, verbose: bool = True) -> bool:
    """Assert the positions export reconciles to its own summary scrape."""
    s = parse_summary(LEAN6_SUM)
    ok = True
    checks = []
    if s.get("Total P/L") and len(s["Total P/L"]) >= 7:
        exp, act = to_num(s["Total P/L"][6]), float(d[PL].sum())
        good = abs(exp - act) < 1
        checks.append(("combined P/L", exp, act, good))
        ok &= good
    if s.get("Max Drawdown") and len(s["Max Drawdown"]) >= 7:
        exp, act = to_num(s["Max Drawdown"][6]), max_dd(d)
        good = abs(exp - act) < 25
        checks.append(("combined max DD", exp, act, good))
        ok &= good
    if s.get("Count") and len(s["Count"]) >= 7:
        exp, act = to_num(s["Count"][6]), float(len(d))
        good = exp == act
        checks.append(("trade count", exp, act, good))
        ok &= good
    if verbose:
        for label, exp, act, good in checks:
            print(f"  {label:<20}{exp:>13,.0f}{act:>13,.0f}"
                  f"{'  OK' if good else '  MISMATCH':>12}")
    if not ok:
        sys.exit("FATAL: positions export does not reconcile to its summary scrape")
    return ok
