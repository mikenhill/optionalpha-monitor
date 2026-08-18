"""Per-scanner HMM regime analysis + overlay design for Lean 5 / 6 / 7.

Reads the HMM-enriched combined books produced by enrich_backtest_csv.py,
resolves OA bot letters to stable scanner NAMES, then:
  1. per-scanner x regime / GEX-sign / VIX performance
  2. candidate overlay rules (negative cells with adequate sample)
  3. SPLIT-SAMPLE VALIDATION so rules are not curve-fit
  4. rebuilds Lean 5 / 6 / 7 with validated overlays only
"""

import os
import numpy as np
import pandas as pd

ROOT = r'G:\My Drive\Colab Notebooks\optionalpha-monitor'
ANALYSIS = os.path.join(ROOT, 'analysis')
SEP = '=' * 108
SUB = '-' * 108

CORE5 = ['Flat Fly', '1:45 Sandwich', 'Afternoon Paycheck', 'Gold Rush',
         'Gold Bull 1DTE']
GEX, HEDGE = 'Overnight GEX Scalper', '0DTE Put Hedge'
LEAN5 = CORE5
LEAN6 = CORE5 + [GEX]
LEAN7 = CORE5 + [GEX, HEDGE]
REGIMES = ['Negative Trending', 'Negative Volatile', 'Positive Stable',
           'Positive Weakening']


def parse_dt(s):
    out = pd.to_datetime(s, format='%b %d, %Y %I:%M%p', errors='coerce')
    if out.isna().any():
        out = out.fillna(pd.to_datetime(s, format='mixed', errors='coerce'))
    return out


def load_enriched(path, named_path):
    d = pd.read_csv(path, sep='\t')
    for c in ('P/L', 'Risk', 'net_gex_b', 'net_gex_pct', 'vix'):
        if c in d.columns:
            d[c] = pd.to_numeric(d[c], errors='coerce')
    d['Risk'] = d['Risk'].abs()
    d = d.dropna(subset=['P/L']).copy()
    d['open_dt'] = parse_dt(d['Opened'])
    d['month'] = d['open_dt'].dt.to_period('M')
    d['date'] = d['open_dt'].dt.normalize()
    d['key'] = (d['Opened'].astype(str) + '|' + d['Legs'].astype(str)
                + '|' + d['Quantity'].astype(str))
    # resolve scanner names from the previously named combined export
    named = pd.read_csv(named_path)
    named['key'] = (named['Opened'].astype(str) + '|'
                    + named['Legs'].astype(str) + '|'
                    + named['Quantity'].astype(str))
    lut = named.drop_duplicates('key').set_index('key')['scanner']
    d['scanner'] = d['key'].map(lut)
    if d['scanner'].isna().any():
        letters = named.drop_duplicates('Test').set_index('Test')['scanner']
        d.loc[d['scanner'].isna(), 'scanner'] = \
            d.loc[d['scanner'].isna(), 'Test'].map(letters)
    return d.sort_values('open_dt').reset_index(drop=True)


e7 = load_enriched(
    os.path.join(ROOT, 'bots', 'Lean 7',
                 'positions - backtest-2025-lean7_hmm_enriched.tsv'),
    os.path.join(ANALYSIS, 'lean7_combined_named.csv'))
e5 = load_enriched(
    os.path.join(ROOT, 'bots', 'Lean 5',
                 'positions - backtest-2025-lean5_hmm_enriched.tsv'),
    os.path.join(ANALYSIS, 'lean5_combined_named.csv'))

print(SEP)
print('  0. ENRICHMENT COVERAGE')
print(SEP)
for lab, d in (('Lean 5', e5), ('Lean 7', e7)):
    miss_r = (d['hmm_label'].isna() | (d['hmm_label'] == '')).sum()
    miss_g = (d['net_gex_sign'].isna() | (d['net_gex_sign'] == 'UNKNOWN')).sum()
    miss_v = d['vix'].isna().sum()
    print(f'{lab}: {len(d)} trades | unresolved scanner {d["scanner"].isna().sum()} '
          f'| missing regime {miss_r} | missing GEX sign {miss_g} '
          f'| missing VIX {miss_v}')
    print(f'   P/L check ${d["P/L"].sum():,.0f}')


def metrics(d):
    pl = d['P/L']
    if not len(pl):
        return None
    cum = pl.cumsum()
    dd = cum - cum.cummax()
    gw, gl = pl[pl > 0].sum(), -pl[pl <= 0].sum()
    mon = d.groupby('month')['P/L'].sum()
    risk = d['Risk'].sum()
    return {
        'trades': len(d), 'total_pl': pl.sum(),
        'win_rate': (pl > 0).mean() * 100,
        'pf': gw / gl if gl else np.inf,
        'max_dd': dd.min(),
        'rodd': pl.sum() / abs(dd.min()) * 100 if dd.min() < 0 else np.nan,
        'avg_pl': pl.mean(),
        'ann_sharpe': mon.mean() / mon.std() * np.sqrt(12) if mon.std() else np.nan,
        'los_mon': f'{int((mon < 0).sum())}/{len(mon)}',
        'worst_mon': mon.min(),
        'risk': risk, 'ror': pl.sum() / risk * 100 if risk else np.nan,
        'top1': pl.max() / pl.sum() * 100 if pl.sum() else np.nan,
    }


