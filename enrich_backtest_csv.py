"""
enrich_backtest_csv.py

Take a backtester position log CSV (e.g. from Option Alpha) and append, for each
row, the HMM regime, Net GEX, Net GEX percentile and VIX at the trade entry time.

Usage:
    python enrich_backtest_csv.py --input-dir "bots/ORB-60/v33" --output-dir "bots/ORB-60/v33"

The script processes every CSV file in the input directory and writes an
"_hmm_enriched.csv" version next to it (or into --output-dir).
"""

import argparse
import csv
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from controllers.gex_calculations import calculate_net_gex

DB_PATH = Path('gex.db')


def parse_datetime_opened(s: str) -> datetime:
    """Parse timestamps like 'May 21, 2026 11:09am' as ET."""
    s = s.strip()
    # Normalize am/pm to upper case so %p handles it reliably
    for lower, upper in [('am', 'AM'), ('pm', 'PM')]:
        if s.lower().endswith(lower) and not s.endswith(upper):
            s = s[:-len(lower)] + upper
    return datetime.strptime(s, '%b %d, %Y %I:%M%S' if ':' in s and s.count(':') > 1 else '%b %d, %Y %I:%M%p')


def parse_float(s):
    if s is None:
        return None
    s = str(s).replace('$', '').replace('%', '').replace(',', '').strip()
    if s == '' or s == '-':
        return None
    try:
        return float(s)
    except ValueError:
        return None


def time_to_ntime(t: datetime) -> int:
    return t.hour * 100 + t.minute


def ndate(t: datetime) -> int:
    return int(t.strftime('%Y%m%d'))


def iso_date(t: datetime) -> str:
    return t.date().isoformat()


def get_hmm_at_entry(cur, ndate: int, target_ntime: int):
    cur.execute(
        """
        SELECT ntime, hmm_state, hmm_label, hmm_model_version
        FROM gex_strike_window
        WHERE ndate=? AND ntime<=? AND hmm_label IS NOT NULL
        ORDER BY ntime DESC LIMIT 1
        """,
        (ndate, target_ntime),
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
        (ndate, target_ntime),
    )
    return cur.fetchone()


def get_snapshot_at_entry(cur, ndate: int, target_ntime: int):
    cur.execute(
        """
        SELECT ntime, data, price
        FROM gex_strike_window
        WHERE ndate=? AND ntime<=? AND data IS NOT NULL
        ORDER BY ntime DESC LIMIT 1
        """,
        (ndate, target_ntime),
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
        (ndate, target_ntime),
    )
    return cur.fetchone()


def get_percentile_at_entry(cur, ndate: int, ntime: int):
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


def get_vix_at_entry(cur, ndate: int, target_ntime: int):
    cur.execute(
        """
        SELECT ntime, close
        FROM vix_5min
        WHERE ndate=? AND ntime<=? AND close IS NOT NULL
        ORDER BY ntime DESC LIMIT 1
        """,
        (ndate, target_ntime),
    )
    row = cur.fetchone()
    if row:
        return row
    cur.execute(
        """
        SELECT ntime, close
        FROM vix_5min
        WHERE ndate=? AND ntime>? AND close IS NOT NULL
        ORDER BY ntime ASC LIMIT 1
        """,
        (ndate, target_ntime),
    )
    return cur.fetchone()


def vix_bucket(vix):
    if vix is None:
        return 'UNKNOWN'
    if vix < 15:
        return '<15'
    if vix < 18:
        return '15-18'
    if vix < 22:
        return '18-22'
    return '>=22'


def net_gex_bucket(pct):
    if pct is None:
        return 'UNKNOWN'
    if pct < 25:
        return '0-25'
    if pct < 50:
        return '25-50'
    if pct < 75:
        return '50-75'
    return '75-100'


