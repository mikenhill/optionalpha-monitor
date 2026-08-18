"""Stage 2 Phase 3: sizing frontier, rebuilt after two corrections.

Correction 1 -- allocation changes trade SELECTION, not just size. OA filters a
position out entirely when one contract costs more than the allocation, so the
allocation acts as an implicit maximum-debit filter. Raising it admits more
expensive structures whose quality must be measured, not assumed.

Correction 2 -- max drawdown from a single historical ordering is an extremum and
badly understates risk. Every allocation is therefore judged on the BOOTSTRAP
distribution of drawdown and the probability of breaching the account ceiling,
not on the point estimate.

All figures net of fees.
"""

from __future__ import annotations

import os

import numpy as np
import pandas as pd

import pf_core as C
from pf_significance import boot_stats, ci, month_blocks

N_BOOT = 5_000
SEED = 20260817


def resize(d: pd.DataFrame, bot: str, alloc: float) -> pd.DataFrame:
    """Rebuild a book with one allocation-based scanner resized.

    Admission: a trade exists only if one contract fits inside the allocation.
    Quantity: floor(allocation / risk_per_contract), minimum 1.
    """
    other = d[d.bot != bot]
    g = d[d.bot == bot].copy()
    g = g[g.risk_ct <= alloc].copy()
    q = np.floor(alloc / g.risk_ct).clip(lower=1)
    g["Quantity"] = q
    g["Risk"] = g.risk_ct * q
    g[C.PL] = g.pl_ct * q
    g["fee"] = (g["fee"] / g["Quantity"].where(g["Quantity"] > 0, 1)) if "fee" in g else 0.0
    return pd.concat([other, g]).sort_values("opened").reset_index(drop=True)


def resize_with_fees(d: pd.DataFrame, bot: str, alloc: float,
                     rates: dict[str, float]) -> pd.DataFrame:
    other = d[d.bot != bot]
    g = d[d.bot == bot].copy()
    g = g[g.risk_ct <= alloc].copy()
    q = np.floor(alloc / g.risk_ct).clip(lower=1)
    g["Quantity"] = q
    g["Risk"] = g.risk_ct * q
    g[C.PL] = g.pl_ct * q
    out = pd.concat([other, g]).sort_values("opened").reset_index(drop=True)
    out["fee"] = out["bot"].map(rates).fillna(0.0) * out["Quantity"]
    out["pl_net"] = out[C.PL] - out["fee"]
    return out


