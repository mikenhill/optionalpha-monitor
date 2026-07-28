"""
Calibrate the Black-Scholes + VIX-scaled-IV approximation model against every
real, closed trade across all bot folders in bots/.

For each trade with a parseable multi-leg structure and a usable entry/exit
SPX price + VIX reading, this script:

  1. Backs out the entry implied volatility (a single flat IV shared across
     all legs) that reproduces the trade's actual recorded openPrice, given
     the SPX price at entry and time-to-expiry (0DTE).
  2. Computes the "0DTE IV vs VIX" bias factor: entry_iv / (VIX_entry / 100).
     This tells us how far off a naive "IV = VIX/100" assumption is for these
     specific ~10:00-14:00 ET 0DTE entries.
  3. Reprices the SAME structure at the trade's actual close time, using
     sigma(t) = entry_iv * VIX(t)/VIX(entry) - i.e. the exact assumption the
     TP/SL/no-stop counterfactual simulations will depend on - and compares
     the model's predicted closePrice to the REAL recorded closePrice.

Output: bots/OPTIONS_MODEL_CALIBRATION_REPORT.txt (full detail, tee'd to
console) plus a summary printed at the end.

This is a validation exercise. It does not change any bot's live behavior.
"""

import sys
from datetime import datetime
from pathlib import Path
from statistics import mean, median, stdev

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot_analysis_common as common
import options_pricing as op

REPORT_PATH = common.BOTS_ROOT / 'OPTIONS_MODEL_CALIBRATION_REPORT.txt'


def main():
    real_stdout = sys.stdout
    tee = common.Tee(real_stdout)
    sys.stdout = tee
    try:
        _run()
    finally:
        sys.stdout = real_stdout
        common.write_report_file(REPORT_PATH, tee.getvalue())
        print(f"Full calibration report also written to: {REPORT_PATH.resolve()}")


