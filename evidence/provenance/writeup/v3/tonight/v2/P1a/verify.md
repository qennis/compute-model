# P1a verification (independent verifier, different model from the researcher)

2026-11-13. Inputs: `CUSHION.md`, `claims.csv` (27 claims + 3 derivations), `proposals.csv` (24 rows). Method: every capture re-extracted from the evkit store with `pipeline.evkit.extract` by my own script (`_scratch/ver_P1a/check_quotes.py`, texts in `_scratch/ver_P1a/text/`), quotes tested as normalised substrings (curly quotes, dashes, whitespace folded); the two uncaptured claims checked against the corpus file and the local report; D01 re-derived from `model/west.py` l.597; proposals checked against the live rows in `params/west.csv` and `params/west_hillclimb_so.csv` and against CONVENTIONS.md sec. 2 (range rule: narrow or move a central only on grade A/B; otherwise the widen-only union of the prior range and the handoff's range, with the handoff's central as the PERT mode). No re-fetch was needed; no Bright Data; no .env or keys opened.

## 1. Claims

All 25 captured quotes are present verbatim in their captures, and every URL matches the capture's URL. The seven "same capture" secondary quotes in the notes column (P1a-004, 006, 013, 018, 020, 021, 026) are also present. Grades: 24 hold, 3 change (one up, two with a wording correction, none down below the proposal's use).

