"""Consolidated Lean 5 / 6 / 7 summary — writes console output and a markdown report."""

import os
from datetime import datetime
import numpy as np
import pandas as pd

ROOT = r'G:\My Drive\Colab Notebooks\optionalpha-monitor'
ANALYSIS = os.path.join(ROOT, 'analysis')

CORE5 = ['Flat Fly', '1:45 Sandwich', 'Afternoon Paycheck', 'Gold Rush',
         'Gold Bull 1DTE']
GEX, HEDGE = 'Overnight GEX Scalper', '0DTE Put Hedge'
PORTS = {'Lean 5': CORE5, 'Lean 6': CORE5 + [GEX], 'Lean 7': CORE5 + [GEX, HEDGE]}
REGIMES = ['Negative Trending', 'Negative Volatile', 'Positive Stable',
           'Positive Weakening']

d = pd.read_csv(os.path.join(ANALYSIS, 'lean7_enriched_named.csv'))
d['month'] = pd.PeriodIndex(d['month'], freq='M')
d['open_dt'] = pd.to_datetime(d['open_dt'])
d['date'] = d['open_dt'].dt.normalize()
for c in ('P/L', 'Risk'):
    d[c] = pd.to_numeric(d[c], errors='coerce')
d = d.dropna(subset=['P/L']).sort_values('open_dt').reset_index(drop=True)


def book(names):
    return d[d['scanner'].isin(names)].sort_values('open_dt').reset_index(drop=True)


def metrics(b):
    pl = b['P/L']
    cum = pl.cumsum()
    dd = cum - cum.cummax()
    gw, gl = pl[pl > 0].sum(), -pl[pl <= 0].sum()
    mon = b.groupby('month')['P/L'].sum()
    per_day = b.groupby('date').agg(n=('P/L', 'size'), risk=('Risk', 'sum'),
                                    pl=('P/L', 'sum'))
    sign = np.where(pl > 0, 1, -1)
    ws = ls = cur = 0
    prev = 0
    for s in sign:
        cur = cur + 1 if s == prev else 1
        prev = s
        ws, ls = (max(ws, cur), ls) if s > 0 else (ws, max(ls, cur))
    t = dd.idxmin()
    p = cum.loc[:t].idxmax()
    aft = cum.loc[t:]
    rec = aft[aft >= cum.loc[p]]
    return {
        'Trades': len(b), 'Total P/L': pl.sum(),
        'Win rate': (pl > 0).mean() * 100,
        'Wins': int((pl > 0).sum()), 'Losses': int((pl <= 0).sum()),
        'Profit factor': gw / gl,
        'Max DD': dd.min(),
        'Return on DD': pl.sum() / abs(dd.min()) * 100,
        'Avg P/L': pl.mean(), 'Std P/L': pl.std(),
        'Sharpe/trade': pl.mean() / pl.std(),
        'Monthly Sharpe': mon.mean() / mon.std(),
        'Ann Sharpe': mon.mean() / mon.std() * np.sqrt(12),
        'Losing months': f'{int((mon < 0).sum())}/{len(mon)}',
        'Worst month': mon.min(), 'Best month': mon.max(),
        'Avg win': pl[pl > 0].mean(), 'Avg loss': pl[pl <= 0].mean(),
        'Best trade': pl.max(), 'Worst trade': pl.min(),
        'Top-1 share': pl.max() / pl.sum() * 100,
        'Top-10 share': pl.nlargest(10).sum() / pl.sum() * 100,
        'Win streak': ws, 'Loss streak': -ls,
        'Avg risk': b['Risk'].mean(), 'Risk deployed': b['Risk'].sum(),
        'Return on risk': pl.sum() / b['Risk'].sum() * 100,
        'Profit/$1k risk': pl.sum() / b['Risk'].sum() * 1000,
        'Trading days': len(per_day),
        'Max pos/day': int(per_day['n'].max()),
        'Peak day risk': per_day['risk'].max(),
        'Worst day': per_day['pl'].min(),
        'Losing days': f'{int((per_day["pl"] < 0).sum())}/{len(per_day)}',
        '_dd_window': (b.loc[p, 'open_dt'].date(), b.loc[t, 'open_dt'].date(),
                       b.loc[rec.index[0], 'open_dt'].date() if len(rec) else None,
                       b.loc[p:t]),
        '_mon': mon,
    }


M = {k: metrics(book(v)) for k, v in PORTS.items()}

