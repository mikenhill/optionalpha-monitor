"""
Shared HMM feature-engineering functions for the GEX regime model.

This module is the single source of truth for:
  - Time-of-day bucket snapping (HMM_BUCKET_TIMES / snap_to_bucket)
  - Cumulative-since-open volume transforms (delta / ratio-to-expected)
  - SPX / VIX as-of-bucket feature builders

It has NO Flask or sqlite3 dependency — callers (the production Flask app in
``gex_viewer.py`` and the offline notebooks under
``machine_learning_python/CODE/``) fetch rows however is natural for their
own context (a live sqlite3 connection vs. a frozen parquet/DataFrame) and
pass plain Python structures (lists of tuples/dicts, or pandas objects) in.

Design notes (see plan-95bc66ee84a4c8d7.md "Design: feature engineering
plan" for the full rationale):

- Cumulative option-volume counters (``cvol``/``pvol`` and everything
  derived from them: ``key_call_vol``, ``key2_call_vol``, ``key_put_vol``,
  ``key2_put_vol``, ``total_call_vol``, ``total_put_vol``, ``vol_ratio``)
  mechanically grow through the trading day regardless of regime. Rather
  than feeding the raw cumulative value (or a single fixed per-bucket
  median subtraction, which doesn't correct for day-specific level shifts)
  into the HMM, these are transformed into two variants:
    * delta:            value(t) - value(t_prev_snapshot_same_day)
    * ratio_to_expected: value(t) / historical_median_for_this_bucket(t)
  Both are ``NaN`` (not zero) when the raw counter is unavailable (e.g. any
  snapshot before 2025-11-14, when the OptionAlpha API had no cvol/pvol
  fields at all) or when there is no previous snapshot in the same day.

- SPX/VIX realized volatility, price range, and directional drift are
  intentionally NOT detrended the way volume is — a widening range or
  rising realized vol through the session is real regime signal, not a
  counting artifact, so these features are left as-is even though they
  also tend to grow through the day.

- All "as-of bucket" lookups here are backward-only (last bar at-or-before
  the target ntime) and never fall back to a later bar, to avoid look-ahead
  leakage into a feature attributed to an earlier bucket.
"""

from __future__ import annotations

import math
from typing import Iterable, Mapping, Optional, Sequence, Tuple

NAN = float("nan")

# ---------------------------------------------------------------------------
# Bucket snapping — moved here from gex_viewer.py (was duplicated in the
# profit-selection notebook too). Both now import from this module.
# ---------------------------------------------------------------------------

# Time-of-day buckets for median computation. Historical snapshots cluster at
# these ~30-minute intervals (~396 snapshots each). Live snapshots arrive at
# arbitrary times and are snapped to the nearest bucket so the TOD median is
# always based on enough data. See snap_to_bucket().
HMM_BUCKET_TIMES = [935, 1000, 1030, 1100, 1130, 1200, 1230, 1300, 1330, 1400, 1430, 1500, 1530, 1555]


def snap_to_bucket(ntime: int) -> int:
    """Snap an ntime to the nearest HMM bucket time.

    Live snapshots arrive at arbitrary times (1101, 1137, etc.) but the
    time-of-day medians are only reliable at the major bucket times where
    historical data is concentrated (~396 snapshots per bucket). Always
    snapping to the nearest bucket ensures the median is based on enough
    data, even when a live ntime happens to match a sparse historical ntime.
    """
    return min(HMM_BUCKET_TIMES, key=lambda b: abs(b - ntime))


# ---------------------------------------------------------------------------
# Cumulative-since-open volume transforms
# ---------------------------------------------------------------------------

