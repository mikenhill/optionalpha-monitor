import sqlite3
import json
from datetime import datetime

DB_PATH = 'gex.db'
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

ndate = 20260728

print(f"=== Tables in {DB_PATH} ===")
cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
for row in cur.fetchall():
    print(row['name'])

print()
print(f"=== Snapshot data for {ndate} (2026-07-28) ===")

# gex_strike_window
print("\n-- gex_strike_window --")
cur.execute("PRAGMA table_info(gex_strike_window)")
cols = [r['name'] for r in cur.fetchall()]
print(f"Columns: {', '.join(cols)}")
cur.execute("""
    SELECT ndate, ntime, symbol, source, price, hmm_state, hmm_label, flip, hmm_model_version
    FROM gex_strike_window
    WHERE ndate = ?
    ORDER BY ntime
""", (ndate,))
rows = cur.fetchall()
print(f"Rows for {ndate}: {len(rows)}")
if rows:
    for r in rows:
        t = f"{r['ntime']:04d}"
        print(f"  {r['ndate']} {t[:2]}:{t[2:]}  price={r['price']}  source={r['source']}  hmm_state={r['hmm_state']}  label={r['hmm_label']}  flip={r['flip']}  model={r['hmm_model_version']}")

# hmm_model
print("\n-- hmm_model --")
cur.execute("PRAGMA table_info(hmm_model)")
cols = [r['name'] for r in cur.fetchall()]
print(f"Columns: {', '.join(cols)}")

# percentile_history
print("\n-- percentile_history --")
cur.execute("PRAGMA table_info(percentile_history)")
cols = [r['name'] for r in cur.fetchall()]
print(f"Columns: {', '.join(cols)}")
cur.execute("""
    SELECT * FROM percentile_history
    WHERE ndate = ?
    ORDER BY ntime
""", (ndate,))
rows = cur.fetchall()
print(f"Rows for {ndate}: {len(rows)}")
if rows:
    for i, r in enumerate(rows):
        t = f"{r['ntime']:04d}"
        print(f"  {r['ndate']} {t[:2]}:{t[2:]}  metric={r['metric_name']}  value={r['value']:.4f}  percentile={r['percentile']:.2f}")
        if i >= 5:
            print("  ...")
            break

# spx_ohlc_5min
print("\n-- spx_ohlc_5min --")
cur.execute("PRAGMA table_info(spx_ohlc_5min)")
cols = [r['name'] for r in cur.fetchall()]
print(f"Columns: {', '.join(cols)}")
cur.execute("""
    SELECT * FROM spx_ohlc_5min
    WHERE ndate = ?
    ORDER BY ntime
""", (ndate,))
rows = cur.fetchall()
print(f"Rows for {ndate}: {len(rows)}")
if rows:
    for i, r in enumerate(rows):
        t = f"{r['ntime']:04d}"
        print(f"  {r['ndate']} {t[:2]}:{t[2:]}  open={r['open']}  high={r['high']}  low={r['low']}  close={r['close']}")
        if i >= 4:
            print("  ...")
            break

# vix_5min
print("\n-- vix_5min --")
cur.execute("PRAGMA table_info(vix_5min)")
cols = [r['name'] for r in cur.fetchall()]
print(f"Columns: {', '.join(cols)}")
cur.execute("""
    SELECT * FROM vix_5min
    WHERE ndate = ?
    ORDER BY ntime
""", (ndate,))
rows = cur.fetchall()
print(f"Rows for {ndate}: {len(rows)}")
if rows:
    for i, r in enumerate(rows):
        t = f"{r['ntime']:04d}"
        print(f"  {r['ndate']} {t[:2]}:{t[2:]}  open={r['open']}  high={r['high']}  low={r['low']}  close={r['close']}")
        if i >= 4:
            print("  ...")
            break

# live_analysis
print("\n-- live_analysis --")
cur.execute("PRAGMA table_info(live_analysis)")
cols = [r['name'] for r in cur.fetchall()]
print(f"Columns: {', '.join(cols)}")
cur.execute("""
    SELECT * FROM live_analysis
    WHERE ndate = ?
    ORDER BY ntime
""", (ndate,))
rows = cur.fetchall()
print(f"Rows for {ndate}: {len(rows)}")
if rows:
    for i, r in enumerate(rows):
        t = f"{r['ntime']:04d}"
        print(f"  {r['ndate']} {t[:2]}:{t[2:]}  {dict(r)}")
        if i >= 2:
            print("  ...")
            break

# daily_narratives
print("\n-- daily_narratives --")
cur.execute("PRAGMA table_info(daily_narratives)")
cols = [r['name'] for r in cur.fetchall()]
print(f"Columns: {', '.join(cols)}")
cur.execute("""
    SELECT * FROM daily_narratives
    WHERE ndate = ?
""", (ndate,))
rows = cur.fetchall()
print(f"Rows for {ndate}: {len(rows)}")
if rows:
    for r in rows:
        print(f"  {dict(r)}")

# ml_labels
print("\n-- ml_labels --")
cur.execute("PRAGMA table_info(ml_labels)")
cols = [r['name'] for r in cur.fetchall()]
print(f"Columns: {', '.join(cols)}")
cur.execute("""
    SELECT * FROM ml_labels
    WHERE ndate = ?
    ORDER BY ntime
""", (ndate,))
rows = cur.fetchall()
print(f"Rows for {ndate}: {len(rows)}")

# magnet_days
print("\n-- magnet_days --")
cur.execute("PRAGMA table_info(magnet_days)")
cols = [r['name'] for r in cur.fetchall()]
print(f"Columns: {', '.join(cols)}")
cur.execute("""
    SELECT * FROM magnet_days
    WHERE ndate = ?
""", (ndate,))
rows = cur.fetchall()
print(f"Rows for {ndate}: {len(rows)}")

conn.close()
