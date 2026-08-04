"""
For each trading day, compare the Key Strike (the GEX-weighted "pin" level)
at the 15:00 ET snapshot to the Key Strike at end-of-day (the last available
RTH snapshot), in percentage terms, grouped by the HMM regime observed at
15:00.

Tests whether the HMM regime prevailing in the last trading hour relates to
how stable the day's dominant "pin" level is into the close.

Output: KEY_STRIKE_SHIFT_VS_HMM_REPORT.txt (tee'd to console).
"""

import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot_analysis_common as common
from controllers.gex_calculations import calculate_key_strike_stats

REPORT_PATH = Path('KEY_STRIKE_SHIFT_VS_HMM_REPORT.txt')
REFERENCE_NTIME = 1500
RTH_END = 1600


def main():
    real_stdout = sys.stdout
    tee = common.Tee(real_stdout)
    sys.stdout = tee
    try:
        _run()
    finally:
        sys.stdout = real_stdout
        common.write_report_file(REPORT_PATH, tee.getvalue())
        print(f"Full report also written to: {REPORT_PATH.resolve()}")


def stats_row(vals):
    if not vals:
        return None
    return {
        'n': len(vals), 'mean': statistics.mean(vals), 'median': statistics.median(vals),
        'stdev': statistics.stdev(vals) if len(vals) > 1 else 0.0,
        'min': min(vals), 'max': max(vals),
    }


def print_row(label, m):
    if m is None:
        print(f"{label:<26} NO DATA")
        return
    print(f"{label:<26} n={m['n']:>4}  mean={m['mean']:>7.3f}  median={m['median']:>7.3f}  "
          f"stdev={m['stdev']:>6.3f}  min={m['min']:>7.3f}  max={m['max']:>7.3f}")


def _run():
    print(f"Report generated: {datetime.now().isoformat(timespec='seconds')}")
    conn = common.get_connection()
    cur = conn.cursor()

    days = cur.execute(
        "SELECT DISTINCT ndate FROM gex_strike_window WHERE symbol='SPX' AND source='gex' "
        "AND ntime>=935 AND hmm_label IS NOT NULL ORDER BY ndate"
    ).fetchall()
    days = [r[0] for r in days]
    print(f"Candidate trading days: {len(days)}\n")

    records = []
    skipped_no_1500 = 0
    skipped_no_eod = 0
    skipped_parse = 0

    for ndate in days:
        row_1500 = cur.execute(
            "SELECT ntime, price, data, hmm_label FROM gex_strike_window "
            "WHERE ndate=? AND symbol='SPX' AND source='gex' AND ntime<=? AND data IS NOT NULL "
            "AND hmm_label IS NOT NULL ORDER BY ntime DESC LIMIT 1",
            (ndate, REFERENCE_NTIME)
        ).fetchone()
        if not row_1500:
            skipped_no_1500 += 1
            continue
        ntime_1500, price_1500, data_1500, hmm_1500 = row_1500

        row_eod = cur.execute(
            "SELECT ntime, price, data FROM gex_strike_window "
            "WHERE ndate=? AND symbol='SPX' AND source='gex' AND ntime<=? AND data IS NOT NULL "
            "ORDER BY ntime DESC LIMIT 1",
            (ndate, RTH_END)
        ).fetchone()
        if not row_eod:
            skipped_no_eod += 1
            continue
        ntime_eod, price_eod, data_eod = row_eod

        if ntime_eod <= ntime_1500:
            # No later snapshot than our 15:00 reference on this day - nothing to compare.
            skipped_no_eod += 1
            continue

        try:
            strikes_1500 = json.loads(data_1500)
            strikes_eod = json.loads(data_eod)
            key_1500 = calculate_key_strike_stats(strikes_1500, price_1500)['key_strike']
            key_eod = calculate_key_strike_stats(strikes_eod, price_eod)['key_strike']
        except Exception:
            skipped_parse += 1
            continue
        if not key_1500 or not key_eod:
            skipped_parse += 1
            continue

        pct_change = (key_eod - key_1500) / key_1500 * 100
        records.append({
            'ndate': ndate, 'ntime_1500': ntime_1500, 'ntime_eod': ntime_eod,
            'hmm_1500': hmm_1500, 'key_1500': key_1500, 'key_eod': key_eod,
            'pct_change': pct_change, 'abs_pct_change': abs(pct_change),
            'unchanged': key_1500 == key_eod,
        })

    print(f"Skipped (no snapshot at/before 15:00): {skipped_no_1500}")
    print(f"Skipped (no later EOD snapshot to compare): {skipped_no_eod}")
    print(f"Skipped (parse/missing key strike): {skipped_parse}")
    print(f"Usable day records: {len(records)}\n")

    print('=' * 110)
    print("Key Strike shift, 15:00 -> EOD, in % terms, grouped by HMM regime AT 15:00")
    print('=' * 110)
    by_hmm = defaultdict(list)
    for r in records:
        by_hmm[r['hmm_1500']].append(r)

    print(f"{'HMM regime @15:00':<20} {'N':>4} {'%Unchanged':>11} {'MeanAbs%':>9} {'MedAbs%':>8} "
          f"{'MeanSigned%':>12} {'MaxAbs%':>8}")
    for label in sorted(by_hmm.keys()):
        recs = by_hmm[label]
        unchanged_pct = sum(1 for r in recs if r['unchanged']) / len(recs) * 100
        abs_pcts = [r['abs_pct_change'] for r in recs]
        signed_pcts = [r['pct_change'] for r in recs]
        print(f"{label:<20} {len(recs):>4} {unchanged_pct:>10.1f}% {statistics.mean(abs_pcts):>9.3f} "
              f"{statistics.median(abs_pcts):>8.3f} {statistics.mean(signed_pcts):>+12.3f} {max(abs_pcts):>8.3f}")

    print("\nFull distribution detail per regime:")
    for label in sorted(by_hmm.keys()):
        recs = by_hmm[label]
        print(f"\n  {label} (n={len(recs)}):")
        print_row('    Abs % change', stats_row([r['abs_pct_change'] for r in recs]))
        print_row('    Signed % change', stats_row([r['pct_change'] for r in recs]))

    print('\n' + '=' * 110)
    print("Largest key-strike shifts observed (top 10 by absolute % change)")
    print('=' * 110)
    print(f"{'Date':<12} {'HMM@15:00':<20} {'Key@15:00':>10} {'Key@EOD':>10} {'%Change':>9}")
    for r in sorted(records, key=lambda r: r['abs_pct_change'], reverse=True)[:10]:
        print(f"{str(r['ndate']):<12} {r['hmm_1500']:<20} {r['key_1500']:>10.1f} {r['key_eod']:>10.1f} "
              f"{r['pct_change']:>+8.2f}%")

    print(
        "\nCAVEATS:\n"
        "- 'Key Strike' is the GEX-weighted, proximity-adjusted highest-absolute-GEX strike - a discrete\n"
        "  value (strikes are typically $5 or $10 apart), so a 0% ('unchanged') outcome is common and\n"
        "  meaningful - it means the dominant pin level held all the way into the close.\n"
        "- HMM regime is taken AT the 15:00 snapshot specifically, not the day's modal regime.\n"
        "- HMM labels reflect the current (2026-07-24) model applied retrospectively - hindsight, not\n"
        "  what a live system would have shown on earlier dates.\n"
        "- Includes snapshots regardless of whether they originated from a historical sync or a manual\n"
        "  'Fetch Live Data' click - not distinguishable in the current schema."
    )

    conn.close()


if __name__ == '__main__':
    main()