FMT = {
    'Trades': '{:,.0f}', 'Total P/L': '${:,.0f}', 'Win rate': '{:.1f}%',
    'Profit factor': '{:.2f}', 'Max DD': '${:,.0f}', 'Return on DD': '{:,.0f}%',
    'Avg P/L': '${:,.0f}', 'Std P/L': '${:,.0f}', 'Sharpe/trade': '{:.3f}',
    'Monthly Sharpe': '{:.2f}', 'Ann Sharpe': '{:.2f}',
    'Worst month': '${:,.0f}', 'Best month': '${:,.0f}',
    'Avg win': '${:,.0f}', 'Avg loss': '${:,.0f}', 'Best trade': '${:,.0f}',
    'Worst trade': '${:,.0f}', 'Top-1 share': '{:.1f}%',
    'Top-10 share': '{:.1f}%', 'Win streak': '{:.0f}', 'Loss streak': '{:.0f}',
    'Avg risk': '${:,.0f}', 'Risk deployed': '${:,.0f}',
    'Return on risk': '{:.1f}%', 'Profit/$1k risk': '${:,.0f}',
    'Trading days': '{:,.0f}', 'Max pos/day': '{:.0f}',
    'Peak day risk': '${:,.0f}', 'Worst day': '${:,.0f}',
}
ORDER = ['Trades', 'Total P/L', 'Win rate', 'Wins', 'Losses', 'Profit factor',
         'Max DD', 'Return on DD', 'Avg P/L', 'Sharpe/trade', 'Monthly Sharpe',
         'Ann Sharpe', 'Losing months', 'Worst month', 'Best month', 'Avg win',
         'Avg loss', 'Best trade', 'Worst trade', 'Top-1 share', 'Top-10 share',
         'Win streak', 'Loss streak', 'Avg risk', 'Risk deployed',
         'Return on risk', 'Profit/$1k risk', 'Trading days', 'Max pos/day',
         'Peak day risk', 'Worst day', 'Losing days']

L = []
L.append(f'# Lean 5 / 6 / 7 — Consolidated Summary')
L.append(f'\n_Generated {datetime.now():%Y-%m-%d %H:%M} | '
         f'OA-filtered combined books, HMM-enriched | '
         f'{d["open_dt"].min():%Y-%m-%d} to {d["open_dt"].max():%Y-%m-%d} '
         f'(20 months)_')

L.append('\n## Composition\n')
L.append('| Portfolio | Scanners |')
L.append('|---|---|')
L.append(f'| **Lean 5** | {", ".join(CORE5)} |')
L.append(f'| **Lean 6** | Lean 5 + **{GEX}** |')
L.append(f'| **Lean 7** | Lean 6 + **{HEDGE}** |')

L.append('\n## Head-to-head\n')
L.append('| Metric | Lean 5 | Lean 6 | Lean 7 | Best |')
L.append('|---|---|---|---|---|')
HIGHER = {'Total P/L', 'Win rate', 'Profit factor', 'Return on DD', 'Avg P/L',
          'Sharpe/trade', 'Monthly Sharpe', 'Ann Sharpe', 'Best month',
          'Avg win', 'Best trade', 'Win streak', 'Return on risk',
          'Profit/$1k risk', 'Max DD', 'Worst month', 'Worst trade',
          'Worst day', 'Avg loss'}
LOWER = {'Top-1 share', 'Top-10 share', 'Avg risk', 'Risk deployed',
         'Peak day risk'}
for k in ORDER:
    vals = [M[p][k] for p in PORTS]
    if isinstance(vals[0], str):
        cells = vals
        best = ''
    else:
        f = FMT.get(k, '{}')
        cells = [f.format(v) for v in vals]
        if k in HIGHER:
            bi = int(np.argmax(vals))
        elif k in LOWER:
            bi = int(np.argmin(vals))
        else:
            bi = None
        best = list(PORTS)[bi] if bi is not None else ''
        if bi is not None:
            cells[bi] = f'**{cells[bi]}**'
    L.append(f'| {k} | ' + ' | '.join(cells) + f' | {best} |')

L.append('\n## Marginal economics\n')
L.append('| Step | ΔP/L | ΔMax DD | ΔRisk deployed | Return on marginal risk | '
         'Marginal RoDD |')
