"""Deep-dive comparison: Lean 5 vs Lean 7 scanner portfolios (2025-01-01+).

Reads OptionAlpha backtest exports from:
    bots/Lean 5/<Scanner Name> scanner/positions - backtest-2025.csv
    bots/Lean 7/<Scanner Name> scanner/positions - backtest-2025.csv

Scanners are referenced by NAME throughout (never A/B/C letters) because
OptionAlpha re-labels bots when the portfolio composition changes.
"""

import os
import numpy as np
import pandas as pd

BOTS = r'G:\My Drive\Colab Notebooks\optionalpha-monitor\bots'
CSV = 'positions - backtest-2025.csv'

# Folder name -> display name
LEAN5_SCANNERS = {
    'Flat Fly scanner': 'Flat Fly',
    '145pm Sandwich scanner': '1:45 Sandwich',
    'Afternoon Paycheck scanner': 'Afternoon Paycheck',
    'Gold Rush scanner': 'Gold Rush',
    'Gold Bull 1DTE scanner': 'Gold Bull 1DTE',
}
LEAN7_SCANNERS = {
    'Flat Fly scanner': 'Flat Fly',
    '145pm Sandwich scanner': '1:45 Sandwich',
    'Afternoon Paycheck scanner': 'Afternoon Paycheck',
    'Gamma Scalper scanner': 'Overnight GEX Scalper',
    'Gold Rush scanner': 'Gold Rush',
    '0DTE Put Hedge scanner': '0DTE Put Hedge',
    'Gold Bull 1DTE scanner': 'Gold Bull 1DTE',
}
# The two scanners present only in Lean 7
LEAN7_ONLY = ['Overnight GEX Scalper', '0DTE Put Hedge']

SEP = '=' * 100
SUB = '-' * 100


def parse_dt(s):
    """OptionAlpha exports dates like 'Jan 8, 2025 10:00am'."""
    out = pd.to_datetime(s, format='%b %d, %Y %I:%M%p', errors='coerce')
    if out.isna().any():
        fallback = pd.to_datetime(s, format='mixed', errors='coerce')
        out = out.fillna(fallback)
    return out


def load(portfolio, scanners):
    """Load every scanner CSV for a portfolio into one tidy DataFrame."""
    frames = []
    for folder, name in scanners.items():
        path = os.path.join(BOTS, portfolio, folder, CSV)
        if not os.path.exists(path):
            print(f'  !! MISSING: {path}')
            continue
        df = pd.read_csv(path)
        df['scanner'] = name
        df['portfolio'] = portfolio
        frames.append(df)
    d = pd.concat(frames, ignore_index=True)

    for col in ('P/L', 'Risk', 'Premium', 'Quantity', 'Max Loss', 'Max Profit'):
        if col in d.columns:
            d[col] = pd.to_numeric(d[col], errors='coerce')
    d['Risk'] = d['Risk'].abs()
    d = d.dropna(subset=['P/L']).copy()

    d['open_dt'] = parse_dt(d['Opened'])
    d['close_dt'] = parse_dt(d['Closed'])
    d['date'] = d['open_dt'].dt.normalize()
    d['month'] = d['open_dt'].dt.to_period('M')
    # Stable identity for a trade so we can diff Lean 5 vs Lean 7
    d['key'] = (d['scanner'] + '|' + d['Opened'].astype(str) + '|'
                + d['Legs'].astype(str) + '|' + d['Quantity'].astype(str))
    return d.sort_values('open_dt').reset_index(drop=True)


