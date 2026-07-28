"""
Validate the synthetic 60-min breakout detector against ORB-60's real
recorded trade dates/directions/times, before trusting it for the wider
config backtest.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot_analysis_common as common
import orb_backtest_engine as engine

DIRECTION_BY_TYPE = {'shortputspread': 'put', 'shortcallspread': 'call'}


def main():
    conn = common.get_connection()
    cur = conn.cursor()

    bot_dir = common.BOTS_ROOT / 'ORB-60'
    trades = common.load_positions(common.find_position_log(bot_dir))

    matches = 0
    direction_mismatches = 0
    no_detection = 0
    print(f"{'Date':<12} {'RealDir':<6} {'RealTime':<8} {'SynthDir':<8} {'SynthTime':<9} {'DeltaMin':>8} {'Result'}")
    for t in trades:
        real_dir = DIRECTION_BY_TYPE.get(t['type'])
        bars = engine.get_day_bars(cur, t['ndate'])
        event = engine.detect_orb_breakout(bars, 60)
        if not event:
            no_detection += 1
            print(f"{t['date'].isoformat():<12} {real_dir:<6} {t['entry_time'].strftime('%H:%M'):<8} "
                  f"{'NONE':<8} {'-':<9} {'-':>8} NO SYNTHETIC BREAKOUT DETECTED")
            continue
        real_ntime = common.time_to_ntime(t['entry_time'])
        delta_min = (event['breakout_ntime'] // 100 * 60 + event['breakout_ntime'] % 100) - \
                    (real_ntime // 100 * 60 + real_ntime % 100)
        ok = event['direction'] == real_dir
        if ok:
            matches += 1
        else:
            direction_mismatches += 1
        print(f"{t['date'].isoformat():<12} {real_dir:<6} {t['entry_time'].strftime('%H:%M'):<8} "
              f"{event['direction']:<8} {event['breakout_ntime']:<9} {delta_min:>8} "
              f"{'MATCH' if ok else 'DIRECTION MISMATCH'}")

    total = len(trades)
    print(f"\nTotal real ORB-60 trades: {total}")
    print(f"Synthetic detector direction matches: {matches}/{total} ({matches/total*100:.0f}%)")
    print(f"Direction mismatches: {direction_mismatches}")
    print(f"No synthetic breakout detected at all: {no_detection}")

    conn.close()


if __name__ == '__main__':
    main()
