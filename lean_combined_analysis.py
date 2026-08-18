"""DEFINITIVE Lean 5 vs Lean 7 analysis using OptionAlpha COMBINED portfolio exports.

Inputs
------
bots/Lean 5/positions - backtest-2025-lean5.csv   (360 rows - OA filtered)
bots/Lean 7/positions - backtest-2025-lean7.csv   (542 rows - OA filtered)
analysis/lean5_trades_2025.csv                    (383 rows - per-bot, unfiltered)
analysis/lean7_trades_2025.csv                    (565 rows - per-bot, unfiltered)

The combined exports carry a 'Test' column holding OptionAlpha's bot LETTER,
which is re-assigned when portfolio composition changes. We therefore resolve
letters to stable scanner NAMES by joining on trade identity against the
preserved per-bot exports.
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
EXTRA2 = ['Overnight GEX Scalper', '0DTE Put Hedge']


def parse_dt(s):
    out = pd.to_datetime(s, format='%b %d, %Y %I:%M%p', errors='coerce')
    if out.isna().any():
        out = out.fillna(pd.to_datetime(s, format='mixed', errors='coerce'))
    return out


def prep(df):
    for c in ('P/L', 'Risk', 'Premium', 'Quantity', 'Max Loss', 'Max Profit'):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors='coerce')
    df['Risk'] = df['Risk'].abs()
    df = df.dropna(subset=['P/L']).copy()
    df['open_dt'] = parse_dt(df['Opened'])
    df['date'] = df['open_dt'].dt.normalize()
    df['month'] = df['open_dt'].dt.to_period('M')
    df['tod'] = df['open_dt'].dt.strftime('%H:%M')
    df['key'] = (df['Opened'].astype(str) + '|' + df['Legs'].astype(str)
                 + '|' + df['Quantity'].astype(str))
    return df.sort_values('open_dt').reset_index(drop=True)


# ------------------------------------------------------------------ load
comb5 = prep(pd.read_csv(os.path.join(ROOT, 'bots', 'Lean 5',
                                      'positions - backtest-2025-lean5.csv')))
comb7 = prep(pd.read_csv(os.path.join(ROOT, 'bots', 'Lean 7',
                                      'positions - backtest-2025-lean7.csv')))
bot5 = prep(pd.read_csv(os.path.join(ANALYSIS, 'lean5_trades_2025.csv')))
bot7 = prep(pd.read_csv(os.path.join(ANALYSIS, 'lean7_trades_2025.csv')))

print(SEP)
print('  0. LETTER -> NAME RESOLUTION (letters are NOT stable across portfolios)')
print(SEP)


def resolve(comb, bots, label):
    """Map OA 'Test' letter -> stable scanner name using trade identity."""
    lut = bots.drop_duplicates('key').set_index('key')['scanner']
    comb = comb.copy()
    comb['scanner'] = comb['key'].map(lut)
    # cross-tab letter vs resolved name to verify a clean 1:1 mapping
    ct = pd.crosstab(comb['Test'], comb['scanner'])
    print(f'\n{label} — letter x resolved name:')
    print(ct.to_string())
    mapping, ambiguous = {}, []
    for letter in ct.index:
        row = ct.loc[letter]
        hits = row[row > 0]
        if len(hits) == 1:
            mapping[letter] = hits.index[0]
        else:
            ambiguous.append((letter, dict(hits)))
    # fill any rows the join missed, using the letter mapping
    miss = comb['scanner'].isna()
    if miss.any():
        comb.loc[miss, 'scanner'] = comb.loc[miss, 'Test'].map(mapping)
    print(f'\n{label} resolved mapping:')
    for k, v in sorted(mapping.items()):
        n = (comb['Test'] == k).sum()
        print(f'   {label} bot "{k}"  ->  {v:<24} ({n} trades)')
    if ambiguous:
        print(f'  !! AMBIGUOUS letters: {ambiguous}')
    still = comb['scanner'].isna().sum()
    if still:
        print(f'  !! {still} trades could not be resolved')
    return comb, mapping


comb5, map5 = resolve(comb5, bot5, 'Lean 5')
comb7, map7 = resolve(comb7, bot7, 'Lean 7')

print(f'\n>> CONFIRMATION OF LETTER INSTABILITY:')
inv5 = {v: k for k, v in map5.items()}
inv7 = {v: k for k, v in map7.items()}
print(f'   {"Scanner":<24}{"Lean 7 letter":>15}{"Lean 5 letter":>15}   Changed?')
for name in inv7:
    l7 = inv7.get(name, '-')
    l5 = inv5.get(name, '(absent)')
    ch = 'n/a' if l5 == '(absent)' else ('YES' if l5 != l7 else 'no')
    print(f'   {name:<24}{l7:>15}{l5:>15}   {ch}')

# --------------------------------------------- filtered trade forensics
print()
print(SEP)
print('  1. THE FILTERED TRADES — what OptionAlpha removed and why')
print(SEP)
for label, comb, bots in (('Lean 5', comb5, bot5), ('Lean 7', comb7, bot7)):
    ck, bk = set(comb['key']), set(bots['key'])
    dropped = bots[~bots['key'].isin(ck)]
    added = comb[~comb['key'].isin(bk)]
    print(f'\n{label}: per-bot {len(bots)} -> combined {len(comb)}  '
          f'({len(dropped)} dropped, {len(added)} unexplained additions)')
    print(f'  Per-bot P/L  ${bots["P/L"].sum():>10,.0f}')
    print(f'  Combined P/L ${comb["P/L"].sum():>10,.0f}   '
          f'delta ${comb["P/L"].sum()-bots["P/L"].sum():+,.0f}')
    if len(dropped):
        print(f'  Dropped: net P/L ${dropped["P/L"].sum():,.0f}  '
              f'({(dropped["P/L"] > 0).sum()}W/{(dropped["P/L"] <= 0).sum()}L), '
              f'avg ${dropped["P/L"].mean():,.0f}, '
              f'risk ${dropped["Risk"].sum():,.0f}')
        print(f'  Dropped by scanner:')
        for s, g in dropped.groupby('scanner'):
            print(f'    {s:<24} {len(g):>3} trades, '
                  f'net ${g["P/L"].sum():>8,.0f}, '
                  f'avg ${g["P/L"].mean():>7,.0f}, '
                  f'{(g["P/L"] > 0).sum()}W/{(g["P/L"] <= 0).sum()}L')
        # why? look for same-day collisions inside the combined book
        print(f'  Dropped trade detail:')
        for _, r in dropped.sort_values('open_dt').iterrows():
            same = comb[comb['date'] == r['date']]
            others = ', '.join(f'{x} @{y}' for x, y in
                               zip(same['scanner'], same['tod'])) or 'none'
            print(f'    {r["open_dt"].strftime("%Y-%m-%d %H:%M")} '
                  f'{r["scanner"]:<22} P/L ${r["P/L"]:>7,.0f} '
                  f'risk ${r["Risk"]:>6,.0f} | same-day kept: {others}')

# ----------------------------------------- per-scanner in combined book
print()
print(SEP)
print('  2. PER-SCANNER METRICS INSIDE THE FILTERED COMBINED BOOK')
print(SEP)


def metrics(d, label=''):
    pl = d['P/L']
    cum = pl.cumsum()
    dd = cum - cum.cummax()
    gw, gl = pl[pl > 0].sum(), -pl[pl <= 0].sum()
    mon = d.groupby('month')['P/L'].sum()
    risk = d['Risk'].sum()
    sign = np.where(pl > 0, 1, -1)
    ws = ls = cur = 0
    prev = 0
    for s in sign:
        cur = cur + 1 if s == prev else 1
        prev = s
        ws, ls = (max(ws, cur), ls) if s > 0 else (ws, max(ls, cur))
    return {
        'label': label, 'trades': len(d), 'total_pl': pl.sum(),
        'win_rate': (pl > 0).mean() * 100,
        'wins': int((pl > 0).sum()), 'losses': int((pl <= 0).sum()),
        'pf': gw / gl if gl else np.inf,
        'max_dd': dd.min(),
        'rodd': pl.sum() / abs(dd.min()) * 100 if dd.min() < 0 else np.nan,
        'avg_pl': pl.mean(), 'std_pl': pl.std(),
        'sharpe_trade': pl.mean() / pl.std() if pl.std() else np.nan,
        'avg_win': pl[pl > 0].mean() if (pl > 0).any() else 0,
        'avg_loss': pl[pl <= 0].mean() if (pl <= 0).any() else 0,
        'best': pl.max(), 'worst': pl.min(),
        'avg_risk': d['Risk'].mean(), 'risk_deployed': risk,
        'ror': pl.sum() / risk * 100 if risk else np.nan,
        'mon_sharpe': mon.mean() / mon.std() if mon.std() else np.nan,
        'ann_sharpe': mon.mean() / mon.std() * np.sqrt(12) if mon.std() else np.nan,
        'los_mon': f'{int((mon < 0).sum())}/{len(mon)}',
        'worst_mon': mon.min(), 'best_mon': mon.max(),
        'win_streak': ws, 'loss_streak': -ls,
        'top1_share': pl.max() / pl.sum() * 100 if pl.sum() else np.nan,
    }


print(f'{"Scanner":<24}{"Port":<8}{"Trades":>7}{"Total P/L":>11}{"Win%":>7}'
      f'{"PF":>6}{"MaxDD":>9}{"RoDD":>8}{"AvgP/L":>8}{"AvgRisk":>9}{"RoR":>8}')
print(SUB)
per = {}
for port, d in (('Lean 5', comb5), ('Lean 7', comb7)):
    order = d.groupby('scanner')['P/L'].sum().sort_values(ascending=False).index
    for name in order:
        m = metrics(d[d['scanner'] == name], name)
        per[(port, name)] = m
        print(f'{name:<24}{port:<8}{m["trades"]:>7}{m["total_pl"]:>11,.0f}'
              f'{m["win_rate"]:>7.1f}{m["pf"]:>6.2f}{m["max_dd"]:>9,.0f}'
              f'{m["rodd"]:>7,.0f}%{m["avg_pl"]:>8,.0f}{m["avg_risk"]:>9,.0f}'
              f'{m["ror"]:>7.1f}%')
    print(SUB)

# ---------------------------------- shared-5 behaviour change L7 -> L5
print()
print(SEP)
print('  3. DID REMOVING 2 SCANNERS CHANGE THE OTHER 5? (filtered view)')
print(SEP)
print(f'{"Scanner":<24}{"L7 n":>7}{"L5 n":>7}{"dn":>6}{"L7 P/L":>11}'
      f'{"L5 P/L":>11}{"dP/L":>10}')
print(SUB)
tot = {'l7n': 0, 'l5n': 0, 'l7p': 0.0, 'l5p': 0.0}
for name in CORE5:
    a, b = comb7[comb7['scanner'] == name], comb5[comb5['scanner'] == name]
    tot['l7n'] += len(a); tot['l5n'] += len(b)
    tot['l7p'] += a['P/L'].sum(); tot['l5p'] += b['P/L'].sum()
    print(f'{name:<24}{len(a):>7}{len(b):>7}{len(b)-len(a):>+6}'
          f'{a["P/L"].sum():>11,.0f}{b["P/L"].sum():>11,.0f}'
          f'{b["P/L"].sum()-a["P/L"].sum():>+10,.0f}')
print(SUB)
print(f'{"TOTAL shared 5":<24}{tot["l7n"]:>7}{tot["l5n"]:>7}'
      f'{tot["l5n"]-tot["l7n"]:>+6}{tot["l7p"]:>11,.0f}{tot["l5p"]:>11,.0f}'
      f'{tot["l5p"]-tot["l7p"]:>+10,.0f}')

print('\nTrade-identity diff on the shared 5 (unlocked / lost):')
any_change = False
for name in CORE5:
    k7 = set(comb7[comb7['scanner'] == name]['key'])
    k5 = set(comb5[comb5['scanner'] == name]['key'])
    only5 = comb5[(comb5['scanner'] == name) & (~comb5['key'].isin(k7))]
    only7 = comb7[(comb7['scanner'] == name) & (~comb7['key'].isin(k5))]
    if len(only5) or len(only7):
        any_change = True
        print(f'\n  {name}:')
        if len(only5):
            print(f'    UNLOCKED in Lean 5: {len(only5)} trades, '
                  f'net ${only5["P/L"].sum():,.0f} '
                  f'({(only5["P/L"] > 0).sum()}W/{(only5["P/L"] <= 0).sum()}L)')
            for _, r in only5.iterrows():
                print(f'      {r["open_dt"].strftime("%Y-%m-%d %H:%M")} '
                      f'{r["Type"]:<16} P/L ${r["P/L"]:>7,.0f} '
                      f'risk ${r["Risk"]:>6,.0f}')
        if len(only7):
            print(f'    LOST vs Lean 7: {len(only7)} trades, '
                  f'net ${only7["P/L"].sum():,.0f}')
            for _, r in only7.iterrows():
                print(f'      {r["open_dt"].strftime("%Y-%m-%d %H:%M")} '
                      f'{r["Type"]:<16} P/L ${r["P/L"]:>7,.0f} '
                      f'risk ${r["Risk"]:>6,.0f}')
if not any_change:
    print('  NONE — the shared 5 traded identically in both filtered books.')

# ------------------------------------------------- portfolio head-to-head
print()
print(SEP)
print('  4. PORTFOLIO HEAD-TO-HEAD (OA-filtered combined books)')
print(SEP)
M5, M7 = metrics(comb5, 'Lean 5'), metrics(comb7, 'Lean 7')
rows = [
    ('Trades', 'trades', '{:,.0f}'),
    ('Total P/L', 'total_pl', '${:,.0f}'),
    ('Win rate', 'win_rate', '{:.1f}%'),
    ('Win / Loss', None, None),
    ('Profit factor', 'pf', '{:.2f}'),
    ('Max drawdown', 'max_dd', '${:,.0f}'),
    ('Return on DD', 'rodd', '{:,.0f}%'),
    ('Avg P/L / trade', 'avg_pl', '${:,.0f}'),
    ('Std dev / trade', 'std_pl', '${:,.0f}'),
    ('Sharpe / trade', 'sharpe_trade', '{:.3f}'),
    ('Monthly Sharpe', 'mon_sharpe', '{:.2f}'),
    ('Annualised Sharpe', 'ann_sharpe', '{:.2f}'),
    ('Losing months', 'los_mon', '{}'),
    ('Worst month', 'worst_mon', '${:,.0f}'),
    ('Best month', 'best_mon', '${:,.0f}'),
    ('Avg win', 'avg_win', '${:,.0f}'),
    ('Avg loss', 'avg_loss', '${:,.0f}'),
    ('Best trade', 'best', '${:,.0f}'),
    ('Worst trade', 'worst', '${:,.0f}'),
    ('Top-1 % of net profit', 'top1_share', '{:.1f}%'),
    ('Longest win streak', 'win_streak', '{:.0f}'),
    ('Longest loss streak', 'loss_streak', '{:.0f}'),
    ('Avg risk / trade', 'avg_risk', '${:,.0f}'),
    ('Cumulative risk', 'risk_deployed', '${:,.0f}'),
    ('Return on risk', 'ror', '{:.1f}%'),
]
print(f'{"Metric":<26}{"Lean 5":>15}{"Lean 7":>15}{"Delta (7-5)":>16}')
print(SUB)
for lab, key, fmt in rows:
    if key is None:
        print(f'{lab:<26}{f"{M5["wins"]}W/{M5["losses"]}L":>15}'
              f'{f"{M7["wins"]}W/{M7["losses"]}L":>15}{"":>16}')
        continue
    v5, v7 = M5[key], M7[key]
    if isinstance(v5, str):
        print(f'{lab:<26}{v5:>15}{v7:>15}{"":>16}')
    else:
        print(f'{lab:<26}{fmt.format(v5):>15}{fmt.format(v7):>15}'
              f'{fmt.format(v7 - v5):>16}')

print(f'\nProfit per $1,000 cumulative risk:  '
      f'Lean 5 ${M5["total_pl"]/M5["risk_deployed"]*1000:,.0f}   '
      f'Lean 7 ${M7["total_pl"]/M7["risk_deployed"]*1000:,.0f}')
mp = M7['total_pl'] - M5['total_pl']
md = abs(M7['max_dd']) - abs(M5['max_dd'])
mr = M7['risk_deployed'] - M5['risk_deployed']
print(f'Marginal P/L ${mp:,.0f} | marginal DD ${md:,.0f} | '
      f'marginal risk ${mr:,.0f}')
if md > 0:
    print(f'Marginal return on marginal DD:   {mp/md*100:,.0f}%  '
          f'(Lean 5 portfolio RoDD {M5["rodd"]:,.0f}%)')
print(f'Return on marginal risk:          {mp/mr*100:.1f}%  '
      f'(Lean 5 RoR {M5["ror"]:.1f}%)')

# --------------------------------------------------- monthly + drawdown
print()
print(SEP)
print('  5. MONTHLY P/L (filtered combined)')
print(SEP)
mon = comb7.pivot_table(index='month', columns='scanner', values='P/L',
                        aggfunc='sum').fillna(0.0)
mon['LEAN 7'] = comb7.groupby('month')['P/L'].sum()
mon['LEAN 5'] = comb5.groupby('month')['P/L'].sum()
print(mon.fillna(0).round(0).to_string())

print()
print(SEP)
print('  6. DRAWDOWN ATTRIBUTION (filtered combined)')
print(SEP)
for label, d in (('Lean 5', comb5), ('Lean 7', comb7)):
    cum = d['P/L'].cumsum()
    dd = cum - cum.cummax()
    t = dd.idxmin()
    p = cum.loc[:t].idxmax()
    w = d.loc[p:t]
    print(f'\n{label}: max DD ${dd.min():,.0f}  '
          f'({d.loc[p,"open_dt"].date()} -> {d.loc[t,"open_dt"].date()}, '
          f'{len(w)} trades, {(d.loc[t,"open_dt"]-d.loc[p,"open_dt"]).days} days)')
    for s, v in w.groupby('scanner')['P/L'].agg(['sum', 'size']).sort_values('sum').iterrows():
        print(f'    {s:<24} ${v["sum"]:>9,.0f}  ({v["size"]:.0f} trades)')
    aft = cum.loc[t:]
    rec = aft[aft >= cum.loc[p]]
    print(f'    Recovered: {d.loc[rec.index[0],"open_dt"].date()}'
          if len(rec) else '    NOT recovered')

# --------------------------------------------------------- variants
print()
print(SEP)
print('  7. VARIANTS built from the Lean 7 filtered book')
print(SEP)


def variant(names, label):
    s = comb7[comb7['scanner'].isin(names)].sort_values('open_dt').reset_index(drop=True)
    m = metrics(s, label)
    return m


vs = [
    variant(CORE5, 'Core 5 (from L7 book)'),
    variant(CORE5 + ['Overnight GEX Scalper'], 'Core5 + GEX Scalper'),
    variant(CORE5 + ['0DTE Put Hedge'], 'Core5 + Put Hedge'),
    variant(CORE5 + EXTRA2, 'Lean 7 (all)'),
]
vdf = pd.DataFrame(vs)[['label', 'trades', 'total_pl', 'win_rate', 'pf',
                        'max_dd', 'rodd', 'avg_pl', 'ann_sharpe', 'los_mon',
                        'worst_mon', 'risk_deployed', 'ror', 'top1_share']]
show = vdf.copy()
show.columns = ['Portfolio', 'Trades', 'Total P/L', 'Win%', 'PF', 'MaxDD',
                'RoDD', 'AvgP/L', 'AnnSharpe', 'LosMon', 'WorstMon',
                'RiskDeployed', 'RoR', 'Top1%']
for c in ('Total P/L', 'MaxDD', 'AvgP/L', 'WorstMon', 'RiskDeployed'):
    show[c] = show[c].map(lambda v: f'${v:,.0f}')
for c, f in [('Win%', '{:.1f}%'), ('PF', '{:.2f}'), ('RoDD', '{:,.0f}%'),
             ('AnnSharpe', '{:.2f}'), ('RoR', '{:.1f}%'), ('Top1%', '{:.1f}%')]:
    show[c] = show[c].map(f.format)
pd.set_option('display.width', 260)
print(show.to_string(index=False))

print('\nActual Lean 5 book vs Core-5-carved-from-Lean-7 book:')
c5 = variant(CORE5, 'carved')
print(f'  Actual Lean 5 : {M5["trades"]} trades, ${M5["total_pl"]:,.0f}, '
      f'DD ${M5["max_dd"]:,.0f}, RoDD {M5["rodd"]:,.0f}%, '
      f'AnnSharpe {M5["ann_sharpe"]:.2f}')
print(f'  Carved from L7: {c5["trades"]} trades, ${c5["total_pl"]:,.0f}, '
      f'DD ${c5["max_dd"]:,.0f}, RoDD {c5["rodd"]:,.0f}%, '
      f'AnnSharpe {c5["ann_sharpe"]:.2f}')
print(f'  -> difference of {M5["trades"]-c5["trades"]:+d} trades and '
      f'${M5["total_pl"]-c5["total_pl"]:+,.0f} is the true effect of '
      f'removing the 2 scanners')

# ------------------------------------------------------ drop-one test
print()
print(SEP)
print('  8. DROP-ONE TEST on the Lean 7 filtered book')
print(SEP)
allnames = CORE5 + EXTRA2
base = metrics(comb7, 'base')
out = []
for n in allnames:
    keep = [x for x in allnames if x != n]
    m = variant(keep, f'-{n}')
    out.append({'Removed': n, 'Trades': m['trades'],
                'Total P/L': m['total_pl'],
                'dP/L': m['total_pl'] - base['total_pl'],
                'MaxDD': m['max_dd'],
                'dDD': abs(m['max_dd']) - abs(base['max_dd']),
                'RoDD': m['rodd'], 'dRoDD': m['rodd'] - base['rodd'],
                'PF': m['pf'], 'AnnSharpe': m['ann_sharpe'],
                'dSharpe': m['ann_sharpe'] - base['ann_sharpe'],
                'RoR': m['ror']})
do = pd.DataFrame(out).sort_values('dRoDD', ascending=False)
sh = do.copy()
for c in ('Total P/L', 'dP/L', 'MaxDD', 'dDD'):
    sh[c] = sh[c].map(lambda v: f'${v:,.0f}')
for c, f in [('RoDD', '{:,.0f}%'), ('dRoDD', '{:+,.0f}pp'), ('PF', '{:.2f}'),
             ('AnnSharpe', '{:.2f}'), ('dSharpe', '{:+.2f}'), ('RoR', '{:.1f}%')]:
    sh[c] = sh[c].map(f.format)
print(f'Baseline Lean 7: ${base["total_pl"]:,.0f} | DD ${base["max_dd"]:,.0f} '
      f'| RoDD {base["rodd"]:,.0f}% | PF {base["pf"]:.2f} | '
      f'AnnSharpe {base["ann_sharpe"]:.2f} | RoR {base["ror"]:.1f}%\n')
print(sh.to_string(index=False))

# -------------------------------------------------------- correlation
print()
print(SEP)
print('  9. DAILY P/L CORRELATION (filtered Lean 7 book)')
print(SEP)
dly = comb7.pivot_table(index='date', columns='scanner', values='P/L',
                        aggfunc='sum').fillna(0.0)
corr = dly.corr()
print(corr.round(3).to_string())
off = corr.where(~np.eye(len(corr), dtype=bool))
print(f'\nAvg pairwise corr (all 7): {off.stack().mean():.3f}')
s5 = corr.loc[CORE5, CORE5]
print(f'Avg pairwise corr (core 5): '
      f'{s5.where(~np.eye(5, dtype=bool)).stack().mean():.3f}')

# ---------------------------------------------------- concurrency
print()
print(SEP)
print(' 10. CONCURRENCY & CAPITAL')
print(SEP)
print(f'{"":<24}{"Lean 5":>15}{"Lean 7":>15}')
pd5 = comb5.groupby('date').agg(n=('P/L', 'size'), risk=('Risk', 'sum'), pl=('P/L', 'sum'))
pd7 = comb7.groupby('date').agg(n=('P/L', 'size'), risk=('Risk', 'sum'), pl=('P/L', 'sum'))
for lab, f in [('Trading days', lambda x: f'{len(x)}'),
               ('Max positions/day', lambda x: f'{x["n"].max()}'),
               ('Avg positions/day', lambda x: f'{x["n"].mean():.2f}'),
               ('Peak day risk', lambda x: f'${x["risk"].max():,.0f}'),
               ('Avg day risk', lambda x: f'${x["risk"].mean():,.0f}'),
               ('Worst day P/L', lambda x: f'${x["pl"].min():,.0f}'),
               ('Best day P/L', lambda x: f'${x["pl"].max():,.0f}'),
               ('Losing days', lambda x: f'{(x["pl"]<0).sum()}/{len(x)}')]:
    print(f'{lab:<24}{f(pd5):>15}{f(pd7):>15}')

# -------------------------------------------------------- recency
print()
print(SEP)
print(' 11. RECENCY — last 3 months vs prior')
print(SEP)
months = sorted(set(comb7['month']))
recent = months[-3:]
print(f'Recent: {recent[0]} .. {recent[-1]}\n')
print(f'{"Series":<24}{"RecP/L":>10}{"n":>5}{"RecAvg":>9}'
      f'{"PriorP/L":>11}{"n":>5}{"PriAvg":>9}{"Change":>9}')
print(SUB)


def rec_row(name, d):
    r = d[d['month'].isin(recent)]
    p = d[~d['month'].isin(recent)]
    ra = r['P/L'].mean() if len(r) else 0
    pa = p['P/L'].mean() if len(p) else 0
    ch = (ra / pa - 1) * 100 if pa else np.nan
    print(f'{name:<24}{r["P/L"].sum():>10,.0f}{len(r):>5}{ra:>9,.0f}'
          f'{p["P/L"].sum():>11,.0f}{len(p):>5}{pa:>9,.0f}{ch:>+8.0f}%')


rec_row('LEAN 5 (total)', comb5)
rec_row('LEAN 7 (total)', comb7)
print(SUB)
for name in comb7.groupby('scanner')['P/L'].sum().sort_values(ascending=False).index:
    rec_row(name, comb7[comb7['scanner'] == name])

# --------------------------------------------------------- exports
comb5.to_csv(os.path.join(ANALYSIS, 'lean5_combined_named.csv'), index=False)
comb7.to_csv(os.path.join(ANALYSIS, 'lean7_combined_named.csv'), index=False)
mon.round(2).to_csv(os.path.join(ANALYSIS, 'combined_monthly_pl.csv'))
corr.round(4).to_csv(os.path.join(ANALYSIS, 'combined_daily_corr.csv'))
vdf.to_csv(os.path.join(ANALYSIS, 'combined_variants.csv'), index=False)
do.to_csv(os.path.join(ANALYSIS, 'combined_drop_one.csv'), index=False)
pd.DataFrame([M5, M7]).to_csv(os.path.join(ANALYSIS, 'combined_portfolio_metrics.csv'), index=False)
pd.DataFrame(per).T.to_csv(os.path.join(ANALYSIS, 'combined_per_scanner.csv'))
print(f'\n\nExports -> {ANALYSIS}')