def process_csv(input_path: Path, output_path: Path, cur, report_lines):
    with open(input_path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames or []

    new_fieldnames = [
        'entry_date', 'entry_time_et', 'entry_ntime',
        'hmm_state', 'hmm_label', 'hmm_version',
        'net_gex_b', 'net_gex_sign', 'net_gex_pct', 'net_gex_pct_bucket',
        'vix', 'vix_bucket',
        'skip_neg_volatile', 'skip_neg_trending_neg_gex',
    ]
    enriched = []
    stats = {
        'by_regime': defaultdict(list),
        'by_sign': defaultdict(list),
        'by_vix': defaultdict(list),
        'by_gex_bucket': defaultdict(list),
    }

    for r in rows:
        opened_raw = (r.get('Opened') or '').strip()
        if not opened_raw:
            r['entry_date'] = ''
            r['entry_time_et'] = ''
            r['entry_ntime'] = ''
            for k in new_fieldnames:
                if k not in r:
                    r[k] = ''
            enriched.append(r)
            continue

        entry_dt = parse_datetime_opened(opened_raw)
        entry_nd = ndate(entry_dt)
        entry_nt = time_to_ntime(entry_dt)

        r['entry_date'] = iso_date(entry_dt)
        r['entry_time_et'] = entry_dt.strftime('%H:%M:%S')
        r['entry_ntime'] = entry_nt

        hmm = get_hmm_at_entry(cur, entry_nd, entry_nt)
        snap = get_snapshot_at_entry(cur, entry_nd, entry_nt)
        vix = get_vix_at_entry(cur, entry_nd, entry_nt)

        r['hmm_state'] = hmm[1] if hmm else ''
        r['hmm_label'] = hmm[2] if hmm else ''
        r['hmm_version'] = hmm[3] if hmm and len(hmm) > 3 else ''

        if snap:
            snap_ntime, data_json, snap_price = snap
            try:
                strikes = json.loads(data_json)
                net_gex = calculate_net_gex(strikes)
                r['net_gex_b'] = round(net_gex / 1e9, 2)
                r['net_gex_sign'] = 'Positive GEX' if net_gex > 0 else 'Negative GEX'
            except Exception as e:
                r['net_gex_b'] = ''
                r['net_gex_sign'] = 'UNKNOWN'

            pct = get_percentile_at_entry(cur, entry_nd, snap_ntime)
            r['net_gex_pct'] = pct[1] if pct else ''
        else:
            r['net_gex_b'] = ''
            r['net_gex_sign'] = 'UNKNOWN'
            r['net_gex_pct'] = ''

        r['net_gex_pct_bucket'] = net_gex_bucket(r['net_gex_pct'] if isinstance(r['net_gex_pct'], (int, float)) else None)

        r['vix'] = vix[1] if vix else ''
        r['vix_bucket'] = vix_bucket(vix[1] if vix else None)

        r['skip_neg_volatile'] = 1 if r['hmm_label'] == 'Negative Volatile' else 0
        r['skip_neg_trending_neg_gex'] = 1 if (r['hmm_label'] == 'Negative Trending' and r['net_gex_sign'] == 'Negative GEX') else 0

        pnl = parse_float(r.get('P/L')) or 0.0
        stats['by_regime'][r['hmm_label'] or 'UNKNOWN'].append(pnl)
        stats['by_sign'][r['net_gex_sign'] or 'UNKNOWN'].append(pnl)
        stats['by_vix'][r['vix_bucket']].append(pnl)
        stats['by_gex_bucket'][r['net_gex_pct_bucket']].append(pnl)

        enriched.append(r)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames + new_fieldnames, delimiter='\t', quoting=csv.QUOTE_MINIMAL)
        writer.writeheader()
        writer.writerows(enriched)

    report = [f"File: {input_path.name} -> {output_path.name}", f"Rows processed: {len(enriched)}"]
    report.append('\nPerformance by HMM Regime')
    report.append(f"{'Regime':<22} {'Trades':>8} {'Total P/L':>12} {'Win Rate':>10}")
    for regime, pnls in sorted(stats['by_regime'].items()):
        wins = sum(1 for x in pnls if x > 0)
        report.append(f"{regime:<22} {len(pnls):>8} {sum(pnls):>12.2f} {wins/len(pnls)*100:>9.1f}%")

    report.append('\nPerformance by Net GEX Sign')
    report.append(f"{'Sign':<22} {'Trades':>8} {'Total P/L':>12} {'Win Rate':>10}")
    for sign in ['Positive GEX', 'Negative GEX', 'UNKNOWN']:
        pnls = stats['by_sign'].get(sign, [])
        if not pnls:
            continue
        wins = sum(1 for x in pnls if x > 0)
        report.append(f"{sign:<22} {len(pnls):>8} {sum(pnls):>12.2f} {wins/len(pnls)*100:>9.1f}%")

    report.append('\nPerformance by Net GEX Percentile Bucket')
    report.append(f"{'Bucket':<22} {'Trades':>8} {'Total P/L':>12} {'Win Rate':>10}")
    for bucket, pnls in sorted(stats['by_gex_bucket'].items()):
        wins = sum(1 for x in pnls if x > 0)
        report.append(f"{bucket:<22} {len(pnls):>8} {sum(pnls):>12.2f} {wins/len(pnls)*100:>9.1f}%")

    report.append('\nPerformance by VIX Bucket')
    report.append(f"{'Bucket':<22} {'Trades':>8} {'Total P/L':>12} {'Win Rate':>10}")
    for bucket, pnls in sorted(stats['by_vix'].items()):
        wins = sum(1 for x in pnls if x > 0)
        report.append(f"{bucket:<22} {len(pnls):>8} {sum(pnls):>12.2f} {wins/len(pnls)*100:>9.1f}%")

    # Filter simulations
    total = [parse_float(r.get('P/L')) or 0.0 for r in enriched]
    report.append('\nGo/No-Go Filter Simulations')
    report.append(f"{'Filter':<40} {'Trades':>8} {'Total P/L':>12}")

    for label, predicate in [
        ('Skip Negative Volatile', lambda r: r.get('hmm_label') != 'Negative Volatile'),
        ('Skip Negative Trending + Negative GEX', lambda r: not (r.get('hmm_label') == 'Negative Trending' and r.get('net_gex_sign') == 'Negative GEX')),
        ('Skip VIX >= 22', lambda r: not (isinstance(r.get('vix'), (int, float)) and r['vix'] >= 22)),
        ('VIX >= 15 + Positive GEX', lambda r: isinstance(r.get('vix'), (int, float)) and r['vix'] >= 15 and r.get('net_gex_sign') == 'Positive GEX'),
    ]:
        kept = [parse_float(r.get('P/L')) or 0.0 for r in enriched if predicate(r)]
        report.append(f"{label:<40} {len(kept):>8} {sum(kept):>12.2f}")

    report.append('')
    report_text = '\n'.join(report)
    report_lines.append(report_text)
    print(report_text)


