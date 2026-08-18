"""Supplementary: test intermediate portfolios between Lean 5 and Lean 7.

Uses the Lean 7 exports (identical per-bot data to Lean 5) so every variant is
built from the same trade universe.
"""

import os
import numpy as np
import pandas as pd

BOTS = r'G:\My Drive\Colab Notebooks\optionalpha-monitor\bots'
CSV = 'positions - backtest-2025.csv'

SCANNERS = {
    'Flat Fly scanner': 'Flat Fly',
    '145pm Sandwich scanner': '1:45 Sandwich',
    'Afternoon Paycheck scanner': 'Afternoon Paycheck',
    'Gamma Scalper scanner': 'Overnight GEX Scalper',
    'Gold Rush scanner': 'Gold Rush',
    '0DTE Put Hedge scanner': '0DTE Put Hedge',
    'Gold Bull 1DTE scanner': 'Gold Bull 1DTE',
}
CORE5 = ['Flat Fly', '1:45 Sandwich', 'Afternoon Paycheck', 'Gold Rush',
         'Gold Bull 1DTE']


def parse_dt(s):
    out = pd.to_datetime(s, format='%b %d, %Y %I:%M%p', errors='coerce')
    if out.isna().any():
        out = out.fillna(pd.to_datetime(s, format='mixed', errors='coerce'))
    return out


frames = []
for folder, name in SCANNERS.items():
    df = pd.read_csv(os.path.join(BOTS, 'Lean 7', folder, CSV))
    df['scanner'] = name
    frames.append(df)
d = pd.concat(frames, ignore_index=True)
for c in ('P/L', 'Risk'):
    d[c] = pd.to_numeric(d[c], errors='coerce')
d['Risk'] = d['Risk'].abs()
d = d.dropna(subset=['P/L'])
d['open_dt'] = parse_dt(d['Opened'])
d['month'] = d['open_dt'].dt.to_period('M')
d['date'] = d['open_dt'].dt.normalize()
d = d.sort_values('open_dt').reset_index(drop=True)


def evaluate(names, label):
    s = d[d['scanner'].isin(names)].sort_values('open_dt').reset_index(drop=True)
    pl = s['P/L']
    cum = pl.cumsum()
    dd = cum - cum.cummax()
    gw, gl = pl[pl > 0].sum(), -pl[pl <= 0].sum()
    mon = s.groupby('month')['P/L'].sum()
    risk = s['Risk'].sum()
    return {
        'Portfolio': label,
        'Bots': len(names),
        'Trades': len(s),
        'Total P/L': pl.sum(),
        'Win%': (pl > 0).mean() * 100,
        'PF': gw / gl,
        'MaxDD': dd.min(),
        'RoDD': pl.sum() / abs(dd.min()) * 100,
        'Avg P/L': pl.mean(),
        'Sharpe/trd': pl.mean() / pl.std(),
        'MonSharpe': mon.mean() / mon.std(),
        'AnnSharpe': mon.mean() / mon.std() * np.sqrt(12),
        'LosMon': f'{(mon < 0).sum()}/{len(mon)}',
        'WorstMon': mon.min(),
        'RiskDeployed': risk,
        'RoR%': pl.sum() / risk * 100,
        'Top1%': pl.max() / pl.sum() * 100,
    }


GEX, HEDGE = 'Overnight GEX Scalper', '0DTE Put Hedge'
variants = [
    (CORE5, 'Lean 5 (core)'),
    (CORE5 + [GEX], 'Lean 6 (+GEX Scalper)'),
    (CORE5 + [HEDGE], 'Lean 6 (+Put Hedge)'),
    (CORE5 + [GEX, HEDGE], 'Lean 7 (all)'),
]
res = pd.DataFrame([evaluate(n, l) for n, l in variants])

pd.set_option('display.width', 250)
print('=' * 118)
print('  VARIANT COMPARISON — same trade universe, 2025-01-01+')
print('=' * 118)
show = res.copy()
for c in ('Total P/L', 'MaxDD', 'Avg P/L', 'WorstMon', 'RiskDeployed'):
    show[c] = show[c].map(lambda v: f'${v:,.0f}')
for c, f in [('Win%', '{:.1f}%'), ('PF', '{:.2f}'), ('RoDD', '{:,.0f}%'),
             ('Sharpe/trd', '{:.3f}'), ('MonSharpe', '{:.2f}'),
             ('AnnSharpe', '{:.2f}'), ('RoR%', '{:.1f}%'), ('Top1%', '{:.1f}%')]:
    show[c] = show[c].map(f.format)