def volume_delta(current_value: Optional[float], prev_value: Optional[float]) -> float:
    """Bar-over-bar delta for a cumulative-since-open volume counter.

    ``current_value``/``prev_value`` are the same named aggregate (e.g. both
    ``total_call_vol``) at the current bucket and the previous same-day
    snapshot respectively. Returns NaN — not 0 — when either value is
    missing (first bucket of the day, or pre-Nov-14-2025 rows with no
    cvol/pvol data at all), so downstream code must explicitly mask/impute
    rather than silently treating "no data" as "no change".
    """
    if current_value is None or prev_value is None:
        return NAN
    try:
        if isinstance(current_value, float) and math.isnan(current_value):
            return NAN
        if isinstance(prev_value, float) and math.isnan(prev_value):
            return NAN
    except TypeError:
        pass
    return current_value - prev_value


def volume_ratio_to_expected(current_value: Optional[float], expected_value: Optional[float]) -> float:
    """Ratio of the actual cumulative volume to the historical median value
    for this time-of-day bucket ("how much more/less volume than usual has
    accrued by this point in the day").

    >1 means more volume than usual has accrued by this bucket, <1 means
    less. NaN if either input is missing or the expected value is 0 (avoids
    a divide-by-zero blowing up into +/-inf).
    """
    if current_value is None or expected_value is None or expected_value == 0:
        return NAN
    try:
        if isinstance(current_value, float) and math.isnan(current_value):
            return NAN
        if isinstance(expected_value, float) and math.isnan(expected_value):
            return NAN
    except TypeError:
        pass
    return current_value / expected_value


def compute_day_volume_deltas(
    day_records: Sequence[Mapping[str, float]],
    fields: Sequence[str],
) -> list:
    """Given one day's snapshot dicts, ordered ascending by ntime, compute the
    bar-over-bar delta for each of ``fields`` at each row.

    Returns a list (same length/order as ``day_records``) of dicts mapping
    ``f"{field}_delta"`` -> delta value. The first row of the day has no
    previous snapshot, so all its deltas are NaN.
    """
    out = []
    prev: Optional[Mapping[str, float]] = None
    for rec in day_records:
        row_out = {}
        for f in fields:
            cur_val = rec.get(f)
            prev_val = prev.get(f) if prev is not None else None
            row_out[f"{f}_delta"] = volume_delta(cur_val, prev_val)
        out.append(row_out)
        prev = rec
    return out


def compute_bucket_medians(
    records: Sequence[Mapping[str, float]],
    fields: Sequence[str],
    bucket_key: str = "ntime_bucket",
) -> dict:
    """Compute the historical median of each field per time-of-day bucket,
    across all supplied records (typically the training split only).

    Returns {field: {bucket_ntime: median_value}}. Records whose field value
    is None/NaN are excluded from that field's median computation (so a
    field that is only available post-Nov-14-2025 gets a median computed
    from the rows where it's actually present, not skewed by absent-as-zero
    values).
    """
    buckets: dict = {f: {} for f in fields}
    for f in fields:
        by_bucket: dict = {}
        for rec in records:
            val = rec.get(f)
            if val is None:
                continue
            try:
                if isinstance(val, float) and math.isnan(val):
                    continue
            except TypeError:
                pass
            b = rec.get(bucket_key)
            if b is None:
                continue
            by_bucket.setdefault(b, []).append(val)
        medians = {}
        for b, vals in by_bucket.items():
            vals_sorted = sorted(vals)
            n = len(vals_sorted)
            if n == 0:
                continue
            mid = n // 2
            medians[b] = vals_sorted[mid] if n % 2 else (vals_sorted[mid - 1] + vals_sorted[mid]) / 2.0
        buckets[f] = medians
    return buckets


def compute_day_volume_ratios(
    day_records: Sequence[Mapping[str, float]],
    fields: Sequence[str],
    medians_by_bucket: Mapping[str, Mapping[int, float]],
    bucket_key: str = "ntime_bucket",
) -> list:
    """Given one day's snapshot dicts and precomputed per-bucket medians
    (from ``compute_bucket_medians``, computed on training data only),
    compute the ratio-to-expected for each field at each row.

    Returns a list of dicts mapping ``f"{field}_ratio"`` -> ratio value.
    """
    out = []
    for rec in day_records:
        row_out = {}
        bucket = rec.get(bucket_key)
        for f in fields:
            cur_val = rec.get(f)
            expected = medians_by_bucket.get(f, {}).get(bucket) if bucket is not None else None
            row_out[f"{f}_ratio"] = volume_ratio_to_expected(cur_val, expected)
        out.append(row_out)
    return out


