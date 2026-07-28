"""
Synthetic ORB breakout detector + config backtest engine, built on top of
options_pricing.py's Black-Scholes approximation.

Scope of this first pass: 60-minute opening range only. Duration is a
parameter so 15/30-min can be added later without rewriting this module.

Entry logic mirrors the live bots' documented criteria:
  - Bullish breakout (-> short PUT spread): SPX's running high since the ORB
    ended first exceeds the ORB high, AND the running low has NOT yet broken
    the ORB low, at the same 5-min bar. Entry at that bar's close.
  - Bearish breakout (-> short CALL spread): mirror image.
  - If both sides break in the same bar, no trade (ambiguous breakout).
  - At most one entry per day (the first qualifying bar).

Strike selection (this pass): $0.01 beyond the ORB boundary (matches current
live bot style), width is a parameter ($5 or $10 in this pass).

Entry pricing: uses the REAL calibrated entry IV from any live trade in the
60-min bot family (ORB-60, ORB-60-Alexis-10 Wide, ORB-60.5-Kirk, ORB-60 Gap)
on the same date if one exists (grounds the estimate in a real fill that
day); otherwise falls back to VIX_entry/100 (median calibrated bias was
0.998, i.e. ~1:1).

Exit-path simulation: prices the structure at every subsequent 5-min SPX bar
through 16:00 using sigma(t) = entry_iv * VIX(t)/VIX(entry), then applies the
requested exit rule (profit target / stop-loss / hold-to-EOD combinations).
"""

import json
import math
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot_analysis_common as common
import options_pricing as op

ORB_START_NTIME = 930
MARKET_CLOSE_NTIME = 1600
STRIKE_BUFFER = 0.01  # current live-bot style: $0.01 beyond the ORB boundary

# Bot folders whose real trades count as "60-minute family" ground truth for
# entry-IV grounding and for detector validation.
SIXTY_MIN_FAMILY_BOTS = ['ORB-60', 'ORB-60-Alexis-10 Wide', 'ORB-60.5-Kirk', 'ORB-60 Gap']


def get_all_spx_days(cur):
    rows = cur.execute("SELECT DISTINCT ndate FROM spx_ohlc_5min ORDER BY ndate").fetchall()
    return [r[0] for r in rows]


def get_day_bars(cur, ndate):
    """All SPX 5-min bars for ndate, ordered by ntime."""
    return cur.execute(
        "SELECT ntime, open, high, low, close FROM spx_ohlc_5min WHERE ndate=? ORDER BY ntime",
        (ndate,)
    ).fetchall()


def detect_orb_breakout(bars, orb_minutes: int):
    """Given a day's SPX 5-min bars, detect the first breakout after an
    orb_minutes-long opening range starting at 09:30.

    Returns a dict {direction, orb_high, orb_low, orb_end_ntime,
    breakout_ntime, breakout_price} or None if no clean breakout occurred.
    """
    orb_end_ntime = _add_minutes(ORB_START_NTIME, orb_minutes)
    orb_bars = [b for b in bars if ORB_START_NTIME <= b[0] < orb_end_ntime]
    post_bars = [b for b in bars if b[0] >= orb_end_ntime]
    if not orb_bars or not post_bars:
        return None

    orb_high = max(b[2] for b in orb_bars)
    orb_low = min(b[3] for b in orb_bars)

    running_high = orb_high
    running_low = orb_low
    for ntime, o, h, l, c in post_bars:
        running_high = max(running_high, h)
        running_low = min(running_low, l)
        broke_up = running_high > orb_high
        broke_down = running_low < orb_low
        if broke_up and broke_down:
            return None  # ambiguous - both sides broke by this point, no clean signal
        if broke_up:
            return {
                'direction': 'put',  # bullish breakout -> short put spread
                'orb_high': orb_high, 'orb_low': orb_low, 'orb_end_ntime': orb_end_ntime,
                'breakout_ntime': ntime, 'breakout_price': c,
            }
        if broke_down:
            return {
                'direction': 'call',  # bearish breakout -> short call spread
                'orb_high': orb_high, 'orb_low': orb_low, 'orb_end_ntime': orb_end_ntime,
                'breakout_ntime': ntime, 'breakout_price': c,
            }
    return None