def metrics(d, label=''):
    pl = d['P/L']
    cum = pl.cumsum()
    dd = cum - cum.cummax()
    gw = pl[pl > 0].sum()
    gl = -pl[pl <= 0].sum()
    wins, losses = (pl > 0).sum(), (pl <= 0).sum()

    # longest streaks
    sign = np.where(pl > 0, 1, -1)
    win_streak = loss_streak = cur = 0
    prev = 0
    for s in sign:
        cur = cur + 1 if s == prev else 1
        prev = s
        if s > 0:
            win_streak = max(win_streak, cur)
        else:
            loss_streak = max(loss_streak, cur)

    risk_deployed = d['Risk'].sum()
    return {
        'label': label,
        'trades': len(d),
        'total_pl': pl.sum(),
        'win_rate': wins / len(d) * 100 if len(d) else np.nan,
        'wins': wins,
        'losses': losses,
        'pf': gw / gl if gl else np.inf,
        'max_dd': dd.min(),
        'rodd': pl.sum() / abs(dd.min()) * 100 if dd.min() < 0 else np.nan,
        'avg_pl': pl.mean(),
        'std_pl': pl.std(),
        'sharpe_trade': pl.mean() / pl.std() if pl.std() else np.nan,
        'avg_win': pl[pl > 0].mean() if wins else 0,
        'avg_loss': pl[pl <= 0].mean() if losses else 0,
        'best': pl.max(),
        'worst': pl.min(),
        'avg_risk': d['Risk'].mean(),
        'risk_deployed': risk_deployed,
        'ror': pl.sum() / risk_deployed * 100 if risk_deployed else np.nan,
        'win_streak': win_streak,
        'loss_streak': -loss_streak,
        'dd_trough_idx': dd.idxmin() if dd.min() < 0 else None,
    }


def fmt_row(m, keys, fmts, width=22):
    return ''.join(f.format(m[k]).rjust(width) for k, f in zip(keys, fmts))


# ---------------------------------------------------------------- load
print(SEP)
print('  LOADING DATA')
print(SEP)
d5 = load('Lean 5', LEAN5_SCANNERS)
d7 = load('Lean 7', LEAN7_SCANNERS)
print(f'Lean 5: {len(d5):>4} trades across {d5["scanner"].nunique()} scanners  '
      f'({d5["open_dt"].min().date()} -> {d5["open_dt"].max().date()})')
print(f'Lean 7: {len(d7):>4} trades across {d7["scanner"].nunique()} scanners  '
      f'({d7["open_dt"].min().date()} -> {d7["open_dt"].max().date()})')
if d5['open_dt'].isna().any() or d7['open_dt'].isna().any():
    print(f'!! Unparsed dates -> Lean5: {d5["open_dt"].isna().sum()}, '
          f'Lean7: {d7["open_dt"].isna().sum()}')

# ------------------------------------------------- per-scanner metrics
print()
print(SEP)
print('  1. PER-SCANNER METRICS')
print(SEP)
hdr = (f'{"Scanner":<24}{"Port":<8}{"Trades":>7}{"Total P/L":>12}{"Win%":>7}'
       f'{"PF":>7}{"Max DD":>10}{"RoDD":>9}{"Avg P/L":>9}{"AvgRisk":>9}{"RoR":>8}')
print(hdr)
print(SUB)
per_scanner = {}
for port, d in (('Lean 5', d5), ('Lean 7', d7)):
    for name in d['scanner'].drop_duplicates():
        m = metrics(d[d['scanner'] == name], name)
        per_scanner[(port, name)] = m
        print(f'{name:<24}{port:<8}{m["trades"]:>7}{m["total_pl"]:>12,.0f}'
              f'{m["win_rate"]:>7.1f}{m["pf"]:>7.2f}{m["max_dd"]:>10,.0f}'
              f'{m["rodd"]:>8,.0f}%{m["avg_pl"]:>9,.0f}{m["avg_risk"]:>9,.0f}'
              f'{m["ror"]:>7.1f}%')
    print(SUB)

# ------------------------------------------- Lean5 vs Lean7 trade diff
print()
print(SEP)
print('  2. TRADE-LEVEL DIFF: what changed when the 2 scanners were removed?')
print(SEP)
print(f'{"Scanner":<24}{"L7 trades":>11}{"L5 trades":>11}{"Delta":>8}'
      f'{"L7 P/L":>11}{"L5 P/L":>11}{"P/L Delta":>12}')
print(SUB)
shared = list(LEAN5_SCANNERS.values())
diff_rows = []
for name in shared:
    a = d7[d7['scanner'] == name]
    b = d5[d5['scanner'] == name]
    diff_rows.append({
        'scanner': name, 'l7_n': len(a), 'l5_n': len(b), 'dn': len(b) - len(a),
        'l7_pl': a['P/L'].sum(), 'l5_pl': b['P/L'].sum(),
        'dpl': b['P/L'].sum() - a['P/L'].sum(),
    })
    print(f'{name:<24}{len(a):>11}{len(b):>11}{len(b)-len(a):>+8}'
          f'{a["P/L"].sum():>11,.0f}{b["P/L"].sum():>11,.0f}'
          f'{b["P/L"].sum()-a["P/L"].sum():>+12,.0f}')
