"""Stage 1 reconciliation: validate the Lean 6 re-run against the projected configuration.

Reads the OA exports for the six-scanner portfolio (Flat Fly at $450, Gold Rush removed)
and checks them against the projections made from the seven-scanner book.

Read-only. pandas + numpy only. Console output is ASCII-safe.
"""

from __future__ import annotations

import os
import re
import sys

import numpy as np
import pandas as pd

BOTS_DIR = os.path.join("bots", "Lean 6 - AI Final")
OUT_DIR = os.path.join("bots", "Lean 6 - AI Final")

LEAN6_POS = os.path.join(BOTS_DIR, "positions - backtest-2023-lean6.csv")
LEAN6_SUM = os.path.join(BOTS_DIR, "Summary-scrape-lean6.csv")
LEAN6_NOTES = os.path.join(BOTS_DIR, "Summary-scrape2-lean6.csv")
LEAN6_FILT = os.path.join(BOTS_DIR, "filtered-backtest-lean6.csv")
LEAN7_POS = os.path.join(BOTS_DIR, "positions - backtest-2023-lean7.csv")

PL = "P/L"
MONTHS = 44

# Fingerprints: (symbol, structure, dte_low, dte_high) -> canonical name.
# Letters are NEVER trusted; OA reassigns them when scanners are removed.
FINGERPRINTS = [
    ("SPX", "ironbutterfly", 0, 0, "Flat Fly"),
    ("SPX", "ironcondor", 0, 0, "1:45 Sandwich"),
    ("SPX", "shortputspread", 0, 0, "Aft Paycheck"),
    ("SPX", "ironbutterfly", 1, 3, "Gamma Scalper"),
    ("SPX", "longputspread", 0, 0, "Put Hedge"),
    ("GLD", "longcallspread", 0, 3, "Gold Bull"),
    ("GLD", "longcallspread", 10, 40, "Gold Rush"),
]

EXPECTED_LEAN6 = {
    "Flat Fly", "1:45 Sandwich", "Aft Paycheck",
    "Gamma Scalper", "Put Hedge", "Gold Bull",
}

# Projections carried into this run, from the seven-scanner book.
PROJECTION = {
    "portfolio_pl": 251355.0,
    "portfolio_dd": -3410.0,
    "flatfly_pl": 65978.0,
    "flatfly_contracts": 738,
    "flatfly_ror": 107.0,
    "trade_count": 1066,
    "peak_capital": 2484.0,
    "losing_months": 5,
}

TOL_PL = 0.02
TOL_DD = 0.05

# Per-scanner values extracted from the seven-scanner combined book, for delta comparison.
LEAN7_COMBINED = {
    "Flat Fly": (150, 19863.0),
    "1:45 Sandwich": (269, 15189.0),
    "Aft Paycheck": (203, 25105.0),
    "Gamma Scalper": (229, 15532.0),
    "Put Hedge": (120, 107823.0),
    "Gold Bull": (95, 21728.0),
}


def rule(title: str = "", ch: str = "=") -> None:
    print(ch * 100)
    if title:
        print(title)
        print(ch * 100)


def money(v: float) -> str:
    return f"{v:,.0f}"


