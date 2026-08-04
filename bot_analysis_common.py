"""
Shared helpers for per-bot HMM + Net GEX + VIX overlay analysis.

Used by analyze_bot_hmm.py (generalized, any bots/<name>/ folder) and can be
adopted by the bot-specific scripts (analyze_orb60_hmm.py, analyze_bocca_hmm.py)
in a future refactor without changing their verified output.
"""

import csv
import io
import json
import re
import sqlite3
import time
from datetime import datetime
from pathlib import Path

DB_PATH = 'gex.db'
BOTS_ROOT = Path('bots')

# Columns that identify a genuine Option Alpha position-log export.
POSITION_LOG_REQUIRED_COLUMNS = {'botName', 'type', 'pnl', 'openDate', 'closeDate', 'status'}
# Alternative position-log schema seen in newer Option Alpha exports (e.g. flat fly).
POSITION_LOG_ALTERNATIVE_COLUMNS = {'Opened', 'Closed', 'P/L', 'Status', 'Symbol', 'Type'}
# Columns that identify a scanner/bot configuration export (not a position log).
CONFIG_REQUIRED_COLUMNS = {'bot_name', 'bot_status', 'scanner_name', 'category', 'path', 'name', 'value'}


class Tee:
    """Print to the console immediately, while buffering everything in memory
    so the report file can be written in a single call at the end.

    Report folders live under a Google Drive-synced path; issuing one tiny
    write() per print() there has been observed to hit transient sync-related
    file-lock errors (OSError: Invalid argument) and, worse, to occasionally
    cause silent partial reads of sibling files mid-write. Buffering avoids
    both by minimizing the number of I/O operations against the synced path.
    """

    def __init__(self, console_stream):
        self.console_stream = console_stream
        self.buffer = io.StringIO()

    def write(self, data):
        self.console_stream.write(data)
        self.buffer.write(data)

    def flush(self):
        self.console_stream.flush()

    def getvalue(self):
        return self.buffer.getvalue()


def write_report_file(report_path: Path, content: str, attempts: int = 3, delay_seconds: float = 1.0):
    """Write the full report content in one shot, retrying on transient I/O
    errors (e.g. Google Drive sync file locks)."""
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return
        except OSError as e:
            last_error = e
            time.sleep(delay_seconds)
    print(f"WARNING: could not write report file {report_path} after {attempts} attempts: {last_error}")


def read_with_retry(read_fn, attempts: int = 2, delay_seconds: float = 0.5):
    """Run read_fn(), retrying once on OSError before giving up. Returns
    (result, error) where error is None on success."""
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return read_fn(), None
        except OSError as e:
            last_error = e
            time.sleep(delay_seconds)
    return None, last_error


def slugify(name: str) -> str:
    """Turn a bot folder name into a safe, lowercase filename prefix."""
    slug = re.sub(r'[^0-9a-zA-Z]+', '_', name).strip('_').lower()
    return re.sub(r'_+', '_', slug)


def time_to_ntime(t: datetime) -> int:
    return t.hour * 100 + t.minute


def get_connection():
    return sqlite3.connect(DB_PATH)


def get_hmm_at_entry(cur, ndate: int, entry_time: datetime):
    """Return (ntime, hmm_state, hmm_label, hmm_model_version) at or before entry_time."""
    target = time_to_ntime(entry_time)
    cur.execute(
        """
        SELECT ntime, hmm_state, hmm_label, hmm_model_version
        FROM gex_strike_window
        WHERE ndate=? AND ntime<=? AND hmm_label IS NOT NULL
        ORDER BY ntime DESC LIMIT 1
        """,
        (ndate, target),
    )
    row = cur.fetchone()
    if row:
        return row
    cur.execute(
        """
        SELECT ntime, hmm_state, hmm_label, hmm_model_version
        FROM gex_strike_window
        WHERE ndate=? AND ntime>? AND hmm_label IS NOT NULL
        ORDER BY ntime ASC LIMIT 1
        """,
        (ndate, target),
    )
    return cur.fetchone()


