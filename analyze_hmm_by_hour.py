import csv
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

DB_PATH = Path('gex.db')
POSITIONS_PATH = Path('bots/ORB-60/v33/ORB-60-Positions.csv')


def bucket(ntime):
    return ntime // 100


def parse_datetime(s):
    # Format: 2026-07-24 10:50:03
    return datetime.strptime(s.strip().split('.')[0], '%Y-%m-%d %H:%M:%S')


def load_positions(path):
    positions = []
    with open(path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            dt = parse_datetime(row['openDate'])
            pos = {
                'date': dt.date(),
                'entry_time': dt.time(),
                'type': row['type'].lower().replace(' ', '').strip(),
                'description': row['description'],
                'pnl': float(row['pnl']),
                'returnPct': float(row['returnPct']) if row.get('returnPct') else 0.0,
            }
            positions.append(pos)
    return positions


def main():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    print('HMM state distribution by hour of day (all snapshots since 2026-01-01):')
    print(f"{'Hour':<8} {'Pos Stable':<12} {'Pos Weak':<12} {'Neg Trend':<12} {'Neg Vol':<12} {'Total':<8}")

    cur.execute("""
        SELECT ntime, hmm_label
        FROM gex_strike_window
        WHERE ndate >= 20260101 AND ntime >= 930 AND hmm_label IS NOT NULL
    """)
    hourly = defaultdict(Counter)
    for ntime, label in cur.fetchall():
        hourly[bucket(ntime)][label] += 1

    for h in sorted(hourly):
        c = hourly[h]
        total = sum(c.values())
        print(f"{h:02d}:00  {c.get('Positive Stable', 0):<12} {c.get('Positive Weakening', 0):<12} {c.get('Negative Trending', 0):<12} {c.get('Negative Volatile', 0):<12} {total:<8}")

    with open('hmm_by_hour.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['hour', 'Positive Stable', 'Positive Weakening', 'Negative Trending', 'Negative Volatile', 'total'])
        for h in sorted(hourly):
            c = hourly[h]
            writer.writerow([f"{h:02d}:00", c.get('Positive Stable', 0), c.get('Positive Weakening', 0), c.get('Negative Trending', 0), c.get('Negative Volatile', 0), sum(c.values())])
    print('\nCSV written to hmm_by_hour.csv')

    positions = load_positions(POSITIONS_PATH)
    print('\nORB-60 live trades by entry hour:')
    print(f"{'Hour':<8} {'Trades':<8} {'Wins':<8} {'Losses':<8} {'Total P/L':<12} {'Avg P/L':<12}")
    by_hour = defaultdict(list)
    for p in positions:
        h = p['entry_time'].hour
        by_hour[h].append(p)

    for h in sorted(by_hour):
        trades = by_hour[h]
        wins = [t for t in trades if t['pnl'] > 0]
        losses = [t for t in trades if t['pnl'] <= 0]
        total_pnl = sum(t['pnl'] for t in trades)
        avg_pnl = total_pnl / len(trades)
        print(f"{h:02d}:00  {len(trades):<8} {len(wins):<8} {len(losses):<8} ${total_pnl:<11.0f} ${avg_pnl:<11.2f}")

    conn.close()


if __name__ == '__main__':
    main()
