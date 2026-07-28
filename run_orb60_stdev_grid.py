"""
Standard-deviation-based strike placement grid: strike distance = k * expected
move (Black-Scholes expected move to close, using that day's reference IV),
instead of a fixed point distance. Scales with both SPX's price level and
that day's actual volatility.

Grid: strike config (orb_boundary + stdev multiples 0.4/0.6/0.8/1.0)
x width ($5/$10) x exit rule (9 variants, corrected stop-loss semantics)
= 90 configs, run across every detected 60-min breakout day.

Output: bots/ORB-60/orb60_stdev_grid_report.txt (tee'd) and
bots/ORB-60/orb60_stdev_grid_results.csv (one row per config x event).
"""

import csv
import sys
from datetime import datetime
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot_analysis_common as common
import orb_backtest_engine as engine
import options_pricing as op

REPORT_PATH = common.BOTS_ROOT / 'ORB-60' / 'orb60_stdev_grid_report.txt'
RESULTS_CSV_PATH = common.BOTS_ROOT / 'ORB-60' / 'orb60_stdev_grid_results.csv'

WIDTHS = [5, 10]
STDEV_MULTIPLES = [0.4, 0.6, 0.8, 1.0]
EXIT_RULES = [
    {'name': 'PT50_noStop', 'profit_target': 50, 'stop_multiple': None},
    {'name': 'PT50_stop130', 'profit_target': 50, 'stop_multiple': 1.30},
    {'name': 'PT50_stop150', 'profit_target': 50, 'stop_multiple': 1.50},
    {'name': 'PT75_noStop', 'profit_target': 75, 'stop_multiple': None},
    {'name': 'PT75_stop130', 'profit_target': 75, 'stop_multiple': 1.30},
    {'name': 'PT75_stop150', 'profit_target': 75, 'stop_multiple': 1.50},
    {'name': 'EOD_noStop', 'profit_target': None, 'stop_multiple': None},
    {'name': 'EOD_stop130', 'profit_target': None, 'stop_multiple': 1.30},
    {'name': 'EOD_stop150', 'profit_target': None, 'stop_multiple': 1.50},
]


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
    print(f"Clean 60-min breakout events detected: {len(events)} of {len(all_days)} trading days\n")

    strike_configs = [('orb_boundary', None)] + [('stdev_distance', k) for k in STDEV_MULTIPLES]

    all_rows = []
    expected_move_samples = []
    for event in events:
        ndate = event['ndate']
        entry_time = engine._ntime_to_datetime(ndate, event['breakout_ntime'])
        vix_entry_row = common.get_vix_at(cur, ndate, entry_time)
        if not vix_entry_row:
            continue
        vix_entry = vix_entry_row[1]

        # Reference IV/expected-move depend only on (ndate, entry_time), not
        # on width or strike choice - compute once per event.
        reference_iv, _ = engine.get_reference_iv(cur, ndate, entry_time)
        if reference_iv is None:
            continue
        T_entry = op.time_to_expiry_years(entry_time)
        move_1sigma = engine.expected_move(event['breakout_price'], reference_iv, T_entry)
        expected_move_samples.append(move_1sigma)

        for strike_mode, stdev_multiple in strike_configs:
            for width in WIDTHS:
                k_short, k_long, option_type = engine.strikes_for_breakout(
                    event, width, strike_mode=strike_mode, stdev_multiple=stdev_multiple,
                    sigma=reference_iv, T_years=T_entry
                )
                legs = engine.legs_for_spread(k_short, k_long, option_type)
                entry_credit = op.structure_price(event['breakout_price'], T_entry, reference_iv, legs)
                if entry_credit <= 0 or entry_credit >= width:
                    continue

                strike_label = strike_mode if strike_mode == 'orb_boundary' else f"stdev_{stdev_multiple}"

                for rule in EXIT_RULES:
                    exit_ntime, exit_price, exit_reason = engine.simulate_exit(
                        cur, ndate, entry_time, reference_iv, vix_entry, legs, entry_credit, rule,
                        direction=option_type, intrabar=True
                    )
                    if exit_price is None:
                        continue
                    pnl = (entry_credit - exit_price) * 100

                    all_rows.append({
                        'ndate': ndate, 'strike_config': strike_label, 'width': width,
                        'exit_rule': rule['name'], 'direction': option_type,
                        'distance_pts': round(abs(k_short - event['breakout_price']), 1),
                        'entry_credit': round(entry_credit, 3), 'exit_price': round(exit_price, 3),
                        'exit_reason': exit_reason, 'pnl': round(pnl, 2),
                    })

    print(f"Median 1-sigma expected move (60-min breakout entries, to close): "
          f"{median(expected_move_samples):.1f} pts\n" if expected_move_samples else "")
    print(f"Total (config x event) rows produced: {len(all_rows)}\n")
    with open(RESULTS_CSV_PATH, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"Full results CSV written to: {RESULTS_CSV_PATH.resolve()}\n")

    by_config = {}
    for row in all_rows:
        key = (row['strike_config'], row['width'], row['exit_rule'])
        by_config.setdefault(key, []).append(row['pnl'])

    summary = []
    for (strike_config, width, exit_rule), pnls in by_config.items():
        wins = sum(1 for p in pnls if p > 0)
        summary.append({
            'strike_config': strike_config, 'width': width, 'exit_rule': exit_rule, 'n': len(pnls),
            'median': median(pnls), 'mean': mean(pnls), 'total': sum(pnls),
            'win_rate': wins / len(pnls) * 100, 'worst': min(pnls),
            'pct_loss_gt_200': sum(1 for p in pnls if p < -200) / len(pnls) * 100,
        })

    def print_table(title, sort_key, reverse):
        print('\n' + '=' * 130)
        print(title)
        print('=' * 130)
        print(f"{'StrikeCfg':<12} {'Width':>5} {'ExitRule':<14} {'N':>4} {'Median':>8} {'Mean':>8} "
              f"{'Total':>9} {'WinRate':>8} {'Worst':>8} {'%Loss>200':>10}")
        summary.sort(key=sort_key, reverse=reverse)
        for r in summary[:20]:
            print(f"{r['strike_config']:<12} {r['width']:>5} {r['exit_rule']:<14} {r['n']:>4} "
                  f"{r['median']:>8.2f} {r['mean']:>8.2f} {r['total']:>9.2f} {r['win_rate']:>7.1f}% "
                  f"{r['worst']:>8.2f} {r['pct_loss_gt_200']:>9.1f}%")

    print_table('Sorted by TOTAL P&L - top 20', lambda r: r['total'], True)
    print_table('Sorted by WORST TRADE (tail-risk safest first) - top 20', lambda r: r['worst'], True)

    print(
        "\nCAVEAT: Black-Scholes/VIX-scaled model, calibrated median entry-IV/VIX bias ~1.0, "
        "~18% median exit-price error, verified stop-loss convention (loss = X% of credit). "
        "stdev_X means the short strike is X standard deviations (expected move to close) from "
        "the breakout price - this distance varies day to day with that day's own volatility, "
        "unlike a fixed point distance. Use TOTAL and WORST together with median/win-rate."
    )

    conn.close()


if __name__ == '__main__':
    main()
