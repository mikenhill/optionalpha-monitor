import csv
import json
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from controllers.gex_calculations import calculate_net_gex

DB_PATH = 'gex.db'
POSITIONS_PATH = Path('bots/ORB-60/v33/ORB-60-Positions.csv')
REPORT_PATH = POSITIONS_PATH.parent / 'orb60_hmm_report.txt'


class _Tee:
    """Duplicate writes to multiple streams (e.g. console + a report file)."""

    def __init__(self, *streams):
        self.streams = streams

    def write(self, data):
        for s in self.streams:
            s.write(data)

    def flush(self):
        for s in self.streams:
            s.flush()


def time_to_ntime(t: datetime) -> int:
    return t.hour * 100 + t.minute


def get_snapshot_at_entry(cur, ndate: int, entry_time: datetime):
    """Return the snapshot row closest to (and not after) entry_time."""
    target = time_to_ntime(entry_time)
    cur.execute(
        """
        SELECT ntime, data, price
        FROM gex_strike_window
        WHERE ndate=? AND ntime<=? AND data IS NOT NULL
        ORDER BY ntime DESC LIMIT 1
        """,
        (ndate, target),
    )
    row = cur.fetchone()
    if row:
        return row
    cur.execute(
        """
        SELECT ntime, data, price
        FROM gex_strike_window
        WHERE ndate=? AND ntime>? AND data IS NOT NULL
        ORDER BY ntime ASC LIMIT 1
        """,
        (ndate, target),
    )
    return cur.fetchone()


def get_hmm_at_entry(cur, ndate: int, entry_time: datetime):
    """Return the HMM label at the snapshot closest to (and not after) entry_time."""
    target = time_to_ntime(entry_time)
    cur.execute(
        """
        SELECT ntime, hmm_state, hmm_label, hmm_model_version
        FROM gex_strike_window
        WHERE ndate=? AND ntime<=? AND hmm_label IS NOT NULL
        ORDER BY ntime DESC LIMIT 1
        """,
        (ndate, target),
    )
    row = cur.fetchone()
    if row:
        return row
    # Fallback: closest after entry
    cur.execute(
        """
        SELECT ntime, hmm_state, hmm_label, hmm_model_version
        FROM gex_strike_window
        WHERE ndate=? AND ntime>? AND hmm_label IS NOT NULL
        ORDER BY ntime ASC LIMIT 1
        """,
        (ndate, target),
    )
    return cur.fetchone()


def get_percentile_at_entry(cur, ndate: int, ntime: int):
    """Return pre-computed net_gex percentile for the given ndate/ntime."""
    cur.execute(
        """
        SELECT value, percentile
        FROM percentile_history
        WHERE ndate=? AND ntime=? AND metric_name='net_gex'
        ORDER BY id DESC LIMIT 1
        """,
        (ndate, ntime),
    )
    row = cur.fetchone()
    if row:
        return row
    # Fallback: closest ntime on same date
    cur.execute(
        """
        SELECT value, percentile
        FROM percentile_history
        WHERE ndate=? AND metric_name='net_gex'
        ORDER BY ABS(ntime - ?) ASC, id DESC LIMIT 1
        """,
        (ndate, ntime),
    )
    return cur.fetchone()


def get_vix_at_entry(cur, ndate: int, entry_time: datetime):
    """Return (ntime, close) for the VIX bar at or before entry_time."""
    target = time_to_ntime(entry_time)
    cur.execute(
        """
        SELECT ntime, close
        FROM vix_5min
        WHERE ndate=? AND ntime<=? AND close IS NOT NULL
        ORDER BY ntime DESC LIMIT 1
        """,
        (ndate, target),
    )
    return cur.fetchone()


def load_positions(path: Path):
    rows = []
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            dt = datetime.strptime(r['openDate'], '%Y-%m-%d %H:%M:%S')
            rows.append({
                'date': dt.date(),
                'ndate': int(dt.strftime('%Y%m%d')),
                'entry_time': dt,
                'type': r['type'],
                'description': r['description'],
                'pnl': float(r['pnl']),
                'ror': float(r['ror']),
                'returnPct': float(r['returnPct']),
                'risk': float(r['risk']),
                'openPrice': float(r['openPrice']),
                'closePrice': float(r['closePrice']),
                'premium': float(r['premium']),
                'underlyingOpen': float(r['underlyingOpen']),
                'underlyingClose': float(r['underlyingClose']),
            })
    return rows


