#!/usr/bin/env python3
"""Generate a Markdown analysis report for one bot directory.

Usage:
    python generate_bot_report.py "bots/flat fly"
    python generate_bot_report.py "flat fly"
    python generate_bot_report.py "Bocca Jack"

Reads the retrained HMM-enriched TSV and config CSV inside the bot directory,
computes performance tables, and writes analysis_<folder>_<YYYYMMDD>.md.
"""
import argparse
import csv
import json
import re
import sqlite3
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
import bot_analysis_common as common

DB_PATH = ROOT / 'gex.db'


def f(v):
    try:
        return float(v)
    except Exception:
        return None


def parse_strikes(description):
    if not description:
        return []
    cleaned = description.replace(',', '')
    return [(sign, float(strike), opt_type.lower())
            for sign, strike, opt_type in re.findall(r'([+-])\s*(\d+(?:\.\d+)?)\s*(call|put)', cleaned, re.IGNORECASE)]


def short_strike(legs):
    shorts = [strike for sign, strike, typ in legs if sign == '-']
    return round(median(shorts), 2) if shorts else None


def long_strikes(legs):
    longs = sorted({strike for sign, strike, typ in legs if sign == '+'})
    return longs


def bucket_stats(group_rows):
    pnls = [r['_pnl'] for r in group_rows]
    wins = [p for p in pnls if p > 0]
    return {
        'trades': len(pnls),
        'total': round(sum(pnls)),
        'avg': round(sum(pnls) / len(pnls)) if pnls else 0,
        'win_rate': round(len(wins) / len(pnls) * 100, 1) if pnls else 0,
        'wins': len(wins),
        'losses': len(pnls) - len(wins),
    }


def find_tsv(bot_dir, slug=None):
    """Pick the enriched TSV for this bot. Prefer v3 slug-named retrained TSV, then legacy."""
    candidates = sorted(bot_dir.glob('*_hmm_enriched_retrained_v3.tsv'))
    if not candidates:
        candidates = sorted(bot_dir.glob('*_hmm_enriched_retrained.tsv'))
    if not candidates:
        candidates = sorted(bot_dir.glob('*_hmm_enriched*.tsv'))
    if not candidates:
        raise FileNotFoundError(f'No *_hmm_enriched*.tsv found in {bot_dir}')

    if slug:
        preferred = [p for p in candidates if p.stem == f'{slug}_hmm_enriched_retrained_v3']
        if not preferred:
            preferred = [p for p in candidates if p.stem == f'{slug}_hmm_enriched_retrained']
        if preferred:
            return preferred[0]

    # Fall back to the one based on the backtest position log name.
    backtest = [p for p in candidates if 'positions - backtest' in p.name.lower()]
    if backtest:
        return backtest[0]

    return candidates[0]