# ---------------------------------------------------------------------------
# SPX / VIX as-of-bucket feature builders
# ---------------------------------------------------------------------------
#
# All functions below take ``bars``: an iterable of (ntime, open, high, low,
# close) tuples for a SINGLE ndate, in any order (they sort internally), and
# a ``target_ntime`` bucket. They only ever use bars with ntime <= target_ntime
# — never a later bar — so they cannot introduce look-ahead leakage even if
# a caller passes the full day's bars (including future-to-the-bucket ones).

Bar = Tuple[int, Optional[float], Optional[float], Optional[float], Optional[float]]


def _bars_at_or_before(bars: Iterable[Bar], target_ntime: int) -> list:
    """Return bars with ntime <= target_ntime, sorted ascending by ntime."""
    filtered = [b for b in bars if b[0] is not None and b[0] <= target_ntime]
    filtered.sort(key=lambda b: b[0])
    return filtered


def _last_close_at_or_before(bars: Iterable[Bar], target_ntime: int) -> Optional[float]:
    subset = _bars_at_or_before(bars, target_ntime)
    if not subset:
        return None
    return subset[-1][4]


def _open_bar(bars: Iterable[Bar], open_ntime: int = 935) -> Optional[Bar]:
    """Find the bar at (or nearest-after, if the exact open bucket is
    missing) the session open."""
    candidates = sorted([b for b in bars if b[0] is not None], key=lambda b: b[0])
    for b in candidates:
        if b[0] >= open_ntime:
            return b
    return None


def compute_spx_features(
    day_bars: Sequence[Bar],
    target_ntime: int,
    prior_day_close: Optional[float] = None,
    open_ntime: int = 935,
) -> dict:
    """Compute SPX features for one bucket, using only bars at-or-before
    ``target_ntime`` from ``day_bars`` (a single ndate's 5-min OHLC bars).

    Features:
      - spx_ret_since_open:        close(t) / open(935) - 1
      - spx_realized_vol_30m/60m:  stdev of 5-min log returns over the
                                    trailing 30/60 minutes (NOT detrended —
                                    genuinely evolving intraday signal)
      - spx_range_pct_since_open:  (high_so_far - low_so_far) / open(935)
                                    (NOT detrended, same rationale)
      - spx_gap_pct:                open(935) / prior_day_close - 1
                                    (day-level constant, known at market
                                    open, so not look-ahead even though it's
                                    constant across the day's buckets)

    Any feature that cannot be computed (no open bar, no prior close, not
    enough trailing bars for a vol window) is NaN.
    """
    subset = _bars_at_or_before(day_bars, target_ntime)
    open_bar = _open_bar(day_bars, open_ntime)
    open_price = open_bar[1] if open_bar and open_bar[1] is not None else None

    out = {
        "spx_ret_since_open": NAN,
        "spx_realized_vol_30m": NAN,
        "spx_realized_vol_60m": NAN,
        "spx_range_pct_since_open": NAN,
        "spx_gap_pct": NAN,
    }

    if not subset or open_price is None or open_price == 0:
        return out

    last_close = subset[-1][4]
    if last_close is not None:
        out["spx_ret_since_open"] = last_close / open_price - 1

    highs = [b[2] for b in subset if b[2] is not None]
    lows = [b[3] for b in subset if b[3] is not None]
    if highs and lows:
        out["spx_range_pct_since_open"] = (max(highs) - min(lows)) / open_price

    closes = [(b[0], b[4]) for b in subset if b[4] is not None]
    for window_min, key in ((30, "spx_realized_vol_30m"), (60, "spx_realized_vol_60m")):
        n_bars = window_min // 5
        trailing = closes[-(n_bars + 1):]
        if len(trailing) >= 2:
            rets = []
            for (_, c0), (_, c1) in zip(trailing[:-1], trailing[1:]):
                if c0 and c1 and c0 > 0 and c1 > 0:
                    rets.append(math.log(c1 / c0))
            if len(rets) >= 2:
                mean_r = sum(rets) / len(rets)
                var = sum((r - mean_r) ** 2 for r in rets) / (len(rets) - 1)
                out[key] = math.sqrt(var)

    if prior_day_close is not None and prior_day_close != 0:
        out["spx_gap_pct"] = open_price / prior_day_close - 1

    return out