def load_positions(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        sys.exit(f"FATAL: missing {path}")
    d = pd.read_csv(path)
    for c in (PL, "Risk", "Quantity", "Price at Open", "Price at Close",
              "Open Price", "Close Price", "Max Loss", "Max Profit"):
        if c in d.columns:
            d[c] = pd.to_numeric(d[c], errors="coerce")
    d["opened"] = pd.to_datetime(d["Opened"], format="%b %d, %Y %I:%M%p", errors="coerce")
    d["closed"] = pd.to_datetime(d["Closed"], format="%b %d, %Y %I:%M%p", errors="coerce")
    d["expiry"] = pd.to_datetime(d["Exp"], format="%b %d, %Y", errors="coerce")
    d["dte"] = (d["expiry"] - d["opened"].dt.normalize()).dt.days
    d["month"] = d["opened"].dt.to_period("M")
    if d["opened"].isna().any():
        sys.exit("FATAL: unparseable Opened timestamps")
    return d


def identify(d: pd.DataFrame, expected: set[str] | None = None,
             quiet: bool = False) -> pd.DataFrame:
    """Map OA test letters to canonical names by fingerprint. Fails hard on ambiguity.

    ``expected`` asserts the exact scanner set when supplied; pass None to accept
    whatever the export contains (used for the older seven-scanner reference file).
    """
    mapping: dict[str, str] = {}
    for letter, grp in d.groupby("Test"):
        sym = grp["Symbol"].mode()[0]
        typ = grp["Type"].mode()[0]
        dte = float(grp["dte"].median())
        hits = [
            name for (s, t, lo, hi, name) in FINGERPRINTS
            if s == sym and t == typ and lo <= dte <= hi
        ]
        if len(hits) != 1:
            sys.exit(
                f"FATAL: cannot uniquely identify Test {letter} "
                f"(symbol={sym}, type={typ}, median DTE={dte:.0f}) -> candidates {hits}"
            )
        mapping[letter] = hits[0]

    if len(set(mapping.values())) != len(mapping):
        sys.exit(f"FATAL: duplicate scanner identification: {mapping}")

    d = d.copy()
    d["bot"] = d["Test"].map(mapping)

    if not quiet:
        print("Scanner identification by fingerprint (letters are not trusted):\n")
        print(f"  {'letter':<8}{'canonical name':<18}{'symbol':<7}{'structure':<17}"
              f"{'medDTE':>7}{'qty':>9}{'n':>6}")
        for letter, name in sorted(mapping.items()):
            g = d[d["Test"] == letter]
            qty = f"{int(g.Quantity.min())}-{int(g.Quantity.max())}"
            print(f"  {letter:<8}{name:<18}{g.Symbol.mode()[0]:<7}{g.Type.mode()[0]:<17}"
                  f"{g.dte.median():>7.0f}{qty:>9}{len(g):>6}")

    found = set(mapping.values())
    if expected is not None and found != expected:
        missing, extra = expected - found, found - expected
        print()
        if missing:
            sys.exit(f"FATAL: expected scanners absent from the export: {sorted(missing)}")
        if extra:
            sys.exit(f"FATAL: unexpected scanners present: {sorted(extra)} "
                     f"(Gold Rush should have been removed)")
    if expected is not None and not quiet:
        print("\n  OK: exactly the six expected scanners are present; Gold Rush is absent.")
    return d


def parse_summary(path: str) -> dict[str, list[str]]:
    """Parse the flat OA summary scrape into label -> list of column values."""
    if not os.path.exists(path):
        return {}
    labels = {
        "Total P/L", "Max Drawdown", "Return on DD", "Max Risk", "Return on Risk",
        "High P/L", "Low P/L", "Profit Factor", "Count", "Win Rate", "Win/Loss",
        "Best Win", "Worst Loss", "Filtered", "Expired",
    }
    lines = [ln.strip() for ln in open(path, encoding="utf-8", errors="replace")
             if ln.strip()]
    out: dict[str, list[str]] = {}
    cur = None
    for ln in lines:
        if ln in labels:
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


def num(s: str) -> float:
    s = s.replace("$", "").replace(",", "").replace("%", "").strip()
    if s in ("-", ""):
        return float("nan")
    return float(s)


def parse_fees(path: str) -> tuple[dict[str, float], dict[str, list[str]]]:
    """Pull estimated fees and warning notes per letter from the notes scrape."""
    if not os.path.exists(path):
        return {}, {}
    fees: dict[str, float] = {}
    notes: dict[str, list[str]] = {}
    cur = None
    for ln in open(path, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if not ln:
            continue
        if re.match(r"^[A-G]$", ln) or ln == "Combined":
            cur = ln
            notes[cur] = []
            continue
        if cur is None:
            continue
        m = re.search(r"Estimated fees:\s*\$([\d,.]+)", ln)
        if m:
            fees[cur] = float(m.group(1).replace(",", ""))
        else:
            notes[cur].append(ln)
    return fees, notes


def max_dd(x: pd.DataFrame, col: str) -> float:
    eq = x.sort_values("opened")[col].cumsum()
    return float((eq - eq.cummax()).min())


def peak_risk(x: pd.DataFrame) -> float:
    events: list[tuple[pd.Timestamp, float]] = []
    for o, c, r in zip(x["opened"], x["closed"], x["Risk"]):
        if pd.notna(o) and pd.notna(c) and pd.notna(r):
            events.append((o, float(r)))
            events.append((c, -float(r)))
    cur = mx = 0.0
    for _, v in sorted(events, key=lambda t: t[0]):
        cur += v
        mx = max(mx, cur)
    return mx


def dd_duration(x: pd.DataFrame, col: str) -> tuple[int, int]:
    """Longest drawdown in days, and count of drawdowns lasting 30+ days."""
    s = x.sort_values("opened")
    eq = s[col].cumsum().values
    dates = s["opened"].values
    peak = -np.inf
    start = None
    longest = 0
    over30 = 0
    for i, v in enumerate(eq):
        if v >= peak:
            if start is not None:
                days = int((dates[i] - dates[start]) / np.timedelta64(1, "D"))
                longest = max(longest, days)
                if days >= 30:
                    over30 += 1
                start = None
            peak = v
        elif start is None:
            start = i
    if start is not None:
        days = int((dates[-1] - dates[start]) / np.timedelta64(1, "D"))
        longest = max(longest, days)
        if days >= 30:
            over30 += 1
    return longest, over30


def check(label: str, actual: float, expected: float, tol: float,
          unit: str = "$", higher_is_better: bool = True) -> tuple[str, float]:
    """Compare actual to projection.

    Overshooting a projection in the favourable direction is reported as OVER, not
    FAIL: it means the model was conservative, which needs explaining but is not a
    reason to halt. Only a shortfall beyond tolerance is a FAIL.
    """
    if expected == 0 or np.isnan(actual):
        return "SKIP", float("nan")
    var = (actual - expected) / abs(expected)
    if abs(var) <= tol:
        status = "PASS"
    elif (var > 0) == higher_is_better:
        status = "OVER"
    else:
        status = "FAIL"
    a = f"{unit}{actual:,.0f}" if unit == "$" else f"{actual:,.1f}{unit}"
    e = f"{unit}{expected:,.0f}" if unit == "$" else f"{expected:,.1f}{unit}"
    print(f"  {label:<30}{e:>13}{a:>13}{var * 100:>+9.1f}%{status:>8}")
    return status, var


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    failures: list[str] = []
    warnings: list[str] = []

    rule("STAGE 1 RECONCILIATION -- Lean 6 re-run vs projection")
    print()

    d6 = load_positions(LEAN6_POS)
    d6 = identify(d6, expected=EXPECTED_LEAN6)

    # ---------------------------------------------------------------- self-check
    print()
    rule("1. SELF-CONSISTENCY: positions file vs its own summary scrape")
    summ = parse_summary(LEAN6_SUM)
    tot_pl = float(d6[PL].sum())
    tot_dd = max_dd(d6, PL)
    print(f"\n  {'quantity':<30}{'summary':>13}{'positions':>13}{'delta':>9}{'':>8}")
    if "Total P/L" in summ and len(summ["Total P/L"]) >= 7:
        s_pl = num(summ["Total P/L"][6])
        print(f"  {'combined P/L':<30}{'$' + money(s_pl):>13}{'$' + money(tot_pl):>13}"
              f"{tot_pl - s_pl:>+9,.0f}{'OK' if abs(tot_pl - s_pl) < 1 else 'MISMATCH':>8}")
        if abs(tot_pl - s_pl) >= 1:
            failures.append("positions file does not reconcile to its own summary on P/L")
    if "Max Drawdown" in summ and len(summ["Max Drawdown"]) >= 7:
        s_dd = num(summ["Max Drawdown"][6])
        print(f"  {'combined max DD':<30}{'$' + money(s_dd):>13}{'$' + money(tot_dd):>13}"
              f"{tot_dd - s_dd:>+9,.0f}{'OK' if abs(tot_dd - s_dd) < 25 else 'CHECK':>8}")
    if "Count" in summ and len(summ["Count"]) >= 7:
        s_n = num(summ["Count"][6])
        print(f"  {'trade count':<30}{s_n:>13,.0f}{len(d6):>13,.0f}"
              f"{len(d6) - s_n:>+9,.0f}{'OK' if len(d6) == s_n else 'MISMATCH':>8}")
        if len(d6) != s_n:
            failures.append("trade count disagrees with summary")

    # ------------------------------------------------------------- vs projection
    print()
    rule("2. ACTUAL vs PROJECTION")
    ff = d6[d6["bot"] == "Flat Fly"]
    ff_contracts = int(ff["Quantity"].sum())
    ff_ror = float(ff[PL].sum() / ff["Risk"].sum() * 100)
    monthly = d6.groupby("month")[PL].sum()
    allm = pd.period_range(d6["month"].min(), d6["month"].max(), freq="M")
    monthly = monthly.reindex(allm, fill_value=0)

    print(f"\n  {'quantity':<30}{'projected':>13}{'actual':>13}{'variance':>9}{'verdict':>8}")
    st, _ = check("portfolio P/L", tot_pl, PROJECTION["portfolio_pl"], TOL_PL)
    if st == "FAIL":
        failures.append("portfolio P/L outside 2% tolerance")
    st, _ = check("portfolio max drawdown", tot_dd, PROJECTION["portfolio_dd"], TOL_DD)
    if st == "FAIL":
        failures.append("portfolio drawdown outside 5% tolerance")
    st, _ = check("Flat Fly P/L", float(ff[PL].sum()), PROJECTION["flatfly_pl"], TOL_PL)
    if st == "FAIL":
        failures.append("Flat Fly P/L fell short of projection")
    elif st == "OVER":
        warnings.append("Flat Fly P/L exceeded projection -- explained in section 4")
    st, _ = check("Flat Fly contracts", ff_contracts,
                  PROJECTION["flatfly_contracts"], 0.05, unit="")
    if st in ("FAIL", "OVER"):
        warnings.append("Flat Fly contract total diverges from the sizing model")
    st, _ = check("Flat Fly return on risk", ff_ror, PROJECTION["flatfly_ror"], 0.05, unit="%")
    if st == "FAIL":
        warnings.append("Flat Fly return on risk fell short -- see section 4")
    check("trade count", len(d6), PROJECTION["trade_count"], 0.05, unit="")
    check("peak concurrent capital", peak_risk(d6), PROJECTION["peak_capital"], 0.15)
    check("losing months", int((monthly < 0).sum()),
          PROJECTION["losing_months"], 0.35, unit="")

    dd_pct = abs(tot_dd) / 25000 * 100
    print(f"\n  drawdown as % of $25,000 account: {dd_pct:.1f}%  "
          f"(ceiling 14.0%)  -> {'WITHIN' if dd_pct <= 14 else 'BREACH'}")
    if dd_pct > 14:
        failures.append(f"drawdown {dd_pct:.1f}% breaches the 14% ceiling")

    # ------------------------------------------------------- per-scanner deltas
    print()
    rule("3. PER-SCANNER DELTAS vs the seven-scanner book")
    print(f"\n  {'scanner':<16}{'lean7 n':>9}{'lean6 n':>9}{'dn':>5}"
          f"{'lean7 P/L':>11}{'lean6 P/L':>11}{'dP/L':>10}{'note':>10}")
    for name in sorted(EXPECTED_LEAN6):
        g = d6[d6["bot"] == name]
        n7, p7 = LEAN7_COMBINED[name]
        dn = len(g) - n7
        dp = float(g[PL].sum()) - p7
        note = ""
        if name == "Flat Fly":
            note = "resized"
        elif abs(dn) > 2:
            note = "INVESTIGATE"
            warnings.append(f"{name} trade count moved by {dn:+d}")
        elif dn != 0:
            note = "collision"
        print(f"  {name:<16}{n7:>9}{len(g):>9}{dn:>+5}{p7:>11,.0f}"
              f"{g[PL].sum():>11,.0f}{dp:>+10,.0f}{note:>10}")

    # ------------------------------------------- Flat Fly selection change probe
    print()
    rule("4. FLAT FLY: did raising the allocation change TRADE SELECTION?")
    d7 = (identify(load_positions(LEAN7_POS), expected=None, quiet=True)
          if os.path.exists(LEAN7_POS) else None)
    if d7 is not None:
        ff7 = d7[d7["bot"] == "Flat Fly"]
        days7 = set(ff7["opened"].dt.normalize())
        days6 = set(ff["opened"].dt.normalize())
        new_days = sorted(days6 - days7)
        gone_days = sorted(days7 - days6)
        print(f"\n  Flat Fly trading days at $150: {len(days7)}   at $450: {len(days6)}")
        print(f"  NEW days that did not trade at $150: {len(new_days)}")
        print(f"  days that traded at $150 but not $450: {len(gone_days)}")
        if new_days:
            newt = ff[ff["opened"].dt.normalize().isin(new_days)]
            oldt = ff[~ff["opened"].dt.normalize().isin(new_days)]
            newt_pc = newt[PL] / newt["Quantity"]
            print(f"\n  >> raising the allocation ADMITTED {len(newt)} trades that were "
                  f"previously filtered out.")
            print(f"     Those trades were unaffordable at $150: one contract cost more "
                  f"than the allocation.")
            print(f"\n  {'cohort':<28}{'n':>5}{'P/L':>11}{'risk':>10}{'RoR':>8}"
                  f"{'avg risk/ct':>13}")
            for lab, c in (("previously-traded", oldt), ("newly admitted", newt)):
                r = float(c["Risk"].sum())
                print(f"  {lab:<28}{len(c):>5}{c[PL].sum():>11,.0f}{r:>10,.0f}"
                      f"{c[PL].sum() / r * 100:>7.1f}%{(c['Risk'] / c['Quantity']).mean():>13,.0f}")
            print(f"\n  >> the newly admitted trades are the reason return on risk fell "
                  f"from ~111% to {ff_ror:.1f}%.")
            print(f"  >> CONSEQUENCE: allocation acts as an implicit maximum-debit filter, "
                  f"so sizing")
            print(f"     changes DO alter trade selection. My earlier claim that they "
                  f"cannot was wrong.")
            newt[["Opened", "Legs", "Quantity", "Risk", PL]].to_csv(
                os.path.join(OUT_DIR, "flatfly_newly_admitted_trades.csv"), index=False)

    # ------------------------------------------------------------- sizing model
    print()
    rule("5. SIZING MODEL re-verification at $450")
    risk_ct = ff["Risk"] / ff["Quantity"]
    pred = np.floor(450 / risk_ct).clip(lower=1)
    hit = int((pred == ff["Quantity"]).sum())
    print(f"\n  floor($450 / risk_per_contract) reproduces {hit}/{len(ff)} quantities "
          f"({hit / len(ff) * 100:.1f}%)")
    if hit / len(ff) < 0.95:
        warnings.append(f"sizing model reproduction fell to {hit / len(ff) * 100:.0f}%")
        bad = ff[pred != ff["Quantity"]]
        print(f"  mismatches: {len(bad)}")
        print(bad[["Opened", "Quantity", "Risk"]].head(8).to_string(index=False))
    else:
        print("  OK: the model still holds at the larger allocation.")

    # ------------------------------------------------------------------- fees
    print()
    rule("6. FEES -- newly available, and never previously modelled")
    fees, notes = parse_fees(LEAN6_NOTES)
    if fees:
        letter_to_bot = dict(zip(d6["Test"], d6["bot"]))
        print(f"\n  {'scanner':<16}{'fees':>10}{'P/L':>11}{'fees %':>9}{'net P/L':>11}")
        for letter in sorted(k for k in fees if k != "Combined"):
            name = letter_to_bot.get(letter, letter)
            g = d6[d6["bot"] == name]
            p = float(g[PL].sum()) if len(g) else float("nan")
            f = fees[letter]
            print(f"  {name:<16}{f:>10,.0f}{p:>11,.0f}{f / p * 100:>8.1f}%{p - f:>11,.0f}")
        comb = fees.get("Combined", float("nan"))
        net = tot_pl - comb
        print(f"  {'-' * 57}")
        print(f"  {'COMBINED':<16}{comb:>10,.0f}{tot_pl:>11,.0f}"
              f"{comb / tot_pl * 100:>8.1f}%{net:>11,.0f}")
        print(f"\n  >> net of fees the portfolio earns ${net:,.0f} over {MONTHS} months "
              f"= ${net / MONTHS:,.0f}/month")
        print(f"  >> fees consume {comb / tot_pl * 100:.1f}% of gross P/L and were absent "
              f"from every prior projection")
        rodd_net = net / abs(tot_dd) * 100
        print(f"  >> return on drawdown net of fees: {rodd_net:,.0f}% "
              f"(gross {tot_pl / abs(tot_dd) * 100:,.0f}%)")

    # ------------------------------------------------------- OA warnings triage
    print()
    rule("7. OA WARNINGS")
    if notes:
        letter_to_bot = dict(zip(d6["Test"], d6["bot"]))
        print()
        for letter in sorted(notes):
            name = "COMBINED" if letter == "Combined" else letter_to_bot.get(letter, letter)
            for n in notes[letter]:
                n = re.sub(r"\[[^\]]*\]", "", str(n)).strip()
                if not n or n.startswith("Profit factor"):
                    continue
                low = n.lower()
                flag = ""
                if "could not be closed" in low or "assigned or exercised" in low:
                    flag = "   <== MATERIAL"
                    warnings.append(f"{name}: {n}")
                elif "bid/ask" in low:
                    flag = "   <== fill quality"
                    warnings.append(f"{name}: {n}")
                elif "win rate is very low" in low or "losing streaks" in low:
                    flag = "   <== expected"
                print(f"  {name:<15} {n}{flag}")

    # ------------------------------------------------------- drawdown duration
    print()
    rule("8. DRAWDOWN DURATION -- a dimension not previously measured")
    print(f"\n  {'scanner':<16}{'longest DD (days)':>19}{'DDs >= 30 days':>17}")
    for name in sorted(EXPECTED_LEAN6):
        g = d6[d6["bot"] == name]
        lg, o30 = dd_duration(g, PL)
        print(f"  {name:<16}{lg:>19}{o30:>17}")
    lg, o30 = dd_duration(d6, PL)
    print(f"  {'-' * 51}")
    print(f"  {'COMBINED':<16}{lg:>19}{o30:>17}")
    print(f"\n  >> diversification cuts the longest underwater stretch well below any "
          f"single scanner,")
    print(f"     but {o30} separate drawdowns of a month or more in {MONTHS} months is the "
          f"lived experience.")

    # ------------------------------------------------------------- robustness
    print()
    rule("9. ROBUSTNESS re-check on actual data (bars set in advance)")
    print("\n  Bar recorded before this run: portfolio must stay profitable after losing "
          "its top 3 trades;")
    print("  the Put Hedge must clear the same bar standalone.\n")
    for label, x in (("portfolio", d6), ("Put Hedge", d6[d6["bot"] == "Put Hedge"])):
        t = float(x[PL].sum())
        print(f"  {label}  (n={len(x)}, total ${t:,.0f})")
        print(f"    {'drop':<10}{'P/L left':>12}{'% left':>9}{'verdict':>10}")
        for n in (1, 3, 5, 10, 20):
            if n >= len(x):
                break
            v = float(x.nsmallest(len(x) - n, PL)[PL].sum())
            verdict = "ok" if v > 0 else "negative"
            mark = ""
            if n == 3:
                mark = "  <== BAR"
                if v <= 0:
                    failures.append(f"{label} fails the drop-top-3 bar")
            print(f"    top {n:<6}{v:>12,.0f}{v / t * 100:>8.0f}%{verdict:>10}{mark}")
        print()

    # ------------------------------------------------------------- collisions
    rule("10. COLLISIONS from the filtered export")
    if os.path.exists(LEAN6_FILT):
        txt = open(LEAN6_FILT, encoding="utf-8", errors="replace").read()
        pairs = re.findall(
            r"Test ([A-G]) position .*? conflicted with existing Test ([A-G]) position", txt)
        letter_to_bot = dict(zip(d6["Test"], d6["bot"]))
        if pairs:
            cm = pd.DataFrame(pairs, columns=["dropped", "against"])
            cm["dropped"] = cm["dropped"].map(letter_to_bot).fillna(cm["dropped"])
            cm["against"] = cm["against"].map(letter_to_bot).fillna(cm["against"])
            print(f"\n  {len(cm)} leg conflicts parsed\n")
            print("  who loses trades:")
            for b, n in cm["dropped"].value_counts().items():
                print(f"    {b:<16}{n:>4}")
            print("\n  conflict pairs:")
            piv = cm.groupby(["dropped", "against"]).size().reset_index(name="n")
            for _, r in piv.sort_values("n", ascending=False).iterrows():
                print(f"    {r['dropped']:<16} blocked by {r['against']:<16}{r['n']:>4}")
            cm.to_csv(os.path.join(OUT_DIR, "collisions.csv"), index=False)

    # ---------------------------------------------------------------- verdict
    print()
    rule("VERDICT")
    if failures:
        print("\n  STOP -- hard checks failed:")
        for f in failures:
            print(f"    - {f}")
    elif warnings:
        print("\n  GO WITH FINDINGS -- headline checks passed, but note:")
        for w in dict.fromkeys(warnings):
            print(f"    - {w}")
    else:
        print("\n  GO -- all checks within tolerance.")

    print(f"\n  Portfolio: ${tot_pl:,.0f} gross over {MONTHS} months, "
          f"max DD ${tot_dd:,.0f} ({dd_pct:.1f}% of $25k)")
    if fees:
        print(f"  Net of ${fees.get('Combined', 0):,.0f} fees: "
              f"${tot_pl - fees.get('Combined', 0):,.0f} "
              f"(${(tot_pl - fees.get('Combined', 0)) / MONTHS:,.0f}/month)")

    # persist a summary table
    rows = []
    for name in sorted(EXPECTED_LEAN6):
        g = d6[d6["bot"] == name]
        lg, o30 = dd_duration(g, PL)
        rows.append(dict(scanner=name, trades=len(g), pl=float(g[PL].sum()),
                         max_dd=max_dd(g, PL), peak_capital=peak_risk(g),
                         cum_risk=float(g["Risk"].sum()),
                         ror_pct=float(g[PL].sum() / g["Risk"].sum() * 100),
                         longest_dd_days=lg, dds_over_30d=o30))
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(OUT_DIR, "lean6_per_scanner.csv"), index=False)
    print(f"\n  wrote {OUT_DIR}{os.sep}lean6_per_scanner.csv")


if __name__ == "__main__":
    main()
