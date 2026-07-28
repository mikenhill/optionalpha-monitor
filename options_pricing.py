"""
Approximate Black-Scholes pricing for 0DTE SPX vertical credit spreads.

This is a MODEL, not observed market data. It exists because Option Alpha's
position-log exports only give entry/exit premiums, not an intraday premium
time series, and gex.db has no historical options-chain data. Every value
produced here should be labeled as an estimate in any report that uses it.

Conventions:
- European option pricing (reasonable approximation for SPX, which is
  cash-settled and European-style).
- A single flat IV is used per leg-pair (no skew modeling between the short
  and long strike).
- Time-to-expiry uses calendar time (ACT/365), floored at a small positive
  value to avoid singularities in the last moments before expiry.
- Risk-free rate defaults to 0 for 0DTE trades; the effect of a realistic
  short-term rate over a few hours is negligible for this use case.
"""

import math
from datetime import datetime, time as dtime

from scipy.optimize import brentq
from scipy.stats import norm

SECONDS_PER_YEAR = 365.25 * 24 * 3600
MIN_T_YEARS = 1.0 / SECONDS_PER_YEAR  # floor at 1 second to avoid T=0 singularities
DEFAULT_RISK_FREE_RATE = 0.0
MARKET_CLOSE_TIME = dtime(16, 0)


def time_to_expiry_years(as_of: datetime, expiry_date=None) -> float:
    """Year-fraction of calendar time remaining until 16:00 ET on expiry_date
    (defaults to as_of's own date, i.e. 0DTE)."""
    expiry_date = expiry_date or as_of.date()
    expiry_dt = datetime.combine(expiry_date, MARKET_CLOSE_TIME)
    seconds_remaining = (expiry_dt - as_of).total_seconds()
    return max(seconds_remaining / SECONDS_PER_YEAR, MIN_T_YEARS)


def bs_price(S: float, K: float, T: float, sigma: float, option_type: str, r: float = DEFAULT_RISK_FREE_RATE) -> float:
    """Black-Scholes European option price. option_type is 'call' or 'put'."""
    if sigma <= 0 or T <= 0:
        intrinsic = max(S - K, 0.0) if option_type == 'call' else max(K - S, 0.0)
        return intrinsic
    sqrt_T = math.sqrt(T)
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * sqrt_T)
    d2 = d1 - sigma * sqrt_T
    if option_type == 'call':
        return S * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
    elif option_type == 'put':
        return K * math.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)
    else:
        raise ValueError(f"option_type must be 'call' or 'put', got {option_type!r}")


def spread_price(S: float, k_short: float, k_long: float, T: float, sigma: float, option_type: str, r: float = DEFAULT_RISK_FREE_RATE) -> float:
    """Credit received to hold a short vertical spread (short k_short, long k_long),
    i.e. the price you'd pay to close it / the mark-to-market liability.

    Works for both put spreads (k_short > k_long) and call spreads (k_short < k_long)
    since it's simply price(short leg) - price(long leg) in both cases.
    """
    return bs_price(S, k_short, T, sigma, option_type, r) - bs_price(S, k_long, T, sigma, option_type, r)


def implied_vol_for_spread(target_price: float, S: float, k_short: float, k_long: float, T: float, option_type: str,
                            r: float = DEFAULT_RISK_FREE_RATE, lo: float = 0.001, hi: float = 5.0):
    """Back out the flat IV that reproduces target_price for this spread.

    Returns None if no solution exists in [lo, hi] (e.g. target_price outside
    the spread's achievable price range for any volatility).
    """
    def f(sigma):
        return spread_price(S, k_short, k_long, T, sigma, option_type, r) - target_price

    f_lo, f_hi = f(lo), f(hi)
    if f_lo * f_hi > 0:
        return None
    try:
        return brentq(f, lo, hi, xtol=1e-6)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# General multi-leg structures (verticals AND iron condors) using the same
# sign convention as the Option Alpha position-log description field:
#   '-' leg = short (sold) -> contributes +price (we'd have to pay to buy it back)
#   '+' leg = long (bought) -> contributes -price (we'd receive its sale proceeds)
# This yields, at any point in time, "value to close the position" - which
# equals the recorded openPrice at entry (credit received) and the recorded
# closePrice at exit (debit paid), verified against real trade data.
# ---------------------------------------------------------------------------

def structure_price(S: float, T: float, sigma: float, legs, r: float = DEFAULT_RISK_FREE_RATE) -> float:
    """legs: iterable of (sign, strike, option_type) as returned by
    bot_analysis_common.parse_legs_signed()."""
    total = 0.0
    for sign, strike, option_type in legs:
        price = bs_price(S, strike, T, sigma, option_type, r)
        total += price if sign == '-' else -price
    return total


def implied_vol_for_structure(target_price: float, S: float, T: float, legs,
                               r: float = DEFAULT_RISK_FREE_RATE, lo: float = 0.001, hi: float = 5.0):
    """Back out the single flat IV (shared across all legs) that reproduces
    target_price for an arbitrary multi-leg structure. Returns None if no
    solution exists in [lo, hi]."""
    def f(sigma):
        return structure_price(S, T, sigma, legs, r) - target_price

    f_lo, f_hi = f(lo), f(hi)
    if f_lo * f_hi > 0:
        return None
    try:
        return brentq(f, lo, hi, xtol=1e-6)
    except Exception:
        return None