def compute_vix_features(
    day_bars: Sequence[Bar],
    target_ntime: int,
    prior_day_close: Optional[float] = None,
    open_ntime: int = 935,
) -> dict:
    """Compute VIX features for one bucket, using only bars at-or-before
    ``target_ntime`` from ``day_bars`` (a single ndate's VIX 5-min bars).

    Features:
      - vix_level:            VIX close at/before the bucket
      - vix_chg_since_open:   vix_level(t) / vix_level(935) - 1
      - vix_chg_prior_close:  vix_level(935) / vix_prior_day_close - 1
                              (day-level constant, known at market open)

    NOTE: These are RESEARCH-ONLY for the production model — there is no live
    VIX feed, so current-day VIX cannot be computed at live decision time.
    They are still computed historically for offline analysis. See
    FEATURE_AVAILABILITY below.
    """
    out = {
        "vix_level": NAN,
        "vix_chg_since_open": NAN,
        "vix_chg_prior_close": NAN,
    }

    level = _last_close_at_or_before(day_bars, target_ntime)
    if level is not None:
        out["vix_level"] = level

    open_bar = _open_bar(day_bars, open_ntime)
    open_level = open_bar[4] if open_bar and open_bar[4] is not None else None

    if level is not None and open_level is not None and open_level != 0:
        out["vix_chg_since_open"] = level / open_level - 1

    if open_level is not None and prior_day_close is not None and prior_day_close != 0:
        out["vix_chg_prior_close"] = open_level / prior_day_close - 1

    return out


# ---------------------------------------------------------------------------
# Prior-day VIX context (production-eligible — known before current session)
# ---------------------------------------------------------------------------
#
# Unlike current-day VIX features above, these use ONLY the previous trading
# day's VIX bars, which are fully known before the current session opens. They
# are therefore safe for live inference as long as prior-day VIX bars are
# persisted in the database (they are — vix_5min is loaded historically).

def compute_prior_day_vix_features(
    prior_day_bars: Sequence[Bar],
    prior_day_close_2d: Optional[float] = None,
    open_ntime: int = 935,
) -> dict:
    """Compute prior-day VIX context features from the previous trading day's
    VIX 5-min bars. These are production-eligible because they are fully known
    before the current session opens.

    Features:
      - prior_day_vix_close:        VIX close of the previous trading day
      - prior_day_vix_return:       prior_day_vix_close / vix_close_2days_prior - 1
                                    (1-day VIX return; needs the close from 2
                                    trading days ago, passed in as
                                    ``prior_day_close_2d``)
      - prior_day_vix_realized_vol: stdev of 5-min log returns across the
                                    entire prior trading day (intraday
                                    realized vol of VIX yesterday)
    """
    out = {
        "prior_day_vix_close": NAN,
        "prior_day_vix_return": NAN,
        "prior_day_vix_realized_vol": NAN,
    }

    if not prior_day_bars:
        return out

    bars_sorted = sorted([b for b in prior_day_bars if b[0] is not None], key=lambda b: b[0])
    if not bars_sorted:
        return out

    prior_close = bars_sorted[-1][4]
    if prior_close is not None:
        out["prior_day_vix_close"] = prior_close

    if prior_close is not None and prior_day_close_2d is not None and prior_day_close_2d != 0:
        out["prior_day_vix_return"] = prior_close / prior_day_close_2d - 1

    closes = [(b[0], b[4]) for b in bars_sorted if b[4] is not None]
    if len(closes) >= 2:
        rets = []
        for (_, c0), (_, c1) in zip(closes[:-1], closes[1:]):
            if c0 and c1 and c0 > 0 and c1 > 0:
                rets.append(math.log(c1 / c0))
        if len(rets) >= 2:
            mean_r = sum(rets) / len(rets)
            var = sum((r - mean_r) ** 2 for r in rets) / (len(rets) - 1)
            out["prior_day_vix_realized_vol"] = math.sqrt(var)

    return out


