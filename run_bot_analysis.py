#!/usr/bin/env python3
"""One-button bot enrichment + analysis pipeline.

Usage:
    python run_bot_analysis.py "flat fly"
    python run_bot_analysis.py "Bocca Jack"
    python run_bot_analysis.py "bots/ORB-60/ORB-60 Call Spread"

Steps performed:
1. python scripts/analysis/analyze_bot_hmm.py "<bot-folder>" -> <slug>_hmm_enriched.tsv + <slug>_hmm_report.txt
2. python scripts/analysis/re_enrich_bots.py                  -> <slug>_hmm_enriched_retrained.tsv
3. python scripts/analysis/generate_bot_report.py "<bot-folder>" -> analysis_<folder>_<YYYYMMDD>.md
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def resolve_bot_dir(arg):
    """Return the bot directory relative to project root."""
    candidate = ROOT / arg
    if candidate.is_dir():
        return candidate
    candidate = ROOT / 'bots' / arg
    if candidate.is_dir():
        return candidate
    raise FileNotFoundError(f'Bot directory not found: {arg}')


def run(cmd):
    print(f'\n>>> {" ".join(cmd)}')
    result = subprocess.run(cmd, cwd=ROOT, check=True)
    return result


def main():
    parser = argparse.ArgumentParser(description='One-button bot enrichment + analysis')
    parser.add_argument('bot', help='Bot folder name (under bots/) or relative path from project root')
    parser.add_argument('--skip-enrich', action='store_true', help='Skip the first enrichment step (use existing TSV)')
    parser.add_argument('--date', help='Report date suffix (e.g. 20260803) passed to generate_bot_report.py')
    args = parser.parse_args()

    bot_dir = resolve_bot_dir(args.bot)
    # Use the path relative to ROOT for commands; prefer just folder name if under bots
    if bot_dir.is_relative_to(ROOT / 'bots'):
        bot_arg = str(bot_dir.relative_to(ROOT / 'bots'))
    else:
        bot_arg = str(bot_dir.relative_to(ROOT))

    bot_rel = str(bot_dir.relative_to(ROOT))
    if not args.skip_enrich:
        run([sys.executable, 'scripts/analysis/analyze_bot_hmm.py', bot_arg])
    run([sys.executable, 'scripts/analysis/re_enrich_bots.py', bot_rel])
    report_cmd = [sys.executable, 'scripts/analysis/generate_bot_report.py', bot_rel]
    if args.date:
        report_cmd.extend(['--date', args.date])
    run(report_cmd)

    print('\nDone. Check the bot folder for the enriched TSV and Markdown report.')


if __name__ == '__main__':
    main()
