"""Walk-forward validation of ALL overlay families for Lean 5 / 6 / 7.

Protocol (no peeking):
  - Fit rules on H1 only (skip any scanner x bucket cell that is net negative
    with n >= MIN_N in H1).
  - Apply those frozen rules to H2 and measure the delta.
  - Repeat for an expanding-window walk-forward month by month.

Families tested: HMM regime, Net GEX sign, Net GEX percentile bucket, VIX bucket.
"""

import os
import numpy as np
import pandas as pd

ROOT = r'G:\My Drive\Colab Notebooks\optionalpha-monitor'
ANALYSIS = os.path.join(ROOT, 'analysis')
SEP = '=' * 104
SUB = '-' * 104

CORE5 = ['Flat Fly', '1:45 Sandwich', 'Afternoon Paycheck', 'Gold Rush',
         'Gold Bull 1DTE']
GEX, HEDGE = 'Overnight GEX Scalper', '0DTE Put Hedge'
PORTS = {'Lean 5': CORE5, 'Lean 6': CORE5 + [GEX], 'Lean 7': CORE5 + [GEX, HEDGE]}
FAMILIES = {
    'HMM regime': 'hmm_label',
    'Net GEX sign': 'net_gex_sign',
    'Net GEX pct bucket': 'net_gex_pct_bucket',
    'VIX bucket': 'vix_bucket',
}

e7 = pd.read_csv(os.path.join(ANALYSIS, 'lean7_enriched_named.csv'))
e7['month'] = pd.PeriodIndex(e7['month'], freq='M')
e7['P/L'] = pd.to_numeric(e7['P/L'], errors='coerce')
e7 = e7.dropna(subset=['P/L'])
months = sorted(e7['month'].unique())


def fit_rules(train, col, min_n):
    """Return set of (scanner, bucket) cells that are net negative in train."""
    g = train.groupby(['scanner', col])['P/L'].agg(['sum', 'size'])
    return set(g[(g['sum'] < 0) & (g['size'] >= min_n)].index)


def apply_rules(d, col, rules):
    if not rules:
        return d
    idx = pd.MultiIndex.from_arrays([d['scanner'], d[col]])
    return d[~idx.isin(rules)]