# ------------------------------------------- per scanner x regime
print()
print(SEP)
print('  1. PER-SCANNER x HMM REGIME (Lean 7 book, 542 trades)')
print(SEP)
for name in LEAN7:
    d = e7[e7['scanner'] == name]
    print(f'\n{name}  —  {len(d)} trades, ${d["P/L"].sum():,.0f} total')
    print(f'  {"Regime":<20}{"n":>5}{"Total P/L":>11}{"Win%":>7}{"Avg":>8}'
          f'{"AvgRisk":>9}{"RoR":>8}')
    for reg in REGIMES:
        g = d[d['hmm_label'] == reg]
        if not len(g):
            continue
        ror = g['P/L'].sum() / g['Risk'].sum() * 100 if g['Risk'].sum() else np.nan
        flag = '  <== NEGATIVE' if g['P/L'].sum() < 0 else ''
        print(f'  {reg:<20}{len(g):>5}{g["P/L"].sum():>11,.0f}'
              f'{(g["P/L"] > 0).mean()*100:>7.1f}{g["P/L"].mean():>8,.0f}'
              f'{g["Risk"].mean():>9,.0f}{ror:>7.1f}%{flag}')

# --------------------------------------- per scanner x GEX sign / VIX
print()
print(SEP)
print('  2. PER-SCANNER x NET GEX SIGN')
print(SEP)
print(f'{"Scanner":<24}{"PosGEX n":>9}{"PosGEX P/L":>12}{"PosWin%":>9}'
      f'{"NegGEX n":>10}{"NegGEX P/L":>12}{"NegWin%":>9}')
print(SUB)
for name in LEAN7:
    d = e7[e7['scanner'] == name]
    p = d[d['net_gex_sign'] == 'Positive GEX']
    n = d[d['net_gex_sign'] == 'Negative GEX']
    print(f'{name:<24}{len(p):>9}{p["P/L"].sum():>12,.0f}'
          f'{(p["P/L"] > 0).mean()*100 if len(p) else 0:>9.1f}'
          f'{len(n):>10}{n["P/L"].sum():>12,.0f}'
          f'{(n["P/L"] > 0).mean()*100 if len(n) else 0:>9.1f}')

print()
print(SEP)
print('  3. PER-SCANNER x VIX BUCKET')
print(SEP)
piv = e7.pivot_table(index='scanner', columns='vix_bucket', values='P/L',
                     aggfunc=['sum', 'size']).fillna(0)
print(piv.round(0).to_string())

