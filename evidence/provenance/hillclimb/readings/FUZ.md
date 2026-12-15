# Block FUZ (night of 2026-11-01/02): frontier-usable starting stock at 2k, parts-stripping lag, domestic SiC rings by 2031

Brief: docs/hillclimb/briefs/NIGHT_1101.md. Rows: `conv.fu.N_Z0_quarters.T2k` (VoI rank 16), `realloc.parts.lag_q` (9),
`etch.sic_ring.dom_share_end` (12). Files: `docs/hillclimb/rederive/FUZ/claims.csv` (RFUZ-F01..F12, L01..L03, S01..S14; dry-run 29
valid, 0 errors, unit warnings only), `proposals.csv` (3 rows, all re-base with values kept), verifier output in the same folder.
Nothing ingested or committed. Unblock credits used: 0 (every page by plain `evkit capture --no-unblock`). Two workers (stock, SiC)
plus this agent (lag); verifier Fable 5.1.

## Definition fit
- N_Z0 T2k: `model/china.py` 1457-1477: under `stock_def fu`, `fu_threshold T2k`, n0 is the FU starting stock in quarters of t=0
  output; built as N = (S_china x f + R_offshore) / O (research/Q4/model_handoff.md section 2).
- parts.lag_q: `model/china.py` `allocate` (~1375-1424), `_reached` = clip((k + dt - lag) / max(ramp, dt)), k counted from the cut
  step; only under a far policy (floor/full/drawn); non-flow parts only (flow consumables read realloc.consumables.lag_q).
- sic_ring.dom_share_end: `_parts` (~873): end of the ramp of the domestic unit share of rings bought (dom_end_yr central 2031).

## Changes and keeps (one line each)
- N_Z0 T2k 5|10|20: **re-base, keep.** MIIT 2,185 -> 2,592 EFLOPS in 2026Q3 (+18.6%, F01/F02, A) confirms the handoff's ~19%/q
  2026H2 projection; MIIT (FP16 conversion, C), Epoch 2.6M H100e arrivals to June 2026 (F07, B) and IFP sit 11-24% below the
  handoff's level (F12): N about 9.6 at the central, inside. FU share at 2k: not measured anywhere; its structure (internet firms
  65-69% of accelerated-server value, IDC; five hyperscalers 0.57 of 24 GW, SemiAnalysis F08/F09; 万卡 42 -> 52, F03/F04;
  telecom 12.7%, F06; state 千卡 projects 25-45% used, F11) agrees with 0.50 (0.35-0.70).
- parts.lag_q 0|1|2: **re-base, keep.** Analogue: Russia's sanctions (late Feb 2022) -> government advice to strip aircraft in June
  (L01, B, ~1.0-1.3 q) -> stripping under way by early August (L02, B, <= 1.8 q). Within-firm cannibalisation routine (GAO,
  B15-040/041); SN2 transfer ~1 quarter (B15-011, C). YMTC's chairman, eight months after the cut: broken tools sit idle for want of
  parts (L03, C), a reach finding, not a start date.
- sic_ring.dom_share_end 0|0.5|1: **re-base, keep.** Start measured: Zhenbao ~1% of China's CVD-SiC parts market in 2024 (P8EV-001,
  A; P8EV-002, B), top five all foreign at 65.1% (S02, B), rings to memory fabs (S01, A), Korean SiC input (S06, A); Kema/Kaixin
  qualified at Naura/AMEC, small batches (S09/S10, A); "<15%" (S11, C, interested). Pace analogues: silicon parts 4.9% domestic
  (S03, B), consumables at a leading foundry ~8% (S04, B). Tokai Carbon Korea (off the US lever, >50% of world solid-SiC rings,
  S13, A) took 26% of 2023 revenue from Greater China (S12, B). Fabs refuse to disclose domestic shares (S14, A).

## Flag for the lead (SiC central)
The record bounds the start (0.01-0.03) and comparable parts' pace (0.5-1.5 points a year), not the 2031 share. At 2-4x that pace
over seven years from 1.5% the share spans about 0.09-0.44 by 2031, 0.25 at about 3 points a year (FE3's and debate 5's 0.25, now with an explicit derivation; the worker proposed
0.02|0.25|0.8). Under the range rule a central moves only on A or two independent B rows that measure the quantity; these measure the
start, so the row is kept at 0.5 (as D-HC-29 decided). If the lead reads FE3's point (a rule that keeps a central the team no longer
believes) as overriding, the move is 0|0.25|1 (widen-only on the ends, central to the derived 0.25); not proposed here.

