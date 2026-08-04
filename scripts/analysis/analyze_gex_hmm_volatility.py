"""
Relate SPX volatility (movement) to the HMM regime and direct Net GEX
reading, using EVERY historical RTH snapshot in gex_strike_window (not just
one snapshot per day), covering both:

  PART 1 - INTRADAY: for each snapshot, how much does SPX move going FORWARD
  (to the next snapshot, and to the day's close) as a function of the HMM
  regime and Net GEX sign/percentile observed AT that snapshot.

  PART 2 - INTERDAY: for each day, the day's overall range/return (from
  spx_ohlc_5min) related to (a) that day's MODAL HMM regime and Net GEX
  reading across all its snapshots, and (b) whether the PRIOR day's regime/
  Net GEX carries forward into today's realized volatility (persistence).

Note: this uses every gex_strike_window snapshot with an HMM label,
regardless of whether it originated from a historical sync or a manual
"Fetch Live Data" click - the `source` column does not distinguish the two
(both are stored as source='gex'), and per user instruction this pass does
not attempt to filter on that basis.

Output: SPX_VOLATILITY_VS_HMM_GEX_REPORT.txt (tee'd to console).
"""

import json
import statistics
import sys
from collections import defaultdict, Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot_analysis_common as common
from controllers.gex_calculations import calculate_net_gex

REPORT_PATH = Path('SPX_VOLATILITY_VS_HMM_GEX_REPORT.txt')
RTH_START = 935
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


