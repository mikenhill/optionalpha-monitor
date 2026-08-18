"""One-off: joint Flat Fly $150 + Put Hedge $200 on $30,000 capital, stop $10,000."""
from __future__ import annotations
import numpy as np, pandas as pd, pf_core as C
from pf_significance import boot_stats, ci, month_blocks

N_BOOT = 10_000
SEED = 20260817
ACCOUNT = 30_000.0
STOP = 10_000.0

d = C.load_lean6()
C.self_check(d)
rates = C.fee_rates(d)
d = C.apply_fees(d, rates)
months = C.all_months(d)
rng = np.random.default_rng(SEED)
draws = rng.integers(0, len(months), size=(N_BOOT, len(months)))

def resize_both(d, ff_alloc, ph_alloc, rates):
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

C.rule("JOINT Flat Fly $150 + Put Hedge $200 on $30,000, stop $10,000")
configs = {
    "current $450/$400 on $25k": (450.0, 400.0, 25_000.0),
    "reverted $150/$200 on $30k": (150.0, 200.0, 30_000.0),
    "reverted $150/$200 on $25k": (150.0, 200.0, 25_000.0),
    "half $300/$300 on $30k": (300.0, 300.0, 30_000.0),
}

print(f"\n  {N_BOOT:,} month-block resamples, seed {SEED}\n")
print(f"  {'config':<32}{'acct':>7}{'P/L net':>10}{'ptDD':>8}{'ptDD%':>7}"
      f"{'DD 95th':>9}{'DD 99th':>9}{'P(>14%)':>9}{'P(>stop)':>10}{'RoDD':>7}{'$/mo':>7}")

for label, (ffa, pha, acct) in configs.items():
    b = resize_both(d, ffa, pha, rates)
    m = C.metrics(b, "pl_net", months)
    bs = boot_stats(month_blocks(b, "pl_net", months), draws)
    dd = np.abs(bs[:, 1])
    p14 = float((dd / acct * 100 > 14.0).mean() * 100)
    p_stop = float((dd > STOP).mean() * 100) if acct == 30000 else float("nan")
    dd95 = float(np.percentile(dd, 95))
    dd99 = float(np.percentile(dd, 99))
    print(f"  {label:<32}${acct:>6,.0f}{m['pl']:>10,.0f}{m['max_dd']:>8,.0f}"
          f"{m['dd_pct_account']:>6.1f}%{dd95:>9,.0f}{dd99:>9,.0f}"
          f"{p14:>8.1f}%{p_stop:>9.1f}%{m['rodd']:>7,.0f}"
          f"{m['pl']/C.MONTHS:>7,.0f}")

# detail for the target config
C.rule("DETAIL: Flat Fly $150 + Put Hedge $200 on $30,000")
b = resize_both(d, 150.0, 200.0, rates)
m = C.metrics(b, "pl_net", months)
bs = boot_stats(month_blocks(b, "pl_net", months), draws)
dd = np.abs(bs[:, 1])
pl = bs[:, 0]

print(f"\n  Per-scanner (net of fees):")
print(f"  {'scanner':<16}{'n':>5}{'qty':>6}{'P/L net':>10}{'RoR':>8}{'peak$':>8}")
for bot in C.LEAN6:
    g = b[b.bot == bot]
    ror = float(g[C.PL].sum() / g.Risk.sum() * 100) if g.Risk.sum() else 0
    print(f"  {bot:<16}{len(g):>5}{int(g.Quantity.sum()):>6}{g.pl_net.sum():>10,.0f}"
          f"{ror:>7.1f}%{C.peak_risk(g):>8,.0f}")

print(f"\n  Drawdown distribution on $30,000:")
print(f"  {'percentile':<14}{'drawdown':>12}{'% of $30k':>12}")
for p in (50, 75, 90, 95, 99):
    v = float(np.percentile(dd, p))
    print(f"  {p:>3}th{'':<10}{v:>12,.0f}{v/acct*100:>11.1f}%")

print(f"\n  P/L distribution:")
print(f"  {'percentile':<14}{'total P/L':>12}{'$/month':>12}")
for p in (1, 5, 25, 50, 75, 95):
    v = float(np.percentile(pl, p))
    print(f"  {p:>3}th{'':<10}{v:>12,.0f}{v/C.MONTHS:>12,.0f}")

print(f"\n  Stop analysis ($10,000 on $30,000 = 33.3%):")
print(f"    P(drawdown exceeds $10,000):  {float((dd > STOP).mean())*100:.2f}%")
print(f"    P(drawdown exceeds $7,500):   {float((dd > 7500).mean())*100:.1f}%")
print(f"    P(drawdown exceeds $5,000):   {float((dd > 5000).mean())*100:.1f}%")
print(f"    P(losing money over 44 months): {float((pl < 0).mean())*100:.2f}%")

print(f"\n  Point estimates:")
print(f"    Total P/L net:  ${m['pl']:,.0f}")
print(f"    Per month:      ${m['pl']/C.MONTHS:,.0f}")
print(f"    Max drawdown:   ${m['max_dd']:,.0f} ({m['dd_pct_account']:.1f}% of $30k)")
print(f"    Peak capital:   ${m['peak_capital']:,.0f} ({m['peak_capital']/acct*100:.1f}% of $30k)")
print(f"    Return on DD:   {m['rodd']:,.0f}%")
print(f"    Losing months:  {m['losing_months']}")
print(f"    Longest DD:     {m['longest_dd_days']} days, {m['dds_over_30d']} DDs >= 30 days")
