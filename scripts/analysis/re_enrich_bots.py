import csv
import json
import re
import sqlite3
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from controllers.gex_calculations import (
    calculate_net_gex,
    calculate_kcs,
    calculate_dominance,
    calculate_key_strike_stats,
    calculate_total_gex,
    calculate_gex_profile_metrics,
)

DB_PATH = ROOT / 'gex.db'
BOTS_ROOT = ROOT / 'bots'

OUTPUT_COLUMNS = [
    'botName', 'type', 'description', 'symbol', 'status', 'quantity',
    'openPrice', 'closePrice', 'premium', 'pnl', 'openDate', 'closeDate',
    'underlyingOpen', 'underlyingClose', 'entry_time', 'entry_date',
    'hmm_ntime', 'hmm_state', 'hmm_label', 'hmm_version',
    'net_gex_b', 'net_gex_sign', 'net_gex_pct', 'net_gex_pct_bucket',
    'vix', 'vix_bucket', 'cross_bot_overlap',
    'gex_total_pct', 'gex_above_pct', 'gex_above_call_pct',
    'gex_profile_combined', 'gex_profile', 'hmm_dominance', 'hmm_kcs',
    'hmm_key_call_vol', 'hmm_key2_call_vol', 'hmm_total_put_gex',
]


def parse_entry_datetime(row: dict):
    """Return (ndate, ntime) from the TSV row."""
    # Prefer the already-parsed entry columns if present
    entry_date = row.get('entry_date') or row.get('openDate')
    ntime_str = row.get('entry_ntime')
    if ntime_str:
        try:
            ntime = int(ntime_str)
            if entry_date:
                try:
                    ndate = int(datetime.strptime(entry_date, '%Y-%m-%d').strftime('%Y%m%d'))
                except Exception:
                    # fallback to parsing the full openDate
                    dt = datetime.strptime(row.get('openDate', entry_date), '%Y-%m-%d %H:%M:%S')
                    ndate = int(dt.strftime('%Y%m%d'))
            else:
                dt = datetime.strptime(row.get('openDate', ''), '%Y-%m-%d %H:%M:%S')
                ndate = int(dt.strftime('%Y%m%d'))
            return ndate, ntime
        except ValueError:
            pass
    # Fallback: parse openDate datetime string
    entry_time = row.get('entry_time_et') or row.get('openDate')
    if not entry_time:
        return None, None
    try:
        dt = datetime.strptime(entry_time, '%Y-%m-%d %H:%M:%S')
    except Exception:
        return None, None
    return int(dt.strftime('%Y%m%d')), dt.hour * 100 + dt.minute


def pct_rank(value, values):
    if not values:
        return 0.0
    return round(sum(v <= value for v in values) / len(values) * 100, 1)


