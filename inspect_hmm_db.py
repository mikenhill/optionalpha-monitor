import sqlite3
from pathlib import Path

db_path = Path('gex.db')
print('DB exists:', db_path.exists(), db_path.resolve())

conn = sqlite3.connect('gex.db')
cur = conn.cursor()

print('\nTables:')
for row in cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    print(' ', row[0])

print('\nsnapshot columns:')
for row in cur.execute('PRAGMA table_info(snapshot)'):
    print(' ', row)

print('\ngex_strike_window columns:')
for row in cur.execute('PRAGMA table_info(gex_strike_window)'):
    print(' ', row)

print('\nSample HMM rows from gex_strike_window:')
for row in cur.execute('SELECT ndate, ntime, hmm_state, hmm_label, hmm_model_version FROM gex_strike_window WHERE hmm_label IS NOT NULL ORDER BY ndate DESC, ntime DESC LIMIT 10'):
    print(' ', row)

print('\nHMM date range:')
for row in cur.execute('SELECT MIN(ndate), MAX(ndate), COUNT(*) FROM gex_strike_window WHERE hmm_label IS NOT NULL'):
    print(' ', row)

print('\nHMM labels distribution:')
for row in cur.execute('SELECT hmm_label, COUNT(*) FROM gex_strike_window WHERE hmm_label IS NOT NULL GROUP BY hmm_label ORDER BY COUNT(*) DESC'):
    print(' ', row)

trade_dates = [20260520, 20260526, 20260527, 20260529, 20260601, 20260602,
               20260608, 20260611, 20260612, 20260616, 20260622, 20260624,
               20260630, 20260706, 20260707, 20260708, 20260709, 20260710,
               20260715, 20260716, 20260720, 20260721, 20260723, 20260724]
print('\nHMM availability for ORB-60 trade dates:')
for d in trade_dates:
    cur.execute('SELECT COUNT(*) FROM gex_strike_window WHERE ndate=? AND hmm_label IS NOT NULL', (d,))
    cnt = cur.fetchone()[0]
    print(' ', d, cnt, 'rows with HMM')

print('\npercentile_history columns:')
for row in cur.execute('PRAGMA table_info(percentile_history)'):
    print(' ', row)

print('\nSample percentile_history rows for net_gex:')
for row in cur.execute("SELECT * FROM percentile_history WHERE metric_name='net_gex' ORDER BY ndate DESC, ntime DESC LIMIT 5"):
    print(' ', row)

print('\nSample gex_strike_window data JSON (first 300 chars):')
for row in cur.execute('SELECT ndate, ntime, SUBSTR(data,1,300) FROM gex_strike_window WHERE ndate=20260710 ORDER BY ntime DESC LIMIT 2'):
    print(' ', row)
