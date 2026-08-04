"""
Investigation pass, per user request:
  1. Validate an EXACT replica of ORB-60's real exit rule (40% profit OR
     130% stop OR $50 profit, whichever first) against the 24 real trade
     dates, to properly test the model (the earlier $50-only comparison was
     not a fair replica).
  2. Compare close-only vs intrabar (high/low) stop-loss checking, to see
     how much that assumption matters.
  3. Compare the current 'orb_boundary' strike placement (short strike at
     the OPPOSITE side of the whole ORB range) against a 'fixed_distance'
     placement (short strike a fixed number of points from the breakout
     price, independent of ORB width) across the full historical sample,
     reporting median/mean/total/win-rate/worst-trade together (not median
     alone), since exit-strategy tail risk must not be hidden.
"""

import sys
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot_analysis_common as common
import orb_backtest_engine as engine
import options_pricing as op

EXACT_MATCH_RULE = {'pct_profit_target': 0.40, 'profit_target': 50, 'stop_multiple': 1.30}
FIXED_DISTANCES = [15, 25, 40]
WIDTH = 10


def full_metrics(pnls):
    if not pnls:
        return None
    losses = [p for p in pnls if p < 0]
    return {
        'n': len(pnls),
        'median': median(pnls),
        'mean': mean(pnls),
        'total': sum(pnls),
        'win_rate': sum(1 for p in pnls if p > 0) / len(pnls) * 100,
        'worst': min(pnls),
        'pct_loss_gt_200': sum(1 for p in pnls if p < -200) / len(pnls) * 100,
    }


def print_metrics(label, m):
    if m is None:
        print(f"{label:<40} NO DATA")
        return
    print(f"{label:<40} n={m['n']:>4}  median={m['median']:>8.2f}  mean={m['mean']:>8.2f}  "
          f"total={m['total']:>9.2f}  winrate={m['win_rate']:>5.1f}%  worst={m['worst']:>8.2f}  "
          f"%loss>$200={m['pct_loss_gt_200']:>5.1f}%")


def main():
    conn = common.get_connection()
    cur = conn.cursor()

    real_trades = common.load_positions(common.find_position_log(Path('bots/ORB-60')))
    real_dates_pnl = {t['ndate']: t['pnl'] for t in real_trades}
    print(f"Real ORB-60: n={len(real_trades)}  total={sum(real_dates_pnl.values()):.0f}\n")

    print('=' * 100)
    print("STEP 1: Exact-match exit rule (40% profit OR $50 profit OR 130% stop) vs real, same 24 dates")
    print('=' * 100)
    for intrabar in [False, True]:
        pnls = []
        for ndate in real_dates_pnl:
            bars = engine.get_day_bars(cur, ndate)
            event = engine.detect_orb_breakout(bars, 60)
            if not event:
                continue
            event['ndate'] = ndate
            entry_time = engine._ntime_to_datetime(ndate, event['breakout_ntime'])
            vix_entry_row = common.get_vix_at(cur, ndate, entry_time)
            if not vix_entry_row:
                continue
            vix_entry = vix_entry_row[1]
            k_short, k_long, opt_type = engine.strikes_for_breakout(event, WIDTH)
            legs = engine.legs_for_spread(k_short, k_long, opt_type)
            entry_iv, _ = engine.get_reference_iv(cur, ndate, entry_time)
            if entry_iv is None:
                continue
            T_entry = op.time_to_expiry_years(entry_time)
            entry_credit = op.structure_price(event['breakout_price'], T_entry, entry_iv, legs)
            if entry_credit <= 0:
                continue
            _, exit_price, _ = engine.simulate_exit(
                cur, ndate, entry_time, entry_iv, vix_entry, legs, entry_credit,
                EXACT_MATCH_RULE, direction=opt_type, intrabar=intrabar
            )
            if exit_price is None:
                continue
            pnls.append((entry_credit - exit_price) * 100)
        label = f"Exact-match, {'intrabar' if intrabar else 'close-only'} stop check"
        print_metrics(label, full_metrics(pnls))
    print(f"{'Real ORB-60 actual':<40} n={len(real_trades):>4}  total={sum(real_dates_pnl.values()):>9.2f}\n")

    print('=' * 100)
    print("STEP 2: Strike placement comparison, full historical sample, exact-match exit rule, width=$10")
    print('=' * 100)
    all_days = engine.get_all_spx_days(cur)
    events = []
    for ndate in all_days:
        bars = engine.get_day_bars(cur, ndate)
        event = engine.detect_orb_breakout(bars, 60)
        if event:
            event['ndate'] = ndate
            events.append(event)

    configs = [('orb_boundary', None)] + [('fixed_distance', d) for d in FIXED_DISTANCES]
    for strike_mode, fixed_distance in configs:
        pnls = []
        credits = []
        for event in events:
            ndate = event['ndate']
            entry_time = engine._ntime_to_datetime(ndate, event['breakout_ntime'])
            vix_entry_row = common.get_vix_at(cur, ndate, entry_time)
            if not vix_entry_row:
                continue
            vix_entry = vix_entry_row[1]
            k_short, k_long, opt_type = engine.strikes_for_breakout(
                event, WIDTH, strike_mode=strike_mode, fixed_distance=fixed_distance
            )
            legs = engine.legs_for_spread(k_short, k_long, opt_type)
            entry_iv, _ = engine.get_reference_iv(cur, ndate, entry_time)
            if entry_iv is None:
                continue
            T_entry = op.time_to_expiry_years(entry_time)
            entry_credit = op.structure_price(event['breakout_price'], T_entry, entry_iv, legs)
            if entry_credit <= 0 or entry_credit >= WIDTH:
                continue
            credits.append(entry_credit)
            _, exit_price, _ = engine.simulate_exit(
                cur, ndate, entry_time, entry_iv, vix_entry, legs, entry_credit,
                EXACT_MATCH_RULE, direction=opt_type, intrabar=True
            )
            if exit_price is None:
                continue
            pnls.append((entry_credit - exit_price) * 100)
        label = f"{strike_mode}" + (f" ({fixed_distance}pt)" if fixed_distance else "")
        avg_credit = mean(credits) * 100 if credits else 0
        print(f"avg entry credit: ${avg_credit:.0f}  ", end='')
        print_metrics(label, full_metrics(pnls))

    print(
        "\nCAVEAT: same Black-Scholes/VIX-scaled model as before (median entry-IV/VIX bias ~1.0, "
        "~18% median exit-price error). Tail-risk metrics (worst trade, %loss>$200) are shown "
        "specifically because median/win-rate alone would hide exactly the risk a stop-loss or "
        "tighter strike is meant to manage."
    )

    conn.close()


if __name__ == '__main__':
    main()