# ---------------------------------------------------------------------------
# Causal day-context features (fixed at/after 10:30 ET)
# ---------------------------------------------------------------------------
#
# These features use ONLY data available by the 10:30 ET bucket — the earliest
# scanner execution time. Once computed for a day, the day_context_1030 label
# is fixed for the remainder of that trading day. No afternoon data ever leaks
# into the morning classification (look-ahead leakage prevention).

# The 10:30 ET bucket — earliest scanner execution time, and the cutoff for
# day-context feature computation.
DAY_CONTEXT_CUTOFF_NTIME = 1030


def compute_day_context_features(
    spx_day_bars: Sequence[Bar],
    gex_state_at_1030: Optional[int],
    prior_day_vix_features: Optional[Mapping[str, float]] = None,
    open_ntime: int = 935,
    cutoff_ntime: int = DAY_CONTEXT_CUTOFF_NTIME,
) -> dict:
    """Compute causal day-context features using only data available at or
    before the 10:30 ET cutoff.

    Features:
      - spx_ret_open_to_1030:           SPX return from open through 10:30
      - spx_range_open_to_1030:         (high - low) / open from open through 10:30
      - spx_realized_vol_open_to_1030:  stdev of 5-min log returns from open
                                        through 10:30
      - spx_opening_range_direction:    categorical: 1=up, -1=down, 0=flat
                                        (close at 10:30 vs open)
      - gex_state_at_1030:              the intraday HMM state at the 10:30
                                        bucket (passed in from the intraday
                                        model — provides a bridge between the
                                        two horizons)
      - prior_day_vix_close:            carried through from prior-day VIX
      - prior_day_vix_return:           carried through from prior-day VIX

    All SPX-based features use only bars with ntime <= cutoff_ntime. If the
    latest available bar is before the cutoff (e.g. 10:25 when cutoff is 10:30),
    that latest bar is used — never a future bar.
    """
    out = {
        "spx_ret_open_to_1030": NAN,
        "spx_range_open_to_1030": NAN,
        "spx_realized_vol_open_to_1030": NAN,
        "spx_opening_range_direction": NAN,
        "gex_state_at_1030": float(gex_state_at_1030) if gex_state_at_1030 is not None else NAN,
        "prior_day_vix_close": NAN,
        "prior_day_vix_return": NAN,
    }

    if prior_day_vix_features:
        out["prior_day_vix_close"] = prior_day_vix_features.get("prior_day_vix_close", NAN)
        out["prior_day_vix_return"] = prior_day_vix_features.get("prior_day_vix_return", NAN)

    subset = _bars_at_or_before(spx_day_bars, cutoff_ntime)
    open_bar = _open_bar(spx_day_bars, open_ntime)
    open_price = open_bar[1] if open_bar and open_bar[1] is not None else None

    if not subset or open_price is None or open_price == 0:
        return out

    last_close = subset[-1][4]
    if last_close is not None:
        out["spx_ret_open_to_1030"] = last_close / open_price - 1
        # Opening range direction: up if positive return, down if negative, flat if ~0
        ret = last_close / open_price - 1
        if ret > 0.001:
            out["spx_opening_range_direction"] = 1.0
        elif ret < -0.001:
            out["spx_opening_range_direction"] = -1.0
        else:
            out["spx_opening_range_direction"] = 0.0

    highs = [b[2] for b in subset if b[2] is not None]
    lows = [b[3] for b in subset if b[3] is not None]
    if highs and lows:
        out["spx_range_open_to_1030"] = (max(highs) - min(lows)) / open_price

    closes = [(b[0], b[4]) for b in subset if b[4] is not None]
    if len(closes) >= 2:
        rets = []
        for (_, c0), (_, c1) in zip(closes[:-1], closes[1:]):
            if c0 and c1 and c0 > 0 and c1 > 0:
                rets.append(math.log(c1 / c0))
        if len(rets) >= 2:
            mean_r = sum(rets) / len(rets)
            var = sum((r - mean_r) ** 2 for r in rets) / (len(rets) - 1)
            out["spx_realized_vol_open_to_1030"] = math.sqrt(var)

    return out