dfdiff = pd.DataFrame(diff_rows)
print(SUB)
print(f'{"TOTAL (shared 5)":<24}{dfdiff["l7_n"].sum():>11}{dfdiff["l5_n"].sum():>11}'
      f'{dfdiff["dn"].sum():>+8}{dfdiff["l7_pl"].sum():>11,.0f}'
      f'{dfdiff["l5_pl"].sum():>11,.0f}{dfdiff["dpl"].sum():>+12,.0f}')

print(f'\nTrades UNLOCKED in Lean 5 (present in L5, absent in L7) — '
      f'these were being blocked by the 2 removed scanners:')
unlocked_all = []
for name in shared:
    k7 = set(d7[d7['scanner'] == name]['key'])
    k5 = set(d5[d5['scanner'] == name]['key'])
    only5 = d5[(d5['scanner'] == name) & (~d5['key'].isin(k7))]
    only7 = d7[(d7['scanner'] == name) & (~d7['key'].isin(k5))]
    if len(only5) or len(only7):
        print(f'\n  {name}:')
        if len(only5):
            print(f'    +{len(only5)} unlocked in Lean 5, net P/L '
                  f'${only5["P/L"].sum():,.0f} '
                  f'({(only5["P/L"] > 0).sum()}W/{(only5["P/L"] <= 0).sum()}L)')
            for _, r in only5.iterrows():
                print(f'       {r["open_dt"].date()}  {r["Type"]:<16} '
                      f'P/L ${r["P/L"]:>8,.0f}  risk ${r["Risk"]:>7,.0f}')
            unlocked_all.append(only5)
        if len(only7):
            print(f'    -{len(only7)} lost vs Lean 7, net P/L '
                  f'${only7["P/L"].sum():,.0f}')
            for _, r in only7.iterrows():
                print(f'       {r["open_dt"].date()}  {r["Type"]:<16} '
                      f'P/L ${r["P/L"]:>8,.0f}  risk ${r["Risk"]:>7,.0f}')
if unlocked_all:
    ua = pd.concat(unlocked_all)
    print(f'\n  >> Total unlocked: {len(ua)} trades, net ${ua["P/L"].sum():,.0f}, '
          f'win rate {(ua["P/L"] > 0).mean()*100:.1f}%, '
          f'avg ${ua["P/L"].mean():,.0f}/trade')
else:
    print('  (none — the shared 5 scanners traded identically in both portfolios)')

# ----------------------------------------------- portfolio comparison
print()
print(SEP)
print('  3. PORTFOLIO HEAD-TO-HEAD')
print(SEP)
m5, m7 = metrics(d5, 'Lean 5'), metrics(d7, 'Lean 7')
labels = [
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
    ('Avg win', 'avg_win', '${:,.0f}'),
    ('Avg loss', 'avg_loss', '${:,.0f}'),
    ('Best trade', 'best', '${:,.0f}'),
    ('Worst trade', 'worst', '${:,.0f}'),
    ('Longest win streak', 'win_streak', '{:.0f}'),
    ('Longest loss streak', 'loss_streak', '{:.0f}'),
    ('Avg risk / trade', 'avg_risk', '${:,.0f}'),
    ('Cumulative risk deployed', 'risk_deployed', '${:,.0f}'),
    ('Return on risk', 'ror', '{:.1f}%'),
]
print(f'{"Metric":<28}{"Lean 5":>16}{"Lean 7":>16}{"Delta (7-5)":>16}')
print(SUB)
for lab, key, fmt in labels:
    if key is None:
        print(f'{lab:<28}{f"{m5["wins"]}W/{m5["losses"]}L":>16}'
              f'{f"{m7["wins"]}W/{m7["losses"]}L":>16}{"":>16}')
        continue
    v5, v7 = m5[key], m7[key]
    delta = v7 - v5
    print(f'{lab:<28}{fmt.format(v5):>16}{fmt.format(v7):>16}'
          f'{fmt.format(delta):>16}')

print(f'\nProfit per $1,000 cumulative risk deployed:')
print(f'  Lean 5: ${m5["total_pl"]/m5["risk_deployed"]*1000:,.0f}')
print(f'  Lean 7: ${m7["total_pl"]/m7["risk_deployed"]*1000:,.0f}')