print(show.to_string(index=False))

print('\n' + '=' * 118)
print('  DROP-ONE TEST — remove each scanner from Lean 7')
print('=' * 118)
allnames = list(SCANNERS.values())
base = evaluate(allnames, 'Lean 7')
rows = []
for n in allnames:
    keep = [x for x in allnames if x != n]
    r = evaluate(keep, f'without {n}')
    rows.append({
        'Removed': n,
        'Trades': r['Trades'],
        'Total P/L': r['Total P/L'],
        'dP/L': r['Total P/L'] - base['Total P/L'],
        'MaxDD': r['MaxDD'],
        'dDD': abs(r['MaxDD']) - abs(base['MaxDD']),
        'RoDD': r['RoDD'],
        'dRoDD': r['RoDD'] - base['RoDD'],
        'PF': r['PF'],
        'AnnSharpe': r['AnnSharpe'],
        'RoR%': r['RoR%'],
    })
dr = pd.DataFrame(rows).sort_values('dRoDD', ascending=False)
out = dr.copy()
for c in ('Total P/L', 'dP/L', 'MaxDD', 'dDD'):
    out[c] = out[c].map(lambda v: f'${v:,.0f}')
for c, f in [('RoDD', '{:,.0f}%'), ('dRoDD', '{:+,.0f}pp'), ('PF', '{:.2f}'),
             ('AnnSharpe', '{:.2f}'), ('RoR%', '{:.1f}%')]:
    out[c] = out[c].map(f.format)
print(f'Baseline Lean 7: ${base["Total P/L"]:,.0f} | DD ${base["MaxDD"]:,.0f} | '
      f'RoDD {base["RoDD"]:,.0f}% | PF {base["PF"]:.2f} | '
      f'AnnSharpe {base["AnnSharpe"]:.2f} | RoR {base["RoR%"]:.1f}%\n')
print(out.to_string(index=False))

print('\n' + '=' * 118)
print('  0DTE PUT HEDGE — monthly profile (is it a hedge or a lottery ticket?)')
print('=' * 118)
h = d[d['scanner'] == HEDGE]
hm = h.groupby('month')['P/L'].sum()
core = d[d['scanner'].isin(CORE5)].groupby('month')['P/L'].sum()
cmp_ = pd.DataFrame({'PutHedge': hm, 'Core5': core}).fillna(0)
cmp_['CoreNegative'] = cmp_['Core5'] < 0
print(cmp_.round(0).to_string())
print(f'\nPositive months: {(hm > 0).sum()}/{len(hm)}   '
      f'Negative months: {(hm < 0).sum()}/{len(hm)}')
print(f'Best month ${hm.max():,.0f} ({hm.idxmax()}) = '
      f'{hm.max()/h["P/L"][h["P/L"]>0].sum()*100:.0f}% of its entire gross profit')
neg = cmp_[cmp_['CoreNegative']]
print(f'\nIn months where the Core 5 lost money ({len(neg)} month(s)):')
for m, r in neg.iterrows():
    print(f'  {m}: Core 5 ${r["Core5"]:,.0f}, Put Hedge ${r["PutHedge"]:,.0f} '
          f'-> {"HEDGED" if r["PutHedge"] > 0 else "ADDED TO THE LOSS"}')

print('\n' + '=' * 118)
print('  GEX SCALPER — trend check (is it improving?)')
print('=' * 118)
g = d[d['scanner'] == GEX]
gm = g.groupby('month')['P/L'].sum()
half = len(gm) // 2
print(f'First half  ({gm.index[0]} .. {gm.index[half-1]}): '
      f'${gm.iloc[:half].sum():,.0f} over {len(g[g["month"].isin(gm.index[:half])])} trades')
print(f'Second half ({gm.index[half]} .. {gm.index[-1]}): '
      f'${gm.iloc[half:].sum():,.0f} over {len(g[g["month"].isin(gm.index[half:])])} trades')
print(f'\nMonthly P/L: {", ".join(f"{m}:{v:+,.0f}" for m, v in gm.items())}')

res.to_csv(os.path.join(BOTS, '..', 'analysis', 'variant_comparison.csv'), index=False)
dr.to_csv(os.path.join(BOTS, '..', 'analysis', 'drop_one_test.csv'), index=False)
print('\nExports -> analysis/variant_comparison.csv, analysis/drop_one_test.csv')
