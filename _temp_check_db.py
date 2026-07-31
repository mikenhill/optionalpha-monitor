import sqlite3, os
for db_file in ['gex.db', 'gex_data.db']:
    if not os.path.exists(db_file):
        print(f"{db_file}: does not exist")
        continue
    conn = sqlite3.connect(db_file)
    cur = conn.cursor()
    print(f"\n=== {db_file} ===")
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in cur.fetchall()]
    print("tables:", tables)
    for tbl in ['gex_strike_window', 'gex_snapshots', 'live_captures', 'percentile_history', 'vix_5min', 'spx_ohlc_5min']:
        if tbl in tables:
            try:
                row = cur.execute(f"SELECT MIN(ndate), MAX(ndate), COUNT(*) FROM {tbl}").fetchone()
                print(f"{tbl}: {row}")
            except Exception as e:
                print(f"{tbl}: error {e}")
    conn.close()