# ------------------------------------------- marginal contribution
print()
print(SEP)
print('  4. MARGINAL CONTRIBUTION OF THE 2 EXTRA SCANNERS')
print(SEP)
extra = d7[d7['scanner'].isin(LEAN7_ONLY)]
for name in LEAN7_ONLY:
    m = metrics(d7[d7['scanner'] == name], name)
    print(f'\n{name}:')
    print(f'  P/L ${m["total_pl"]:,.0f} | {m["trades"]} trades | '
          f'avg ${m["avg_pl"]:,.0f}/trade | PF {m["pf"]:.2f} | '
          f'WR {m["win_rate"]:.1f}% ({m["wins"]}W/{m["losses"]}L)')
    print(f'  Max DD ${m["max_dd"]:,.0f} | RoDD {m["rodd"]:,.0f}% | '
          f'risk deployed ${m["risk_deployed"]:,.0f} | RoR {m["ror"]:.1f}%')
    print(f'  Best ${m["best"]:,.0f} | worst ${m["worst"]:,.0f} | '
          f'longest loss streak {m["loss_streak"]:.0f}')
    # single-trade dependency
    pl = d7[d7['scanner'] == name]['P/L']
    print(f'  Without its single best trade: ${pl.sum()-pl.max():,.0f}  '
          f'(best trade = {pl.max()/pl[pl>0].sum()*100:.0f}% of gross wins)')

marg_pl = m7['total_pl'] - m5['total_pl']
marg_dd = abs(m7['max_dd']) - abs(m5['max_dd'])
marg_risk = m7['risk_deployed'] - m5['risk_deployed']
marg_trades = m7['trades'] - m5['trades']
print(f'\n{SUB}')
print(f'Marginal P/L (Lean7 - Lean5):        ${marg_pl:,.0f}  ({marg_pl/m5["total_pl"]*100:+.1f}%)')
print(f'Marginal trades:                     {marg_trades:+,.0f}  ({marg_trades/m5["trades"]*100:+.1f}%)')
print(f'Marginal drawdown:                   ${marg_dd:,.0f} deeper')
print(f'Marginal risk deployed:              ${marg_risk:,.0f}  ({marg_risk/m5["risk_deployed"]*100:+.1f}%)')
if marg_dd > 0:
    print(f'Marginal return on marginal DD:      {marg_pl/marg_dd*100:,.0f}%   '
          f'vs Lean 5 portfolio RoDD {m5["rodd"]:,.0f}%')
print(f'Return on marginal risk:             {marg_pl/marg_risk*100:.1f}%   '
      f'vs Lean 5 RoR {m5["ror"]:.1f}%')
print(f'Sum of the 2 extra scanners P/L:     ${extra["P/L"].sum():,.0f}')
print(f'  (difference from marginal P/L = ${marg_pl-extra["P/L"].sum():,.0f} '
      f'-> effect of unlocked/blocked trades in the shared 5)')

# ------------------------------------------------ correlation matrix
print()
print(SEP)
print('  5. DAILY P/L CORRELATION (Lean 7 universe) — diversification test')
print(SEP)
daily7 = d7.pivot_table(index='date', columns='scanner', values='P/L',
                        aggfunc='sum').fillna(0.0)
corr = daily7.corr()
print(corr.round(3).to_string())
off = corr.where(~np.eye(len(corr), dtype=bool))
print(f'\nAverage pairwise correlation (all 7):   {off.stack().mean():.3f}')
sh = corr.loc[shared, shared]
print(f'Average pairwise correlation (Lean 5):  '
      f'{sh.where(~np.eye(len(sh), dtype=bool)).stack().mean():.3f}')
for name in LEAN7_ONLY:
    others = [c for c in corr.columns if c != name]
    print(f'  {name:<24} avg corr vs others: {corr.loc[name, others].mean():+.3f}  '
          f'(max {corr.loc[name, others].max():+.3f} vs '
          f'{corr.loc[name, others].idxmax()})')

# ---------------------------------------------------- monthly returns
print()
print(SEP)
print('  6. MONTHLY P/L')
print(SEP)
mon = d7.pivot_table(index='month', columns='scanner', values='P/L',
                     aggfunc='sum').fillna(0.0)