# ------------------------------------- candidate rules + validation
print()
print(SEP)
print('  4. CANDIDATE OVERLAY RULES + SPLIT-SAMPLE VALIDATION')
print(SEP)
months = sorted(e7['month'].unique())
mid = months[len(months) // 2]
print(f'In-sample (H1):  {months[0]} .. {months[len(months)//2 - 1]}')
print(f'Out-of-sample (H2): {mid} .. {months[-1]}')
print(f'\nRule = skip (scanner, regime) cells that are net negative.')
print(f'A rule VALIDATES only if the cell is negative in BOTH halves.\n')
print(f'{"Scanner":<24}{"Regime":<20}{"Full P/L":>10}{"n":>5}'
      f'{"H1 P/L":>9}{"n":>4}{"H2 P/L":>9}{"n":>4}   Verdict')
print(SUB)
validated, rejected = [], []
for name in LEAN7:
    d = e7[e7['scanner'] == name]
    for reg in REGIMES:
        g = d[d['hmm_label'] == reg]
        if len(g) < 8 or g['P/L'].sum() >= 0:
            continue
        h1 = g[g['month'] < mid]
        h2 = g[g['month'] >= mid]
        both_neg = (h1['P/L'].sum() < 0) and (h2['P/L'].sum() < 0)
        enough = len(h1) >= 3 and len(h2) >= 3
        if both_neg and enough:
            verdict, tgt = 'VALIDATED', validated
        elif both_neg:
            verdict, tgt = 'thin sample', rejected
        else:
            verdict, tgt = 'REJECTED (sign flip)', rejected
        tgt.append((name, reg))
        print(f'{name:<24}{reg:<20}{g["P/L"].sum():>10,.0f}{len(g):>5}'
              f'{h1["P/L"].sum():>9,.0f}{len(h1):>4}'
              f'{h2["P/L"].sum():>9,.0f}{len(h2):>4}   {verdict}')
if not validated:
    print('  (no rules validated)')
print(f'\nValidated rules: {validated}')
print(f'Rejected rules:  {rejected}')

# ------------------------------- apply overlays to Lean 5 / 6 / 7
print()
print(SEP)
print('  5. LEAN 5 / 6 / 7 — RAW vs VALIDATED OVERLAY')
print(SEP)


def apply_rules(d, rules):
    if not rules:
        return d
    mask = pd.Series(False, index=d.index)
    for name, reg in rules:
        mask |= (d['scanner'] == name) & (d['hmm_label'] == reg)
    return d[~mask]


rows = []
for lab, names in (('Lean 5', LEAN5), ('Lean 6', LEAN6), ('Lean 7', LEAN7)):
    book = e7[e7['scanner'].isin(names)]
    rel = [r for r in validated if r[0] in names]
    for tag, dd, rr in (('raw', book, []),
                        ('+overlay', apply_rules(book, rel), rel)):
        m = metrics(dd)
        m.update({'Portfolio': lab, 'Variant': tag,
                  'Rules': len(rr)})
        rows.append(m)
res = pd.DataFrame(rows)[['Portfolio', 'Variant', 'Rules', 'trades', 'total_pl',
                          'win_rate', 'pf', 'max_dd', 'rodd', 'avg_pl',
                          'ann_sharpe', 'los_mon', 'worst_mon', 'risk', 'ror',
                          'top1']]
res.columns = ['Portfolio', 'Variant', 'Rules', 'Trades', 'Total P/L', 'Win%',
               'PF', 'MaxDD', 'RoDD', 'AvgP/L', 'AnnSharpe', 'LosMon',
               'WorstMon', 'RiskDeployed', 'RoR', 'Top1%']
show = res.copy()
for c in ('Total P/L', 'MaxDD', 'AvgP/L', 'WorstMon', 'RiskDeployed'):
    show[c] = show[c].map(lambda v: f'${v:,.0f}')
for c, f in [('Win%', '{:.1f}%'), ('PF', '{:.2f}'), ('RoDD', '{:,.0f}%'),
             ('AnnSharpe', '{:.2f}'), ('RoR', '{:.1f}%'), ('Top1%', '{:.1f}%')]:
    show[c] = show[c].map(f.format)
pd.set_option('display.width', 300)
print(show.to_string(index=False))

# ---------------------------- out-of-sample only evaluation of overlay
print()
print(SEP)
print('  6. HONEST TEST — overlay applied to H2 ONLY (rules fit on H1)')
print(SEP)
print('Re-derive rules using H1 alone, then measure the effect on H2.\n')
h1 = e7[e7['month'] < mid]
h2 = e7[e7['month'] >= mid]
h1_rules = []
for name in LEAN7:
    for reg in REGIMES:
        g = h1[(h1['scanner'] == name) & (h1['hmm_label'] == reg)]
        if len(g) >= 5 and g['P/L'].sum() < 0:
            h1_rules.append((name, reg))
print(f'Rules derived from H1 only ({len(h1_rules)}):')
for n, r in h1_rules:
    g = h1[(h1['scanner'] == n) & (h1['hmm_label'] == r)]
    print(f'   skip {n} in {r}  (H1: ${g["P/L"].sum():,.0f} over {len(g)})')
print(f'\n{"Portfolio":<12}{"H2 raw P/L":>12}{"H2 n":>7}'
      f'{"H2 overlay P/L":>16}{"n":>6}{"Delta":>10}   Verdict')
print(SUB)
for lab, names in (('Lean 5', LEAN5), ('Lean 6', LEAN6), ('Lean 7', LEAN7)):
    b = h2[h2['scanner'].isin(names)]
    rel = [r for r in h1_rules if r[0] in names]
    f = apply_rules(b, rel)
    delta = f['P/L'].sum() - b['P/L'].sum()
    print(f'{lab:<12}{b["P/L"].sum():>12,.0f}{len(b):>7}'
          f'{f["P/L"].sum():>16,.0f}{len(f):>6}{delta:>+10,.0f}   '
          f'{"HELPED" if delta > 0 else "HURT"}')

# ------------------------------------------- regime frequency context
print()
print(SEP)
print('  7. REGIME FREQUENCY & PORTFOLIO-LEVEL REGIME P/L')
print(SEP)
print(f'{"Regime":<22}{"L7 n":>7}{"L7 P/L":>11}{"L7 Win%":>9}'
      f'{"L6 n":>7}{"L6 P/L":>11}{"L5 n":>7}{"L5 P/L":>11}')
print(SUB)
b6 = e7[e7['scanner'].isin(LEAN6)]
b5 = e7[e7['scanner'].isin(LEAN5)]
for reg in REGIMES:
    a = e7[e7['hmm_label'] == reg]
    c = b6[b6['hmm_label'] == reg]
    f = b5[b5['hmm_label'] == reg]
    print(f'{reg:<22}{len(a):>7}{a["P/L"].sum():>11,.0f}'
          f'{(a["P/L"] > 0).mean()*100:>9.1f}{len(c):>7}{c["P/L"].sum():>11,.0f}'
          f'{len(f):>7}{f["P/L"].sum():>11,.0f}')

e7.to_csv(os.path.join(ANALYSIS, 'lean7_enriched_named.csv'), index=False)
e5.to_csv(os.path.join(ANALYSIS, 'lean5_enriched_named.csv'), index=False)
res.to_csv(os.path.join(ANALYSIS, 'lean567_overlay_comparison.csv'), index=False)
print(f'\n\nExports -> {ANALYSIS}')
