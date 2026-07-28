"""
Run the 60-minute ORB config grid (2 widths x 9 exit rules = 18 configs)
across every detected historical breakout day in spx_ohlc_5min, using the
calibrated Black-Scholes/VIX pricing model.

Output: bots/ORB-60/orb60_config_grid_report.txt (tee'd), plus
bots/ORB-60/orb60_config_grid_results.csv (one row per config x event).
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

REPORT_PATH = common.BOTS_ROOT / 'ORB-60' / 'orb60_config_grid_report.txt'
RESULTS_CSV_PATH = common.BOTS_ROOT / 'ORB-60' / 'orb60_config_grid_results.csv'

WIDTHS = [5, 10]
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
    print(f"SPX trading days available: {len(all_days)} ({all_days[0]} - {all_days[-1]})")

    events = []
    for ndate in all_days:
        bars = engine.get_day_bars(cur, ndate)
        event = engine.detect_orb_breakout(bars, 60)
        if event:
            event['ndate'] = ndate
            events.append(event)
    print(f"Clean 60-min breakout events detected: {len(events)} "
          f"({len(events)/len(all_days)*100:.0f}% of trading days)\n")

    all_rows = []
    skipped_no_iv = 0
    skipped_no_vix_entry = 0

    for event in events:
        ndate = event['ndate']
        entry_time = engine._ntime_to_datetime(ndate, event['breakout_ntime'])
        vix_entry_row = common.get_vix_at(cur, ndate, entry_time)
        if not vix_entry_row:
            skipped_no_vix_entry += 1
            continue
        vix_entry = vix_entry_row[1]

        for width in WIDTHS:
            k_short, k_long, option_type = engine.strikes_for_breakout(event, width)
            legs = engine.legs_for_spread(k_short, k_long, option_type)

            T_entry = op.time_to_expiry_years(entry_time)
            entry_iv, iv_source = engine.get_reference_iv(cur, ndate, entry_time)
            if entry_iv is None:
                skipped_no_iv += 1
                continue
            entry_credit = op.structure_price(event['breakout_price'], T_entry, entry_iv, legs)
            if entry_credit <= 0:
                continue  # degenerate/no credit structure, skip

            hmm = common.get_hmm_at_entry(cur, ndate, entry_time)
            gex_snap = common.get_snapshot_at_entry(cur, ndate, entry_time)
            pct = common.get_percentile_at_entry(cur, ndate, hmm[0] if hmm else common.time_to_ntime(entry_time))

            for rule in EXIT_RULES:
                exit_ntime, exit_price, exit_reason = engine.simulate_exit(
                    cur, ndate, entry_time, entry_iv, vix_entry, legs, entry_credit, rule
                )
                if exit_price is None:
                    continue
                pnl = (entry_credit - exit_price) * 100  # $100 multiplier, 1 contract

                all_rows.append({
                    'ndate': ndate,
                    'direction': option_type,
                    'width': width,
                    'exit_rule': rule['name'],
                    'entry_time': entry_time.strftime('%H:%M'),
                    'entry_credit': round(entry_credit, 3),
                    'exit_price': round(exit_price, 3),
                    'exit_reason': exit_reason,
                    'pnl': round(pnl, 2),
                    'hmm_label': hmm[2] if hmm else None,
                    'net_gex_pct': pct[1] if pct else None,
                    'vix_entry': vix_entry,
                    'iv_source': iv_source,
                })

    print(f"Skipped (no VIX at entry): {skipped_no_vix_entry}")
    print(f"Skipped (no invertible entry IV): {skipped_no_iv}")
    print(f"Total (config x event) rows produced: {len(all_rows)}\n")

    with open(RESULTS_CSV_PATH, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"Full results CSV written to: {RESULTS_CSV_PATH.resolve()}\n")

    print('=' * 120)
    print('Ranked summary by config (width x exit rule) - full metrics, sorted by median PnL')
    print('=' * 120)

    by_config = {}
    for row in all_rows:
        key = (row['width'], row['exit_rule'])
        by_config.setdefault(key, []).append(row)

    summary_rows = []
    for (width, rule_name), rows in by_config.items():
        pnls = [r['pnl'] for r in rows]
        wins = sum(1 for p in pnls if p > 0)
        summary_rows.append({
            'width': width, 'exit_rule': rule_name, 'n': len(pnls),
            'median_pnl': median(pnls), 'mean_pnl': mean(pnls),
            'total_pnl': sum(pnls), 'win_rate': wins / len(pnls) * 100,
            'worst': min(pnls), 'pct_loss_gt_200': sum(1 for p in pnls if p < -200) / len(pnls) * 100,
        })

    print(f"{'Width':>5} {'ExitRule':<14} {'N':>5} {'MedianPnL':>10} {'MeanPnL':>10} {'TotalPnL':>10} "
          f"{'WinRate':>8} {'Worst':>9} {'%Loss>200':>10}")
    summary_rows.sort(key=lambda r: r['median_pnl'], reverse=True)
    for r in summary_rows:
        print(f"{r['width']:>5} {r['exit_rule']:<14} {r['n']:>5} {r['median_pnl']:>10.2f} "
              f"{r['mean_pnl']:>10.2f} {r['total_pnl']:>10.2f} {r['win_rate']:>7.1f}% "
              f"{r['worst']:>9.2f} {r['pct_loss_gt_200']:>9.1f}%")

    print(
        "\nCAVEAT: pricing uses the calibrated Black-Scholes/VIX-scaled model "
        "(median entry-IV/VIX bias ~1.0, but ~18% median exit-price error observed "
        "in validation). Treat 'better' only when the median-PnL gap between configs "
        "clearly exceeds this noise level. Use this ranking to narrow candidates, not "
        "as exact dollar forecasts."
    )

    conn.close()


if __name__ == '__main__':
    main()