def get_snapshot_at_entry(cur, ndate: int, entry_time: datetime):
    """Return (ntime, data, price) at or before entry_time."""
    target = time_to_ntime(entry_time)
    cur.execute(
        """
        SELECT ntime, data, price
        FROM gex_strike_window
        WHERE ndate=? AND ntime<=? AND data IS NOT NULL
        ORDER BY ntime DESC LIMIT 1
        """,
        (ndate, target),
    )
    row = cur.fetchone()
    if row:
        return row
    cur.execute(
        """
        SELECT ntime, data, price
        FROM gex_strike_window
        WHERE ndate=? AND ntime>? AND data IS NOT NULL
        ORDER BY ntime ASC LIMIT 1
        """,
        (ndate, target),
    )
    return cur.fetchone()


def get_percentile_at_entry(cur, ndate: int, ntime: int):
    """Return (value, percentile) for net_gex at ndate/ntime, falling back to nearest ntime."""
    cur.execute(
        """
        SELECT value, percentile
        FROM percentile_history
        WHERE ndate=? AND ntime=? AND metric_name='net_gex'
        ORDER BY id DESC LIMIT 1
        """,
        (ndate, ntime),
    )
    row = cur.fetchone()
    if row:
        return row
    cur.execute(
        """
        SELECT value, percentile
        FROM percentile_history
        WHERE ndate=? AND metric_name='net_gex'
        ORDER BY ABS(ntime - ?) ASC, id DESC LIMIT 1
        """,
        (ndate, ntime),
    )
    return cur.fetchone()


def get_spx_price_at(cur, ndate: int, at_time: datetime):
    """Return (ntime, close) for the SPX 5-min bar at or before at_time on ndate."""
    target = time_to_ntime(at_time)
    cur.execute(
        """
        SELECT ntime, close
        FROM spx_ohlc_5min
        WHERE ndate=? AND ntime<=? AND close IS NOT NULL
        ORDER BY ntime DESC LIMIT 1
        """,
        (ndate, target),
    )
    return cur.fetchone()


def get_vix_at_entry(cur, ndate: int, entry_time: datetime):
    """Return (ntime, close) for the VIX bar at or before entry_time."""
    target = time_to_ntime(entry_time)
    cur.execute(
        """
        SELECT ntime, close
        FROM vix_5min
        WHERE ndate=? AND ntime<=? AND close IS NOT NULL
        ORDER BY ntime DESC LIMIT 1
        """,
        (ndate, target),
    )
    return cur.fetchone()


# Alias: get_vix_at_entry is generic over any datetime, not just trade entries.
get_vix_at = get_vix_at_entry