mon['LEAN 7'] = d7.groupby('month')['P/L'].sum()
mon['LEAN 5'] = d5.groupby('month')['P/L'].sum()
mon = mon.fillna(0.0)
print(mon.round(0).to_string())
m5mon = d5.groupby('month')['P/L'].sum()
m7mon = d7.groupby('month')['P/L'].sum()
print(f'\n{"":<22}{"Lean 5":>14}{"Lean 7":>14}')
print(f'{"Losing months":<22}{f"{(m5mon<0).sum()}/{len(m5mon)}":>14}'
      f'{f"{(m7mon<0).sum()}/{len(m7mon)}":>14}')
print(f'{"Worst month":<22}{f"${m5mon.min():,.0f}":>14}{f"${m7mon.min():,.0f}":>14}')
print(f'{"Best month":<22}{f"${m5mon.max():,.0f}":>14}{f"${m7mon.max():,.0f}":>14}')
print(f'{"Mean month":<22}{f"${m5mon.mean():,.0f}":>14}{f"${m7mon.mean():,.0f}":>14}')
print(f'{"Monthly std dev":<22}{f"${m5mon.std():,.0f}":>14}{f"${m7mon.std():,.0f}":>14}')
print(f'{"Monthly Sharpe":<22}{m5mon.mean()/m5mon.std():>14.2f}'
      f'{m7mon.mean()/m7mon.std():>14.2f}')
print(f'{"Annualised Sharpe":<22}{m5mon.mean()/m5mon.std()*np.sqrt(12):>14.2f}'
      f'{m7mon.mean()/m7mon.std()*np.sqrt(12):>14.2f}')

# ------------------------------------------------ drawdown attribution
print()
print(SEP)
print('  7. DRAWDOWN ATTRIBUTION')
print(SEP)
for label, d in (('Lean 5', d5), ('Lean 7', d7)):
    cum = d['P/L'].cumsum()
    dd = cum - cum.cummax()
    trough = dd.idxmin()
    peak = cum.loc[:trough].idxmax()
    win = d.loc[peak:trough]
    print(f'\n{label}: max DD ${dd.min():,.0f}')
    print(f'  Window: {d.loc[peak,"open_dt"].date()} -> '
          f'{d.loc[trough,"open_dt"].date()}  ({len(win)} trades, '
          f'{(d.loc[trough,"open_dt"]-d.loc[peak,"open_dt"]).days} days)')
    print(f'  Contribution by scanner during the drawdown window:')
    for s, v in win.groupby('scanner')['P/L'].agg(['sum', 'size']).sort_values('sum').iterrows():
        print(f'    {s:<24} ${v["sum"]:>9,.0f}  ({v["size"]:.0f} trades)')
    # recovery
    after = cum.loc[trough:]
    rec = after[after >= cum.loc[peak]]
    if len(rec):
        ri = rec.index[0]
        print(f'  Recovered by {d.loc[ri,"open_dt"].date()} '
              f'({ri-trough} trades later)')
    else:
        print(f'  NOT yet recovered to prior peak')

# --------------------------------------- concurrency / capital needs
print()
print(SEP)
print('  8. CONCURRENCY & CAPITAL REQUIREMENTS')
print(SEP)
print(f'{"":<22}{"Lean 5":>16}{"Lean 7":>16}')
stats = {}
for label, d in (('Lean 5', d5), ('Lean 7', d7)):
    per_day = d.groupby('date').agg(n=('P/L', 'size'), risk=('Risk', 'sum'),
                                    pl=('P/L', 'sum'))
    stats[label] = per_day
print(f'{"Trading days":<22}{len(stats["Lean 5"]):>16}{len(stats["Lean 7"]):>16}')
print(f'{"Max positions / day":<22}{stats["Lean 5"]["n"].max():>16}'
      f'{stats["Lean 7"]["n"].max():>16}')
print(f'{"Avg positions / day":<22}{stats["Lean 5"]["n"].mean():>16.2f}'
      f'{stats["Lean 7"]["n"].mean():>16.2f}')
print(f'{"Peak single-day risk":<22}{f"${stats["Lean 5"]["risk"].max():,.0f}":>16}'
      f'{f"${stats["Lean 7"]["risk"].max():,.0f}":>16}')
print(f'{"Avg single-day risk":<22}{f"${stats["Lean 5"]["risk"].mean():,.0f}":>16}'
      f'{f"${stats["Lean 7"]["risk"].mean():,.0f}":>16}')