| Claim | Quote in capture | Grade | Verdict and reason |
|---|---|---|---|
| P1a-001 | yes (C-3c8c38a4) | B | PASS. Arithmetic 1/0.95-1/0.90 = 1.05-1.11 correct. |
| P1a-002 | yes | B | PASS. |
| P1a-003 | yes | B | PASS. |
| P1a-004 | yes (C-974c06c9) | B | PASS with a wording correction: the capture says carmakers "delayed orders in the first half of last year", not cancelled. Fix "cancelled" in the note and in CUSHION.md sec. 1. |
| P1a-005 | yes | B | PASS. |
| P1a-006 | yes (C-7c85537a) | C | PASS. 52-70 weeks present in the same capture. |
| P1a-007 | yes (C-b02a2ff8) | B | PASS. The same capture also carries the German request (Altmaier's letter), so "Germany" in CUSHION.md is covered. "The US" pressing TSMC is not in any capture of this block: see Article lines. |
| P1a-008 | yes | C | PASS. |
| P1a-009 | yes | B | PASS. $210bn present. |
| P1a-010 | yes (C-c5a0e0cc) | B | PASS. 1 - 4.2/5.0 = 16% correct. |
| P1a-011 | yes | B | PASS with a wording correction: Murata "announced a plan for a 10% increase"; CUSHION.md's "added about 10% to output" overstates (a plan, not a delivered increase). AVX 20% miss present. |
| P1a-012 | yes | C | PASS. |
| P1a-013 | yes | C | PASS. "consolidated that production for the automotive industry" present. |
| P1a-014 | yes (C-07d71640) | B | PASS. Suzuki, CLEPA, Bajaj, Bosch, BMW, ZF all present; no data-centre, server or electronics firm appears anywhere in the capture (checked), so the absence claim is accurate as stated. |
| P1a-015 | yes | B | PASS. |
| P1a-016 | yes (C-e6f89c44) | C | PASS. Full-year 330,000 t present; 67.3% "down 5 pp MoM" gives 72.3% for November, so 1/0.723-1/0.673 = 1.38-1.49: the researcher's 1.37-1.49 holds. Note the basis: 28,700 t/month at 67.3% implies about 510 kt/yr of "capacity" on SMM's blank basis, not Skillings' 380 kt, so the two sources do not measure the same thing (the researcher says so in D03). |
| P1a-017 | yes (C-3ca0c2ed) | C | PASS. 300 kt (2024), 340-350 kt (2025), 380 kt capacity and IEA 94% all present. 380/350-380/340 = 1.09-1.12 (the researcher's 1.09-1.15 reaches 1.15 only by using SMM's 330 kt output against Skillings' capacity; acceptable, mixed basis). |
| P1a-018 | yes (C-3a8ea0e4) | C | PASS. 50-60% present. |
| P1a-019 | yes (C-eea3dfa2) | C | PASS. 5-10 months and 4Q26-to-2027 slip present. |
| P1a-020 | yes (C-332ebc4d) | C | PASS. Goldman double-digit shortage present. |
| P1a-021 | yes (C-50af3fa9) | B | PASS. Both the LightCounting April 2026 figure and Lumentum ">30% below" are in the capture. Caveat for the grade: the article itself says LightCounting's figure "match[es] Lumentum's own", so the two may not be independent measurements; B is kept because a research firm's forecast and a CEO's shipment statement are different kinds of evidence, but it should not be read as two independent counts. Arithmetic: 1/1.3 = 0.77; ">30% below what customers want" means supply/demand below 0.70. |
| P1a-022 | yes | B | PASS. The researcher's own caveat (telecom-side supply, not bids) is right and matters for inp.outbid below. |
| P1a-023 | no capture | B -> **C** | PASS-with-grade-change. Quote and the 84.7% / 86.2% figures are present in `~/Projects/OpticalTransceivers/transceiver-sourcing-report.md` l.116, 122-123, and that report marks the section verified. But this block has no capture of the prospectus and the claim rests on a transcription; the project's grade for an uncaptured secondary transcription is C until the PDF is captured (then A, as the researcher says). Nothing in the proposals depends on the B. |
| P1a-024 | yes (C-f7d5a171) | B | PASS. |
| P1a-025 | corpus file | A | PASS. Quote present in `raw/filings/west/nvidia/edgar/1624d8b01523_nvda-20240128.htm.gz`; the sha256 in the claim (1624d8b0...) is the decompressed file's hash and matches `raw/manifests/filings_west.csv` l.1384. |
| P1a-026 | yes (C-9998038b) | C | PASS. "Silicon devices are employed where switching losses are minimal" present. |
| P1a-027 | yes (C-cd1a76ad) | A | PASS. |
| P1a-D01 | derivation | C | PASS with an omission. Re-derived from west.py l.597 (cut form): with ob = 1 and a full cut, met/normal = keep + min(1-keep, others x keep) with keep = 1-c, others = (1-d)/d, so the shortfall is max(0, c - (1-d)(1-c)/d) = max(0, (c+d-1)/d) = max(0, d-(1-c))/d. Correct. At current centrals: optics 0.357, every other input 0: correct. At the rows' high ends the list "optics, InP, gallium, yttrium, HF" (0.65, 0.94, 0.93, 1.0, 0.875) is incomplete: faraday 0.92, germanium 0.80, battery 0.80, pv 0.83, tungsten 0.75 and electronics 0.67 also reach the band. Amend the derivation text to "0.65-1.0 for eleven of the fifteen inputs; zero at every high end only for transformer, GOES and the two magnet rows". The caveats (unpoliced re-sorting; the recovery limit for outbid_upstream inputs) stand. |
| P1a-D02 | derivation | D | PASS. 0.4x0.7+0.6x0.1 = 0.34; 0.6x1.0+0.4x0.5 = 0.80; midpoint 0.575. 0.35/0.6/0.8 follows. The workload shares and losses are judgement, and the 40% is revenue, not compute, so D is right. "Rising since" is unsourced in this block. |
| P1a-D03 | derivation | C | PASS. 0.94x(1.09..1.49)+0.06x1.0 = 1.08-1.46; the researcher's 1.1-1.5 holds. Two C sources on different bases: C. |

## 2. Proposed rows

First, two facts the researcher's `current` column misses. (a) MOD-W (D-HC-66, 2026-11-13) has already applied the mini's power rows to `params/west.csv` under the range rule: `west.transformer.outbid` is now 0/0.4/1, `battery.outbid` 0/0.4/1, `pv.outbid` 0/0.4/1, `yttrium.outbid` 0/0.5/1, `west.supply_slack` 0.9/1.15/2, `goes.supply_ratio0` 0.6/1/1.8. The "endorse mini" rows therefore need no action, and the mini's narrowed high ends (0.7, 0.9, 0.8, 0.9, 1.5) were correctly not taken. (b) `west.nd_magnet.supply_own` lives in `params/west_hillclimb_so.csv` (0.62/1.5/4.2), read under `nd_magnet_supply: own`; its note says it is a refit of the old placeholder product with "no record [that] measures world sintered-NdFeB capacity".

Second, the mechanics: `core.own_supply` reads `west.<j>.supply_own` for any input that has such a row, so the researcher's "better: a supply_own row" for optics_module and dy_magnet needs a new params row and nothing in the model code. Under `west_supply: own_gate` the product `supply_slack x supply_ratio0` is used only for inputs without one.

Every proposal below that narrows does so on C or D evidence except `inp.supply_own` (B), so the range rule converts each to the widen-only union with the handoff central as PERT mode. Values are low/central/high.

| Row | Live range | Proposal (grade) | Verdict | Value to apply and reason |
|---|---|---|---|---|
| west.dy_magnet.outbid | 0/0.3/1 | 0.15/0.5/0.85 (D) | ADJUST | **0/0.5/1**. The central move is reasoned (dc_share 0.02, trivial cost per GW, no DC stoppage in 2025 while Ford stopped) and the handoff rule permits it as mode; the narrowing is D and is not taken. Log the before-range. |
| west.nd_magnet.outbid | 0/0.3/1 | 0.15/0.5/0.85 (D) | ADJUST | **0/0.5/1**, as dy_magnet. |
| west.electronics.outbid | 0/0.3/1 | 0.2/0.5/0.85 (C) | ADJUST | **0/0.5/1**. The T-glass case (P1a-020) is the one live observation of AI buyers taking a shared input; the 2021 server lead times (P1a-006) show the recovery is partial, which supports a central well below 1. Narrowing not taken (C). |
| west.optics_module.outbid | 0/0.3/1 | 0.2/0.6/0.9 (C) | ADJUST | **0/0.6/1**. Little effect either way: at dc_share 0.7 the cap `others x keep` binds, as the researcher says. P1a-022 is weak support; the central is a judgement. |
| west.inp.outbid | 0/0.3/1 | 0.15/0.5/0.85 (D) | REJECT (keep 0/0.3/1) | The only InP-specific evidence is P1a-022, where the CEO attributes the datacom tilt to telecom-side supply, not to bids; P1a-021 measures the shortage, not allocation; and InP is in `outbid_upstream` (inside the recovery limit) with AI already the main buyer (dc_share 0.4), which is the researcher's own "no pool to outbid" case. Add P1a-021/022 to the note; no value change. |
| west.gallium / germanium / faraday / tungsten .outbid | 0/0.3/1 | 0.1/0.4/0.8 (D) | ADJUST | **0/0.4/1** each. The only cited evidence (P1a-027, A) bounds the high end, which the rule does not let a D handoff cut; the central move from 0.3 to 0.4 is a small judgement the handoff rule permits. If the phase prompt prefers evidence-only central moves, keep 0.3: nothing here measures recovery for these four. |
| west.hf.outbid | 0/0.3/1 | 0.1/0.4/0.8 (D) | ADJUST | **0/0.4/1**. P1a-004 is about chip allocation by fabs, not HF allocation to fabs; the analogy (leading-edge fabs as the high-margin HF buyer) is reasonable but is analogy. |
| west.goes.outbid | 0/0.3/1 | 0.1/0.35/0.7 (D) | ADJUST | **0/0.35/1**. Derived by analogy from the transformer row (mini); the mini itself said "keep: no evidence". Low stakes (goes dc_share 0.15). Keeping 0.3 is equally defensible. |
| west.transformer.outbid | 0/0.4/1 (already MOD-W) | endorse mini 0.2/0.4/0.7 (C) | ACCEPT as already applied | No change. The WoodMac caveat (DC-bound units more Chinese, PW-TRF-030) belongs in the note. |
| west.battery.outbid | 0/0.4/1 (already) | endorse (D) | ACCEPT as already applied | No change. |
| west.pv.outbid | 0/0.4/1 (already) | endorse (C) | ACCEPT as already applied | No change. |
| west.yttrium.outbid | 0/0.5/1 (already) | endorse (C) | ACCEPT as already applied | No change. |
| west.outbid_lag_q | 0/4/12 | keep (C) | ACCEPT | Add P1a-005/006/019 to the note. |
| west.hw.optics.essential | 0.2/0.6/1 | 0.35/0.6/0.8 (D) | REJECT narrowing (keep 0.2/0.6/1) | Central unchanged; the narrowing rests on D02, a judgement. Add P1a-024/025 and D02 to the note as the first evidence for the row (it currently has "no source"). |
| west.hw.power_electronics.essential | 0.2/0.6/1 | 0.1/0.35/0.8 (D) | ADJUST | **0.1/0.35/1**. The central move is supported by P1a-026 (GaN buys density; silicon does the job in the same PSU) and by the row's own note ("silicon parts substitute at lower density"); the low end widens (allowed); the high end stays at 1 (D cannot cut it, and a Si requalification takes time the row does not otherwise carry). |
| west.nd_magnet.supply_own (west_hillclimb_so.csv) | 0.62/1.5/4.2 | 0.95/1.25/1.6 (C) | ADJUST | **0.62/1.25/4.2**. The current central is a refit of a placeholder product with no measurement behind it, so moving it to the first measured value (D03, two C sources) is right; the high end 4.2 is a placeholder artefact but the rule keeps it on C evidence. Note in the row that the measured Chinese capacity/output band is 1.09-1.5 and that the spare is Chinese (spare_china_share applies). |
| west.dy_magnet.supply_ratio0 | 0.6/1.2/1.8 | 0.65/0.85/1.05 (D) | ADJUST | **0.6/0.85/1.8** (x live slack 0.9/1.15/2 gives a central product of about 0.98). Better, as the researcher says: add `west.dy_magnet.supply_own` = nd_magnet's adopted row (0.62/1.25/4.2), which `own_supply` reads with no code change; then supply_ratio0 is unread. Note the researcher's product arithmetic used the old slack 1/1.5/2; the live slack is 0.9/1.15/2. |
| west.optics_module.supply_ratio0 | 0.6/1.2/1.8 (placeholder copied from faraday) | 0.45/0.55/0.7 (C) | ADJUST | Preferred: add **`west.optics_module.supply_own` 0.6/0.77/1.0** (B: P1a-021 gives supply/demand 0.70-0.77 in 2026; high end 1.0 from LightCounting's "gone by end of 2026"; low end widened for Lumentum's "more than 30%"), which removes the phantom spare directly. If staying with the product: **0.45/0.67/1.8** for supply_ratio0 (0.67 x live slack 1.15 = 0.77; high kept per the rule). The researcher's 0.55 central was computed against the old slack 1.5 and would give 0.63 under the live slack. The current central (1.2 x 1.15 = 1.38, about 40% spare) has no support, so moving it is required whatever the grade; the evidence for the central is B, so this is one of the two narrowings the rule allows if the supply_own route is taken. |
| west.inp.supply_own | 0.4/0.85/1.2 | 0.6/0.75/0.95 (B) | ACCEPT | B evidence (P1a-021: 0.70-0.77 now; shortage expected to clear by end 2026) supports both the central and the narrowing. The row's note already cites the same two sources for the old range, so this is an update of the same evidence to April 2026, not a new reading. Carry the independence caveat from P1a-021. |
| west.electronics.supply_own | 0.45/0.7/1.2 | 0.5/0.7/0.95 (C) | REJECT (keep 0.45/0.7/1.2) | Central unchanged; the narrowing is on three C relays (TrendForce). The current note already explains the high end as ordinary-grade spare. Add P1a-018/019/020 to the note. |
| west.supply_slack | 0.9/1.15/2 (already MOD-W) | 0.9/1.15/1.5 (C) | ACCEPT as already applied | The high end 1.5 is the mini's D/C narrowing and was correctly not taken. |

Net: 2 ACCEPT (inp.supply_own; outbid_lag_q keep), 5 ACCEPT-as-already-applied, 13 ADJUST to unions, 4 REJECT (inp.outbid central, optics.essential narrowing, electronics.supply_own narrowing, and no value change for any of them). One new row recommended (`west.optics_module.supply_own`, B) and one optional (`west.dy_magnet.supply_own`).

Direction for the next rebuild (not a run): with the unions instead of the narrowed ranges, the ob = 0 tail is kept, so the upper-tail shrinkage the researcher expects in sec. 5 is smaller; the optics supply correction (central product from about 1.38 to 0.77) pushes the other way and is the one change here with a B grade. The researcher's "both sets together" advice stands.

## 3. Article lines

Line 1 (allocation pattern): **reword**. As written it says suppliers served large customers first in "every recent shortage we checked" including "China's 2025 magnet curbs", but in that episode Beijing's licences, not suppliers, chose who got Chinese supply (P1a-015), and the evidence for data centres is absence from a factbox plus stocks (P1a-014). Also "served first" was not "served in full" (52-70 week server-chip waits, P1a-006). Safe version:
> In the shortages we checked where suppliers chose the queue, the 2021 chip crunch, the 2018 capacitor squeeze and today's transformer backlog, the largest, highest-margin, long-contract customers were served first, though not in full; carmakers, small utilities and gadget makers waited longest. In China's 2025 magnet curbs the queue was Beijing's licences: car plants stopped, data centres did not, though stocks and the short squeeze explain that as well as priority does. For most inputs, AI data centres are now the customer suppliers serve first.

Line 2 (where protection works): **safe with two words changed.** "That protection is real where AI is a sliver of demand" overstates D-grade rows; use "has the most room to work where AI is a sliver of demand: magnets, rare earths, transformers." "Roughly a quarter to a third short of demand" is correct (1-1/1.3 = 23%; Lumentum ">30%"). Keep "there is no telecom buyer big enough to outbid" (telecom and enterprise are about 30% of the market at the central dc_share). Add, if space allows, that for transformers data centres had been buying the Chinese units (PW-TRF-030), so a cut lands on them first.

Line 3 (political ceiling): **reword one clause.** "Taipei, Berlin and Washington pressed TSMC" is captured for Taipei and Berlin (P1a-007 and the Altmaier letter in the same capture) but not for Washington in this block. Either capture a source for the US request or write "Taipei and Berlin pressed TSMC to put auto chips first". "US defence orders legally jump the queue" is A-grade (P1a-027). Change "invites the same reallocation" to "could invite the same reallocation": it is an inference, not an observed case for AI.

Line 4 (targeting): **safe as written**, resting on D01 (C) with the two conditions (non-Chinese capacity short of AI demand; Beijing policing re-supply) stated. Optionally "roughly a third of AI's module demand" could be added for optics at the central rows (0.36), but it is a central of placeholder shares, so leave it out of the article.

## 4. Smaller corrections to CUSHION.md

- Sec. 1: "carmakers had cancelled orders" -> "delayed orders" (P1a-004 capture).
- Sec. 1: "Murata ... added about 10% to output" -> "announced a 10% increase" (P1a-011).
- Sec. 0 and the proposals table: the "current" values for transformer, battery, pv and yttrium outbid and for supply_slack are stale; the live rows already carry MOD-W's unions.
- Sec. 3 table and proposals.csv: the product arithmetic for dy_magnet and optics_module uses the old slack 1/1.5/2; the live slack is 0.9/1.15/2.
- Sec. 4 / D01: the list of inputs that reach 0.65-1.0 at the high ends is eleven inputs, not five (see D01 above).
- Sec. 5: dampers.md's base is 0.99 months at year 2 and 2.07 without outbidding; "about 1.0 to 2.1" is right, and the "not for citation" label is correctly carried.