L.append('|---|---|---|---|---|---|')
for a, b in (('Lean 5', 'Lean 6'), ('Lean 6', 'Lean 7'), ('Lean 5', 'Lean 7')):
    dp = M[b]['Total P/L'] - M[a]['Total P/L']
    dd = abs(M[b]['Max DD']) - abs(M[a]['Max DD'])
    dr = M[b]['Risk deployed'] - M[a]['Risk deployed']
    L.append(f'| {a} -> {b} | ${dp:,.0f} | ${dd:,.0f} | ${dr:,.0f} | '
             f'{dp/dr*100:.1f}% | {dp/dd*100:,.0f}% |')

L.append('\n## Drawdown attribution\n')
for p in PORTS:
    st, en, rec, win = M[p]['_dd_window']
    L.append(f'\n**{p}** — max DD {FMT["Max DD"].format(M[p]["Max DD"])} '
             f'({st} to {en}, {len(win)} trades; '
             f'recovered {rec if rec else "NOT recovered"})\n')
    L.append('| Scanner | Contribution | Trades |')
    L.append('|---|---|---|')
    agg = win.groupby('scanner')['P/L'].agg(['sum', 'size']).sort_values('sum')
    for s, v in agg.iterrows():
        L.append(f'| {s} | ${v["sum"]:,.0f} | {v["size"]:.0f} |')

L.append('\n## Monthly P/L\n')
mon = pd.DataFrame({p: M[p]['_mon'] for p in PORTS}).fillna(0)
L.append('| Month | Lean 5 | Lean 6 | Lean 7 |')
L.append('|---|---|---|---|')
for m, row in mon.iterrows():
    L.append(f'| {m} | ${row["Lean 5"]:,.0f} | ${row["Lean 6"]:,.0f} | '
             f'${row["Lean 7"]:,.0f} |')

L.append('\n## Performance by HMM regime\n')
L.append('| Regime | L5 n | L5 P/L | L6 n | L6 P/L | L7 n | L7 P/L | L7 Win% |')
L.append('|---|---|---|---|---|---|---|---|')
for r in REGIMES:
    c = []
    for p in PORTS:
        b = book(PORTS[p])
        g = b[b['hmm_label'] == r]
        c += [len(g), g['P/L'].sum()]
    b7 = book(PORTS['Lean 7'])
    g7 = b7[b7['hmm_label'] == r]
    L.append(f'| {r} | {c[0]} | ${c[1]:,.0f} | {c[2]} | ${c[3]:,.0f} | '
             f'{c[4]} | ${c[5]:,.0f} | {(g7["P/L"] > 0).mean()*100:.1f}% |')

L.append('\n## Per-scanner x regime (Lean 7 book)\n')
L.append('| Scanner | Negative Trending | Negative Volatile | Positive Stable '
         '| Positive Weakening | Total |')
L.append('|---|---|---|---|---|---|')
for s in CORE5 + [GEX, HEDGE]:
    g = d[d['scanner'] == s]
    cells = []
    for r in REGIMES:
        x = g[g['hmm_label'] == r]
        cells.append(f'${x["P/L"].sum():,.0f} ({len(x)})' if len(x) else '—')
    L.append(f'| **{s}** | ' + ' | '.join(cells) + f' | ${g["P/L"].sum():,.0f} |')

L.append('\n## Recency — last 3 months vs prior\n')
months = sorted(d['month'].unique())
recent = months[-3:]
L.append('| Series | Recent P/L | n | Recent avg | Prior P/L | n | Prior avg | '
         'Change |')
L.append('|---|---|---|---|---|---|---|---|')
for lab, b in [(p, book(PORTS[p])) for p in PORTS] + \
              [(s, d[d['scanner'] == s]) for s in CORE5 + [GEX, HEDGE]]:
    r = b[b['month'].isin(recent)]
    pr = b[~b['month'].isin(recent)]
    ra = r['P/L'].mean() if len(r) else 0
    pa = pr['P/L'].mean() if len(pr) else 0
    ch = f'{(ra/pa-1)*100:+.0f}%' if pa else 'n/a'
    L.append(f'| {lab} | ${r["P/L"].sum():,.0f} | {len(r)} | ${ra:,.0f} | '
             f'${pr["P/L"].sum():,.0f} | {len(pr)} | ${pa:,.0f} | {ch} |')

md = '\n'.join(L)
out = os.path.join(ANALYSIS, f'lean567-summary-{datetime.now():%Y%m%d-%H%M}.md')
with open(out, 'w', encoding='utf-8') as f:
    f.write(md + '\n')

print(md)
print(f'\n\nMarkdown summary written to: {out}')
