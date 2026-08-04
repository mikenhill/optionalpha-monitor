"""
Generalized HMM + Net GEX + VIX overlay analysis for any bot folder under bots/.

Usage:
    python analyze_bot_hmm.py "<bot-folder-name>"

Example:
    python analyze_bot_hmm.py "ORB-60-Alexis-10 Wide"

Auto-detects the position-log CSV and any scanner/config CSVs inside
bots/<bot-folder-name>/, enriches every closed/expired trade with:
  - the HMM regime label at or before entry
  - direct Net GEX (value, sign, percentile) at or before entry
  - VIX close at or before entry
  - cross-bot overlap flags (same date, close entry time, shared strike
    with a trade from a DIFFERENT bot folder)

Outputs, written into the bot's own folder:
    bots/<name>/<slug>_hmm_enriched.tsv   (tab-separated, includes original position-log columns + HMM/Net GEX/VIX enrichment)
    bots/<name>/<slug>_hmm_report.txt     (full console output, tee'd)

VIX buckets default to a generic set since a new bot's own sensitivity has
not yet been established; treat them as a starting point, not a tuned set.
"""

import csv
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from controllers.gex_calculations import calculate_net_gex
import bot_analysis_common as common

DEFAULT_VIX_BUCKETS = [(0, 15), (15, 18), (18, 20), (20, 22), (22, 100)]


def bucket_label(value, edges):
    if value is None:
        return 'UNKNOWN'
    for lo, hi in edges:
        if lo <= value < hi:
            return f"{lo}-{hi}" if hi < 100 else f">={lo}"
    return 'UNKNOWN'


def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze_bot_hmm.py \"<bot-folder-name>\"")
        sys.exit(1)

    bot_name = sys.argv[1]
    bot_dir = common.BOTS_ROOT / bot_name
    if not bot_dir.is_dir():
        print(f"Bot folder not found: {bot_dir}")
        sys.exit(1)

    slug = common.slugify(bot_name)
    report_path = bot_dir / f"{slug}_hmm_report.txt"
    enriched_path = bot_dir / f"{slug}_hmm_enriched_v3.tsv"

    real_stdout = sys.stdout
    tee = common.Tee(real_stdout)
    sys.stdout = tee
    try:
        _run(bot_name, bot_dir, enriched_path)
    finally:
        sys.stdout = real_stdout
        common.write_report_file(report_path, tee.getvalue())
        print(f"Full console report also written to: {report_path.resolve()}")