# Day-context label names (the classification output)
DAY_CONTEXT_LABELS = ["RISING_DAY", "FLAT_DAY", "FALLING_DAY", "VOLATILE_DAY"]


def classify_day_context_1030(
    features: Mapping[str, float],
    ret_threshold: float = 0.003,
    vol_threshold: float = 0.004,
) -> str:
    """Classify the day context from causal 10:30 features into one of
    DAY_CONTEXT_LABELS.

    Rule-based classification (initial approach — validated against scanner
    cases in the notebook; can be upgraded to clustering later if it proves
    valuable):

      - VOLATILE_DAY: realized vol through 10:30 exceeds vol_threshold
                      (regardless of direction — high early vol is its own
                      regime)
      - RISING_DAY:  SPX return through 10:30 > +ret_threshold (and not volatile)
      - FALLING_DAY: SPX return through 10:30 < -ret_threshold (and not volatile)
      - FLAT_DAY:    |SPX return through 10:30| <= ret_threshold (and not volatile)

    The thresholds are defaults to be tuned in the notebook against the actual
    distribution of opening returns and vol. NaN features default to
    FLAT_DAY (the most conservative / least restrictive classification).
    """
    ret = features.get("spx_ret_open_to_1030", NAN)
    vol = features.get("spx_realized_vol_open_to_1030", NAN)

    if not (isinstance(vol, float) and math.isnan(vol)) and vol > vol_threshold:
        return "VOLATILE_DAY"

    if isinstance(ret, float) and math.isnan(ret):
        return "FLAT_DAY"

    if ret > ret_threshold:
        return "RISING_DAY"
    if ret < -ret_threshold:
        return "FALLING_DAY"
    return "FLAT_DAY"


# ---------------------------------------------------------------------------
# Feature availability registry
# ---------------------------------------------------------------------------
#
# Every candidate feature is tagged as "production" or "research". The
# production feature set may only contain "production" features. "research"
# features are scored in the notebook for curiosity but cannot be registered
# as active without explicit user sign-off and a confirmed live data path.
#
# Production-eligible means: the feature's inputs are available with the same
# freshness at live inference time as they are historically.
#
# Key availability facts:
#   - GEX snapshot fields: available live in every snapshot -> production
#   - SPX current price (uprice): available live -> production
#   - SPX 5-min bars: available live ONLY if current-day spx_ohlc_5min is
#     maintained as the day progresses -> CONDITIONAL (treat as research until
#     confirmed; spx_ret_since_open and spx_gap_pct can be computed from
#     uprice alone and are production-eligible)
#   - Current-day VIX: NO live feed -> research-only
#   - Prior-day VIX: known before current session -> production
#   - Volume transforms (cvol/pvol): NaN pre-Nov-14, live availability TBD ->
#     research-only by default

# Cumulative-since-open volume base fields these transforms apply to. Only
# available (non-NaN) from 2025-11-14 onward — see module docstring.
VOLUME_BASE_FIELDS = [
    "key_call_vol", "key2_call_vol", "key_put_vol", "key2_put_vol",
    "total_call_vol", "total_put_vol", "vol_ratio",
]

