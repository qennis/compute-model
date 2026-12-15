# Block STK: stockpiling rows re-derived for the default (D-HC-49: model.surge and model.pullforward on)

Block STK, 2026-10-27. Files: `docs/hillclimb/rederive/STK/claims.csv` (RSTK-001..026; the dry-run ingest reports 0 errors and
1 unit warning) and `docs/hillclimb/rederive/STK/proposals.csv` (6 rows). No code, config, params or evidence table was edited.

## What was examined
- **Code.** model/china.py: `import_pace`, `surge_multiple`, `surge_at`, `_groups` (pullforward ~412-416; surge ~479-489), and `_parts`
  (~714-717). model/bchina.py: the same at ~786-788, 899-906 and 1151-1156. The working tree already holds D-HC-49:
  - `surge_parts` own;
  - `surge_window` group (a group's window is surge.window_q plus the quarters from the US cut to its own first cut).
- **Base of the pullforward share.** litho.M0's central is the Jan-Aug 2026 trade pace (its high is the 2024-25 pace). etch.rate_q's
  central is the 2026 customs count. So the share is defined on the **2026 pace**, which is B18-013's basis, not B18-012's 2024-25 one.
- **The pre-registered import backtest** (IMPORT_BACKTEST.md, BX.md, validation/results/import_backtest_*.csv). Its numbers are cited as
  claims RSTK-003..006 where they measure a row's quantity.
- **Customs.** trade_data/clean_v2/china_monthly_spliced.parquet:
  - 8486.20 and 8486.90 by quarter, 2019-2026Q3;
  - Dutch-origin litho units and values, with immersion implied at litho.M0's own $75M/$12M split.
- **Corpus.** Earnings calls and remarks of ASML, Applied, KLA and Tokyo Electron; SMIC's HKEX results (2020 and 2025-26). The
  toolmakers' China revenue rows already in the evidence table (Q5-R3-023..026, W2-001..003).

## Changes, each with its evidence in one line
| Row | Before | Proposed | Action | Evidence (grade) |
|---|---|---|---|---|
| surge.multiple | 1 / 1.4 / 2.4 | 1 / **1.1** / 2.4 | move central | Pre-registered delivered machine multiple 1.037 [0.816, 1.319] in the 2023 allied window (RSTK-003, A). ASML: 2023-24 was backlog delivery (RSTK-007, A), and order intake before the Dec 2024 rule was "relatively normal" (RSTK-008, A). B18-014's 1.7-2.0 is a level shift: the window ran at 69.5 units a quarter against 68.8 in 2024 (RSTK-002). High kept: countrywide-cut incentive; SMIC's capex rose 1.70x in 3Q20 (RSTK-022, a neighbouring quantity) |
| surge.delivery_cap | 1 / 1.6 / 2.6 | 1 / **1.3** / 2.6 | move central | ASML is capacity-bound through 2028 (RSTK-012, A); 2026 immersion output flat (RSTK-013, A); the increase flows to non-Chinese customers (RSTK-014, A); 2023's extra China deliveries came from other customers' deferrals (RSTK-009, A); lead times 6-8 months against a 6-month window (RSTK-020, A); SMIC 2020: lead times lengthened under export restrictions (RSTK-023, A) |
| surge.window_q | 0.5 / 2 / 4 | unchanged | keep (reason re-written) | S. 4281 day 150 and BIS lags (Q8 rows); no ordering ahead since the bill's introduction (RSTK-001, A) |
| surge.parts.multiple | (new; 1 / 1.1 / 1.3 placed by D-HC-49) | 1 / **1.02** / 1.3 | new | Pre-registered parts cell 1.017 [0.853, 1.204] (RSTK-004, A). Pre-control y/y 0.74-1.10 (RSC-021, TD-002, A). 2026Q1-Q3 y/y 0.92-0.97 (RSTK-001, A). Mirror +28% before Apr 2026 = high (B18-016) |
| import.pullforward_share | 0 / 0.15 / 0.4 | 0 / **0.1** / 0.4 | move central | Litho counts already -31% from 2024 to Jan-Aug 2026 (RSTK-006, A). All-tool pace flat 2024-26 (RSTK-001, A). China's share of Applied, KLA and ASML revenue back at each firm's stated normal in 2026 (RSTK-011/015/019 with Q5-R3 and W2 rows, A). SMIC 2026 capex flat (RSTK-025, A) |
| import.pullforward_decay_q | 4 / 8 / 16 (placeholder) | unchanged | re-base | The 2023-24 China peak returned to the firms' normal shares in about 4 quarters (KLA, Lam), 7 (Applied) and 8 (ASML, TEL), and litho units fell over about 8 (RSTK-015/016/019/006, Q5-R3 rows, A). High 16: China dollars at Applied, Lam and KLA have not run off at all (RSTK-026), and Applied speaks of "a longer period" (RSTK-017) |

Counts by action: move central 3; new 1; re-base 1; keep 1. No narrowing of any end; no widening.

## Does the record support one multiple for all tool groups?
- **On demand, yes, for want of anything better.** By group, the 2023 window's count multiples are litho 1.13, etch 0.81 and deposition
  1.23. Every band spans 1 (RSTK-005). The record cannot separate the groups.
- **On supply, no.** ASML is capacity-bound and holds China near 20% (RSTK-011..014). Etch and deposition makers state no binding
  capacity now; their limits are normal lead times (RSTK-020) and customers' cleanroom space (RSTK-021).
- **Proposed fix.** A single surge.delivery_cap mixes the two. A separate litho cap (about 1 / 1.15 / 1.6 on this record) would let the
  other groups keep 1 / 1.3 / 2.6. Not proposed as a row: it needs a code change.

## Consistency with the import backtest (BX)
- **surge.** The proposals sit inside the backtest's result. The delivered multiple min(multiple, cap) now has its mode near 1.1, inside
  the primary counts band [0.82, 1.32]. Before, the multiple's mode was 1.4, above that band.
- **The tail above the band is deliberate.**
  - The 2023 window cut only part of the flow: Dutch NXT:2000i and up, and Japan's 23 classes.
  - The pooled S therefore understates the multiple on a slice that is being cut. S. 4281 cuts every covered tool countrywide.
  - Experts can disagree on how far that carries, so the high 2.4 stays.
- **Values.** The values cells (+71%) are a mix shift that persisted after the window (RSTK-002). They are not a surge in the model's
  unit, which is tools.
- **pullforward.** The default was CONSISTENT on Q. Moving the central down moves the predictions toward the record: Q_A counts -0.053.

## What the record does not state (and what would settle it)
- **How China orders when a countrywide cut has a known date.** Every past window was partial or short. Would settle it: China's 8486.20
  counts in the months between S. 4281's enactment and its rule. The customs series will show it within a quarter.
- **Toolmakers' lead times and capacity for China-bound tools now.** Only KLA states lead times (6-8 months). Applied, Lam and TEL give no
  2026 figure in the corpus. Would settle it: their next calls, or a question to them.
- **The run-off of China's own buying, in dollars, absent new controls.** The share paths mix in growth elsewhere. Would settle it:
  2027 customs and the toolmakers' 2027 China revenue.
- **Dutch-origin litho in December 2025.** It was the largest month on record: 37 machines, $2.2bn (TD-005), and 2025Q4 came to $3.81bn,
  1.55 times 2024Q4. Then came 2026H1 at $1.37bn a quarter.
  - This may be ASML's usual year-end shipment, buying ahead of an expected measure, or both. The record does not say which.
  - If it was buying ahead, the 2026 litho base (litho.M0 central) is the payback dip. A pullforward share on that base would then
    double-count, which is one more reason for the lower central.

## Mechanism findings (for the lead; no code changed)
1. **surge.window_q and t.us_rule are the same interval, drawn independently.** Their ranges are 0.5 / 2 / 4 and 1.633 / 2 / 4.
   - In a draw the surge window need not match the cut it precedes, and scenario.cut_start_q dates the cut on its own.
   - Fix: read the window from t.us_rule, or from the draw's realised enactment-to-cut lag.
2. **The group window grows the surge without bound** (D-HC-49, `surge_at`).
   - The excess is (k - 1) x (window_q + allied delay) x m0. t.allied_rule runs to 6.3 quarters after day 150, so an allied-only group
     can surge for about 8 quarters of pace.
   - The precedent the code comment cites, the Dutch window of 2023, shows no machine surge at all (RSTK-003, RSTK-002).
   - Fabs' cleanroom space and lead times limit how much can be absorbed (RSTK-020, RSTK-021).
   - Fix: cap the window (for example at 2-4 quarters), or cap the total surge in quarters of pace.
   - Whether allied-only groups should surge at all: yes, the incentive is the same, but on the 2023 record the size is about zero in
     machines. The cap matters more than the switch.
3. **Groups split by vendor.**
   - The surge is computed on the group's whole m0 at the first step with any loss, which is the US cut. Only the US vendors' share is
     lost then.
   - The allied vendors' share gets no surge at its own later cut.
   - Fix: per lever, share_L x (k - 1) x window_L x m0.
4. **The parts surge and stock.cover_months overlap.**
   - The t=0 spares pool's central (12 months) rests on SMIC's 2020 buying ahead. A parts surge on top counts stock-building twice.
   - At the proposed 1.02 this is negligible; at 1.3 it is not.
   - The parts surge also has no delivery cap (`surge_multiple` returns the parts row directly). That is acceptable with a 1.3 high.
5. **pullforward and the litho base.**
   - litho.M0's central already uses the 2026 pace, after the run-off (RSTK-006).
   - The pullforward share is drawn independently of litho.M0, so a high share at M0's central double-counts the run-off in litho.
   - A dependency would remove this: the share larger when M0 is drawn near its 2024-25 high.
   - etch.rate_q's 2026 central matches its 2019-24 pace (RET-016), so it has no elevated part to run off.
6. **pullforward and surge together.**
   - No double count in arithmetic: the surge reads the decayed m0[at].
   - Both are "China hoards" behaviour, though, and they are drawn independently. The record gives no correlation, so none is proposed.
7. **Localisation is not pull-forward.** If the lead wants imports to fall in the no-cut world as domestic tools take share (Applied:
   "the local Chinese vendors have some advantages"), that is a different mechanism. Folding it into pullforward_share would change what
   the row means.

## Not done
- I did not search SMIC or Hua Hong exchange Q&A for statements on buying ahead. Only SMIC's capex lines were used.
- Hua Hong's capex guidance was not extracted.
- Applied's, Lam's and TEL's 2026 lead times were not found in the corpus.

## Verifier

Verified 2026-10-27 (Fable 5.1). Files: `docs/hillclimb/rederive/STK/verdicts.csv`, `claim_verdicts.csv`, `claims_verified.csv`
(26 rows; dry-run ingest 0 errors, 1 unit warning). Nothing else edited; no git.

**Claims: 21 accept, 5 amend, 0 reject.** Every quote was found in the stored payload (verbatim, or after whitespace folding for
the two prepared-remarks rows) and read in context; every number was recomputed.
- RSTK-001 and RSTK-002 reproduce from `china_monthly_spliced.parquet` to the stated precision; RSTK-003..006 reproduce from
  `validation/results/import_backtest_*.csv` (1 + S on every point and band). RSTK-026's six ratios reproduce from the cited rows
  (TEL FY2025 = 277.0 + 233.9 + 279.4 + 224.6 = 1,014.9; AMAT nine months 6,688 annualised).
- Side statements in notes checked: SMIC 1Q20 777.2, 1Q21 534.1 and 2025 capex $8.1bn (all in the corpus); ASML FY2023 "catch-up
  in the backlog of DUV orders to Chinese customers"; AMAT 9M FY2026 28%; KLA 42.8 / 33.3 / 29.8%.
- Amended: **RSTK-017** was attributed to Brice Hill; the speaker is Gary Dickerson (and so is the "longer period of time" sentence
  the notes quote). **RSTK-021..024** `source_type` (a presentation deck and quarterly results are not call transcripts or annual
  reports). RSTK-023's quote keeps the block's "unce rtain": the ingest's own PDF extraction carries that split and its quote check
  does not fold it (the index text reads "uncertain"); noted in the row.
- Grade note: RSTK-003..006 are graded A on their customs inputs; the bands are the project's pre-registered bootstrap, not a
  published statistic. Accepted with that said in the verifier notes.

**Proposals: 3 accept, 3 amend, 0 reject.** Values accepted as proposed on every row.
| Row | Proposed | Verdict | Why |
|---|---|---|---|
| surge.multiple | 1 / 1.1 / 2.4 | amend (wording) | Central moves on A (RSTK-003 band excludes 1.4; ASML calls). Fixed: the US 2023 window is two months (2023-10..11), not one; "points at 0.94-1.17" omitted 0.89 and the group points 0.81-1.23; the window is now t.us_rule at the US cut (variant: surge.window_q) |
| surge.delivery_cap | 1 / 1.3 / 2.6 | accept | A statements fix the direction; the 1.3 arithmetic rests on B18-015-c1 (C), which the row says. The one-cap-for-all-groups weakness is real and is filed as a finding; the high 2.6 covers it |
| surge.window_q | 0.5 / 2 / 4 | amend (reason) | Now a variant-only row (surge_window_cut); the default reads t.us_rule directly. The proposal's text described it as the default's shared interval. Rewritten; finding 1 is resolved by the lead's change. Narrowing the low to t.us_rule's 1.633 would need an A/B basis this row does not have, so the widen-only union stands |
| surge.parts.multiple | 1 / 1.02 / 1.3 | amend (wording) | Central on A (RSTK-004, RSC-021, RSTK-001; all recomputed). Fixed: 2026Q1 predates the 13 Apr introduction; the window is t.us_rule at the US cut, not "the part's first cut"; the 2023 window controlled tools, not parts, so the parts cell is a weaker analogue than it read (the US windows that reached servicing still show falls) |
| import.pullforward_share | 0 / 0.1 / 0.4 | accept | Base is the 2026 pace (B18-013's basis). A record (firms at their stated normal shares; litho -31%; all-tool pace flat; SMIC capex flat) would support a central below 0.1; 0.1 with the high kept is the conservative side |
| import.pullforward_decay_q | 4 / 8 / 16 | accept | Re-base; the 4-8 quarter durations check from the cited rows |

**Systemic.** (1) The block wrote against the `surge_window group` default; the lead's switch to `us_rule` makes the window
t.us_rule for every group, delivered at the US cut. The three amended reasons now say so; the accepted rows do not mention the
window. (2) Definition fit is sound on all six: the multiples are unitless ratios of the same customs flows the model's m0 are built
from, and the proposals say where the evidence is a neighbouring quantity (SMIC capex, firm-wide shares). (3) Where an expert will
push: the single delivery cap across groups (finding, not fixable by a row), and the pullforward share drawn independently of
litho.M0 (block finding 5). Neither is a reason to reject the values; both are code questions for the lead.