def _run(bot_name, bot_dir, enriched_path):
    print(f"Report generated: {datetime.now().isoformat(timespec='seconds')}")
    print(f"Bot folder: {bot_dir.resolve()}")

    position_log = common.find_position_log(bot_dir)
    config_files = common.find_config_files(bot_dir)
    print(f"Position log: {position_log.name}")
    print(f"Config file(s): {[c.name for c in config_files] or 'NONE FOUND'}")

    conn = common.get_connection()
    cur = conn.cursor()
    positions = common.load_positions(position_log)
    for p in positions:
        p['botName'] = bot_name
    if not positions:
        print("No closed/expired trades found in the position log. Nothing to analyze.")
        return

    overlaps = common.find_cross_bot_overlaps(bot_dir, positions)

    enriched = []
    for i, p in enumerate(positions):
        hmm = common.get_hmm_at_entry(cur, p['ndate'], p['entry_time'])
        snap = common.get_snapshot_at_entry(cur, p['ndate'], p['entry_time'])
        vix = common.get_vix_at_entry(cur, p['ndate'], p['entry_time'])
        p['vix'] = vix[1] if vix else None
        p['hmm_ntime'] = hmm[0] if hmm else None
        p['hmm_state'] = hmm[1] if hmm else None
        p['hmm_label'] = hmm[2] if hmm else None
        p['hmm_version'] = hmm[3] if hmm else None
        p['cross_bot_overlap'] = '; '.join(overlaps.get(i, [])) or None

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
            pct = common.get_percentile_at_entry(cur, p['ndate'], p['snap_ntime'] or common.time_to_ntime(p['entry_time']))
            p['net_gex_pct'] = pct[1] if pct else None
        else:
            p['snap_ntime'] = None
            p['snap_price'] = None
            p['net_gex'] = None
            p['net_gex_sign'] = 'UNKNOWN'
            p['net_gex_pct'] = None
        enriched.append(p)

    n = len(enriched)
    n_hmm = sum(1 for p in enriched if p['hmm_label'])
    n_gex = sum(1 for p in enriched if p['net_gex'] is not None)
    n_vix = sum(1 for p in enriched if p['vix'] is not None)
    n_overlap = sum(1 for p in enriched if p['cross_bot_overlap'])
    print(f"\nTrades analyzed: {n}")
    print(f"HMM match coverage: {n_hmm}/{n} ({n_hmm/n*100:.0f}%)")
    print(f"Net GEX match coverage: {n_gex}/{n} ({n_gex/n*100:.0f}%)")
    print(f"VIX match coverage: {n_vix}/{n} ({n_vix/n*100:.0f}%)")
    print(f"Trades with a cross-bot overlap flag: {n_overlap}/{n}")

    print('\n' + '=' * 120)
    print(f'{bot_name}: trades with HMM + direct Net GEX + VIX at entry')
    print('=' * 120)
    header = (f"{'Date':<12} {'Time':<8} {'Type':<18} {'P/L':>8} {'Return%':>8} "
              f"{'HMM ntime':>10} {'HMM Regime':<18} {'Net GEX':>14} {'Pct':>6} {'Condition':<14} {'VIX':>6} {'Overlap':<8}")
    print(header)
    by_regime = defaultdict(list)
    by_gex_sign = defaultdict(list)
    by_gex_bucket = defaultdict(list)
    by_vix = defaultdict(list)
    total_pnl = 0.0
    for p in enriched:
        label = p['hmm_label'] or 'UNKNOWN'
        gex_sign = p['net_gex_sign'] or 'UNKNOWN'
        gex_b = p['net_gex_pct']
        gex_bucket = (
            '0-25' if gex_b is not None and gex_b < 25 else
            '25-50' if gex_b is not None and gex_b < 50 else
            '50-75' if gex_b is not None and gex_b < 75 else
            '75-100' if gex_b is not None else
            'UNKNOWN'
        )
        vix_bucket = bucket_label(p['vix'], DEFAULT_VIX_BUCKETS)
        by_regime[label].append(p)
        by_gex_sign[gex_sign].append(p)
        by_gex_bucket[gex_bucket].append(p)
        by_vix[vix_bucket].append(p)
        pnl = p['pnl'] or 0.0
        total_pnl += pnl
        ngex_str = f"{p['net_gex']/1e9:+.2f}B" if p['net_gex'] is not None else 'N/A'
        pct_str = f"{p['net_gex_pct']:.1f}" if p['net_gex_pct'] is not None else 'N/A'
        vix_str = f"{p['vix']:.2f}" if p['vix'] is not None else 'N/A'
        return_str = f"{p['returnPct']*100:.1f}%" if p['returnPct'] is not None else 'N/A'
        overlap_str = 'YES' if p['cross_bot_overlap'] else ''
        print(f"{p['date'].isoformat():<12} {p['entry_time'].strftime('%H:%M:%S'):<8} {(p['type'] or ''):<18} "
              f"{pnl:>8.0f} {return_str:>8} {p['hmm_ntime'] or 0:>10} {label:<18} "
              f"{ngex_str:>14} {pct_str:>6} {gex_sign:<14} {vix_str:>6} {overlap_str:<8}")

    def _summary_table(title, groups, order=None):
        print('\n' + '=' * 120)
        print(title)
        print('=' * 120)
        print(f"{'Group':<20} {'Trades':>8} {'Total P/L':>12} {'Avg P/L':>10} {'Win Rate':>10}")
        keys = order if order else sorted(groups.keys())
        for key in keys:
            trades = groups.get(key, [])
            if not trades:
                continue
            pnls = [t['pnl'] or 0.0 for t in trades]
            wins = sum(1 for x in pnls if x > 0)
            print(f"{key:<20} {len(trades):>8} {sum(pnls):>12.0f} {sum(pnls)/len(pnls):>10.0f} "
                  f"{wins/len(trades)*100:>9.1f}%")

    _summary_table("Performance by HMM regime at entry", by_regime)
    _summary_table("Performance by direct Net GEX sign at entry", by_gex_sign, order=['Positive GEX', 'Negative GEX', 'UNKNOWN'])
    _summary_table("Performance by Net GEX percentile bucket at entry", by_gex_bucket, order=['0-25', '25-50', '50-75', '75-100', 'UNKNOWN'])
    _summary_table(
        "Performance by VIX at entry (generic buckets - not yet tuned for this bot)",
        by_vix,
        order=[bucket_label(lo + 0.01, DEFAULT_VIX_BUCKETS) for lo, _ in DEFAULT_VIX_BUCKETS] + ['UNKNOWN'],
    )

    print(f"\nTotal P/L: ${total_pnl:,.0f}")

    print('\n' + '=' * 120)
    print('Filter simulations: HMM regimes')
    print('=' * 120)
    for skip in sorted(by_regime.keys()):
        kept = [p for p in enriched if (p['hmm_label'] or 'UNKNOWN') != skip]
        skipped_pnl = sum((p['pnl'] or 0.0) for p in enriched if (p['hmm_label'] or 'UNKNOWN') == skip)
        kept_pnl = sum((p['pnl'] or 0.0) for p in kept)
        print(f"Skip {skip:<20} -> kept {len(kept):>2} trades, P/L ${kept_pnl:>7.0f}  (skipped ${skipped_pnl:>7.0f})")

    print('\n' + '=' * 120)
    print('Filter simulations: direct Net GEX condition')
    print('=' * 120)
    for sign in ['Positive GEX', 'Negative GEX']:
        kept = [p for p in enriched if p['net_gex_sign'] == sign]
        if not kept:
            continue
        print(f"Trade only {sign:<14} -> {len(kept):>2} trades, P/L ${sum((p['pnl'] or 0.0) for p in kept):>7.0f}")

    if n_overlap:
        print('\n' + '=' * 120)
        print('Cross-bot overlap detail (same date, entry within 10 min, shared strike with a DIFFERENT bot folder)')
        print('=' * 120)
        for p in enriched:
            if p['cross_bot_overlap']:
                print(f"{p['date'].isoformat()} {p['entry_time'].strftime('%H:%M:%S')}: {p['cross_bot_overlap']}")
        print(
            "\nNOTE: overlapping trades are not independent observations. Any cross-bot "
            "comparison or pooled statistic must account for this, since these bots may be "
            "trading the same underlying signal with slightly different configuration."
        )

    # Build full TSV output with the original position-log columns preserved.
    output_fieldnames = [
        'botName', 'type', 'description', 'symbol', 'status', 'quantity',
        'openPrice', 'closePrice', 'premium', 'pnl', 'ror', 'returnPct', 'risk',
        'openDate', 'closeDate', 'expiration', 'tags', 'underlyingOpen', 'underlyingClose',
        'date', 'entry_time', 'entry_date', 'entry_time_et', 'entry_ntime',
        'hmm_ntime', 'hmm_state', 'hmm_label', 'hmm_version',
        'net_gex_b', 'net_gex_sign', 'net_gex_pct', 'net_gex_pct_bucket',
        'vix', 'vix_bucket', 'cross_bot_overlap',
    ]

    with open(enriched_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=output_fieldnames, extrasaction='ignore', delimiter='\t')
        writer.writeheader()
        for p in enriched:
            gex_b = p['net_gex_pct']
            gex_bucket = (
                '0-25' if gex_b is not None and gex_b < 25 else
                '25-50' if gex_b is not None and gex_b < 50 else
                '50-75' if gex_b is not None and gex_b < 75 else
                '75-100' if gex_b is not None else
                'UNKNOWN'
            )
            row = {
                'botName': p.get('botName') or '',
                'type': p.get('type') or '',
                'description': p.get('description') or '',
                'symbol': p.get('symbol') or '',
                'status': p.get('status') or '',
                'quantity': '' if p.get('quantity') is None else p['quantity'],
                'openPrice': '' if p.get('openPrice') is None else p['openPrice'],
                'closePrice': '' if p.get('closePrice') is None else p['closePrice'],
                'premium': '' if p.get('premium') is None else p['premium'],
                'pnl': '' if p.get('pnl') is None else p['pnl'],
                'ror': '' if p.get('ror') is None else p['ror'],
                'returnPct': '' if p.get('returnPct') is None else p['returnPct'],
                'risk': '' if p.get('risk') is None else p['risk'],
                'openDate': p.get('openDate') or '',
                'closeDate': p.get('closeDate') or '',
                'expiration': p.get('expiration') or '',
                'tags': p.get('tags') or '',
                'underlyingOpen': '' if p.get('underlyingOpen') is None else p['underlyingOpen'],
                'underlyingClose': '' if p.get('underlyingClose') is None else p['underlyingClose'],
                'date': p['date'].isoformat(),
                'entry_time': p['entry_time'].strftime('%H:%M:%S'),
                'entry_date': p['date'].isoformat(),
                'entry_time_et': p['entry_time'].strftime('%Y-%m-%d %H:%M:%S'),
                'entry_ntime': common.time_to_ntime(p['entry_time']),
                'hmm_ntime': '' if p['hmm_ntime'] is None else p['hmm_ntime'],
                'hmm_state': '' if p['hmm_state'] is None else p['hmm_state'],
                'hmm_label': p.get('hmm_label') or '',
                'hmm_version': p.get('hmm_version') or '',
                'net_gex_b': round(p['net_gex'] / 1e9, 2) if p['net_gex'] is not None else '',
                'net_gex_sign': p.get('net_gex_sign') or '',
                'net_gex_pct': '' if p['net_gex_pct'] is None else p['net_gex_pct'],
                'net_gex_pct_bucket': gex_bucket,
                'vix': '' if p['vix'] is None else p['vix'],
                'vix_bucket': bucket_label(p['vix'], DEFAULT_VIX_BUCKETS),
                'cross_bot_overlap': p.get('cross_bot_overlap') or '',
            }
            writer.writerow(row)

    print(f"\nEnriched TSV written to: {enriched_path.resolve()}")

    conn.close()


if __name__ == '__main__':
    main()