FEATURE_AVAILABILITY = {
    # GEX safe features (24) — all production-eligible
    "net_gex": "production",
    "total_call_gex": "production",
    "total_put_gex": "production",
    "sentiment": "production",
    "gex_ratio": "production",
    "gex_total_pct": "production",
    "gex_above_pct": "production",
    "gex_above_call_pct": "production",
    "gex_profile_combined": "production",
    "kcs": "production",
    "dominance": "production",
    "key_call_gex": "production",
    "key_put_gex": "production",
    "key_call_oi": "production",
    "key_put_oi": "production",
    "key2_abs": "production",
    "total_call_oi": "production",
    "total_put_oi": "production",
    "oi_ratio": "production",
    "pcmag": "production",
    "cotm": "production",
    "potm": "production",
    "dist_to_key": "production",
    "dist_to_flip": "production",
    # SPX features — split by live data path
    "spx_ret_since_open": "production",       # computable from live uprice
    "spx_gap_pct": "production",              # known at market open
    "spx_realized_vol_30m": "research",       # needs current-day 5-min bars live (TBD)
    "spx_realized_vol_60m": "research",       # needs current-day 5-min bars live (TBD)
    "spx_range_pct_since_open": "research",   # needs current-day 5-min bars live (TBD)
    # Current-day VIX — research-only (no live feed)
    "vix_level": "research",
    "vix_chg_since_open": "research",
    "vix_chg_prior_close": "research",
    # Prior-day VIX — production-eligible (known before session)
    "prior_day_vix_close": "production",
    "prior_day_vix_return": "production",
    "prior_day_vix_realized_vol": "production",
    # Day-context features — production-eligible (causal, known by 10:30)
    "spx_ret_open_to_1030": "production",
    "spx_range_open_to_1030": "research",     # needs current-day 5-min bars live (TBD)
    "spx_realized_vol_open_to_1030": "research",  # needs current-day 5-min bars live (TBD)
    "spx_opening_range_direction": "production",
    "gex_state_at_1030": "production",        # from intraday HMM at 10:30 bucket
}

# Volume transform features are all research-only by default (NaN pre-Nov-14,
# live availability TBD). Generate their entries dynamically.
for _f in VOLUME_BASE_FIELDS:
    FEATURE_AVAILABILITY[f"{_f}_delta"] = "research"
    FEATURE_AVAILABILITY[f"{_f}_ratio"] = "research"
del _f


def get_production_features() -> list:
    """Return the list of feature names tagged as 'production' in
    FEATURE_AVAILABILITY."""
    return [f for f, tag in FEATURE_AVAILABILITY.items() if tag == "production"]


def get_research_features() -> list:
    """Return the list of feature names tagged as 'research' in
    FEATURE_AVAILABILITY."""
    return [f for f, tag in FEATURE_AVAILABILITY.items() if tag == "research"]


def filter_by_availability(features: Sequence[str], availability: str = "production") -> list:
    """Filter a feature list to only those matching the given availability tag."""
    return [f for f in features if FEATURE_AVAILABILITY.get(f) == availability]


SPX_FEATURES = ["spx_ret_since_open", "spx_realized_vol_30m", "spx_realized_vol_60m",
                 "spx_range_pct_since_open", "spx_gap_pct"]

VIX_FEATURES = ["vix_level", "vix_chg_since_open", "vix_chg_prior_close"]

PRIOR_DAY_VIX_FEATURES = ["prior_day_vix_close", "prior_day_vix_return",
                           "prior_day_vix_realized_vol"]

DAY_CONTEXT_FEATURES = ["spx_ret_open_to_1030", "spx_range_open_to_1030",
                         "spx_realized_vol_open_to_1030",
                         "spx_opening_range_direction", "gex_state_at_1030",
                         "prior_day_vix_close", "prior_day_vix_return"]