def main():
    parser = argparse.ArgumentParser(description='Enrich backtester position CSVs with HMM and Net GEX')
    parser.add_argument('--input-dir', required=True, help='Directory containing raw position CSV(s)')
    parser.add_argument('--output-dir', help='Directory for enriched CSVs (defaults to input-dir)')
    parser.add_argument('--db', default=str(DB_PATH), help='Path to gex.db')
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir) if args.output_dir else input_dir
    db_path = Path(args.db)

    if not input_dir.is_dir():
        print(f'Error: input-dir does not exist: {input_dir}', file=sys.stderr)
        sys.exit(1)
    if not db_path.is_file():
        print(f'Error: db not found: {db_path}', file=sys.stderr)
        sys.exit(1)

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    csv_files = sorted(input_dir.glob('*.csv'))
    if not csv_files:
        print(f'No CSV files found in {input_dir}')
        return

    all_reports = []
    for csv_file in csv_files:
        if '_hmm_enriched' in csv_file.name:
            continue
        output_file = output_dir / f"{csv_file.stem}_hmm_enriched.tsv"
        process_csv(csv_file, output_file, cur, all_reports)

    conn.close()

    if all_reports:
        report_path = output_dir / f'backtest_enrichment_report.txt'
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write('\n\n'.join(all_reports))
        print(f"\nCombined report written to: {report_path.resolve()}")


if __name__ == '__main__':
    main()