def pearson(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mean_x, mean_y = sum(xs) / n, sum(ys) / n
    cov = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    var_x = sum((x - mean_x) ** 2 for x in xs)
    var_y = sum((y - mean_y) ** 2 for y in ys)
    if var_x == 0 or var_y == 0:
        return None
    return cov / (var_x ** 0.5 * var_y ** 0.5)


def stats_row(vals):
    if not vals:
        return None
    return {
        'n': len(vals), 'mean': statistics.mean(vals), 'median': statistics.median(vals),
        'stdev': statistics.stdev(vals) if len(vals) > 1 else 0.0,
    }


def print_row(label, m):
    if m is None:
        print(f"{label:<26} NO DATA")
        return
    print(f"{label:<26} n={m['n']:>5}  mean={m['mean']:>8.3f}  median={m['median']:>8.3f}  stdev={m['stdev']:>7.3f}")


def gex_pct_bucket(p):
    if p is None:
        return 'UNKNOWN'
    if p < 25:
        return '0-25 (extreme neg)'
    if p < 50:
        return '25-50 (mild neg)'
    if p < 75:
        return '50-75 (mild pos)'
    return '75-100 (extreme pos)'


def _run():
    print(f"Report generated: {datetime.now().isoformat(timespec='seconds')}")
    conn = common.get_connection()
    cur = conn.cursor()

    snap_rows = cur.execute(
        "SELECT ndate, ntime, price, data, hmm_label FROM gex_strike_window "
        "WHERE symbol='SPX' AND source='gex' AND ntime>=? AND ntime<=? AND hmm_label IS NOT NULL "
        "AND data IS NOT NULL AND price IS NOT NULL "
        "ORDER BY ndate, ntime",
        (RTH_START, RTH_END)
    ).fetchall()
    print(f"Total labeled RTH snapshots (all sources, live-fetch clicks not excluded - see header note): {len(snap_rows)}")

    by_day = defaultdict(list)
    for ndate, ntime, price, data, hmm_label in snap_rows:
        try:
            strikes = json.loads(data)
            net_gex = calculate_net_gex(strikes) if strikes else None
        except Exception:
            net_gex = None
        if net_gex is None:
            continue
        by_day[ndate].append({'ntime': ntime, 'price': price, 'net_gex': net_gex, 'hmm_label': hmm_label})

    print(f"Trading days with at least 1 labeled RTH snapshot: {len(by_day)}\n")

    # --- Pre-fetch percentiles for every (ndate, ntime) pair up front ---
    pct_lookup = {}
    for ndate, snaps in by_day.items():
        for s in snaps:
            row = common.get_percentile_at_entry(cur, ndate, s['ntime'])
            pct_lookup[(ndate, s['ntime'])] = row[1] if row else None

    # =========================================================================
    # PART 1: INTRADAY - forward move from each snapshot, by regime/GEX at that snapshot
    # =========================================================================
    print('=' * 115)
    print('PART 1: INTRADAY - forward SPX move FROM each snapshot, by that snapshot\'s HMM regime / Net GEX')
    print('=' * 115)

    intraday_records = []
    for ndate, snaps in by_day.items():
        snaps_sorted = sorted(snaps, key=lambda s: s['ntime'])
        day_close_price = snaps_sorted[-1]['price']
        for i, s in enumerate(snaps_sorted):
            next_price = snaps_sorted[i + 1]['price'] if i + 1 < len(snaps_sorted) else None
            fwd_to_next = abs(next_price - s['price']) if next_price is not None else None
            fwd_to_next_pct = (fwd_to_next / s['price'] * 100) if fwd_to_next is not None else None
            fwd_to_close = abs(day_close_price - s['price'])
            fwd_to_close_pct = fwd_to_close / s['price'] * 100
            intraday_records.append({
                'ndate': ndate, 'ntime': s['ntime'], 'hmm_label': s['hmm_label'],
                'net_gex': s['net_gex'], 'net_gex_pct': pct_lookup.get((ndate, s['ntime'])),
                'net_gex_sign': 'Positive GEX' if s['net_gex'] >= 0 else 'Negative GEX',
                'fwd_to_next_pct': fwd_to_next_pct, 'fwd_to_close_pct': fwd_to_close_pct,
            })

    print(f"\nTotal snapshot-level observations: {len(intraday_records)}\n")

    print("By HMM regime at the snapshot (forward move to NEXT snapshot, and to day's close, in %):")
    by_hmm = defaultdict(list)
    for r in intraday_records:
        by_hmm[r['hmm_label']].append(r)
    for label in sorted(by_hmm.keys()):
        recs = by_hmm[label]
        print(f"\n  {label} (n={len(recs)}):")
        print_row('    Fwd move to next snap %', stats_row([r['fwd_to_next_pct'] for r in recs if r['fwd_to_next_pct'] is not None]))
        print_row('    Fwd move to close %', stats_row([r['fwd_to_close_pct'] for r in recs]))

    print("\nBy direct Net GEX sign at the snapshot:")
    by_sign = defaultdict(list)
    for r in intraday_records:
        by_sign[r['net_gex_sign']].append(r)
    for label in ['Positive GEX', 'Negative GEX']:
        recs = by_sign.get(label, [])
        print(f"\n  {label} (n={len(recs)}):")
        print_row('    Fwd move to next snap %', stats_row([r['fwd_to_next_pct'] for r in recs if r['fwd_to_next_pct'] is not None]))
        print_row('    Fwd move to close %', stats_row([r['fwd_to_close_pct'] for r in recs]))

    print("\nBy Net GEX percentile bucket at the snapshot:")
    by_bucket = defaultdict(list)
    for r in intraday_records:
        by_bucket[gex_pct_bucket(r['net_gex_pct'])].append(r)
    for label in ['0-25 (extreme neg)', '25-50 (mild neg)', '50-75 (mild pos)', '75-100 (extreme pos)']:
        recs = by_bucket.get(label, [])
        print(f"\n  {label} (n={len(recs)}):")
        print_row('    Fwd move to next snap %', stats_row([r['fwd_to_next_pct'] for r in recs if r['fwd_to_next_pct'] is not None]))
        print_row('    Fwd move to close %', stats_row([r['fwd_to_close_pct'] for r in recs]))

    pcts = [r['net_gex_pct'] for r in intraday_records if r['net_gex_pct'] is not None]
    fwd_close = [r['fwd_to_close_pct'] for r in intraday_records if r['net_gex_pct'] is not None]
    fwd_next = [r['fwd_to_next_pct'] for r in intraday_records if r['net_gex_pct'] is not None and r['fwd_to_next_pct'] is not None]
    pcts_for_next = [r['net_gex_pct'] for r in intraday_records if r['net_gex_pct'] is not None and r['fwd_to_next_pct'] is not None]
    print(f"\nCorrelation(Net GEX percentile at snapshot, fwd move to close %): {pearson(pcts, fwd_close):+.3f}  (n={len(pcts)})")
    print(f"Correlation(Net GEX percentile at snapshot, fwd move to NEXT snap %): {pearson(pcts_for_next, fwd_next):+.3f}  (n={len(pcts_for_next)})")

    # =========================================================================
    # PART 2: INTERDAY - day-level range/return vs. that day's modal regime/GEX,
    # and vs. the PRIOR day's regime/GEX (persistence check)
    # =========================================================================
    print('\n' + '=' * 115)
    print("PART 2: INTERDAY - day range/return vs. that day's MODAL HMM regime and mean Net GEX,")
    print("and vs. the PRIOR day's values (persistence)")
    print('=' * 115)

    day_records = {}
    sorted_days = sorted(by_day.keys())
    for ndate in sorted_days:
        snaps = sorted(by_day[ndate], key=lambda s: s['ntime'])
        bars = cur.execute(
            "SELECT open, high, low, close FROM spx_ohlc_5min WHERE ndate=? AND ntime>=? AND ntime<=? ORDER BY ntime",
            (ndate, RTH_START, RTH_END)
        ).fetchall()
        if not bars:
            continue
        day_open = bars[0][0]
        day_high = max(b[1] for b in bars)
        day_low = min(b[2] for b in bars)
        day_close = bars[-1][3]
        day_range_pct = (day_high - day_low) / day_open * 100
        abs_return_pct = abs(day_close - day_open) / day_open * 100

        labels_today = [s['hmm_label'] for s in snaps]
        modal_label = Counter(labels_today).most_common(1)[0][0]
        mean_net_gex = statistics.mean(s['net_gex'] for s in snaps)
        first_gex, last_gex = snaps[0]['net_gex'], snaps[-1]['net_gex']
        intraday_gex_drift = last_gex - first_gex

        day_records[ndate] = {
            'day_range_pct': day_range_pct, 'abs_return_pct': abs_return_pct,
            'modal_hmm': modal_label, 'mean_net_gex': mean_net_gex,
            'mean_net_gex_sign': 'Positive GEX' if mean_net_gex >= 0 else 'Negative GEX',
            'intraday_gex_drift': intraday_gex_drift,
            'n_snaps': len(snaps),
        }

    print(f"\nUsable days (with both snapshot data and spx_ohlc_5min RTH bars): {len(day_records)}\n")

    print("By that day's MODAL HMM regime:")
    by_modal = defaultdict(list)
    for d in day_records.values():
        by_modal[d['modal_hmm']].append(d)
    for label in sorted(by_modal.keys()):
        recs = by_modal[label]
        print(f"\n  {label} (n={len(recs)}):")
        print_row('    Day range %', stats_row([r['day_range_pct'] for r in recs]))
        print_row('    |Day return| %', stats_row([r['abs_return_pct'] for r in recs]))

    print("\nBy that day's MEAN Net GEX sign:")
    by_mean_sign = defaultdict(list)
    for d in day_records.values():
        by_mean_sign[d['mean_net_gex_sign']].append(d)
    for label in ['Positive GEX', 'Negative GEX']:
        recs = by_mean_sign.get(label, [])
        print(f"\n  {label} (n={len(recs)}):")
        print_row('    Day range %', stats_row([r['day_range_pct'] for r in recs]))
        print_row('    |Day return| %', stats_row([r['abs_return_pct'] for r in recs]))

    print("\nIntraday Net GEX drift (last snapshot - first snapshot of the day) vs. day range:")
    drifts = [d['intraday_gex_drift'] for d in day_records.values()]
    ranges = [d['day_range_pct'] for d in day_records.values()]
    print(f"  Correlation(intraday GEX drift, day range %): {pearson(drifts, ranges):+.3f}  (n={len(drifts)})")

    print("\nPERSISTENCE CHECK: does YESTERDAY's modal regime / mean Net GEX relate to TODAY's day range?")
    persistence_records = []
    for i in range(1, len(sorted_days)):
        today, yesterday = sorted_days[i], sorted_days[i - 1]
        if today not in day_records or yesterday not in day_records:
            continue
        persistence_records.append({
            'prior_modal_hmm': day_records[yesterday]['modal_hmm'],
            'prior_mean_gex_sign': day_records[yesterday]['mean_net_gex_sign'],
            'today_day_range_pct': day_records[today]['day_range_pct'],
        })
    print(f"\n  Consecutive-day pairs available: {len(persistence_records)}")
    by_prior_regime = defaultdict(list)
    for r in persistence_records:
        by_prior_regime[r['prior_modal_hmm']].append(r['today_day_range_pct'])
    print("\n  Today's day range %, grouped by YESTERDAY's modal HMM regime:")
    for label in sorted(by_prior_regime.keys()):
        print_row(f"    {label}", stats_row(by_prior_regime[label]))

    by_prior_sign = defaultdict(list)
    for r in persistence_records:
        by_prior_sign[r['prior_mean_gex_sign']].append(r['today_day_range_pct'])
    print("\n  Today's day range %, grouped by YESTERDAY's mean Net GEX sign:")
    for label in ['Positive GEX', 'Negative GEX']:
        print_row(f"    {label}", stats_row(by_prior_sign.get(label, [])))

    print(
        "\nCAVEATS:\n"
        "- Includes every gex_strike_window snapshot with an HMM label, regardless of whether it came\n"
        "  from a historical sync or a manual 'Fetch Live Data' click - these are not distinguishable\n"
        "  in the current schema (both stored as source='gex'); not excluded per user instruction.\n"
        "- HMM labels reflect the current (2026-07-24) model applied retrospectively to all historical\n"
        "  snapshots - hindsight, not what would have been visible live on earlier dates.\n"
        "- 'Modal regime' can be dominated by whichever regime the model favors most often in this\n"
        "  dataset; a near-single-regime day distribution would limit this metric's discriminating power.\n"
        "- Correlational only - does not establish causation."
    )

    conn.close()


if __name__ == '__main__':
    main()
