import csv

with open('orb60_hmm_enriched.csv', 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    trades = [r for r in reader]

print('Filter: trade only entries between 10:00 and 11:00 ET,')
print('and in Negative Trending only if Net GEX is Positive.')
print()
kept = []
for t in trades:
    et = t['entry_time']
    hour = int(et.split(':')[0])
    minute = int(et.split(':')[1])
    in_window = (10 <= hour < 11) or (hour == 11 and minute == 0)
    if not in_window:
        continue
    hmm = t['hmm_label']
    sign = t['net_gex_sign']
    if hmm == 'Negative Trending' and sign != 'Positive GEX':
        continue
    kept.append(t)

print(f'Trades kept: {len(kept)} of {len(trades)}')
print(f'Total P/L: ${sum(float(t["pnl"]) for t in kept):.0f}')
wins = [t for t in kept if float(t['pnl']) > 0]
print(f'Wins: {len(wins)}/{len(kept)} ({len(wins)/len(kept)*100:.1f}%)')
print()
print('Kept trades:')
for t in kept:
    print(f"{t['date']} {t['entry_time']} {t['type']:<16} {t['hmm_label']:<18} {t['net_gex_sign']:<14} ${float(t['pnl']):>7.0f}")
