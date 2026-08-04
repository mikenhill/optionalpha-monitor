import pandas as pd

files = {
    'ORB-60 Put': 'bots/ORB-60/ORB-60 Put Spread/positions - backtest_hmm_enriched.tsv',
    'ORB-60 Call': 'bots/ORB-60/ORB-60 Call Spread/positions - backtest_hmm_enriched.tsv',
    'Kirk SPS': 'bots/ORB-60 Kirk/Kirk SPS/positions - backtest_hmm_enriched.tsv',
    'Kirk SCS': 'bots/ORB-60 Kirk/Kirk SCS/positions - backtest_hmm_enriched.tsv',
}

for name, f in files.items():
    df = pd.read_csv(f, sep='\t')
    df['win'] = df['P/L'] > 0
    pl = df['P/L']
    total = pl.sum()
    trades = len(df)
    wr = df['win'].mean() * 100
    avg_win = pl[pl > 0].mean() if (pl > 0).any() else 0
    avg_loss = pl[pl < 0].mean() if (pl < 0).any() else 0
    max_loss = pl.min()
    max_win = pl.max()
    print(f'=== {name} ===')
    print(f'  Trades={trades}, Total P/L={total:.0f}, WR={wr:.1f}%, AvgWin={avg_win:.0f}, AvgLoss={avg_loss:.0f}, MaxLoss={max_loss:.0f}, MaxWin={max_win:.0f}')

    # HMM breakdown
    print('  By HMM:')
    for h in sorted(df['hmm_label'].dropna().unique()):
        s = df[df['hmm_label'] == h]
        print(f'    {h}: trades={len(s)}, P/L={s["P/L"].sum():.0f}, WR={s["win"].mean()*100:.1f}%')

    # GEX sign
    print('  By GEX sign:')
    for g in sorted(df['net_gex_sign'].dropna().unique()):
        s = df[df['net_gex_sign'] == g]
        print(f'    {g}: trades={len(s)}, P/L={s["P/L"].sum():.0f}, WR={s["win"].mean()*100:.1f}%')

    # VIX bucket
    print('  By VIX bucket:')
    for v in ['<15', '15-18', '18-22', '>=22']:
        s = df[df['vix_bucket'] == v]
        if len(s) > 0:
            print(f'    {v}: trades={len(s)}, P/L={s["P/L"].sum():.0f}, WR={s["win"].mean()*100:.1f}%')

    # GEX pct bucket
    print('  By GEX pct bucket:')
    for b in ['0-25', '25-50', '50-75', '75-100']:
        s = df[df['net_gex_pct_bucket'] == b]
        if len(s) > 0:
            print(f'    {b}: trades={len(s)}, P/L={s["P/L"].sum():.0f}, WR={s["win"].mean()*100:.1f}%')

    # Filter simulations
    print('  FILTER SIMULATIONS:')

    filters = [
        ('Skip Neg Volatile', df['hmm_label'] != 'Negative Volatile'),
        ('Skip Pos Weakening', df['hmm_label'] != 'Positive Weakening'),
        ('Skip Neg Trending', df['hmm_label'] != 'Negative Trending'),
        ('Skip Neg GEX', df['net_gex_sign'] != 'Negative GEX'),
        ('Skip Pos GEX', df['net_gex_sign'] != 'Positive GEX'),
        ('Only Positive GEX', df['net_gex_sign'] == 'Positive GEX'),
        ('Only Negative GEX', df['net_gex_sign'] == 'Negative GEX'),
        ('VIX < 18', df['vix'] < 18),
        ('VIX < 22', df['vix'] < 22),
        ('VIX >= 18', df['vix'] >= 18),
        ('GEX pct >= 50', df['net_gex_pct'] >= 50),
        ('GEX pct >= 25', df['net_gex_pct'] >= 25),
        ('Skip Neg Vol + Neg GEX', ~((df['hmm_label'] == 'Negative Volatile') | ((df['hmm_label'] == 'Negative Trending') & (df['net_gex_sign'] == 'Negative GEX')))),
        ('Skip Pos Weakening + VIX>=22', ~((df['hmm_label'] == 'Positive Weakening') | (df['vix'] >= 22))),
        ('Only Neg Trending + Neg GEX', (df['hmm_label'] == 'Negative Trending') & (df['net_gex_sign'] == 'Negative GEX')),
        ('Only Pos HMM + Pos GEX', df['hmm_label'].isin(['Positive Stable', 'Positive Weakening']) & (df['net_gex_sign'] == 'Positive GEX')),
        ('VIX 15-18 + Pos GEX', (df['vix'] >= 15) & (df['vix'] < 18) & (df['net_gex_sign'] == 'Positive GEX')),
        ('VIX >= 15 + Pos GEX', (df['vix'] >= 15) & (df['net_gex_sign'] == 'Positive GEX')),
        ('Skip Pos Weak + Neg Vol', ~df['hmm_label'].isin(['Positive Weakening', 'Negative Volatile'])),
        ('Skip Pos Weak + VIX>=22 + NegVol', ~((df['hmm_label'] == 'Positive Weakening') | (df['vix'] >= 22) | (df['hmm_label'] == 'Negative Volatile'))),
        ('Only Neg Trending (any GEX)', df['hmm_label'] == 'Negative Trending'),
        ('Skip Neg Trending + Neg GEX (col)', df['skip_neg_trending_neg_gex'] == 0),
        ('Skip Neg Volatile (col)', df['skip_neg_volatile'] == 0),
    ]

    for label, mask in filters:
        s = df[mask]
        if len(s) > 0:
            print(f'    {label}: trades={len(s)}, P/L={s["P/L"].sum():.0f}, WR={s["win"].mean()*100:.1f}%')
        else:
            print(f'    {label}: trades=0')

    print()