## What the record does not state (and what would settle it)
- FU share of China's AI chips in clusters >= 2,000 cards: a CAICT/MIIT split of 智能算力 by cluster size, IDC's 2025-26
  accelerated-server market by buyer, hyperscaler card counts. The "52 万卡" figure has no Chinese original found (relay only).
- When a Chinese fab starts stripping running tools after a cut: no chip-fab case in any language; a fab's or MIIT's dated 备件共享
  programme would settle it.
- The 2031 domestic SiC-ring share: Zhenbao's/Kema's 2026 annual reports (ring revenue and pieces), TCK's 사업보고서 China sales,
  a fab's purchases by origin.

## Mechanism findings
- realloc.parts.lag_q is counted from the cut, but stripping in practice starts at the first tool down for a part (the analogue:
  months after the cut, once spares ran short). With spares cover of several quarters, the lag rarely binds; the binding quantities
  are reach and yield (YMTC's 2023 complaint). A lag counted from the first shortfall would match the world better.
- dom_share_end applies to all of the part's rings while TCK's off-lever rings compete for the same channel; the model has no
  off-lever foreign supply of SiC rings beyond jp_share's split.

## Query matrix (section B)

| source class | conv.fu.N_Z0 T2k (zh / en) | realloc.parts.lag_q (zh / en) | sic_ring.dom_share_end (zh / en / ja / ko) |
|---|---|---|---|
| Filings, IR, calls | hit (corpus 万卡, 千卡集群, 智算规模: vendor products only) / not run (capex in money) | no hit (拆机, 拆件, 零部件 调拨, 备件 调配; YMTC prospectus 闲置, 备品备件) / no hit (cannibaliz*) | hit (Zhenbao reply and prospectus, Kema H1 2026, Jiangfeng, AMEC) / hit (Tokai IR) / hit (Tokai calls, no China share) / no hit (TCK 사업보고서 not run) |
| Government | hit (MIIT F01/F02, NDA F03) / hit (F04 relay) | not run / not run | MIIT first-batch catalogue (seen, not claimed) / not run / not run / not run |
| Industry analysts | hit CAICT (no split), F11 / hit Epoch F07 | n/a | no hit (paid abstracts only) / no hit / no hit / n/a |
| Sell-side | not run / no hit for the quantity (MS, Bernstein) | not run | no hit / not run / not run / hit (Yuanta, IBK on TCK) |
| Think tanks | not run / held IFP rows, none newer | not run / CSIS held (B15-011) | n/a |
| Trade press | hit (F05, F09) / hit (F08) | hit (Yahoo TW relay of YMTC, L03) / hit (Tom's Hardware on DUV grey parts, not a row) | hit (36Kr S11) / hit (36Kr en) / no hit / with sell-side |
| Wires | held / no newer offshore figure | not run / hit (Reuters on Russian aviation, L01/L02) | not run / Reuters mandate relay (not captured) |
| Firm events | not run | n/a | n/a |
| Procurement | held (Q4-2-034/035) | n/a | no hit (碳化硅环 采购 招标) |

Old absences re-run: WEBRE's "no stripping of running tools documented in China" (still holds); ET's "no Chinese filing states a
target or forecast share of etch rings" (still holds). Gaps (unrun cells): zh sell-side and firm events for the stock; government
and sell-side cells for the lag; TCK's DART filing, Hunan Dezhi's filings, Tokai Carbon Dalian (SEMI directory capture 403) for SiC.

## Verification (Fable 5.1)
Claims: 25 accept, 4 amend (F02 and F11 quoted a neighbouring sentence, not the one carrying the value; F01 derivation cited an
unrecorded end-March figure; F12 ratio is 0.75-0.79 and reads Q4-D-001-c1), 0 reject; claims_verified.csv dry-run 29 valid, 0 errors.
Proposals: lag accept; stock amend (reason cited the superseded Q4-D-001 and its pre-census offshore high 2.34M: with Q4-D-001-c1's
1.91M the all-high corner is 18.3; the IDC and SemiAnalysis readings are not "two independent B" on one quantity); SiC amend
(the pace sentence reworded as above). Values unchanged in all three. On the low end of the stock row the verifier finds no widening
forced (the 4.3 corner stacks the level discount on a P10; it is not a stated value); the lead may widen to 4. On the SiC central
the verifier agrees the rule as written keeps 0.5, and notes the handoff route in CONVENTIONS section 2 (widen-only union, research
central as PERT mode) would give 0|0.25|1: the lead's call. Systemic: a value-against-quote check is not done by the ingest; briefs
should say "cite the -c1 row where one exists".