def _run():
    print(f"Report generated: {datetime.now().isoformat(timespec='seconds')}")
    conn = common.get_connection()
    cur = conn.cursor()

    bot_dirs = common.discover_all_bot_dirs()
    print(f"Bot folders discovered: {[d.name for d in bot_dirs]}\n")

    results = []
    skipped = {'no_legs': 0, 'no_open_price': 0, 'no_spx_entry': 0, 'no_vix_entry': 0,
               'iv_inversion_failed': 0, 'no_spx_exit': 0, 'no_vix_exit': 0, 'no_close_time': 0,
               'no_close_price': 0}

    for bot_dir in bot_dirs:
        position_log = common.find_position_log(bot_dir)
        trades = common.load_positions(position_log)
        for t in trades:
            legs = t.get('legs') or []
            if len(legs) < 2:
                skipped['no_legs'] += 1
                continue
            if t.get('openPrice') is None:
                skipped['no_open_price'] += 1
                continue

            spx_entry = common.get_spx_price_at(cur, t['ndate'], t['entry_time'])
            if not spx_entry:
                skipped['no_spx_entry'] += 1
                continue
            vix_entry = common.get_vix_at(cur, t['ndate'], t['entry_time'])
            if not vix_entry:
                skipped['no_vix_entry'] += 1
                continue

            S_entry = spx_entry[1]
            VIX_entry = vix_entry[1]
            T_entry = op.time_to_expiry_years(t['entry_time'])

            entry_iv = op.implied_vol_for_structure(t['openPrice'], S_entry, T_entry, legs)
            if entry_iv is None:
                skipped['iv_inversion_failed'] += 1
                continue

            bias = entry_iv / (VIX_entry / 100.0)

            record = {
                'bot': bot_dir.name,
                'date': t['date'].isoformat(),
                'entry_time': t['entry_time'],
                'openPrice': t['openPrice'],
                'S_entry': S_entry,
                'VIX_entry': VIX_entry,
                'entry_iv': entry_iv,
                'bias': bias,
                'exit_error': None,
                'exit_pct_error': None,
            }

            close_time = t.get('close_time')
            if close_time is None:
                skipped['no_close_time'] += 1
                results.append(record)
                continue
            if t.get('closePrice') is None:
                skipped['no_close_price'] += 1
                results.append(record)
                continue

            spx_exit = common.get_spx_price_at(cur, t['ndate'], close_time)
            if not spx_exit:
                skipped['no_spx_exit'] += 1
                results.append(record)
                continue
            vix_exit = common.get_vix_at(cur, t['ndate'], close_time)
            if not vix_exit:
                skipped['no_vix_exit'] += 1
                results.append(record)
                continue

            S_exit = spx_exit[1]
            VIX_exit = vix_exit[1]
            T_exit = op.time_to_expiry_years(close_time)
            sigma_exit = entry_iv * (VIX_exit / VIX_entry)
            predicted_close = op.structure_price(S_exit, T_exit, sigma_exit, legs)
            actual_close = t['closePrice']

            record['S_exit'] = S_exit
            record['VIX_exit'] = VIX_exit
            record['predicted_close'] = predicted_close
            record['actual_close'] = actual_close
            record['exit_error'] = predicted_close - actual_close
            record['exit_pct_error'] = (
                (predicted_close - actual_close) / actual_close * 100 if actual_close else None
            )
            results.append(record)

    print(f"Trades with a usable entry-IV calibration: {len(results)}")
    print(f"Skipped (reason -> count): {skipped}\n")

    print('=' * 110)
    print('Per-trade calibration detail')
    print('=' * 110)
    header = (f"{'Bot':<22} {'Date':<12} {'Time':<8} {'OpenPx':>7} {'EntryIV':>8} {'VIX_e':>6} "
              f"{'Bias':>6} {'PredClose':>10} {'ActClose':>9} {'Err':>8} {'Err%':>8}")
    print(header)
    for r in results:
        pred_str = f"{r['predicted_close']:.2f}" if 'predicted_close' in r else 'N/A'
        act_str = f"{r['actual_close']:.2f}" if 'actual_close' in r else 'N/A'
        err_str = f"{r['exit_error']:+.2f}" if r['exit_error'] is not None else 'N/A'
        pct_str = f"{r['exit_pct_error']:+.1f}%" if r['exit_pct_error'] is not None else 'N/A'
        print(f"{r['bot']:<22} {r['date']:<12} {r['entry_time'].strftime('%H:%M:%S'):<8} "
              f"{r['openPrice']:>7.2f} {r['entry_iv']:>8.3f} {r['VIX_entry']:>6.2f} "
              f"{r['bias']:>6.2f} {pred_str:>10} {act_str:>9} {err_str:>8} {pct_str:>8}")

    biases = [r['bias'] for r in results]
    print('\n' + '=' * 110)
    print('Entry IV vs VIX bias factor (entry_iv / (VIX/100))')
    print('=' * 110)
    if biases:
        print(f"n={len(biases)}  mean={mean(biases):.3f}  median={median(biases):.3f}"
              + (f"  stdev={stdev(biases):.3f}" if len(biases) > 1 else ""))
        print(f"min={min(biases):.3f}  max={max(biases):.3f}")
    else:
        print("No usable entry-IV observations.")

    exit_errors = [r['exit_error'] for r in results if r['exit_error'] is not None]
    exit_pct_errors = [r['exit_pct_error'] for r in results if r['exit_pct_error'] is not None]
    abs_errors = [abs(e) for e in exit_errors]
    abs_pct_errors = [abs(e) for e in exit_pct_errors]

    print('\n' + '=' * 110)
    print('Exit-price prediction error (model vs actual recorded closePrice)')
    print('=' * 110)
    if exit_errors:
        print(f"n={len(exit_errors)}")
        print(f"Mean error: {mean(exit_errors):+.3f}  Mean absolute error: {mean(abs_errors):.3f}")
        print(f"Median absolute error: {median(abs_errors):.3f}")
        if abs_pct_errors:
            print(f"Mean absolute %% error: {mean(abs_pct_errors):.1f}%  Median absolute %% error: {median(abs_pct_errors):.1f}%")
    else:
        print("No usable exit-price comparisons (see skip reasons above).")

    print('\n' + '=' * 110)
    print('Breakdown by bot')
    print('=' * 110)
    by_bot = {}
    for r in results:
        by_bot.setdefault(r['bot'], []).append(r)
    for bot_name, recs in sorted(by_bot.items()):
        b = [r['bias'] for r in recs]
        e = [abs(r['exit_error']) for r in recs if r['exit_error'] is not None]
        bias_str = f"bias mean={mean(b):.2f}" if b else "bias: n/a"
        err_str = f"exit MAE={mean(e):.2f}" if e else "exit MAE: n/a"
        print(f"{bot_name:<22} n={len(recs):>3}  {bias_str}  {err_str}")

    print(
        "\nINTERPRETATION NOTE: 'bias' > 1 means 0DTE options were pricing with a HIGHER effective "
        "IV than same-moment VIX; < 1 means lower. If bias is roughly stable across bots/dates, it can "
        "be applied as a correction factor when pricing purely synthetic (no real trade) days. If bias "
        "varies widely, VIX-scaled repricing is a weaker assumption and any synthetic TP/SL/no-stop "
        "result must be presented with this uncertainty explicitly stated."
    )

    conn.close()


if __name__ == '__main__':
    main()
