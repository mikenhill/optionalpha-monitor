"""Stage 2 Phase 2: is the six-scanner choice statistically real, or a noise-driven pick?

Three tests:
  1. Block bootstrap by month -> confidence intervals on P/L, drawdown and RoDD.
  2. Paired bootstrap of every subset against the chosen portfolio, using common
     random numbers, to ask how often each rival would have beaten it.
  3. Split-half stability -- rank every subset on 2023-24 and again on 2025-26.

Also re-tests the Gold Rush -> Gamma Scalper decision on the seven-scanner book,
since that swap was decided on point estimates alone.

All figures are NET OF FEES.
"""

from __future__ import annotations

import itertools
import os

import numpy as np
import pandas as pd

import pf_core as C

N_BOOT = 10_000
SEED = 20260817
MIN_BOTS = 3


# --------------------------------------------------------------------- bootstrap

def month_blocks(x: pd.DataFrame, col: str,
                 months: pd.PeriodIndex) -> list[np.ndarray]:
    """Per-month arrays of trade P/L, in original order. Empty months included."""
    g = {m: v[col].to_numpy() for m, v in x.groupby("month")}
    return [g.get(m, np.array([])) for m in months]


def boot_stats(blocks: list[np.ndarray], draws: np.ndarray) -> np.ndarray:
    """Return (n_boot, 3) array of total P/L, max drawdown, RoDD per resample."""
    out = np.empty((draws.shape[0], 3))
    for i in range(draws.shape[0]):
        seq = np.concatenate([blocks[j] for j in draws[i]]) if len(blocks) else np.array([])
        if seq.size == 0:
            out[i] = (0.0, 0.0, np.nan)
            continue
        eq = np.cumsum(seq)
        dd = float((eq - np.maximum.accumulate(eq)).min())
        tot = float(eq[-1])
        out[i] = (tot, dd, tot / abs(dd) * 100.0 if dd < 0 else np.nan)
    return out


def ci(v: np.ndarray, lo: float = 2.5, hi: float = 97.5) -> tuple[float, float]:
    v = v[~np.isnan(v)]
    return (float(np.percentile(v, lo)), float(np.percentile(v, hi))) if v.size else (np.nan, np.nan)


# -------------------------------------------------------------------------- main