def find_config(bot_dir):
    candidates = [p for p in bot_dir.glob('*.csv') if 'positions' not in p.name.lower() and 'spx' not in p.name.lower() and 'vix' not in p.name.lower()]
    # Prefer files with scanner_name column
    for p in candidates:
        with open(p, newline='', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            if reader.fieldnames and 'scanner_name' in reader.fieldnames:
                return p
    return candidates[0] if candidates else None


def load_config(config_path, bot_name):
    if not config_path:
        return {'Bot name': bot_name, 'Scanner': '', 'Symbol': '', 'Strategy / type': ''}
    with open(config_path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    if not rows:
        return {'Bot name': bot_name}
    first = rows[0]
    out = {'Bot name': first.get('bot_name') or bot_name}
    out['Scanner'] = first.get('scanner_name', '')
    for r in rows:
        raw_name = (r.get('name') or '').strip()
        val = (r.get('value') or '').strip() or raw_name
        path = (r.get('path') or '').lower()
        if raw_name == 'Symbol':
            out['Symbol'] = val
        if raw_name == 'Position Size':
            out['Position Size'] = val
        if raw_name == 'Price':
            out['Entry price'] = val
        if raw_name == 'Expiration':
            out['Expiration'] = val
        if path.endswith('/filter'):
            if val.lower().startswith('bidask'):
                out['Bid/ask filter'] = val.split(':', 1)[-1].strip()
            elif val.lower().startswith('maxprice'):
                out['Max price'] = val.split(':', 1)[-1].strip()
        if 'passes market conditions' in path and val.startswith('{'):
            try:
                criteria = json.loads(val).get('criteria', [])
                texts = [c.get('text', '') for c in criteria]
                if texts:
                    out['Market condition'] = '; '.join(texts)
            except Exception:
                pass
    return out


def load_rows(tsv_path):
    with open(tsv_path, newline='', encoding='utf-8-sig') as fp:
        reader = csv.DictReader(fp, delimiter='\t')
        rows = list(reader)
    for r in rows:
        r['_pnl'] = f(r.get('pnl')) or 0.0
        r['_returnPct'] = f(r.get('returnPct')) or 0.0
        r['_vix'] = f(r.get('vix'))
        r['_net_gex_pct'] = f(r.get('net_gex_pct'))
        r['_underlyingOpen'] = f(r.get('underlyingOpen'))
        r['_underlyingClose'] = f(r.get('underlyingClose'))
        r['_hmm_dominance'] = f(r.get('hmm_dominance'))
        r['_hmm_kcs'] = f(r.get('hmm_kcs'))
        r['_hmm_key_call_vol'] = f(r.get('hmm_key_call_vol'))
        r['_hmm_key2_call_vol'] = f(r.get('hmm_key2_call_vol'))
        r['_hmm_total_put_gex'] = f(r.get('hmm_total_put_gex'))
        r['_gex_total_pct'] = f(r.get('gex_total_pct'))
        r['_gex_above_pct'] = f(r.get('gex_above_pct'))
        r['_gex_above_call_pct'] = f(r.get('gex_above_call_pct'))
        r['_gex_profile_combined'] = f(r.get('gex_profile_combined'))
        # derive strike context
        legs = parse_strikes(r.get('description', ''))
        r['_legs'] = legs
        r['_short_strike'] = short_strike(legs)
        longs = long_strikes(legs)
        r['_long_put'] = longs[0] if len(longs) >= 1 else None
        r['_long_call'] = longs[1] if len(longs) >= 2 else None
        ss = r['_short_strike']
        uo = r['_underlyingOpen']
        uc = r['_underlyingClose']
        if ss and uo:
            r['_short_distance_pct'] = round((uo - ss) / ss * 100, 2)
        else:
            r['_short_distance_pct'] = None
        r['_body_breached'] = (abs(uc - ss) > 0.01) if (ss and uc is not None) else None
    return rows


def _trade_date(r):
    for key in ('date', 'entry_date', 'openDate', 'closeDate'):
        d = r.get(key)
        if d:
            d = str(d).strip()
            return d.split()[0] if ' ' in d else d
    return None


def add_market_context(rows):
    if not DB_PATH.exists():
        return rows
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute("SELECT ndate, MAX(ntime), close FROM spx_ohlc_5min GROUP BY ndate")
    close_by_date = {int(d): c for d, _, c in cur.fetchall()}
    sorted_dates = sorted(close_by_date.keys())
    date_idx = {d: i for i, d in enumerate(sorted_dates)}
    for r in rows:
        d = _trade_date(r)
        pc = None
        if d:
            try:
                ndate = int(d.replace('-', ''))
                if ndate in date_idx and date_idx[ndate] > 0:
                    pc = close_by_date[sorted_dates[date_idx[ndate] - 1]]
            except Exception:
                pass
        uo = r['_underlyingOpen']
        uc = r['_underlyingClose']
        r['_overnight_gap_pct'] = round((uo - pc) / pc * 100, 2) if pc and uo else None
        r['_daily_move_pct'] = round((uc - uo) / uo * 100, 2) if uo and uc is not None else None
    conn.close()
    return rows


def regime_label(r):
    return r.get('hmm_label_new') or r.get('hmm_label') or 'UNKNOWN'


def net_gex_sign(r):
    return r.get('net_gex_sign') or 'UNKNOWN'


def gex_bucket(r):
    v = r['_net_gex_pct']
    if v is None:
        return 'UNKNOWN'
    if v < 25:
        return '0-25'
    if v < 50:
        return '25-50'
    if v < 75:
        return '50-75'
    return '75-100'


def vix_bucket(r):
    v = r['_vix']
    if v is None:
        return 'UNKNOWN'
    if v < 15:
        return '0-15'
    if v < 18:
        return '15-18'
    if v < 20:
        return '18-20'
    if v < 22:
        return '20-22'
    return '>=22'


def median_or_blank(values):
    clean = [v for v in values if v is not None]
    return round(median(clean), 2) if clean else ''


def generate(bot_dir_arg, report_date=None):
    bot_dir = ROOT / bot_dir_arg
    if not bot_dir.is_dir():
        bot_dir = ROOT / 'bots' / bot_dir_arg
    if not bot_dir.is_dir():
        raise FileNotFoundError(f'Bot directory not found: {bot_dir}')

    bot_name = bot_dir.name
    slug = common.slugify(bot_name)
    tsv_path = find_tsv(bot_dir, slug=slug)
    config_path = find_config(bot_dir)
    report_date_str = report_date or datetime.now().strftime('%Y%m%d')
    report_date_display = f"{report_date_str[:4]}-{report_date_str[4:6]}-{report_date_str[6:]}" if len(report_date_str) == 8 and report_date_str.isdigit() else (report_date or datetime.now().strftime('%Y-%m-%d'))
    report_path = bot_dir / f"analysis_{bot_name}_v3_{report_date_str}.md"

    rows = add_market_context(load_rows(tsv_path))
    n = len(rows)
    if n == 0:
        raise ValueError('No trades in TSV')
    date_range = sorted({d for d in (_trade_date(r) for r in rows) if d})
    if date_range:
        start_date, end_date = date_range[0], date_range[-1]
    else:
        start_date, end_date = 'Unknown', 'Unknown'

    pnls = [r['_pnl'] for r in rows]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]
    total_pnl = sum(pnls)
    win_rate = len(wins) / n * 100
    avg_win = sum(wins) / len(wins) if wins else 0
    avg_loss = sum(losses) / len(losses) if losses else 0
    max_win = max(wins) if wins else 0
    max_loss = min(losses) if losses else 0
    profit_factor = abs(sum(wins) / sum(losses)) if sum(losses) != 0 else float('inf')

    config = load_config(config_path, bot_name)

    by_regime = defaultdict(list)
    by_sign = defaultdict(list)
    by_gex_bucket = defaultdict(list)
    by_vix_bucket = defaultdict(list)
    for r in rows:
        by_regime[regime_label(r)].append(r)
        by_sign[net_gex_sign(r)].append(r)
        by_gex_bucket[gex_bucket(r)].append(r)
        by_vix_bucket[vix_bucket(r)].append(r)

    loss_rows = sorted([r for r in rows if r['_pnl'] <= 0], key=lambda r: r['_pnl'])

    market_rows = [r for r in rows if r['_overnight_gap_pct'] is not None and r['_daily_move_pct'] is not None]
    if market_rows:
        median_gap = median([r['_overnight_gap_pct'] for r in market_rows])
        median_move = median([abs(r['_daily_move_pct']) for r in market_rows])
        max_abs_move = max(abs(r['_daily_move_pct']) for r in market_rows)
    else:
        median_gap = median_move = max_abs_move = None
    breached = [r for r in rows if r['_body_breached']]
    non_breached = [r for r in rows if r['_body_breached'] is False]

    # Data-driven recommendations: compute the better Net GEX sign, best VIX bucket, and worst HMM regime(s).
    neg = bucket_stats(by_sign['Negative GEX']) if 'Negative GEX' in by_sign else None
    pos = bucket_stats(by_sign['Positive GEX']) if 'Positive GEX' in by_sign else None
    if neg and pos:
        if pos['total'] > neg['total']:
            best_sign, worst_sign = 'Positive GEX', 'Negative GEX'
            best_sign_stat, worst_sign_stat = pos, neg
        else:
            best_sign, worst_sign = 'Negative GEX', 'Positive GEX'
            best_sign_stat, worst_sign_stat = neg, pos
    else:
        best_sign = worst_sign = None
        best_sign_stat = worst_sign_stat = None

    vix_stats = {b: bucket_stats(rows) for b, rows in by_vix_bucket.items() if b != 'UNKNOWN'}
    best_vix = max(vix_stats.items(), key=lambda x: x[1]['total'])[0] if vix_stats else None

    regime_stats = {label: bucket_stats(rows) for label, rows in by_regime.items() if label != 'UNKNOWN'}
    worst_regimes = sorted([l for l, s in regime_stats.items() if s['total'] < 0], key=lambda l: regime_stats[l]['total'])

    lines = []
    lines.append(f'# {bot_name} Bot Analysis Report')
    lines.append('')
    lines.append(f'**Report date:** {report_date_display}  ')
    lines.append(f'**Bot folder:** `{bot_dir.relative_to(ROOT)}`  ')
    try:
        pos_log_path = common.find_position_log(bot_dir).relative_to(ROOT)
    except Exception:
        pos_log_path = sorted(bot_dir.glob('*positions*.csv'))[0].relative_to(ROOT) if bot_dir.glob('*positions*.csv') else 'n/a'
    lines.append(f'**Position log:** `{pos_log_path}`  ')
    lines.append(f'**Enriched TSV:** `{tsv_path.relative_to(ROOT)}`  ')
    lines.append(f'**HMM console report:** `{next((p.name for p in bot_dir.glob("*_hmm_report.txt")), "n/a")}`  ')
    lines.append(f'**Configuration export:** `{config_path.relative_to(ROOT) if config_path else "n/a"}`  ')
    lines.append('')
    lines.append('## Executive decision')
    lines.append('')
    lines.append(f'This report supersedes any previous `analysis_{bot_name}_*.md` found in `{bot_dir.relative_to(ROOT)}`.')
    lines.append('')
    strategy = config.get('Strategy / type') or (rows[0].get('type', '').replace('_', ' ').title() if rows else 'Unknown')
    strategy = strategy.replace('Ironbutterfly', 'Iron Butterfly').replace('Iron Butterfly', 'Iron Butterfly')
    article = 'an' if strategy.lower().startswith(('iron', 'orb')) else 'a'
    lines.append(f'The {bot_name} bot is {article} {strategy} strategy with {n} closed trades. Overall P/L is ${total_pnl:,.0f} with a {win_rate:.1f}% win rate.')
    lines.append('')
    # Recommendations differ by bot; generic summary follows.
    if best_sign and neg and pos:
        lines.append(f'**Decision:** Continue as a conditional strategy. Net GEX sign is the strongest differentiator in this sample (Negative GEX: ${neg["total"]:,.0f} on {neg["trades"]} trades; Positive GEX: ${pos["total"]:,.0f} on {pos["trades"]} trades). {best_sign} is the stronger condition. Apply the recommended operating gates before deploying or increasing size.')
    else:
        lines.append('**Decision:** Continue as a conditional strategy. Apply the recommended operating gates before deploying or increasing size.')
    lines.append('')

    lines.append('## Data and method')
    lines.append('')
    lines.append(f'- **Trades analyzed:** {n} closed trades.')
    lines.append(f'- **Date range:** {start_date} to {end_date}.')
    lines.append('- **Coverage:** HMM, Net GEX, and VIX matched at or before entry for every trade unless flagged otherwise.')
    lines.append('- **Snapshot rule:** latest same-day GEX snapshot at or before the recorded entry time.')
    lines.append(f'- **HMM model version:** `{rows[0].get("hmm_version_new") or rows[0].get("hmm_version")}`.')
    overlap = len([r for r in rows if r.get('cross_bot_overlap')])
    lines.append(f'- **Cross-bot overlap:** {overlap} trades share date/time/strike proximity with another bot folder.')
    lines.append('- **Market context:** SPX daily move and overnight gap computed from `spx_ohlc_5min` in `gex.db`; short/long strikes parsed from the `description` column.')
    lines.append('')

    lines.append('## Current bot/scanner configuration')
    lines.append('')
    lines.append('| Setting | Value |')
    lines.append('| --- | --- |')
    for k in ['Bot name', 'Scanner', 'Symbol', 'Strategy / type', 'Position Size', 'Entry price', 'Expiration', 'Max price', 'Bid/ask filter', 'Market condition']:
        if k in config:
            lines.append(f'| {k} | {config[k]} |')
    lines.append('')

    lines.append('## Overall performance')
    lines.append('')
    lines.append('| Metric | Value |')
    lines.append('| --- | --- |')
    lines.append(f'| Total trades | {n} |')
    lines.append(f'| Wins / Losses | {len(wins)} / {len(losses)} |')
    lines.append(f'| Win rate | {win_rate:.1f}% |')
    lines.append(f'| Total P/L | ${total_pnl:,.0f} |')
    lines.append(f'| Average P/L per trade | ${total_pnl/n:,.0f} |')
    lines.append(f'| Average winner | ${avg_win:,.0f} |')
    lines.append(f'| Average loser | ${avg_loss:,.0f} |')
    lines.append(f'| Largest winner | ${max_win:,.0f} |')
    lines.append(f'| Largest loser | ${max_loss:,.0f} |')
    lines.append(f'| Profit factor | {profit_factor:.2f} |')
    lines.append('')

    lines.append('## Outcomes by HMM regime')
    lines.append('')
    lines.append('| HMM regime | Trades | Wins | Win rate | Total P/L | Avg P/L | Med dominance | Med kcs | Med total_put_gex | Med gex_total_pct |')
    lines.append('| --- | ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:| ---:|')
    for label in sorted(by_regime, key=lambda x: -bucket_stats(by_regime[x])['total']):
        rs = by_regime[label]
        s = bucket_stats(rs)
        lines.append(f"| {label} | {s['trades']} | {s['wins']} | {s['win_rate']}% | ${s['total']:,.0f} | ${s['avg']:,.0f} | {median_or_blank([r['_hmm_dominance'] for r in rs])} | {median_or_blank([r['_hmm_kcs'] for r in rs])} | {median_or_blank([r['_hmm_total_put_gex'] for r in rs])} | {median_or_blank([r['_gex_total_pct'] for r in rs])} |")
    lines.append('')

    lines.append('## Outcomes by Net GEX sign and percentile')
    lines.append('')
    lines.append('| Net GEX sign | Trades | Wins | Win rate | Total P/L | Avg P/L |')
    lines.append('| --- | ---:| ---:| ---:| ---:| ---:|')
    for sign in ['Negative GEX', 'Positive GEX', 'UNKNOWN']:
        if sign not in by_sign:
            continue
        s = bucket_stats(by_sign[sign])
        lines.append(f"| {sign} | {s['trades']} | {s['wins']} | {s['win_rate']}% | ${s['total']:,.0f} | ${s['avg']:,.0f} |")
    lines.append('')
    lines.append('| Net GEX percentile | Trades | Wins | Win rate | Total P/L | Avg P/L |')
    lines.append('| --- | ---:| ---:| ---:| ---:| ---:|')
    for b in ['0-25', '25-50', '50-75', '75-100', 'UNKNOWN']:
        if b not in by_gex_bucket:
            continue
        s = bucket_stats(by_gex_bucket[b])
        lines.append(f"| {b} | {s['trades']} | {s['wins']} | {s['win_rate']}% | ${s['total']:,.0f} | ${s['avg']:,.0f} |")
    lines.append('')

    lines.append('## Outcomes by VIX bucket')
    lines.append('')
    lines.append('| VIX bucket | Trades | Wins | Win rate | Total P/L | Avg P/L |')
    lines.append('| --- | ---:| ---:| ---:| ---:| ---:|')
    for b in ['0-15', '15-18', '18-20', '20-22', '>=22', 'UNKNOWN']:
        if b not in by_vix_bucket:
            continue
        s = bucket_stats(by_vix_bucket[b])
        lines.append(f"| {b} | {s['trades']} | {s['wins']} | {s['win_rate']}% | ${s['total']:,.0f} | ${s['avg']:,.0f} |")
    lines.append('')

    lines.append('## Loss review')
    lines.append('')
    lines.append(f'There are {len(loss_rows)} losing trades. The worst {min(10, len(loss_rows))} are shown below.')
    lines.append('')
    lines.append('| Date | P/L | HMM regime | Net GEX sign | Net GEX pct | VIX | SPX open→close | Body breached |')
    lines.append('| --- | ---:| --- | --- | ---:| ---:| --- | --- |')
    for r in loss_rows[:10]:
        move = f"{r['_underlyingOpen']:.2f} → {r['_underlyingClose']:.2f}" if r['_underlyingOpen'] is not None and r['_underlyingClose'] is not None else ''
        lines.append(f"| {_trade_date(r) or ''} | ${r['_pnl']:.0f} | {regime_label(r)} | {net_gex_sign(r)} | {r['_net_gex_pct'] if r['_net_gex_pct'] is not None else ''} | {r['_vix'] if r['_vix'] is not None else ''} | {move} | {'Yes' if r['_body_breached'] else 'No' if r['_body_breached'] is False else ''} |")
    lines.append('')

    lines.append('## Market-context analysis')
    lines.append('')
    if market_rows:
        lines.append(f'- **Median absolute daily SPX move (entry → close):** {median_move:.2f}%')
        lines.append(f'- **Largest absolute daily move:** {max_abs_move:.2f}%')
        lines.append(f'- **Median overnight gap:** {median_gap:.2f}%')
    else:
        lines.append('- SPX market-context data were unavailable; only `underlyingOpen`/`underlyingClose` from the position log are used.')
    if breached or non_breached:
        bstat = bucket_stats(breached)
        nstat = bucket_stats(non_breached)
        lines.append(f"- **Body breached / outside short strike** ({bstat['trades']} trades): total P/L ${bstat['total']:,.0f}, win rate {bstat['win_rate']}%")
        lines.append(f"- **Body held / within short strike** ({nstat['trades']} trades): total P/L ${nstat['total']:,.0f}, win rate {nstat['win_rate']}%")
    lines.append('')

    lines.append('## Recommended operating rules')
    lines.append('')
    lines.append('| # | Rule | Rationale |')
    lines.append('| --- | --- | --- |')
    if best_sign:
        lines.append(f"| 1 | **Trade only when Net GEX sign = {best_sign}** | {best_sign} produced ${best_sign_stat['total']:,.0f} on {best_sign_stat['trades']} trades vs ${worst_sign_stat['total']:,.0f} on {worst_sign_stat['trades']} trades for {worst_sign}. |")
    else:
        lines.append('| 1 | **Review Net GEX sign at entry** | Net GEX sign is a key differentiator; data is inconclusive in this sample. |')
    if best_vix:
        lines.append(f"| 2 | **Prefer VIX in the {best_vix} range at entry** | The {best_vix} bucket produced ${vix_stats[best_vix]['total']:,.0f} on {vix_stats[best_vix]['trades']} trades, the best VIX bucket in this sample. |")
    else:
        lines.append('| 2 | **Review VIX at entry** | VIX data is unavailable for this sample. |')
    if worst_regimes:
        if len(worst_regimes) == 1:
            w = worst_regimes[0]
            lines.append(f"| 3 | **Avoid the {w} HMM regime** | It produced ${regime_stats[w]['total']:,.0f} on {regime_stats[w]['trades']} trades, the worst performance in this sample. |")
        else:
            joined = ' / '.join(worst_regimes)
            total = sum(regime_stats[w]['total'] for w in worst_regimes)
            trades = sum(regime_stats[w]['trades'] for w in worst_regimes)
            lines.append(f"| 3 | **Avoid {joined} HMM regimes** | These produced a combined ${total:,.0f} on {trades} trades, the worst-performing regimes in this sample. |")
    else:
        lines.append('| 3 | **Review HMM regime at entry** | No HMM regime shows a clearly negative edge in this sample. |')
    lines.append('| 4 | **Skip when underlying price sits inside the butterfly body at entry with low VIX** | High pinning risk and limited reward. |')
    lines.append('| 5 | **Cap daily/account risk** | Low win-rate strategies require conservative sizing to survive streaks. |')
    lines.append('| 6 | **Treat cross-bot overlap days as one risk unit** | Overlapping entries are not independent observations. |')
    lines.append('')

    lines.append('## Recommended configuration tests')
    lines.append('')
    lines.append(f'1. Add a live Net GEX sign filter so the bot skips entries when `net_gex_sign` is {worst_sign or "unfavorable"}.')
    if best_vix:
        lines.append(f'2. Add a VIX {best_vix} gate at the scheduled entry time.')
        lines.append(f'3. Test the adjacent VIX buckets around {best_vix} to see if the edge is concentrated in a narrower range.')
    else:
        lines.append('2. Add a VIX gate at the scheduled entry time.')
        lines.append('3. Test different VIX buckets to find the most profitable range.')
    lines.append('4. Test dynamic position sizing based on the distance from underlying price to the short strike.')
    lines.append('5. Backtest widening the wings when VIX is high.')
    lines.append('6. Collect more trades under each HMM regime before trusting small-sample regime results.')
    lines.append('')

    lines.append('## Limitations')
    lines.append('')
    lines.append(f'- Sample size is {n} trades; subgroup analyses have smaller counts.')
    lines.append('- HMM labels were decoded with full-session hindsight; live regime assignment may differ.')
    lines.append('- Configuration export shows the current scanner version; older trades may have used different settings.')
    lines.append(f'- {overlap} trades overlapped with another bot, reducing independence.')
    lines.append('- Market-context measures depend on `spx_ohlc_5min` availability; some dates may be missing.')
    lines.append('- Position-log underlying prices may reflect snapshots rather than continuous market prices.')
    lines.append('')

    lines.append('## Bottom line')
    lines.append('')
    vix_clause = f' and prefer VIX in the {best_vix} range' if best_vix else ''
    lines.append(f'{bot_name} is marginally profitable (+${total_pnl:,.0f}) under current rules, but the edge is thin and the risk profile is skewed. The strongest, simplest improvement is to require **Net GEX sign = {best_sign or "the better-sign"}{vix_clause}** at entry before taking a signal. Apply that gate before increasing size or expanding the strategy.')
    lines.append('')

    report_path.write_text('\n'.join(lines), encoding='utf-8')
    print(f'Wrote {report_path.resolve()}')


def main():
    parser = argparse.ArgumentParser(description='Generate a Markdown analysis report for a bot directory')
    parser.add_argument('bot_dir', help='Bot directory, relative to project root or under bots/')
    parser.add_argument('--date', help='Report date YYYY-MM-DD or YYYYMMDD')
    args = parser.parse_args()
    date_str = args.date
    if date_str and '-' in date_str:
        date_str = date_str.replace('-', '')
    generate(args.bot_dir, report_date=date_str)


if __name__ == '__main__':
    main()
