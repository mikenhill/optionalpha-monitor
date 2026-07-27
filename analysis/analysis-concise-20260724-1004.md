# Daily GEX Analysis — 2026-07-24 10:04

**SPX Last:** 7407.31  
**Key Strike:** 7400 | **Key2 Strike:** 7420  
**Setup Classification:** NEGATIVE GAMMA ACCELERATION

## A — Today's Values in Isolation

- **SPX Last:** 7407.31
- **Snapshot Time:** 2026-07-24 10:04
- **Key Strike:** 7400 | **Key2 Strike:** 7420
- **Setup Classification:** NEGATIVE GAMMA ACCELERATION
- **Distance to Key:** 7.31 pts
- **Sentiment:** 35.0% of strikes positive gamma
- **Net GEX:** -14.35B (acceleration risk)
- **Total Call GEX:** 10.40B
- **Total Put GEX:** -24.75B
- **GEX Ratio:** -2.3803
- **KCS (Key Call Support):** 6.24
- **Dominance:** 11.17% of total absolute GEX sits at the key strike
- **Flip Level:** None
- **Key Absolute GEX:** 3.93B
- **Key Net GEX:** -1.81B | **Key Balance:** -46.06%
- **Key Call / Put GEX:** 1.06B / -2.87B
- **Key OI:** Call 1,959 / Put 5,305 → Net OI -3,346
- **Key Volume:** Call 6,256 / Put 20,171 → Net Vol -13,915
- **Total Call OI:** 49,990
- **Total Put OI:** 85,873
- **Total Call Volume:** 223,856
- **Total Put Volume:** 228,917
- **Top OI Strike:** 7500 (total 13,371)
- **Top Vol Strike:** 7400 (total 26,427)
- **Weighted Mean Put Strike (GEX):** 7392.76

## B — Today vs History

Historical rows available: 16
- Sentiment: 43.8% — middle of historical range
- Net GEX: 12.5% — low/extreme vs history
- Key Absolute: 50.0% — middle of historical range
- Key Dominance: 37.5% — middle of historical range
- Previous session (2026-06-26 11:17) key strike: 7350

## C — ML Enrichment

- **Vol Regime:** WIDE (confidence 61.90%)
- **Direction:** FLAT (confidence 68.50%)
- **RF Outcome:** NEUTRAL (probability 50.00%)
- **HMM Regime:** Positive Weakening

## D — Trade Logic & Invalidation

**No short premium:** Negative gamma environment — avoid selling premium.

## E — Caution Notes

- Check tomorrow's GEX profile before pinning / iron butterfly theses.
- Verify economic calendar for FOMC, CPI, or other binary events.
- On monthly expiration / triple witching / end-of-quarter days, GEX signals are less reliable.

## F — OI & Volume Structure (Top Strikes)

| Strike | Char | Call OI | Put OI | Total OI | Call Vol | Put Vol | Abs GEX | Notes |
|--------|------|---------|--------|----------|----------|---------|---------|-------|
| 7500 | balanced | 8,542 | 4,829 | 13,371 | 7,841 | 462 | 0.54B |  |
| 7475 | balanced | 4,562 | 3,097 | 7,659 | 15,331 | 523 | 0.78B |  |
| 7400 | PUT PILLAR | 1,959 | 5,305 | 7,264 | 6,256 | 20,171 | 3.93B | KEY |
| 7350 | PUT PILLAR | 354 | 6,808 | 7,162 | 221 | 17,270 | 1.75B |  |
| 7450 | balanced | 3,039 | 4,026 | 7,065 | 20,639 | 1,287 | 1.88B |  |
| 7375 | PUT PILLAR | 246 | 4,222 | 4,468 | 295 | 11,265 | 1.82B |  |
| 7480 | CALL WALL | 3,052 | 1,340 | 4,392 | 10,210 | 132 | 0.37B |  |
| 7470 | CALL WALL | 3,628 | 752 | 4,380 | 18,692 | 288 | 0.54B |  |
| 7460 | balanced | 1,756 | 2,621 | 4,377 | 10,892 | 703 | 0.81B |  |
| 7465 | CALL WALL | 3,388 | 641 | 4,029 | 10,062 | 175 | 0.61B |  |

- **OI SANDWICH: price 7407.31 between put-heavy 7350 and call-heavy 7460**

## G — Percentile Context (vs History)

- **Sample:** 2 historical days at time 1004
- **Net GEX:** 50.0% percentile (2 days at 1004)
- **Call GEX:** 50.0% percentile (2 days at 1004)
- **Put GEX:** 50.0% percentile (2 days at 1004)
- **Call OI:** 50.0% percentile (2 days at 1004)
- **Put OI:** 100.0% percentile (2 days at 1004)
- **Call Volume:** 50.0% percentile (2 days at 1004)
- **Put Volume:** 100.0% percentile (2 days at 1004)
- **KCS:** 50.0% percentile (2 days at 1004)
- **Dominance:** 50.0% percentile (2 days at 1004)

## H — Live Trade Signal

- **Setup Type:** NEG_GAMMA
- **Action:** STAY_OUT
- **Structure:** No Trade
- **Rationale:** NEG_GAMMA: Net GEX = -14.35B — strongly negative. Market maker hedging may amplify moves. Do not sell premium into negative gamma. Risk of cascade below flip point.
- **Invalidation:** N/A — no trade.
- **Caution:** Avoid all short premium strategies until GEX turns positive or neutral.

## I — Lessons from GEX Teaching Files

### Core Principles
- Gamma is potential energy — it is highest at at-the-money, short-dated strikes.
- Market makers hedge continuously to stay delta-neutral; their hedging creates pressure at key strikes.
- Open interest alone is not directional — it can be condors, hedges, or spreads (Captain Condor artifact).
- GEX works best on normal days; it is less reliable on monthly expiration, FOMC, CPI, triple witching, and end-of-month/quarter/year.
- Charm (delta decay) causes hedging flows to change over time even if price does not move.

### Setup-Specific Recommendation
**NEGATIVE GAMMA lesson:** When net GEX is strongly negative, market makers are short gamma. They sell into falls and buy into rallies, which can amplify moves in either direction (convexity / cascade risk).
- **Trade:** No short premium. Avoid credit spreads and iron butterflies.
- **Opportunity:** Long directional spreads (long call or put spreads) in the direction of the break, but only on confirmed momentum.
- **Caution:** If key2 (7420) is close below key (7400), a break of both can produce a rapid move.

### Discipline Checklist (from transcripts)
- [ ] Why am I making this trade? Is the gamma profile still valid at entry?
- [ ] Did I wait for price to stretch slightly beyond the key level before entering on reversion?
- [ ] Is this a defined-risk structure (spread / butterfly / condor)? No naked shorts.
- [ ] Have I checked tomorrow's GEX profile to confirm the same key strike?
- [ ] Is today a normal day, or is it end-of-month, FOMC, CPI, or triple witching?
- [ ] Am I in a state of peace / logic, or chasing/recovering from a previous loss?
- [ ] Did I set a profit target and invalidation level before entering?

### Live Trade Signal Integration
- **Action:** STAY_OUT
- **Structure:** No Trade
- **Caution:** Avoid all short premium strategies until GEX turns positive or neutral.
- **Teaching note:** The live signal applies the same embedded rules plus feedback-loop filtering and RF outcome override. Use it as a confirmation, not a guarantee.

## J — OHLC

- Open: 7406.3 | High: 7423.01 | Low: 7397.58 | Close: 7414.0