def main():
    search_root = BOTS_ROOT
    if len(sys.argv) > 1:
        arg = Path(sys.argv[1])
        if not arg.is_absolute():
            arg = Path.cwd() / arg
        if arg.is_dir():
            search_root = arg
        else:
            print(f'Bot directory not found: {arg}')
            return

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Pre-build total_abs_gex history by ntime for GEX total percentile
    total_abs_by_ntime = defaultdict(list)
    for ntime, total_abs in cur.execute(
        "SELECT ntime, total_abs_gex FROM gex_profile_metrics "
        "WHERE symbol='SPX' AND source='gex' AND ntime>=935"
    ):
        if total_abs is not None:
            total_abs_by_ntime[ntime].append(total_abs)

    tsv_paths = sorted(set(
        list(search_root.rglob('*_hmm_enriched_v3.tsv')) +
        list(search_root.rglob('*_hmm_enriched.tsv'))
    ))
    if not tsv_paths:
        print(f'No *_hmm_enriched*.tsv files found under {search_root}')
        return

    for tsv_path in tsv_paths:
        print(f'Re-enriching: {tsv_path}')
        slug = re.sub(r'_hmm_enriched(_v3)?$', '', tsv_path.stem)
        out_path = tsv_path.parent / f'{slug}_hmm_enriched_retrained_v3.tsv'

        with open(tsv_path, newline='', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f, delimiter='\t')
            rows = list(reader)
            fieldnames = list(reader.fieldnames) if reader.fieldnames else []

        with open(out_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS, delimiter='\t', extrasaction='ignore')
            writer.writeheader()

            for row in rows:
                ndate, ntime = parse_entry_datetime(row)
                defaults = {
                    'gex_total_pct': '',
                    'gex_above_pct': '',
                    'gex_above_call_pct': '',
                    'gex_profile_combined': '',
                    'gex_profile': '',
                    'hmm_dominance': '',
                    'hmm_kcs': '',
                    'hmm_key_call_vol': '',
                    'hmm_key2_call_vol': '',
                    'hmm_total_put_gex': '',
                }

                if not ndate or not ntime:
                    row.update(defaults)
                    writer.writerow(row)
                    continue

                # Get the closest HMM-labelled and data-bearing snapshot at or before entry
                cur.execute(
                    """
                    SELECT ntime, hmm_state, hmm_label, hmm_model_version, data, price
                    FROM gex_strike_window
                    WHERE ndate=? AND ntime<=? AND symbol='SPX' AND source='gex' AND hmm_label IS NOT NULL AND data IS NOT NULL
                    ORDER BY ntime DESC LIMIT 1
                    """,
                    (ndate, ntime),
                )
                snap = cur.fetchone()
                if not snap:
                    cur.execute(
                        """
                        SELECT ntime, hmm_state, hmm_label, hmm_model_version, data, price
                        FROM gex_strike_window
                        WHERE ndate=? AND ntime>? AND symbol='SPX' AND source='gex' AND hmm_label IS NOT NULL AND data IS NOT NULL
                        ORDER BY ntime ASC LIMIT 1
                        """,
                        (ndate, ntime),
                    )
                    snap = cur.fetchone()

                if snap:
                    snap_ntime, hmm_state, hmm_label, hmm_version, data_json, uprice = snap
                    defaults['hmm_ntime'] = snap_ntime
                    defaults['hmm_state'] = '' if hmm_state is None else hmm_state
                    defaults['hmm_label'] = '' if hmm_label is None else hmm_label
                    defaults['hmm_version'] = '' if hmm_version is None else hmm_version

                    try:
                        strikes = json.loads(data_json)
                    except Exception:
                        strikes = []

                    if strikes and uprice:
                        # GEX profile (pre-computed table, fallback to live calc if missing)
                        cur.execute(
                            """
                            SELECT total_abs_gex, gex_above_pct, gex_above_call_pct, gex_profile_combined
                            FROM gex_profile_metrics
                            WHERE ndate=? AND ntime=? AND symbol='SPX' AND source='gex'
                            """,
                            (ndate, snap_ntime),
                        )
                        profile_row = cur.fetchone()
                        if profile_row:
                            total_abs, gex_above_pct, gex_above_call_pct, gex_profile_combined = profile_row
                            history = total_abs_by_ntime.get(snap_ntime, [])
                            gex_total_pct = pct_rank(total_abs, history) if total_abs is not None and history else ''
                            defaults['gex_total_pct'] = gex_total_pct if gex_total_pct != '' else ''
                            defaults['gex_above_pct'] = gex_above_pct if gex_above_pct is not None else ''
                            defaults['gex_above_call_pct'] = gex_above_call_pct if gex_above_call_pct is not None else ''
                            defaults['gex_profile_combined'] = gex_profile_combined if gex_profile_combined is not None else ''
                            if gex_total_pct != '':
                                defaults['gex_profile'] = f"{gex_total_pct} / {gex_above_pct}A / {gex_above_call_pct}C"
                        else:
                            profile = calculate_gex_profile_metrics(strikes, uprice)
                            history = total_abs_by_ntime.get(snap_ntime, [])
                            gex_total_pct = pct_rank(profile['total_abs_gex'], history) if history else 0
                            defaults.update({
                                'gex_total_pct': gex_total_pct,
                                'gex_above_pct': profile['gex_above_pct'],
                                'gex_above_call_pct': profile['gex_above_call_pct'],
                                'gex_profile_combined': 0,
                                'gex_profile': f"{gex_total_pct} / {profile['gex_above_pct']}A / {profile['gex_above_call_pct']}C",
                            })

                        # HMM features (new 5-feature set)
                        key_stats = calculate_key_strike_stats(strikes, uprice)
                        total_gex = calculate_total_gex(strikes)
                        defaults.update({
                            'hmm_dominance': round(calculate_dominance(strikes, uprice), 4),
                            'hmm_kcs': round(calculate_kcs(strikes, uprice), 4),
                            'hmm_key_call_vol': round(key_stats.get('key_call_vol', 0) / 1e3, 2),
                            'hmm_key2_call_vol': round(key_stats.get('key2_call_vol', 0) / 1e3, 2),
                            'hmm_total_put_gex': round(total_gex.get('total_put_gex', 0) / 1e9, 4),
                        })

                row.update(defaults)
                writer.writerow(row)

        print(f'  wrote: {out_path}')

    conn.close()
    print('Done.')


if __name__ == '__main__':
    main()