print(f'{"Worst single day P/L":<22}{f"${stats["Lean 5"]["pl"].min():,.0f}":>16}'
      f'{f"${stats["Lean 7"]["pl"].min():,.0f}":>16}')
print(f'{"Best single day P/L":<22}{f"${stats["Lean 5"]["pl"].max():,.0f}":>16}'
      f'{f"${stats["Lean 7"]["pl"].max():,.0f}":>16}')
print(f'{"Losing days":<22}'
      f'{f"{(stats["Lean 5"]["pl"]<0).sum()}/{len(stats["Lean 5"])}":>16}'
      f'{f"{(stats["Lean 7"]["pl"]<0).sum()}/{len(stats["Lean 7"])}":>16}')

# ------------------------------------------------------- tail risk
print()
print(SEP)
print('  9. TAIL RISK & PROFIT CONCENTRATION')
print(SEP)
print(f'{"":<30}{"Lean 5":>16}{"Lean 7":>16}')
for lab, fn in [
    ('Worst trade', lambda p: f'${p.min():,.0f}'),
    ('5th percentile trade', lambda p: f'${p.quantile(0.05):,.0f}'),
    ('Worst 10 trades total', lambda p: f'${p.nsmallest(10).sum():,.0f}'),
    ('Best 10 trades total', lambda p: f'${p.nlargest(10).sum():,.0f}'),
    ('Top-10 share of net profit', lambda p: f'{p.nlargest(10).sum()/p.sum()*100:.1f}%'),
    ('Top-1 share of net profit', lambda p: f'{p.max()/p.sum()*100:.1f}%'),
    ('P/L without best trade', lambda p: f'${p.sum()-p.max():,.0f}'),
    ('P/L without best 5 trades', lambda p: f'${p.sum()-p.nlargest(5).sum():,.0f}'),
]:
    print(f'{lab:<30}{fn(d5["P/L"]):>16}{fn(d7["P/L"]):>16}')

# --------------------------------------------------- recency check
print()
print(SEP)
print(' 10. RECENCY — last 3 months vs prior')
print(SEP)
months = sorted(set(m7mon.index) | set(m5mon.index))
recent = months[-3:]
print(f'Recent window: {recent[0]} .. {recent[-1]}')
print(f'\n{"":<24}{"Recent P/L":>13}{"Recent n":>10}{"Rec avg":>10}'
      f'{"Prior P/L":>12}{"Prior n":>9}{"Pri avg":>10}')
print(SUB)
for label, d in (('LEAN 5 (total)', d5), ('LEAN 7 (total)', d7)):
    r = d[d['month'].isin(recent)]
    p = d[~d['month'].isin(recent)]
    print(f'{label:<24}{r["P/L"].sum():>13,.0f}{len(r):>10}'
          f'{r["P/L"].mean():>10,.0f}{p["P/L"].sum():>12,.0f}{len(p):>9}'
          f'{p["P/L"].mean():>10,.0f}')
print(SUB)
for name in d7['scanner'].drop_duplicates():
    d = d7[d7['scanner'] == name]
    r = d[d['month'].isin(recent)]
    p = d[~d['month'].isin(recent)]
    ra = r['P/L'].mean() if len(r) else 0
    pa = p['P/L'].mean() if len(p) else 0
    print(f'{name:<24}{r["P/L"].sum():>13,.0f}{len(r):>10}{ra:>10,.0f}'
          f'{p["P/L"].sum():>12,.0f}{len(p):>9}{pa:>10,.0f}')

# ---------------------------------------------------------- exports
out = os.path.join(BOTS, '..', 'analysis')
os.makedirs(out, exist_ok=True)
d5.to_csv(os.path.join(out, 'lean5_trades_2025.csv'), index=False)
d7.to_csv(os.path.join(out, 'lean7_trades_2025.csv'), index=False)
mon.round(2).to_csv(os.path.join(out, 'monthly_pl_comparison.csv'))
corr.round(4).to_csv(os.path.join(out, 'daily_pl_correlation.csv'))
pd.DataFrame([m5, m7]).to_csv(os.path.join(out, 'portfolio_metrics.csv'), index=False)
pd.DataFrame(per_scanner).T.to_csv(os.path.join(out, 'per_scanner_metrics.csv'))
print(f'\n\nExports written to: {os.path.abspath(out)}')