def _read_csv_header(path: Path):
    try:
        with open(path, newline='', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            return next(reader, [])
    except Exception:
        return []


def find_position_log(bot_dir: Path) -> Path:
    """Auto-detect the Option Alpha position-log CSV inside a bot folder.

    Skips config exports and our own enriched-output files.
    Raises FileNotFoundError / ValueError if none or multiple candidates are found.
    """
    candidates = []
    for path in sorted(bot_dir.glob('*.csv')):
        if '_hmm_enriched' in path.stem:
            continue
        header = set(_read_csv_header(path))
        if (POSITION_LOG_REQUIRED_COLUMNS.issubset(header) or
                POSITION_LOG_ALTERNATIVE_COLUMNS.issubset(header)):
            candidates.append(path)
    if not candidates:
        raise FileNotFoundError(
            f"No position-log CSV found in {bot_dir} "
            f"(expected columns: {sorted(POSITION_LOG_REQUIRED_COLUMNS)} "
            f"or {sorted(POSITION_LOG_ALTERNATIVE_COLUMNS)})"
        )
    if len(candidates) > 1:
        for preferred in ('positions - backtest.csv', 'positions.csv'):
            exact = [p for p in candidates if p.name.lower() == preferred]
            if exact:
                return exact[0]
        raise ValueError(f"Multiple candidate position-log CSVs found in {bot_dir}: {[str(p) for p in candidates]}. Please keep only one.")
    return candidates[0]


def find_config_files(bot_dir: Path):
    """Auto-detect scanner/bot configuration export CSVs inside a bot folder."""
    configs = []
    for path in sorted(bot_dir.glob('*.csv')):
        header = set(_read_csv_header(path))
        if CONFIG_REQUIRED_COLUMNS.issubset(header):
            configs.append(path)
    return configs


def parse_strikes_from_description(description: str):
    """Extract numeric strike prices from a position description string.

    e.g. "-7,425 call, +7,435 call" -> [7425.0, 7435.0]
    """
    if not description:
        return []
    cleaned = description.replace(',', '')
    return [float(m) for m in re.findall(r'(\d+(?:\.\d+)?)', cleaned)]


def parse_legs_signed(description: str):
    """Extract (sign, strike, option_type) legs from a position description.

    e.g. "-7,425 call, +7,435 call" -> [('-', 7425.0, 'call'), ('+', 7435.0, 'call')]
    e.g. "+7,425 put, -7,430 put, -7,440 call, +7,445 call" -> 4 legs (iron condor)

    Sign convention: '-' means we are short (sold) that leg, '+' means long (bought).
    """
    if not description:
        return []
    cleaned = description.replace(',', '')
    return [
        (sign, float(strike), opt_type.lower())
        for sign, strike, opt_type in re.findall(r'([+-])\s*(\d+(?:\.\d+)?)\s*(call|put)', cleaned, re.IGNORECASE)
    ]


def _normalize_position_row(r: dict) -> dict:
    """Map newer Option Alpha export column names to the canonical schema."""
    r = dict(r)
    if 'Opened' in r:
        try:
            open_dt = datetime.strptime(r['Opened'], '%b %d, %Y %I:%M%p')
            r['openDate'] = open_dt.strftime('%Y-%m-%d %H:%M:%S')
        except Exception:
            pass
    if 'Closed' in r:
        try:
            close_dt = datetime.strptime(r['Closed'], '%b %d, %Y %I:%M%p')
            r['closeDate'] = close_dt.strftime('%Y-%m-%d %H:%M:%S')
        except Exception:
            pass
    if 'P/L' in r:
        r['pnl'] = r['P/L']
    if 'Status' in r:
        r['status'] = r['Status']
    if 'Type' in r:
        r['type'] = r['Type']
    if 'Symbol' in r:
        r['symbol'] = r['Symbol']
        if not r.get('botName'):
            r['botName'] = r['Symbol']
    if 'Quantity' in r:
        r['quantity'] = r['Quantity']
    if 'Open Price' in r:
        r['openPrice'] = r['Open Price']
    if 'Close Price' in r:
        r['closePrice'] = r['Close Price']
    if 'Premium' in r:
        r['premium'] = r['Premium']
    if 'Risk' in r:
        r['risk'] = r['Risk']
    if 'ROR' in r:
        # ROR is stored as a percentage figure (e.g. -100, 488.97); convert to decimal.
        try:
            ror_dec = float(r['ROR'].replace(',', '').replace('%', '')) / 100.0
        except Exception:
            ror_dec = r['ROR']
        r['ror'] = ror_dec
        r['returnPct'] = ror_dec
    if 'Price at Open' in r:
        r['underlyingOpen'] = r['Price at Open']
    if 'Price at Close' in r:
        r['underlyingClose'] = r['Price at Close']
    if 'Exp' in r:
        try:
            exp_dt = datetime.strptime(r['Exp'], '%b %d, %Y')
            r['expiration'] = exp_dt.strftime('%Y-%m-%d')
        except Exception:
            r['expiration'] = r['Exp']
    if 'Legs' in r:
        r['description'] = r['Legs']
    return r


def load_positions(path: Path):
    """Generic Option Alpha position-log loader. Tolerates missing optional columns."""
    rows = []
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for raw in reader:
            r = _normalize_position_row(raw)
            CLOSED_STATUSES = {'closed', 'expired', 'touch', 'profits', 'loss', 'win', 'stopped', 'assigned'}
            if (r.get('status') or '').strip().lower() not in CLOSED_STATUSES:
                continue
            try:
                dt = datetime.strptime(r['openDate'], '%Y-%m-%d %H:%M:%S')
            except Exception:
                continue
            try:
                close_dt = datetime.strptime(r['closeDate'], '%Y-%m-%d %H:%M:%S') if r.get('closeDate') else None
            except Exception:
                close_dt = None

            def _f(key):
                val = r.get(key)
                try:
                    return float(val) if val not in (None, '') else None
                except ValueError:
                    return None

            rows.append({
                'bot_name': r.get('botName') or r.get('bot_name'),
                'botName': r.get('botName') or r.get('bot_name'),
                'date': dt.date(),
                'ndate': int(dt.strftime('%Y%m%d')),
                'entry_time': dt,
                'close_time': close_dt,
                'openDate': r.get('openDate'),
                'closeDate': r.get('closeDate'),
                'type': r.get('type'),
                'description': r.get('description'),
                'symbol': r.get('symbol'),
                'status': r.get('status'),
                'quantity': _f('quantity'),
                'pnl': _f('pnl'),
                'ror': _f('ror'),
                'returnPct': _f('returnPct'),
                'risk': _f('risk'),
                'openPrice': _f('openPrice'),
                'closePrice': _f('closePrice'),
                'premium': _f('premium'),
                'underlyingOpen': _f('underlyingOpen'),
                'underlyingClose': _f('underlyingClose'),
                'expiration': r.get('expiration'),
                'tags': r.get('tags'),
                'strikes': parse_strikes_from_description(r.get('description')),
                'legs': parse_legs_signed(r.get('description')),
            })
    return rows


def discover_all_bot_dirs(bots_root: Path = BOTS_ROOT):
    """Return every subfolder of bots_root that contains an auto-detectable position log."""
    result = []
    for child in sorted(bots_root.iterdir()):
        if not child.is_dir():
            continue
        try:
            find_position_log(child)
        except (FileNotFoundError, ValueError):
            continue
        result.append(child)
    return result


def find_cross_bot_overlaps(this_bot_dir: Path, this_trades: list, bots_root: Path = BOTS_ROOT, minutes_window: int = 10):
    """Flag trades in this_trades that share a date + an overlapping strike + a close
    entry time with a trade from a DIFFERENT bot folder.

    Returns a dict mapping the index in this_trades to a list of overlap descriptions.
    """
    overlaps = {}
    other_dirs = [d for d in discover_all_bot_dirs(bots_root) if d.resolve() != this_bot_dir.resolve()]

    other_trades_by_dir = {}
    skipped_dirs = []
    for other_dir in other_dirs:
        def _load():
            other_path = find_position_log(other_dir)
            return load_positions(other_path)
        trades, error = read_with_retry(_load)
        if error is not None:
            skipped_dirs.append((other_dir.name, str(error)))
            continue
        other_trades_by_dir[other_dir.name] = trades
    if skipped_dirs:
        print(
            "WARNING: could not read the following bot folders for cross-bot overlap "
            f"comparison (excluded from this run's overlap results): {skipped_dirs}"
        )

    for i, trade in enumerate(this_trades):
        matches = []
        for other_name, other_trades in other_trades_by_dir.items():
            for other in other_trades:
                if other['ndate'] != trade['ndate']:
                    continue
                minute_gap = abs((other['entry_time'] - trade['entry_time']).total_seconds()) / 60.0
                if minute_gap > minutes_window:
                    continue
                shared_strikes = set(trade['strikes']) & set(other['strikes'])
                if shared_strikes:
                    matches.append(
                        f"{other_name} entered {other['entry_time'].strftime('%H:%M:%S')} "
                        f"(±{minute_gap:.0f} min), shared strike(s) {sorted(shared_strikes)}"
                    )
        if matches:
            overlaps[i] = matches
    return overlaps
