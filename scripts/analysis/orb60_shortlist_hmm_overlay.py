"""
Final step: for the 4 shortlisted ORB-60 configs, join each synthetic
breakout event's outcome to the HMM regime, direct Net GEX (sign/percentile),
and VIX at entry - same overlay approach used for the live ORB-60/Bocca
reports - to derive "when to run" rules per config.

Output: bots/ORB-60/orb60_shortlist_hmm_overlay_report.txt (tee'd)
"""

import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot_analysis_common as common
import orb_backtest_engine as engine
import options_pricing as op

REPORT_PATH = common.BOTS_ROOT / 'ORB-60' / 'orb60_shortlist_hmm_overlay_report.txt'

SHORTLIST = [
    {'label': 'Conservative', 'strike_mode': 'orb_boundary', 'width': 5,
     'exit_rule': {'profit_target': 75, 'stop_multiple': 1.50}},
    {'label': 'Balanced', 'strike_mode': 'fixed_distance', 'fixed_distance': 40, 'width': 5,
     'exit_rule': {'profit_target': None, 'stop_multiple': None}},
    {'label': 'Growth', 'strike_mode': 'fixed_distance', 'fixed_distance': 25, 'width': 5,
     'exit_rule': {'profit_target': 75, 'stop_multiple': None}},
    {'label': 'Aggressive', 'strike_mode': 'fixed_distance', 'fixed_distance': 15, 'width': 10,
     'exit_rule': {'profit_target': None, 'stop_multiple': None}},
]


def full_metrics(pnls):
    if not pnls:
        return None
    return {
        'n': len(pnls), 'median': median(pnls), 'mean': mean(pnls), 'total': sum(pnls),
        'win_rate': sum(1 for p in pnls if p > 0) / len(pnls) * 100, 'worst': min(pnls),
        'pct_loss_gt_200': sum(1 for p in pnls if p < -200) / len(pnls) * 100,
    }


def print_metrics_row(label, m):
    if m is None:
        print(f"{label:<28} NO DATA")
        return
    print(f"{label:<28} n={m['n']:>4}  median={m['median']:>8.2f}  mean={m['mean']:>8.2f}  "
          f"total={m['total']:>9.2f}  winrate={m['win_rate']:>5.1f}%  worst={m['worst']:>8.2f}  "
          f"%loss>200={m['pct_loss_gt_200']:>5.1f}%")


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


def _run():
    print(f"Report generated: {datetime.now().isoformat(timespec='seconds')}")
    conn = common.get_connection()
    cur = conn.cursor()

    all_days = engine.get_all_spx_days(cur)
    events = []
    for ndate in all_days:
        bars = engine.get_day_bars(cur, ndate)
        event = engine.detect_orb_breakout(bars, 60)
        if event:
            event['ndate'] = ndate
            events.append(event)
    print(f"Clean 60-min breakout events: {len(events)} of {len(all_days)} trading days\n")

    for config in SHORTLIST:
        print('=' * 130)
        print(f"CONFIG: {config['label']}  "
              f"(strike={config['strike_mode']}"
              + (f" {config.get('fixed_distance')}pt" if config['strike_mode'] == 'fixed_distance' else "")
              + f", width=${config['width']}, exit_rule={config['exit_rule']})")
        print('=' * 130)

        rows = []
        for event in events:
            ndate = event['ndate']
            entry_time = engine._ntime_to_datetime(ndate, event['breakout_ntime'])
            vix_entry_row = common.get_vix_at(cur, ndate, entry_time)
            if not vix_entry_row:
                continue
            vix_entry = vix_entry_row[1]

            reference_iv, _ = engine.get_reference_iv(cur, ndate, entry_time)
            if reference_iv is None:
                continue
            T_entry = op.time_to_expiry_years(entry_time)

            k_short, k_long, option_type = engine.strikes_for_breakout(
                event, config['width'], strike_mode=config['strike_mode'],
                fixed_distance=config.get('fixed_distance')
            )
            legs = engine.legs_for_spread(k_short, k_long, option_type)
            entry_credit = op.structure_price(event['breakout_price'], T_entry, reference_iv, legs)
            if entry_credit <= 0 or entry_credit >= config['width']:
                continue

            _, exit_price, _ = engine.simulate_exit(
                cur, ndate, entry_time, reference_iv, vix_entry, legs, entry_credit,
                config['exit_rule'], direction=option_type, intrabar=True
            )
            if exit_price is None:
                continue
            pnl = (entry_credit - exit_price) * 100

            hmm = common.get_hmm_at_entry(cur, ndate, entry_time)
            pct = common.get_percentile_at_entry(cur, ndate, hmm[0] if hmm else common.time_to_ntime(entry_time))
            net_gex_sign = 'Positive GEX' if (pct and pct[0] is not None and pct[0] > 0) else (
                'Negative GEX' if pct else 'UNKNOWN')

            vix_bucket = (
                '<15' if vix_entry < 15 else '15-18' if vix_entry < 18 else
                '18-22' if vix_entry < 22 else '>=22'
            )

            rows.append({
                'pnl': pnl, 'hmm_label': hmm[2] if hmm else 'UNKNOWN',
                'net_gex_sign': net_gex_sign, 'net_gex_pct': pct[1] if pct else None,
                'vix_bucket': vix_bucket,
            })

        print_metrics_row('Overall', full_metrics([r['pnl'] for r in rows]))

        print("\nBy HMM regime:")
        by_hmm = defaultdict(list)
        for r in rows:
            by_hmm[r['hmm_label']].append(r['pnl'])
        for label in sorted(by_hmm.keys()):
            print_metrics_row(f"  {label}", full_metrics(by_hmm[label]))

        print("\nBy direct Net GEX sign:")
        by_gex = defaultdict(list)
        for r in rows:
            by_gex[r['net_gex_sign']].append(r['pnl'])
        for label in ['Positive GEX', 'Negative GEX', 'UNKNOWN']:
            if label in by_gex:
                print_metrics_row(f"  {label}", full_metrics(by_gex[label]))

        print("\nBy Net GEX percentile bucket:")
        by_bucket = defaultdict(list)
        for r in rows:
            p = r['net_gex_pct']
            bucket = ('0-25' if p is not None and p < 25 else '25-50' if p is not None and p < 50 else
                      '50-75' if p is not None and p < 75 else '75-100' if p is not None else 'UNKNOWN')
            by_bucket[bucket].append(r['pnl'])
        for label in ['0-25', '25-50', '50-75', '75-100', 'UNKNOWN']:
            if label in by_bucket:
                print_metrics_row(f"  {label}", full_metrics(by_bucket[label]))

        print("\nBy VIX bucket at entry:")
        by_vix = defaultdict(list)
        for r in rows:
            by_vix[r['vix_bucket']].append(r['pnl'])
        for label in ['<15', '15-18', '18-22', '>=22']:
            if label in by_vix:
                print_metrics_row(f"  {label}", full_metrics(by_vix[label]))

        print()

    print(
        "CAVEAT: Black-Scholes/VIX-scaled model, ~18% median exit-price error observed in calibration. "
        "HMM labels reflect the current (2026-07-24) model version applied retrospectively to all "
        "historical snapshots - a hindsight application, not what a live bot would have seen in real "
        "time on earlier dates before that model existed. Use these regime breakdowns as directional "
        "permission filters, not precise forecasts."
    )

    conn.close()


if __name__ == '__main__':
    main()