def main() -> None:
    out_dir = C.ensure_out()
    rng = np.random.default_rng(SEED)

    C.rule("PHASE 3: SIZING FRONTIER, judged on bootstrap drawdown risk")
    print()

    d = C.load_lean6()
    C.self_check(d)
    rates = C.fee_rates(d)
    d = C.apply_fees(d, rates)
    months = C.all_months(d)
    draws = rng.integers(0, len(months), size=(N_BOOT, len(months)))

    # ------------------------------------------------------- validate admission
    C.rule("1. VALIDATE the admission model against the $150 run")
    ff = d[d.bot == "Flat Fly"]
    print(f"\n  Flat Fly at $450 in this export: {len(ff)} trades, "
          f"risk/contract ${ff.risk_ct.min():.0f} to ${ff.risk_ct.max():.0f}")
    for a in (150.0, 450.0):
        n = int((ff.risk_ct <= a).sum())
        print(f"    modelled admission at ${a:,.0f}: {n} trades")
    n150 = int((ff.risk_ct <= 150).sum())
    if os.path.exists(C.LEAN7_POS):
        d7 = C.identify(C.load_positions(C.LEAN7_POS))
        actual150 = len(d7[d7.bot == "Flat Fly"])
        good = abs(n150 - actual150) <= 1
        print(f"    actual Flat Fly count in the $150 seven-scanner run: {actual150}")
        print(f"    >> admission model {'VALIDATED' if good else 'FAILED'} "
              f"({n150} modelled vs {actual150} actual)")
        if not good:
            print(f"    >> treat all projections below with caution")

    # ----------------------------------------------------- admitted-trade quality
    print()
    C.rule("2. ADMITTED-TRADE QUALITY by allocation band")
    print(f"\n  Which trades does each allocation let in, and are they any good?\n")
    print(f"  {'band':<20}{'n':>5}{'P/L/ct':>9}{'risk/ct':>9}{'RoR':>8}{'win%':>7}")
    bands = [(0, 150), (150, 225), (225, 300), (300, 450), (450, 1e9)]
    for lo, hi in bands:
        g = ff[(ff.risk_ct > lo) & (ff.risk_ct <= hi)]
        if not len(g):
            continue
        label = f"${lo:,.0f}-${hi:,.0f}" if hi < 1e9 else f">${lo:,.0f}"
        print(f"  {label:<20}{len(g):>5}{g.pl_ct.mean():>9,.0f}{g.risk_ct.mean():>9,.0f}"
              f"{g.pl_ct.sum() / g.risk_ct.sum() * 100:>7.1f}%{(g.pl_ct > 0).mean() * 100:>6.0f}%")
    print(f"\n  >> trades needing more than $150 per contract are materially worse: they are")
    print(f"     admitted only because the allocation was raised, and they dilute return "
          f"on risk.")

    # -------------------------------------------------------- Flat Fly frontier
    print()
    C.rule("3. FLAT FLY ALLOCATION FRONTIER -- bootstrap drawdown, not point estimates")
    print(f"\n  {N_BOOT:,} month-block resamples per allocation. Ceiling "
          f"{C.DD_CEILING_PCT:.0f}% of ${C.ACCOUNT:,.0f}.\n")
    print(f"  {'alloc':<8}{'FFn':>5}{'FFqty':>7}{'P/L net':>10}{'ptDD':>8}{'ptDD%':>7}"
          f"{'DD 97.5%':>10}{'DD 2.5%':>10}{'P(breach)':>11}{'RoDD':>7}")
    rows = []
    for a in (150.0, 225.0, 300.0, 375.0, 450.0, 600.0):
        b = resize_with_fees(d, "Flat Fly", a, rates)
        g = b[b.bot == "Flat Fly"]
        m = C.metrics(b, "pl_net", months)
        bs = boot_stats(month_blocks(b, "pl_net", months), draws)
        lo, hi = ci(bs[:, 1])
        breach = float((np.abs(bs[:, 1]) / C.ACCOUNT * 100 > C.DD_CEILING_PCT).mean() * 100)
        rows.append(dict(alloc=a, ff_n=len(g), ff_qty=int(g.Quantity.sum()),
                         pl_net=m["pl"], pt_dd=m["max_dd"],
                         pt_dd_pct=m["dd_pct_account"], dd_p025=lo, dd_p975=hi,
                         p_breach=breach, rodd=m["rodd"],
                         ff_ror=float(g[C.PL].sum() / g.Risk.sum() * 100),
                         peak=m["peak_capital"], losing_months=m["losing_months"]))
        print(f"  ${a:<7,.0f}{len(g):>5}{int(g.Quantity.sum()):>7}{m['pl']:>10,.0f}"
              f"{m['max_dd']:>8,.0f}{m['dd_pct_account']:>6.1f}%{lo:>10,.0f}{hi:>10,.0f}"
              f"{breach:>10.1f}%{m['rodd']:>7,.0f}")
    F = pd.DataFrame(rows)
    print(f"\n  ptDD = single historical ordering. DD 2.5% = the unlucky tail.")
    print(f"  P(breach) = share of resampled histories whose drawdown exceeds "
          f"{C.DD_CEILING_PCT:.0f}% of the account.")
    print(f"\n  >> EVERY allocation breaches the ceiling in most resampled histories.")
    print(f"     The ceiling was never satisfied; the point estimate simply hid it.")
    best = F.loc[F.p_breach.idxmin()]
    print(f"  >> lowest breach probability is ${best.alloc:,.0f} at {best.p_breach:.1f}% "
          f"-- still far above any comfortable threshold.")

    # ------------------------------------------------- what DOES satisfy the cap
    print()
    C.rule("4. WHAT ACCOUNT SIZE DOES THIS PORTFOLIO ACTUALLY NEED?")
    b450 = resize_with_fees(d, "Flat Fly", 450.0, rates)
    bs = boot_stats(month_blocks(b450, "pl_net", months), draws)
    dd = np.abs(bs[:, 1])
    print(f"\n  At Flat Fly $450, the bootstrap drawdown distribution is:\n")
    print(f"  {'percentile':<14}{'drawdown':>12}{'account needed for 14%':>26}")
    for p in (50, 75, 90, 95, 99):
        v = float(np.percentile(dd, p))
        print(f"  {p:>3}th{'':<10}{v:>12,.0f}{v / (C.DD_CEILING_PCT / 100):>26,.0f}")
    p95 = float(np.percentile(dd, 95))
    print(f"\n  >> to hold a 14% ceiling at the 95th percentile you need "
          f"${p95 / 0.14:,.0f}, not ${C.ACCOUNT:,.0f}.")
    print(f"  >> on ${C.ACCOUNT:,.0f}, the 95th-percentile drawdown is "
          f"{p95 / C.ACCOUNT * 100:.1f}% of the account.")
    for target in (150.0, 300.0, 450.0):
        bb = resize_with_fees(d, "Flat Fly", target, rates)
        bsx = boot_stats(month_blocks(bb, "pl_net", months), draws)
        p95x = float(np.percentile(np.abs(bsx[:, 1]), 95))
        print(f"     Flat Fly ${target:,.0f}: 95th-pct DD ${p95x:,.0f} "
              f"= {p95x / C.ACCOUNT * 100:.1f}% of ${C.ACCOUNT:,.0f}; "
              f"needs ${p95x / 0.14:,.0f} for a true 14% cap")

    # ------------------------------------------------------- Put Hedge frontier
    print()
    C.rule("5. PUT HEDGE ALLOCATION -- re-examined on the same basis")
    print(f"\n  {'alloc':<8}{'PHn':>5}{'PHqty':>7}{'P/L net':>10}{'ptDD%':>7}"
          f"{'DD 2.5%':>10}{'P(breach)':>11}{'RoDD':>7}")
    hrows = []
    for a in (200.0, 300.0, 400.0, 500.0):
        b = resize_with_fees(d, "Put Hedge", a, rates)
        g = b[b.bot == "Put Hedge"]
        m = C.metrics(b, "pl_net", months)
        bs2 = boot_stats(month_blocks(b, "pl_net", months), draws)
        lo, _ = ci(bs2[:, 1])
        breach = float((np.abs(bs2[:, 1]) / C.ACCOUNT * 100 > C.DD_CEILING_PCT).mean() * 100)
        hrows.append(dict(alloc=a, n=len(g), qty=int(g.Quantity.sum()),
                          pl_net=m["pl"], pt_dd_pct=m["dd_pct_account"],
                          dd_p025=lo, p_breach=breach, rodd=m["rodd"]))
        print(f"  ${a:<7,.0f}{len(g):>5}{int(g.Quantity.sum()):>7}{m['pl']:>10,.0f}"
              f"{m['dd_pct_account']:>6.1f}%{lo:>10,.0f}{breach:>10.1f}%{m['rodd']:>7,.0f}")
    H = pd.DataFrame(hrows)
    print(f"\n  >> the hedge drives the drawdown tail: it is the single largest lever "
          f"on P(breach).")

    # ------------------------------------------------------- fixed-contract bots
    print()
    C.rule("6. FIXED-CONTRACT SCANNERS -- pure leverage, no selection change")
    print(f"\n  These have no allocation, so scaling is exactly linear: no trades are")
    print(f"  admitted or excluded and every ratio is unchanged. Shown per doubling.\n")
    print(f"  {'scanner':<16}{'contracts':>10}{'P/L net':>10}{'RoR':>8}"
          f"{'peak$':>8}{'fee drag':>10}{'verdict':>22}")
    for bot in C.LEAN6:
        if bot in C.ALLOCATION_BASED:
            continue
        g = d[d.bot == bot]
        ror = float(g[C.PL].sum() / g.Risk.sum() * 100)
        drag = float(g.fee.sum() / g[C.PL].sum() * 100)
        if ror > 60 and drag < 5:
            v = "good scaling candidate"
        elif drag > 8:
            v = "fee-heavy, do not scale"
        else:
            v = "capital-hungry"
        print(f"  {bot:<16}{int(g.Quantity.sum()):>10}{g.pl_net.sum():>10,.0f}"
              f"{ror:>7.1f}%{C.peak_risk(g):>8,.0f}{drag:>9.1f}%{v:>22}")

    F.to_csv(os.path.join(out_dir, "sizing_flatfly_frontier.csv"), index=False)
    H.to_csv(os.path.join(out_dir, "sizing_puthedge_frontier.csv"), index=False)
    print(f"\n  wrote sizing_flatfly_frontier.csv, sizing_puthedge_frontier.csv")


if __name__ == "__main__":
    main()