def main() -> None:
    out_dir = C.ensure_out()
    rng = np.random.default_rng(SEED)

    C.rule("PHASE 2: STATISTICAL SEPARABILITY -- is the six-scanner choice real?")
    print()

    d = C.load_lean6()
    C.self_check(d)
    d = C.apply_fees(d)
    months = C.all_months(d)
    draws = rng.integers(0, len(months), size=(N_BOOT, len(months)))

    rates = C.fee_rates(d)
    print(f"\n  fee model, per contract (empirical, from OA estimates):")
    for b in C.LEAN6:
        g = d[d.bot == b]
        print(f"    {b:<16}${rates[b]:>6.2f}/contract  x {int(g.Quantity.sum()):>4} "
              f"contracts = ${g.fee.sum():>8,.0f}")
    print(f"    {'TOTAL':<16}{'':>7}{'':>23}  ${d.fee.sum():>8,.0f}  "
          f"(OA combined estimate ${C.FEES_COMBINED:,.0f})")

    # ------------------------------------------------ 1. CIs for chosen portfolio
    print()
    C.rule("1. CONFIDENCE INTERVALS for the chosen six-scanner portfolio (net of fees)")
    blocks = month_blocks(d, "pl_net", months)
    bs = boot_stats(blocks, draws)
    m = C.metrics(d, "pl_net", months)
    print(f"\n  {N_BOOT:,} month-block resamples, seed {SEED}\n")
    print(f"  {'metric':<26}{'point':>12}{'2.5%':>12}{'97.5%':>12}{'width':>12}")
    for label, point, arr in (
        ("total P/L (net)", m["pl"], bs[:, 0]),
        ("max drawdown", m["max_dd"], bs[:, 1]),
        ("return on drawdown %", m["rodd"], bs[:, 2]),
    ):
        lo, hi = ci(arr)
        print(f"  {label:<26}{point:>12,.0f}{lo:>12,.0f}{hi:>12,.0f}{hi - lo:>12,.0f}")

    dd_lo, dd_hi = ci(bs[:, 1])
    worse = float((np.abs(bs[:, 1]) / C.ACCOUNT * 100 > C.DD_CEILING_PCT).mean() * 100)
    print(f"\n  drawdown point estimate is {m['dd_pct_account']:.1f}% of "
          f"${C.ACCOUNT:,.0f} (ceiling {C.DD_CEILING_PCT:.0f}%)")
    print(f"  >> in {worse:.1f}% of resamples the drawdown BREACHES the "
          f"{C.DD_CEILING_PCT:.0f}% ceiling")
    print(f"  >> 95% interval for drawdown: ${dd_lo:,.0f} to ${dd_hi:,.0f} "
          f"({abs(dd_lo) / C.ACCOUNT * 100:.1f}% to {abs(dd_hi) / C.ACCOUNT * 100:.1f}%)")
    if worse > 5:
        print(f"  >> MATERIAL: the 14% ceiling is not comfortably safe. The point "
              f"estimate understates tail drawdown.")

    pl_lo, _ = ci(bs[:, 0])
    print(f"\n  >> 5th-percentile total P/L ${np.percentile(bs[:, 0], 5):,.0f} "
          f"= ${np.percentile(bs[:, 0], 5) / C.MONTHS:,.0f}/month; "
          f"P(losing 44 months) = {float((bs[:, 0] < 0).mean()) * 100:.2f}%")

    # ------------------------------------------------------ 2. subsets, paired boot
    print()
    C.rule("2. ALL SUBSETS vs the chosen six, paired bootstrap (common random numbers)")
    rows = []
    sub_blocks = {}
    for k in range(MIN_BOTS, len(C.LEAN6) + 1):
        for combo in itertools.combinations(C.LEAN6, k):
            x = d[d.bot.isin(combo)]
            mm = C.metrics(x, "pl_net", months)
            key = "+".join(combo)
            sub_blocks[key] = month_blocks(x, "pl_net", months)
            rows.append(dict(combo=key, k=k, **{
                kk: mm[kk] for kk in
                ("n", "pl", "max_dd", "dd_pct_account", "rodd", "peak_capital",
                 "ror", "losing_months", "worst_month", "sharpe",
                 "longest_dd_days", "dds_over_30d")}))
    R = pd.DataFrame(rows)
    chosen = "+".join(C.LEAN6)
    print(f"\n  {len(R)} subsets of the six (minimum {MIN_BOTS} scanners)")

    # respect the drawdown ceiling
    ok = R[R.dd_pct_account <= C.DD_CEILING_PCT]
    print(f"  {len(ok)} of {len(R)} respect the {C.DD_CEILING_PCT:.0f}% drawdown ceiling")

    chosen_bs = boot_stats(sub_blocks[chosen], draws)
    beat_pl, beat_rodd = {}, {}
    for key in sub_blocks:
        if key == chosen:
            continue
        b = boot_stats(sub_blocks[key], draws)
        beat_pl[key] = float((b[:, 0] > chosen_bs[:, 0]).mean() * 100)
        beat_rodd[key] = float((b[:, 2] > chosen_bs[:, 2]).mean() * 100)
    R["beats_chosen_pl_pct"] = R.combo.map(beat_pl)
    R["beats_chosen_rodd_pct"] = R.combo.map(beat_rodd)

    print(f"\n  Top 10 rivals by return on drawdown, with how often they beat the "
          f"chosen six\n")
    print(f"  {'combo':<58}{'P/L':>9}{'DD%':>6}{'RoDD':>7}{'beatPL%':>9}{'beatRoDD%':>11}")
    show = R.nlargest(10, "rodd")
    for _, r in show.iterrows():
        tag = " <== CHOSEN" if r.combo == chosen else ""
        bp = "-" if r.combo == chosen else f"{r.beats_chosen_pl_pct:.1f}"
        br = "-" if r.combo == chosen else f"{r.beats_chosen_rodd_pct:.1f}"
        print(f"  {r.combo[:57]:<58}{r.pl:>9,.0f}{r.dd_pct_account:>6.1f}"
              f"{r.rodd:>7,.0f}{bp:>9}{br:>11}{tag}")

    rivals = R[R.combo != chosen]
    sep_pl = rivals[rivals.beats_chosen_pl_pct > 5]
    sep_rodd = rivals[rivals.beats_chosen_rodd_pct > 5]
    print(f"\n  SEPARABILITY VERDICT")
    print(f"    subsets that beat the chosen six on P/L in >5% of resamples:   "
          f"{len(sep_pl)} of {len(rivals)}")
    print(f"    subsets that beat it on return on drawdown in >5%:             "
          f"{len(sep_rodd)} of {len(rivals)}")
    if len(sep_rodd):
        print(f"\n    Genuine rivals on RoDD (not statistically distinguishable):")
        for _, r in sep_rodd.nlargest(6, "beats_chosen_rodd_pct").iterrows():
            print(f"      {r.combo[:56]:<57}beats {r.beats_chosen_rodd_pct:>5.1f}% "
                  f"of the time  (P/L ${r.pl:,.0f}, DD {r.dd_pct_account:.1f}%)")
    if not len(sep_pl):
        print(f"\n    >> On P/L the chosen six is not beaten by ANY subset in more "
              f"than 5% of resamples.")
        print(f"       That is a strong result: the full set dominates on return.")

    # -------------------------------------------------- 3. split-half stability
    print()
    C.rule("3. SPLIT-HALF STABILITY -- does the ranking hold out of sample?")
    early = d[d.year <= 2024]
    late = d[d.year >= 2025]
    em = C.all_months(early)
    lm = C.all_months(late)
    print(f"\n  early: {early.month.min()} to {early.month.max()} "
          f"({len(em)} months, {len(early)} trades, ${early.pl_net.sum():,.0f})")
    print(f"  late : {late.month.min()} to {late.month.max()} "
          f"({len(lm)} months, {len(late)} trades, ${late.pl_net.sum():,.0f})")
    se = []
    for combo in R.combo:
        bots = combo.split("+")
        a = C.metrics(early[early.bot.isin(bots)], "pl_net", em)
        b = C.metrics(late[late.bot.isin(bots)], "pl_net", lm)
        se.append(dict(combo=combo,
                       early_pl_mo=a.get("pl_per_month", np.nan),
                       late_pl_mo=b.get("pl_per_month", np.nan),
                       early_rodd=a.get("rodd", np.nan),
                       late_rodd=b.get("rodd", np.nan)))
    S = pd.DataFrame(se).merge(R[["combo", "k"]], on="combo")
    for a, b, label in (("early_pl_mo", "late_pl_mo", "P/L per month"),
                        ("early_rodd", "late_rodd", "return on drawdown")):
        v = S[[a, b]].dropna()
        sp = v[a].rank().corr(v[b].rank())
        pe = v[a].corr(v[b])
        print(f"\n  {label}: Spearman rank correlation early vs late = {sp:.3f} "
              f"(Pearson {pe:.3f})")
        if sp > 0.7:
            print(f"    >> stable: the ranking largely persists out of sample")
        elif sp > 0.4:
            print(f"    >> moderate: ranking partially persists; treat fine "
                  f"distinctions as noise")
        else:
            print(f"    >> UNSTABLE: ranking does not persist. Selecting on this "
                  f"metric is unsafe.")
    ce = S[S.combo == chosen].iloc[0]
    print(f"\n  chosen six: ${ce.early_pl_mo:,.0f}/mo early vs "
          f"${ce.late_pl_mo:,.0f}/mo late   "
          f"(RoDD {ce.early_rodd:,.0f}% vs {ce.late_rodd:,.0f}%)")
    print(f"  rank on P/L per month: {int(S.early_pl_mo.rank(ascending=False)[S.combo == chosen].iloc[0])}"
          f" of {len(S)} early, "
          f"{int(S.late_pl_mo.rank(ascending=False)[S.combo == chosen].iloc[0])} of {len(S)} late")

    # ------------------------------------- 4. re-test the Gold Rush decision
    print()
    C.rule("4. RE-TEST: was dropping Gold Rush justified, or a point-estimate artefact?")
    if os.path.exists(C.LEAN7_POS):
        d7 = C.apply_fees(C.identify(C.load_positions(C.LEAN7_POS)))
        m7 = C.all_months(d7)
        dr7 = rng.integers(0, len(m7), size=(N_BOOT, len(m7)))
        core = ["Flat Fly", "1:45 Sandwich", "Aft Paycheck", "Put Hedge", "Gold Bull"]
        cands = {
            "core5 + Gold Rush (old rec)": core + ["Gold Rush"],
            "core5 + Gamma Scalper (chosen)": core + ["Gamma Scalper"],
            "all 7": core + ["Gold Rush", "Gamma Scalper"],
        }
        print(f"\n  NOTE: fee rates here are derived from the six-scanner run; Gold Rush "
              f"has no fee estimate,")
        print(f"  so its fees are treated as zero. That biases this comparison IN "
              f"Gold Rush's favour.\n")
        print(f"  {'portfolio':<34}{'P/L net':>10}{'DD':>9}{'DD%':>6}{'RoDD':>7}{'peak$':>8}")
        bsr = {}
        for label, bots in cands.items():
            x = d7[d7.bot.isin(bots)]
            mm = C.metrics(x, "pl_net", m7)
            bsr[label] = boot_stats(month_blocks(x, "pl_net", m7), dr7)
            print(f"  {label:<34}{mm['pl']:>10,.0f}{mm['max_dd']:>9,.0f}"
                  f"{mm['dd_pct_account']:>6.1f}{mm['rodd']:>7,.0f}"
                  f"{mm['peak_capital']:>8,.0f}")
        a = bsr["core5 + Gold Rush (old rec)"]
        b = bsr["core5 + Gamma Scalper (chosen)"]
        print(f"\n  paired bootstrap, Gamma Scalper version vs Gold Rush version:")
        print(f"    higher P/L in                 {float((b[:, 0] > a[:, 0]).mean()) * 100:>5.1f}% of resamples")
        print(f"    shallower drawdown in         {float((b[:, 1] > a[:, 1]).mean()) * 100:>5.1f}% of resamples")
        print(f"    higher return on drawdown in  {float((b[:, 2] > a[:, 2]).mean()) * 100:>5.1f}% of resamples")
        w = float((b[:, 2] > a[:, 2]).mean()) * 100
        if w >= 95:
            print(f"    >> the swap is statistically robust on RoDD")
        elif w >= 80:
            print(f"    >> the swap is probably right but not proven at 95%")
        else:
            print(f"    >> NOT SEPARABLE: the swap was a point-estimate artefact. "
                  f"Either choice is defensible;")
            print(f"       prefer the one that is cheaper in capital or simpler to run.")

    # ------------------------------------------------------------------ persist
    R.to_csv(os.path.join(out_dir, "significance_subsets.csv"), index=False)
    S.to_csv(os.path.join(out_dir, "significance_splithalf.csv"), index=False)
    pd.DataFrame(bs, columns=["pl", "max_dd", "rodd"]).to_csv(
        os.path.join(out_dir, "significance_bootstrap_chosen.csv"), index=False)
    print(f"\n  wrote significance_subsets.csv, significance_splithalf.csv, "
          f"significance_bootstrap_chosen.csv")


if __name__ == "__main__":
    main()