# ------------------------------------------- single split H1 -> H2
mid = months[len(months) // 2]
print(SEP)
print('  A. SINGLE SPLIT — fit on H1, apply frozen rules to H2')
print(SEP)
print(f'H1 {months[0]}..{months[len(months)//2 - 1]}   '
      f'H2 {mid}..{months[-1]}\n')
h1, h2 = e7[e7['month'] < mid], e7[e7['month'] >= mid]

results = []
for fam, col in FAMILIES.items():
    for min_n in (5, 8, 12):
        rules = fit_rules(h1, col, min_n)
        for pname, names in PORTS.items():
            b = h2[h2['scanner'].isin(names)]
            rel = {r for r in rules if r[0] in names}
            f = apply_rules(b, col, rel)
            results.append({
                'Family': fam, 'MinN': min_n, 'Portfolio': pname,
                'Rules': len(rel), 'H2 raw': b['P/L'].sum(),
                'H2 filtered': f['P/L'].sum(),
                'Delta': f['P/L'].sum() - b['P/L'].sum(),
                'Trades cut': len(b) - len(f),
            })
r = pd.DataFrame(results)
print(f'{"Family":<22}{"MinN":>5}{"Portfolio":<9}{"Rules":>6}{"H2 raw":>10}'
      f'{"H2 filt":>10}{"Delta":>10}{"Cut":>5}  Verdict')
print(SUB)
for _, x in r.iterrows():
    v = 'HELPED' if x['Delta'] > 0 else ('neutral' if x['Delta'] == 0 else 'HURT')
    print(f'{x["Family"]:<22}{x["MinN"]:>5}{x["Portfolio"]:<9}{x["Rules"]:>6}'
          f'{x["H2 raw"]:>10,.0f}{x["H2 filtered"]:>10,.0f}'
          f'{x["Delta"]:>+10,.0f}{x["Trades cut"]:>5}  {v}')

print(f'\nSummary: {(r["Delta"] > 0).sum()} helped, '
      f'{(r["Delta"] == 0).sum()} neutral, {(r["Delta"] < 0).sum()} hurt '
      f'(of {len(r)} tests)')
print(f'Mean delta: ${r["Delta"].mean():,.0f}   '
      f'Total delta: ${r["Delta"].sum():,.0f}')

# ------------------------------------- expanding-window walk-forward
print()
print(SEP)
print('  B. EXPANDING-WINDOW WALK-FORWARD (refit each month, trade next month)')
print(SEP)
warm = 8
print(f'Warm-up {warm} months, then for each subsequent month: fit on all prior '
      f'months, apply to that month.\n')
wf = []
for fam, col in FAMILIES.items():
    for min_n in (5, 8):
        for pname, names in PORTS.items():
            raw_t = filt_t = 0.0
            cut = 0
            for i in range(warm, len(months)):
                train = e7[e7['month'] < months[i]]
                test = e7[(e7['month'] == months[i]) & (e7['scanner'].isin(names))]
                if not len(test):
                    continue
                rules = {x for x in fit_rules(train, col, min_n) if x[0] in names}
                kept = apply_rules(test, col, rules)
                raw_t += test['P/L'].sum()
                filt_t += kept['P/L'].sum()
                cut += len(test) - len(kept)
            wf.append({'Family': fam, 'MinN': min_n, 'Portfolio': pname,
                       'Raw': raw_t, 'Filtered': filt_t,
                       'Delta': filt_t - raw_t, 'Cut': cut})
w = pd.DataFrame(wf)
print(f'{"Family":<22}{"MinN":>5}{"Portfolio":<9}{"Raw P/L":>11}'
      f'{"Filtered":>11}{"Delta":>10}{"Cut":>6}  Verdict')
print(SUB)
for _, x in w.iterrows():
    v = 'HELPED' if x['Delta'] > 0 else ('neutral' if x['Delta'] == 0 else 'HURT')
    print(f'{x["Family"]:<22}{x["MinN"]:>5}{x["Portfolio"]:<9}{x["Raw"]:>11,.0f}'
          f'{x["Filtered"]:>11,.0f}{x["Delta"]:>+10,.0f}{x["Cut"]:>6}  {v}')

print(f'\nSummary: {(w["Delta"] > 0).sum()} helped, '
      f'{(w["Delta"] == 0).sum()} neutral, {(w["Delta"] < 0).sum()} hurt '
      f'(of {len(w)} tests)')
print(f'Mean delta: ${w["Delta"].mean():,.0f}')
best = w.loc[w['Delta'].idxmax()]
print(f'Best:  {best["Family"]} minN={best["MinN"]} {best["Portfolio"]} '
      f'{best["Delta"]:+,.0f}')
worst = w.loc[w['Delta"'.replace(chr(34), "")].idxmin()] if False else w.loc[w['Delta'].idxmin()]
print(f'Worst: {worst["Family"]} minN={worst["MinN"]} {worst["Portfolio"]} '
      f'{worst["Delta"]:+,.0f}')

# ------------------------------------- per-portfolio verdict summary
print()
print(SEP)
print('  C. VERDICT BY PORTFOLIO (walk-forward, across all families/thresholds)')
print(SEP)
for pname in PORTS:
    sub = w[w['Portfolio'] == pname]
    print(f'{pname}: {(sub["Delta"] > 0).sum()}/{len(sub)} configs helped | '
          f'mean delta ${sub["Delta"].mean():,.0f} | '
          f'best ${sub["Delta"].max():,.0f} | worst ${sub["Delta"].min():,.0f}')

r.to_csv(os.path.join(ANALYSIS, 'overlay_single_split.csv'), index=False)
w.to_csv(os.path.join(ANALYSIS, 'overlay_walkforward.csv'), index=False)
print(f'\nExports -> {ANALYSIS}')
