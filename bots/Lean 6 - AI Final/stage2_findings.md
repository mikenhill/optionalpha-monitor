# Stage 2 Findings — Significance and Sizing

**Headline: the six-scanner portfolio is robustly the best set, but the 14% drawdown ceiling was never achievable on $25,000 — at any allocation, including the original $150.** The point-estimate drawdowns I have been reporting are close to a best case, not a central expectation.

Modules: `pf_core.py`, `pf_significance.py`, `pf_sizing.py`. Raw output in `phase2_output.txt`, `phase3_output.txt`.

---

## 1. What holds up

**The six-scanner set is genuinely the right set.** Of 41 rival subsets, **not one beats it on total P/L in more than 5% of 10,000 month-block resamples.** It also ranks **1st of 42 on P/L per month in both halves** of the record independently. That conclusion is solid and survives every test applied.

**Both robustness bars still clear.** The portfolio stays profitable after losing its 20 best trades of 1,075; the Put Hedge clears its drop-top-3 bar.

**The admission model is validated.** Modelling Flat Fly at $150 reproduces exactly the 150 trades the $150 run actually produced, so the projections below are trustworthy in mechanism.

---

## 2. What does not hold up — the drawdown ceiling

Max drawdown is an **extremum** statistic: the worst peak-to-trough in the one ordering history happened to deal. Resample the months and it is usually worse. Bootstrapping exposes how badly the point estimate flatters:

| Flat Fly allocation | Net P/L | Point DD | Point DD % | DD 2.5th pct | **P(breach 14%)** |
|---|---|---|---|---|---|
| **$150** (original) | $202,800 | -$3,236 | 12.9% | -$5,822 | **52.3%** |
| $225 | $212,627 | -$3,309 | 13.2% | -$6,300 | 59.5% |
| $300 | $225,773 | -$3,382 | 13.5% | -$6,650 | 67.4% |
| $375 | $236,292 | -$3,456 | 13.8% | -$7,110 | 78.7% |
| **$450** (current) | **$248,906** | **-$3,665** | **14.7%** | **-$7,881** | **89.0%** |
| $600 | $274,360 | -$4,824 | 19.3% | -$9,426 | 99.0% |

**Even at the original $150, the ceiling is breached in over half of resampled histories.** The 14% limit was never satisfied — the point estimate simply concealed it. Raising Flat Fly to $450 moved breach probability from 52% to 89%, which I did not flag when recommending it.

Note too that **net of fees the point-estimate drawdown is -$3,665 (14.7%), already past the ceiling** before any resampling. The -$3,393 I reported was gross.

### What the account actually needs

Bootstrap drawdown distribution at Flat Fly $450:

| Percentile | Drawdown | Account needed for a true 14% cap |
|---|---|---|
| 50th | $4,611 | $32,934 |
| 75th | $5,414 | $38,675 |
| 90th | $6,458 | $46,128 |
| **95th** | **$7,162** | **$51,160** |
| 99th | $8,794 | $62,812 |

| Flat Fly | 95th-pct drawdown | As % of $25k | Account for true 14% |
|---|---|---|---|
| $150 | $5,424 | 21.7% | $38,744 |
| $300 | $6,074 | 24.3% | $43,383 |
| $450 | $7,162 | **28.6%** | $51,160 |

**Against your stated tolerance of $3,000–5,000, only the $150 setting is consistent** — its 95th-percentile drawdown of $5,424 sits just above the top of that range. At $450 the figure is $7,162, roughly 43% beyond your stated maximum.

### The Put Hedge is the larger lever

| Hedge allocation | Net P/L | Point DD % | P(breach 14%) |
|---|---|---|---|
| $200 | $193,275 | 11.9% | 56.5% |
| $300 | $219,336 | 13.6% | 69.4% |
| **$400** (current) | $248,906 | 14.7% | **89.0%** |
| $500 | $278,336 | 16.9% | 96.8% |

---

## 3. The selection method does not survive out of sample

Split-half, ranking all 42 subsets on 2023–24 and again on 2025–26:

| Ranking metric | Spearman early vs late | |
|---|---|---|
| P/L per month | **0.308** | unstable |
| **Return on drawdown** | **−0.378** | **inverted** |

**Return on drawdown ranks subsets in roughly the opposite order out of sample.** RoDD was the primary metric I used to select this portfolio and to justify dropping Gold Rush. As a *ranking* tool it has no demonstrated validity.

What rescues the conclusion is that the winner is the full set, and "more scanners earn more" is a robust relationship that does not depend on RoDD — hence the 1st-of-42 placing in both halves.

### The Gold Rush swap was not justified

Re-tested on the seven-scanner book with paired bootstrap:

| Portfolio | Net P/L | DD | DD % | RoDD |
|---|---|---|---|---|
| Core 5 + Gold Rush (my earlier rec) | $202,051 | -$4,056 | 16.2% | 4,981% |
| Core 5 + Gamma Scalper (chosen) | $199,433 | -$3,477 | 13.9% | 5,736% |
| All 7 | $216,136 | -$3,797 | 15.2% | 5,693% |

The Gamma Scalper version wins on **P/L in only 38.2%** of resamples, on **drawdown in 30.7%**, and on **RoDD in 29.9%**. **Not separable** — and on the point estimates it looked decisive. Either choice is defensible; the swap should be justified on capital saved and Gold Rush's per-contract decay, not on statistics. *(This comparison is biased in Gold Rush's favour, since it has no fee estimate and is treated as zero-fee.)*

---

## 4. Returns are decaying

| Period | Months | Net P/L | Per month | RoDD |
|---|---|---|---|---|
| 2023–24 | 24 | $165,358 | **$6,890** | 4,975% |
| 2025–26 | 20 | $83,548 | **$4,177** | 2,279% |

**The recent 20 months earn 61% of the earlier 24 per month.** Whether this is decay or unusually favourable early conditions cannot be distinguished from 44 months, but forward expectations should be anchored on the recent figure, not the full-period average.

---

## 5. The Gamma Scalper is the weakest link

| Scanner | Contracts | Net P/L | Return on risk | Peak capital | Fee drag |
|---|---|---|---|---|---|
| Gold Bull | 192 | $21,704 | **88.6%** | $982 | 0.1% |
| 1:45 Sandwich | 265 | $15,027 | 30.5% | $250 | 6.2% |
| Aft Paycheck | 202 | $25,534 | 17.1% | $863 | 1.3% |
| **Gamma Scalper** | 229 | **$14,085** | **11.4%** | $745 | **9.3%** |

Lowest return on risk, highest fee drag, plus OA's flag of **13 positions with wider than normal bid/ask spreads**. Dropping it beats the chosen six on RoDD in **55.2% of resamples** while giving up $14,085. It is retained on P/L grounds only — it is the marginal member and should be first out if anything is cut.

**Gold Bull is the only clean scaling candidate**: 88.6% return on risk with negligible fees. Its constraint is the 30 positions OA could not close for want of a valid mid price, not its economics.

---

## 6. Admitted-trade quality — the mechanism behind Correction 1

| Risk per contract | n | P/L per contract | Return on risk | Win rate |
|---|---|---|---|---|
| $0–150 | 150 | $96 | **101.2%** | 31% |
| $150–225 | 13 | $68 | **38.0%** | 46% |

Trades needing more than $150 per contract are admitted *only* because the allocation was raised, and they return 38% against 101%. **Any future allocation increase must be checked for admitted-trade quality**; at $600 or beyond, admitted trades could be outright unprofitable.

---

## 7. Recommendation

The changes you made are not wrong — **$450 does earn $46,106 more net than $150** — but they are riskier than I represented. The decision rests on which is true:

- **If the $3,000–5,000 drawdown tolerance is real**, Flat Fly belongs at **$150–225** and the hedge at **$200–300**. That is the only combination whose 95th-percentile drawdown lands near your stated limit.
- **If $25,000 is a starting balance you are willing to see fall by 25–30%**, $450 and $400 are defensible and earn substantially more.
- **If the tolerance is firm and you want the current sizing**, the portfolio wants roughly **$40,000–50,000** of capital.

What should *not* happen is running $450/$400 on $25,000 while believing the drawdown is 13.6%.

---

## 8. Remaining phases

| Phase | Status |
|---|---|
| 2 — significance | done |
| 3 — sizing | done |
| 4 — robustness suite | drop-top-N done in Stage 1; dry-spell and rolling-window outstanding |
| 5 — bot health | partly covered above; per-year per-contract diagnostic outstanding |
| 6 — operational (GLD register) | outstanding |
| 7 — metrics audit (jackknife) | Sortino already shown unreliable; full audit outstanding |
| 8 — pre-registration | **should now be built against recent-period expectations and bootstrap drawdown, not full-period point estimates** |

## Files

| File | Contents |
|---|---|
| `phase2_output.txt`, `phase3_output.txt` | Full console output |
| `significance_subsets.csv` | All 42 subsets with paired-bootstrap win rates |
| `significance_splithalf.csv` | Early vs late rankings |
| `significance_bootstrap_chosen.csv` | 10,000 resamples of the chosen portfolio |
| `sizing_flatfly_frontier.csv`, `sizing_puthedge_frontier.csv` | Allocation frontiers with breach probabilities |