def main():
    real_stdout = sys.stdout
    report_file = open(REPORT_PATH, 'w', encoding='utf-8')
    sys.stdout = _Tee(real_stdout, report_file)
    try:
        _run(report_file)
    finally:
        sys.stdout = real_stdout
        report_file.close()
        print(f"Full console report also written to: {REPORT_PATH.resolve()}")


def _run(report_file):
    print(f"Report generated: {datetime.now().isoformat(timespec='seconds')}")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    positions = load_positions(POSITIONS_PATH)

    enriched = []
    for p in positions:
        hmm = get_hmm_at_entry(cur, p['ndate'], p['entry_time'])
        snap = get_snapshot_at_entry(cur, p['ndate'], p['entry_time'])
        vix = get_vix_at_entry(cur, p['ndate'], p['entry_time'])
        p['vix'] = vix[1] if vix else None
        p['hmm_ntime'] = hmm[0] if hmm else None
        p['hmm_state'] = hmm[1] if hmm else None
        p['hmm_label'] = hmm[2] if hmm else None
        p['hmm_version'] = hmm[3] if hmm else None

        if snap:
            p['snap_ntime'] = snap[0]
            p['snap_price'] = snap[2]
            try:
                strikes = json.loads(snap[1])
                p['net_gex'] = calculate_net_gex(strikes)
                p['net_gex_sign'] = 'Positive GEX' if p['net_gex'] > 0 else 'Negative GEX'
            except Exception as e:
                p['net_gex'] = None
                p['net_gex_sign'] = 'UNKNOWN'
                p['parse_error'] = str(e)
            pct = get_percentile_at_entry(cur, p['ndate'], p['snap_ntime'] or time_to_ntime(p['entry_time']))
            if pct:
                p['net_gex_pct'] = pct[1]
            else:
                p['net_gex_pct'] = None
        else:
            p['snap_ntime'] = None
            p['snap_price'] = None
            p['net_gex'] = None
            p['net_gex_sign'] = 'UNKNOWN'
            p['net_gex_pct'] = None
        enriched.append(p)

    print('=' * 100)
    print('ORB-60 live trades with HMM + direct Net GEX at entry')
    print('=' * 100)
    header = (f"{'Date':<12} {'Time':<8} {'Type':<18} {'P/L':>8} {'Return%':>8} "
              f"{'HMM ntime':>10} {'HMM Regime':<18} {'Net GEX':>14} {'Pct':>6} {'Condition':<14} {'VIX':>6}")
    print(header)
    by_regime = defaultdict(list)
    by_gex_sign = defaultdict(list)
    by_gex_bucket = defaultdict(list)
    by_vix = defaultdict(list)
    total_pnl = 0.0
    for p in enriched:
        label = p['hmm_label'] or 'UNKNOWN'
        gex_sign = p['net_gex_sign'] or 'UNKNOWN'
        gex_b = p['net_gex_pct'] if p['net_gex_pct'] is not None else None
        gex_bucket = (
            '0-25' if gex_b is not None and gex_b < 25 else
            '25-50' if gex_b is not None and gex_b < 50 else
            '50-75' if gex_b is not None and gex_b < 75 else
            '75-100' if gex_b is not None else
            'UNKNOWN'
        )
        # Breakout-oriented VIX buckets: ORB needs enough range to break out,
        # but very high VIX widens stops faster than it widens edge.
        vix_bucket = (
            '<15' if p['vix'] and p['vix'] < 15 else
            '15-18' if p['vix'] and p['vix'] < 18 else
            '18-22' if p['vix'] and p['vix'] < 22 else
            '>=22' if p['vix'] else
            'UNKNOWN'
        )
        by_regime[label].append(p)
        by_gex_sign[gex_sign].append(p)
        by_gex_bucket[gex_bucket].append(p)
        by_vix[vix_bucket].append(p)
        total_pnl += p['pnl']
        ngex_str = f"{p['net_gex']/1e9:+.2f}B" if p['net_gex'] is not None else 'N/A'
        pct_str = f"{p['net_gex_pct']:.1f}" if p['net_gex_pct'] is not None else 'N/A'
        vix_str = f"{p['vix']:.2f}" if p['vix'] is not None else 'N/A'
        date_str = p['date'].isoformat()
        print(f"{date_str:<12} {p['entry_time'].strftime('%H:%M:%S'):<8} {p['type']:<18} "
              f"{p['pnl']:>8.0f} {p['returnPct']*100:>7.1f}% {p['hmm_ntime'] or 0:>10} {label:<18} "
              f"{ngex_str:>14} {pct_str:>6} {gex_sign:<14} {vix_str:>6}")

    print('\n' + '=' * 100)
    print('Performance by HMM regime at entry')
    print('=' * 100)
    print(f"{'Regime':<20} {'Trades':>8} {'Total P/L':>12} {'Avg P/L':>10} {'Win Rate':>10} {'Avg Return%':>12}")
    for regime, trades in sorted(by_regime.items()):
        pnls = [t['pnl'] for t in trades]
        returns = [t['returnPct'] * 100 for t in trades]
        wins = sum(1 for x in pnls if x > 0)
        print(f"{regime:<20} {len(trades):>8} {sum(pnls):>12.0f} {sum(pnls)/len(pnls):>10.0f} "
              f"{wins/len(trades)*100:>9.1f}% {sum(returns)/len(returns):>12.1f}%")

    print('\n' + '=' * 100)
    print('Performance by direct Net GEX sign at entry')
    print('=' * 100)
    print(f"{'Net GEX Sign':<20} {'Trades':>8} {'Total P/L':>12} {'Avg P/L':>10} {'Win Rate':>10} {'Avg Return%':>12}")
    for sign in ['Positive GEX', 'Negative GEX', 'UNKNOWN']:
        trades = by_gex_sign.get(sign, [])
        if not trades:
            continue
        pnls = [t['pnl'] for t in trades]
        returns = [t['returnPct'] * 100 for t in trades]
        wins = sum(1 for x in pnls if x > 0)
        print(f"{sign:<20} {len(trades):>8} {sum(pnls):>12.0f} {sum(pnls)/len(pnls):>10.0f} "
              f"{wins/len(trades)*100:>9.1f}% {sum(returns)/len(returns):>12.1f}%")

    print('\n' + '=' * 100)
    print('Performance by Net GEX percentile bucket at entry')
    print('=' * 100)
    print(f"{'Percentile Bucket':<20} {'Trades':>8} {'Total P/L':>12} {'Avg P/L':>10} {'Win Rate':>10} {'Avg Return%':>12}")
    for bucket in ['0-25', '25-50', '50-75', '75-100', 'UNKNOWN']:
        trades = by_gex_bucket.get(bucket, [])
        if not trades:
            continue
        pnls = [t['pnl'] for t in trades]
        returns = [t['returnPct'] * 100 for t in trades]
        wins = sum(1 for x in pnls if x > 0)
        print(f"{bucket:<20} {len(trades):>8} {sum(pnls):>12.0f} {sum(pnls)/len(pnls):>10.0f} "
              f"{wins/len(trades)*100:>9.1f}% {sum(returns)/len(returns):>12.1f}%")

    print('\n' + '=' * 100)
    print('Performance by VIX at entry')
    print('=' * 100)
    print(f"{'VIX Bucket':<20} {'Trades':>8} {'Total P/L':>12} {'Avg P/L':>10} {'Win Rate':>10} {'Avg Return%':>12}")
    for bucket in ['<15', '15-18', '18-22', '>=22', 'UNKNOWN']:
        trades = by_vix.get(bucket, [])
        if not trades:
            continue
        pnls = [t['pnl'] for t in trades]
        returns = [t['returnPct'] * 100 for t in trades]
        wins = sum(1 for x in pnls if x > 0)
        print(f"{bucket:<20} {len(trades):>8} {sum(pnls):>12.0f} {sum(pnls)/len(pnls):>10.0f} "
              f"{wins/len(trades)*100:>9.1f}% {sum(returns)/len(returns):>12.1f}%")

    print(f"\nTotal live P/L: ${total_pnl:,.0f}")

    print('\n' + '=' * 100)
    print('Filter simulations: HMM regimes')
    print('=' * 100)
    all_labels = sorted(by_regime.keys())
    for skip in all_labels:
        kept = [p for p in enriched if p['hmm_label'] != skip]
        skipped_pnl = sum(p['pnl'] for p in enriched if p['hmm_label'] == skip)
        kept_pnl = sum(p['pnl'] for p in kept)
        print(f"Skip {skip:<20} -> kept {len(kept):>2} trades, P/L ${kept_pnl:>7.0f}  (skipped ${skipped_pnl:>7.0f})")

    positive = ['Positive Stable', 'Positive Weakening']
    kept_pos = [p for p in enriched if p['hmm_label'] in positive]
    pos_pnl = sum(p['pnl'] for p in kept_pos)
    print(f"Keep only Positive regimes -> {len(kept_pos):>2} trades, P/L ${pos_pnl:>7.0f}")

    kept_non_nv = [p for p in enriched if p['hmm_label'] != 'Negative Volatile']
    non_nv_pnl = sum(p['pnl'] for p in kept_non_nv)
    print(f"Skip Negative Volatile     -> {len(kept_non_nv):>2} trades, P/L ${non_nv_pnl:>7.0f}")

    print('\n' + '=' * 100)
    print('Filter simulations: direct Net GEX condition')
    print('=' * 100)
    kept_pos_gex = [p for p in enriched if p['net_gex_sign'] == 'Positive GEX']
    pos_gex_pnl = sum(p['pnl'] for p in kept_pos_gex)
    print(f"Trade only Positive GEX  -> {len(kept_pos_gex):>2} trades, P/L ${pos_gex_pnl:>7.0f}")

    kept_neg_gex = [p for p in enriched if p['net_gex_sign'] == 'Negative GEX']
    neg_gex_pnl = sum(p['pnl'] for p in kept_neg_gex)
    print(f"Trade only Negative GEX  -> {len(kept_neg_gex):>2} trades, P/L ${neg_gex_pnl:>7.0f}")

    kept_pos_gex_hmm = [p for p in enriched if p['net_gex_sign'] == 'Positive GEX' and p['hmm_label'] in positive]
    pos_gex_hmm_pnl = sum(p['pnl'] for p in kept_pos_gex_hmm)
    print(f"Positive GEX + HMM Positive -> {len(kept_pos_gex_hmm):>2} trades, P/L ${pos_gex_hmm_pnl:>7.0f}")

    kept_neg_gex_not_trend = [p for p in enriched if p['net_gex_sign'] == 'Negative GEX' and p['hmm_label'] != 'Negative Trending']
    neg_gex_not_trend_pnl = sum(p['pnl'] for p in kept_neg_gex_not_trend)
    print(f"Negative GEX, skip HMM Neg Trending -> {len(kept_neg_gex_not_trend):>2} trades, P/L ${neg_gex_not_trend_pnl:>7.0f}")

    print('\n' + '=' * 100)
    print('Filter simulations: VIX combined with HMM / Net GEX')
    print('=' * 100)
    for lo, hi in [(0, 15), (15, 18), (18, 22), (0, 18), (15, 100)]:
        kept = [p for p in enriched if p['vix'] is not None and lo <= p['vix'] < hi]
        if not kept:
            continue
        print(f"VIX in [{lo},{hi})              -> {len(kept):>2} trades, P/L ${sum(p['pnl'] for p in kept):>7.0f}")

    kept_vix_gex = [p for p in enriched
                    if p['vix'] is not None and p['vix'] >= 15 and p['net_gex_sign'] == 'Positive GEX']
    print(f"VIX >= 15 + Positive GEX     -> {len(kept_vix_gex):>2} trades, "
          f"P/L ${sum(p['pnl'] for p in kept_vix_gex):>7.0f}")

    kept_vix_not_trend = [p for p in enriched
                          if p['vix'] is not None and p['vix'] >= 15
                          and not (p['hmm_label'] == 'Negative Trending' and p['net_gex_sign'] == 'Negative GEX')]
    print(f"VIX >= 15, skip NegTrend+NegGEX -> {len(kept_vix_not_trend):>2} trades, "
          f"P/L ${sum(p['pnl'] for p in kept_vix_not_trend):>7.0f}")

    # Write enriched CSV for reporting
    out_csv = POSITIONS_PATH.parent / 'orb60_hmm_enriched.csv'
    with open(out_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'date', 'entry_time', 'type', 'description', 'pnl', 'returnPct',
            'hmm_ntime', 'hmm_label', 'net_gex_b', 'net_gex_pct', 'net_gex_sign',
            'vix', 'underlyingOpen', 'underlyingClose'
        ])
        for p in enriched:
            writer.writerow([
                p['date'].isoformat(),
                p['entry_time'].strftime('%H:%M:%S'),
                p['type'],
                p['description'],
                p['pnl'],
                p['returnPct'],
                p['hmm_ntime'],
                p['hmm_label'] or '',
                round(p['net_gex'] / 1e9, 2) if p['net_gex'] is not None else '',
                p['net_gex_pct'] if p['net_gex_pct'] is not None else '',
                p['net_gex_sign'] or '',
                p['vix'] if p['vix'] is not None else '',
                p['underlyingOpen'],
                p['underlyingClose'],
            ])
    print(f"\nEnriched CSV written to: {out_csv.resolve()}")

    conn.close()


if __name__ == '__main__':
    main()