def _add_minutes(ntime: int, minutes: int) -> int:
    """Add minutes to an HHMM integer time, handling the hour rollover."""
    h, m = divmod(ntime, 100)
    total = h * 60 + m + minutes
    return (total // 60) * 100 + (total % 60)


def _ntime_to_datetime(ndate: int, ntime: int) -> datetime:
    h, m = divmod(ntime, 100)
    return datetime.strptime(str(ndate), '%Y%m%d').replace(hour=h, minute=m)


def expected_move(breakout_price: float, sigma: float, T_years: float) -> float:
    """1 standard-deviation expected move of the underlying over the
    remaining time to expiry, given a (Black-Scholes) volatility estimate."""
    return breakout_price * sigma * math.sqrt(T_years)


def strikes_for_breakout(event: dict, width: float, strike_mode: str = 'orb_boundary',
                          fixed_distance: float = None, stdev_multiple: float = None,
                          sigma: float = None, T_years: float = None):
    """Return (k_short, k_long, option_type) for a detected breakout event.

    strike_mode:
      'orb_boundary' (current live-bot style): short strike is $0.01 beyond
          the OPPOSITE side of the opening range from the breakout direction.
          This distance grows with the day's ORB width, decoupled from where
          price actually is at entry, and does not scale with SPX's price
          level or that day's volatility.
      'fixed_distance': short strike is placed fixed_distance points from the
          breakout (entry) price itself, regardless of ORB width. Tighter to
          price -> higher credit, smaller max loss for the same width, but a
          higher probability of being touched. Does not scale with SPX price
          level (a fixed point distance shrinks as a % of price as SPX rises
          over a multi-year backtest) or with that day's volatility.
      'stdev_distance': short strike is placed stdev_multiple standard
          deviations from the breakout price, where 1 stdev = the Black-
          Scholes-implied expected move to market close given that day's
          reference IV. Automatically scales with BOTH SPX's price level and
          that day's specific volatility - the statistically principled
          choice. Requires sigma and T_years.
    """
    if strike_mode == 'fixed_distance':
        if fixed_distance is None:
            raise ValueError("fixed_distance must be provided when strike_mode='fixed_distance'")
        distance = fixed_distance
    elif strike_mode == 'stdev_distance':
        if stdev_multiple is None or sigma is None or T_years is None:
            raise ValueError("stdev_multiple, sigma, and T_years must all be provided when strike_mode='stdev_distance'")
        distance = stdev_multiple * expected_move(event['breakout_price'], sigma, T_years)
    else:
        distance = None  # orb_boundary mode below doesn't use a computed distance

    if distance is not None:
        if event['direction'] == 'put':
            k_short = round(event['breakout_price'] - distance, 2)
            k_long = k_short - width
            return k_short, k_long, 'put'
        else:
            k_short = round(event['breakout_price'] + distance, 2)
            k_long = k_short + width
            return k_short, k_long, 'call'

    if event['direction'] == 'put':
        k_short = round(event['orb_low'] - STRIKE_BUFFER, 2)
        k_long = k_short - width
        return k_short, k_long, 'put'
    else:
        k_short = round(event['orb_high'] + STRIKE_BUFFER, 2)
        k_long = k_short + width
        return k_short, k_long, 'call'


def legs_for_spread(k_short, k_long, option_type):
    return [('-', k_short, option_type), ('+', k_long, option_type)]


def get_reference_iv(cur, ndate: int, entry_time: datetime):
    """Ground a reference IV for this day/time in a real same-day 60-min-family
    trade if one exists (backed out from that trade's own real strikes/credit);
    otherwise fall back to VIX/100 (calibrated median bias ~1.0).

    This is deliberately independent of any specific strike selection, since
    stdev-based strike placement needs an IV estimate BEFORE strikes can be
    built (to compute the expected move), not after.
    """
    for bot_name in SIXTY_MIN_FAMILY_BOTS:
        bot_dir = common.BOTS_ROOT / bot_name
        if not bot_dir.is_dir():
            continue
        try:
            trades = common.load_positions(common.find_position_log(bot_dir))
        except Exception:
            continue
        for t in trades:
            if t['ndate'] != ndate or t.get('openPrice') is None or len(t.get('legs') or []) < 2:
                continue
            spx_entry = common.get_spx_price_at(cur, ndate, t['entry_time'])
            if not spx_entry:
                continue
            T = op.time_to_expiry_years(t['entry_time'])
            iv = op.implied_vol_for_structure(t['openPrice'], spx_entry[1], T, t['legs'])
            if iv is not None:
                return iv, f"grounded in real {bot_name} trade same day"
    vix = common.get_vix_at(cur, ndate, entry_time)
    if not vix:
        return None, "no VIX available"
    return vix[1] / 100.0, "fallback: VIX/100 (calibrated median bias ~1.0)"


def simulate_exit(cur, ndate: int, entry_time: datetime, entry_iv: float, vix_entry: float,
                   legs, entry_credit: float, exit_rule: dict, direction: str = None, intrabar: bool = False):
    """Walk forward from entry_time to market close, applying exit_rule.

    exit_rule: {'profit_target': float or None, 'pct_profit_target': float or None,
                'stop_multiple': float or None}
      profit_target: dollars per spread of profit to lock in (exit when
                     credit received - current value >= profit_target/100)
      pct_profit_target: e.g. 0.40 means exit when 40% of the credit has
                     been captured (entry_credit - value >= entry_credit*0.40)
      stop_multiple: the LOSS as a fraction of credit received, matching
                     Option Alpha's "Stop Loss: 130%" convention, i.e. exit
                     when the loss reaches 130% of the credit collected -
                     value >= entry_credit * (1 + stop_multiple). Verified
                     against real ORB-60 stop-outs: openPrice/closePrice
                     ratios of ~2.37-2.46 for its recorded "130%" stops,
                     confirming this convention (NOT value >= credit*1.3).
      Whichever condition is met FIRST (in time) triggers the exit - this
      replicates Option Alpha's "OR" semantics across multiple exit options.
      If all are None -> hold to EOD unconditionally.

    intrabar: if True, use the bar's high/low (whichever side is adverse for
      this position's direction) for the STOP-LOSS check, instead of only the
      bar's close - a more conservative/pessimistic assumption about whether
      a transient intrabar spike would have triggered a real stop.

    Returns (exit_ntime, exit_price, exit_reason).
    """
    bars = [b for b in get_day_bars(cur, ndate) if b[0] > common.time_to_ntime(entry_time)]
    profit_target_pts = exit_rule.get('profit_target') / 100.0 if exit_rule.get('profit_target') else None
    pct_profit_target = exit_rule.get('pct_profit_target')
    stop_multiple = exit_rule.get('stop_multiple')

    for ntime, o, h, l, c in bars:
        bar_time = _ntime_to_datetime(ndate, ntime)
        vix_row = common.get_vix_at(cur, ndate, bar_time)
        if not vix_row:
            continue
        sigma = entry_iv * (vix_row[1] / vix_entry)
        T = op.time_to_expiry_years(bar_time)
        value = op.structure_price(c, T, sigma, legs)

        hit_profit = False
        if profit_target_pts is not None and (entry_credit - value) >= profit_target_pts:
            hit_profit = True
        if pct_profit_target is not None and (entry_credit - value) >= entry_credit * pct_profit_target:
            hit_profit = True
        if hit_profit:
            return ntime, value, 'profit_target'

        if stop_multiple is not None:
            stop_check_value = value
            if intrabar and direction is not None:
                # Worst-case price within the bar for this position's direction.
                adverse_price = l if direction == 'put' else h
                stop_check_value = max(value, op.structure_price(adverse_price, T, sigma, legs))
            if stop_check_value >= entry_credit * (1 + stop_multiple):
                return ntime, stop_check_value, 'stop_loss'

    # Hold to EOD (16:00 settlement, intrinsic value only)
    close_row = cur.execute(
        "SELECT close FROM spx_ohlc_5min WHERE ndate=? AND ntime<=? ORDER BY ntime DESC LIMIT 1",
        (ndate, MARKET_CLOSE_NTIME)
    ).fetchone()
    if not close_row:
        return None, None, 'no_eod_price'
    S_eod = close_row[0]
    value = op.structure_price(S_eod, op.MIN_T_YEARS, 0.0, legs)  # intrinsic only at settlement
    return MARKET_CLOSE_NTIME, value, 'eod'
