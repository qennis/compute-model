# SC2: FE6's bill-text and scenario findings, verified and measured; FE6 F8-F10 and FE7 F2-F3 parameter items (block SC2, 2026-10-27 night)

Scope: FE6 findings 1, 3, 4, 5, 6 (scenario definitions: decisions for Quinn); FE6 8 and 10 (parameters); FE6 9 (US-firm parts
made abroad); FE7 finding 2 (TC's cascade constant and the rare-earth central; lead's request) and FE7 finding 3's parameter half
(ally.leakage.JP and .KR on the four-quarter basis).

Files:
- this reading;
- `docs/hillclimb/rederive/SC2/claims.csv`: RSC2-001..005 (ingest dry-run: 5 valid, 0 errors);
- `docs/hillclimb/rederive/SC2/proposals.csv`: 6 rows (2 move central by definition correction, 3 keep, 1 flag). Every row was
  evaluated with its derivation function against the evidence table, and through `apply_rederive.range_rule`. All pass.

No config, code, parameter or evidence file was edited. Scenario variants were defined only through `--set` overrides of the run
(listed in section 2).

**Summary for the lead.**
- **F6 (certification route) is the decision that matters.** At 16 quarters, no reallocation, the median moves from 9.4 months under
  C-B-fast (the default) to 1.8 under C-A, 6.2 under C-B-slow and 4.3 under C-B-partial. Nothing else in this block comes close.
- **F1 (resist).** The text reaches resist at covered facilities. Adding it raises the median by 4.7 months at 16 q (none, C-B timing)
  and 6.6 months under floor. Under mix it adds about 0.6 months, under full nothing, and under C-A nothing (C-A's case-by-case
  leakage).
- **F3 (stockpiling).** Surge plus pull-forward lowers the median by 1.1 / 1.7 months at 16 / 28 q (none). Moving retaliation to
  enactment does nothing measurable (0.1 months or less).
- **F5 (SA 6691 timing).** SA 6691's statutory C-B timing adds 0.5-0.9 months (none).
- **F4 (truce).** Taking the truce collapse out of the bill's account adds 0.5-0.9 months (none), and about 0.4 at P(lapse) 0.5.
- **FE7.** Drawing TC's cascade: +0.0-0.1 months. The ree central at 0.75: +0.1-0.4 months.
- **Parameter items: all second order** (at most 0.15 months).

## 1. Verification against the texts and the code

Texts read:
- S. 4281 as introduced (`raw/bills/S4281-is.htm`), all of sec. 3;
- SA 6691 sec. 6040 (`raw/bills/SA6691-CREC-2026-07-14-pt1-PgS3947.htm`).

Code read:
- `configs/toy.yaml`: model flags and the `phase2`, `phase6` and `phase8b` blocks;
- `model/core.py`: `cut_window`, `cut_step`;
- `model/west.py` and `model/bwest.py`: `_retaliation`;
- `model/cert.py`;
- `model/china.py` and `model/bchina.py`: bite, leakage, surge, pullforward;
- `model/p5out.py` and `model/phase2.py`.

| finding | verdict | what the text / code says |
|---|---|---|
| F1 resist at covered facilities | **confirmed** | S. 4281 3(b)(1)(B), 3(c)(2)(A)(ii) (RSC2-003), 3(c)(3)(C) (RSC2-001), 3(d)(5) and 3(g)(3) (RSC2-002) all run on "applicable items" to covered facilities, not on covered SME. 3(g)(3) reads "any item that is or can be made subject to the Export Administration Regulations". Resist is outside only the countrywide limb (covered SME). SA 6691 6040(b)(1)(B), (b)(3)(A) and (c)(2)(A)(ii)(III) say the same, with "presumption of denial". 3(c)(1)(B) (day 150, US rules) also applies "comprehensive end-user or end-use restrictions to all covered facilities" (RSC-032); that reaches resist that is US-origin, foreign direct product or above de minimis at day 150. In the code, JPX is on no lever of M. `M+JPresist` carries it on ally.cert_q with mirror leakage, labelled "NOT IN BILL TEXT", and `docs/ASSUMPTIONS.md:418` says no text sets it. **What is contested is implementation, not the text:** will BIS assert jurisdiction over a Japanese resist with no US content? "Can be made subject to" is the stretch. |
| F3 clock at day 150 | **confirmed** | `core.cut_window` starts retaliation at `grid.cut_step(p)` = scenario.cut_start_q, the same step as the US cut (west._retaliation, bwest._retaliation). Nothing in `model/` reads `t.us_rule` or `t.cert` (grep). Only `surge.window_q` is read (china.py 376, 600; bchina.py 881, 1134). `surge`, `pullforward` and `idle_tools` are false (toy.yaml 317-319). The text: 3(c)(4)(A)(ii) "interim steps ... to prevent stockpiling"; (B)(i) "the risk that countries of concern may take advantage of the delay to further stockpile". **Caveat on the variant:** the existing `surge` variant surges every group with lost imports **and parts** (china.py 598). SC found the record does not support a surge for parts: 8486.90 never surged (RSC-021). |
| F4 truce collapse in every draw | **confirmed in the code**; dates not re-checked | Every headline pair is `[M*, TC]` or `[M*-fold, TCf]` (phase6.report.headline, phase8b.headline_pairs). The Ann. 70 suspension of Ann. 58 is on the record (RSC-002, RSC-003). The expiry dates (10 Nov 2026, 27 Nov 2026) come from FE6's web check, which I did not repeat. |
| F5 SA 6691 | **confirmed** | The `SA6691` scenario exists only in the `phase2` block (toy.yaml 1008: S4281 with presumption-of-denial servicing rows); the phase-6 M family has none. `model.bill_text: SA6691` swaps only the fold and concession rows (`.SA6691`) and turns the Q8 servicing reach off (`reach.py:82`, S4281 only). Text differences verified: (1) the covered-SME minimum list drops "materials and software that require a licence" and names 3B001, 3B002 and 3B993.f.1 (excluding f.1.b2); (2) covered facilities name SMIC, Hua Hong, Huawei, CXMT, YMTC and Chinese SME makers, extended only to "subsidiary or affiliate of or a successor to" (the JV, teaming, joint-development and technology-transfer partners are gone); (3) the extension rules are due "not later than the date of the submission of such certification", with a 30-day deferral (RSC2-004) and the 90-day waiver; (4) (e) allows confidential certifications; (5) (h) applies ECRA 1762, so the APA does not; (6) (c)(1) says "update" where S. 4281 says "apply". |
| F6 C-B-fast default | **confirmed** | `model.cert_scenario: {NL: C-B-fast, JP: C-B-fast, rest: as_NL}` (toy.yaml 339). `cert.py` reports the five scenarios side by side (phase6.cert_report). The headline table carries every scenario in its `cert` column, but the default pair is C-B-fast. **The text point:** S. 4281 sets no date for the (c)(3) rules, so its own reading is closer to C-B-slow. SA 6691 dates them at day 150 (+30 days), which is C-B-fast's timing or faster. |
| FE7 F2 TC cascade | **confirmed** | phase6 `TC: {..., cascade: 1.0}` (toy.yaml 1148-1149; also in the phase4 and phase5 blocks). R1, R2 and R2w draw `retal.cascade` (0\|0.5\|1). |
| FE7 F3 JP/KR basis | **confirmed** | `ally.leakage.JP` (0.2\|0.6\|1.0) bounds B17-032/033, which are four-quarter shares. `ally.leakage.KR` adopts Q7-P25, which sits between B17's four-quarter reference points. NL was converted to the in-window rate in D-HC-41; these two were not. |

## 2. How the measurements were made

**Model state.**
- The repository's working tree changed while I worked:
  - D-HC-45 (`litho.light_src.us_share` 0.3 -> 0.525) was committed at 00:59;
  - block MT2 was editing `model/*.py` and `configs/toy.yaml` uncommitted.
- My first batch therefore mixed parameter states, so I discarded it (it is kept, not cited, in `scratchpad/sc2/runs_mixed_state`).
- Every number below comes from an export of **HEAD 9b21165c** (`git archive` of model/, params*/ and configs/ into
  `scratchpad/sc2/head`). That is the canonical run p6-5b3e58971e2d plus D-HC-45, read-only.
- Parameter tables are identical across runs except for each run's named override (checked: `params_used.csv` diffs).
- The X matrix is identical. Where a run changes the West side only, China's delay is identical draw for draw.
- The base gives M x TC 1.56 / 9.38 / 27.08 months at 8 / 16 / 28 q (none). The canonical gives 1.60 / 9.61 / 27.55; the
  difference is D-HC-45.

**Runs.**
- Command: `nice -n 10 .venv-uv/bin/python -m model.run --steps p6 --set stochastic.draws=1000` with
  `runs_dir=<scratchpad>/sc2/runs`.
- Lead slice only: `phase6.slices={p:[central], smic_op:[defect]}`, and `phase6.chain=[default]`.
- `phase6.claim_quarters` extended to 8-11, 16-19 and 28-30 for the timing composite.
- One process at a time. The scripts are `scratchpad/sc2/run_all.sh`, `cmp.py` and `an_base.py`.
- Series: `relative_installed` (months), the median of 1,000 draws.
- **"d" is the paired per-draw difference.** Its median is often 0 because the change binds only in some draws. So the tables give
  the change in the median (level minus level), and quote paired 5-95% bands where they help.

**Scenarios defined by `--set` in the base run (no file edits).**
- The resist companion at every policy and under fold: `M{-mix,-floor,-full,-fold}+JPresist`.
- `M*+JPXcb`: resist on JPX from the C-B rule date (`lag:JPX = cert.rule_q.fast + t.apa_overlay`), mirror leakage
  `ally.leakage.JP`.
- `M*+JPXca`: resist under C-A (`cert_scenario: C-A`, `leak:JPX = ally.leakage_ca.JP` with no window).
- `M*+JPX0`: resist cut at day 150 (`lag:JPX = 0`). This is the reading that 3(c)(1)(B)'s US end-user rule reaches it at once.
- `TCcd` and `TCfcd`: TC and TCf with `cascade: retal.cascade`.

**Runs with overrides** (`--set overrides={row: [low, central, high]}`, which keeps the row sampled, so the pairing holds):

| run | override |
|---|---|
| `surge` | variant surge |
| `pullforward` | variant pullforward |
| `surgepf` | both |
| `sa6691` | cert.rule_q.fast 0\|0.33\|1.33 |
| `ree75` | retal.TC.depth.ree 0.25\|0.75\|1 |
| `leakjpkr` | ally.leakage.JP and .KR 0.6\|1\|1 |
| `outbid` | both magnet outbid rows 0.3\|0.8\|1 |
| `toolleak` | scenario.cut_effectiveness.tool 0.5\|0.9\|1 |
| `rfsg` | etch.rf_gen.lever SG |
| `rfnone` | etch.rf_gen.lever on no lever |

**Headline reference (base, C-B-fast).** M x TC, median at 8 / 16 / 28 q:
- none: 1.56 / 9.38 / 27.08;
- mix: 0.15 / 1.42 / 6.75;
- floor: 0.01 / 5.34 / 22.41;
- full: 0.00 / 0.00 / 0.12;
- M-fold x TCf: 1.18 / 8.86 / 26.27.

## 3. Decisions for Quinn (scenario definitions)

Ordered by measured effect on the headline. "Change" is the change in the median, in months, at 8 / 16 / 28 quarters.

### D1 (FE6 F6). Which certification route does the headline stand for?

**Question.** The headline pair runs with `cert_scenario` C-B-fast for NL and JP. Under that route the US certifies diplomacy
"exhausted" and imposes (c)(3) rules on Dutch and Japanese items 0-1.7 quarters after day 150. Should the headline stay
conditional on that route, sit beside C-A, or move?

**What the text says.**
- S. 4281 3(c)(2) leaves (A) or (B) to the executive.
- 3(c)(3) gives the extension rules no date, which is the C-B-slow timing (cert.rule_q.slow 2.4-6.3 q).
- SA 6691 6040(c)(2)(A) makes them due with the certification (+30 days deferral, +90 days waiver), which is C-B-fast or faster.
- The record (2023) is a negotiated trilateral with later, narrower allied rules. Dutch licensing then passed 88-92% of the flow
  (B17-029/030).

**Measured** (base run, same draws; median; hold unless marked):

| route | none 8/16/28 | mix 8/16/28 | floor 8/16/28 | full 28 | fold none 8/16/28 | P(>6 mo) at 16 q, none |
|---|---|---|---|---|---|---|
| C-B-fast (default) | 1.56 / 9.38 / 27.08 | 0.15 / 1.42 / 6.75 | 0.01 / 5.34 / 22.41 | 0.12 | 1.18 / 8.86 / 26.27 | 0.79 |
| C-B-slow | 0.48 / 6.16 / 23.12 | 0.02 / 0.60 / 5.07 | 0.00 / 2.21 / 18.03 | 0.00 | 0.40 / 5.62 / 22.31 | 0.52 |
| C-B-partial | 0.81 / 4.28 / 12.01 | 0.06 / 0.32 / 1.35 | 0.00 / 0.12 / 1.51 | 0.00 | 0.63 / 3.82 / 10.95 | 0.33 |
| C-A | 0.37 / 1.83 / 5.44 | 0.02 / 0.09 / 0.51 | 0.00 / 0.00 / 0.00 | 0.00 | 0.36 / 1.61 / 4.58 | 0.04 |
| C-none | 0.29 / 1.50 / 4.43 | 0.00 / 0.04 / 0.31 | 0.00 / 0.00 / 0.00 | 0.00 | 0.31 / 1.26 / 3.52 | 0.02 |

The canonical run p6-5b3e58971e2d gives the same picture: none at 16 q, C-B-fast 9.61, C-A 1.80.

**This is the largest single choice in the model's scenario layer.** Under C-A the bill's effect at 16 q is a fifth of the
headline. Under C-A, floor policy closes the gap entirely.

**Options.**
- (a) Keep C-B-fast as the single headline and say in the headline sentence that it is conditional on the (B) route with prompt
  rules.
- (b) Co-headline C-A and C-B-fast as the bounding pair (cert.BOUNDING already names them).
- (c) Make C-B-slow the S. 4281 headline (the text's no-date reading). Keep C-B-fast as the SA 6691 reading (its statutory date)
  and C-A beside them.

**Recommendation: (b), with the vehicle stated (see D3).** If the headline stands for SA 6691, C-B-fast's timing is the text. If it
stands for S. 4281, C-B-fast is the least text-supported timing and C-B-slow should sit beside it. In no case should a single number
be shown without C-A next to it: the gap (9.4 against 1.8 months) is the headline's main uncertainty, and it is a choice by the
executive that has no base rate.

### D2 (FE6 F1). Is ArF resist at covered facilities in the bill?

**Question.** The text's covered-facility limb reaches "all applicable items". Should resist (JPX) leave the "NOT IN BILL TEXT"
companions and enter the headline, or be reported beside it?

**What the text says.**
- After a (B) filing, 3(c)(3)(C) establishes US jurisdiction over applicable items from the ally and prohibits their export to any
  covered facility (RSC2-001).
- An (A) certification requires the ally to license all applicable items to covered facilities with a policy of denial
  (RSC2-003).
- "Applicable item" covers any item that is or can be made subject to the EAR (RSC2-002).
- At day 150, 3(c)(1)(B)'s US end-user rule covers resist that is US-origin, foreign direct product or above de minimis (RSC-032).
- The extraterritorial step for a Japanese resist with no US content ("can be made subject to") is an implementation question.
  The text does not settle it.

**Measured** (base run; change in the median from adding resist, hold M x TC; fold M-fold x TCf):

| reading | none | mix | floor | full | fold none |
|---|---|---|---|---|---|
| C-B timing (`JPXcb`: from cert.rule_q.fast, mirror leakage) | +2.21 / +4.70 / +3.64 | +0.08 / +0.60 / +0.63 | +2.69 / +6.59 / +5.77 | 0 / 0 / +0.02 | +2.55 / +5.12 / +4.25 |
| existing companion (`M+JPresist`: ally.cert_q timing) | +1.88 / +4.56 / +3.59 | +0.07 / +0.56 / +0.66 | +2.24 / +6.41 / +5.72 | 0 / 0 / +0.03 | +2.19 / +4.92 / +4.17 |
| day 150 (`JPX0`) | +3.24 / +5.16 / +3.82 | | | 0 / 0 / +0.01 | |
| C-A (`JPXca`: case-by-case leakage, no run-off; against M~C-A) | +0.01 / +0.08 / +0.16 | | | 0 | |

Under C-B timing, P(>6 months) at 16 q (none) rises from 0.79 to 0.95.

**Caveat.** The resist rows are thin:
- `litho.resist.alpha` and `dom_share_end` are placeholders;
- `cover_scale` 0.15-1 rests on B12 (grade C);
- the 5-95% band of the paired change runs from about 0 to +10 months at 16 q.

**Options.**
- (a) Leave it as a companion, but relabel it: "in the text's covered-facility limb (3(c)(3)(C), 3(g)(3)); implementation
  contested".
- (b) Report the resist pair beside the headline at every policy and route, in the headline table, not among the companions.
- (c) Put JPX in the headline under C-B with a drawn implementation probability (FE6: 0.3 | 0.6 | 0.9). This needs a drawn-switch
  key, which is a code change.

**Recommendation: (b) now, with (a)'s label in every case.** "NOT IN BILL TEXT" is wrong on the text and an expert will say so.
(c) would add roughly 0.6 x 4.7, about 3 months, to the 16 q median under none. That is too large to rest on placeholder rows and on
an untested jurisdictional reach without Quinn's decision. Option (c) also requires `docs/ASSUMPTIONS.md:354` and `:418` to change.

### D3 (FE6 F5). Which vehicle does the headline stand for, and should SA 6691 be a full scenario?

**Question.** The MATCH language is moving as SA 6691 sec. 6040 (the Senate NDAA amendment); S. 4281 is in committee (RSC-026). The
M family is S. 4281. Should the headline say which text it is, and should SA 6691 get its own M scenario?

**What the text says.** See section 1, F5. The material differences:
- dated C-B rules (day 150 + 30);
- narrower covered SME (no "materials ... that require a licence"; 3B993 limited to f.1);
- narrower covered facilities (the JV and technology-transfer partners are gone);
- confidential certifications;
- APA exempt.

**Measured.** Only the timing can be expressed with existing knobs: `cert.rule_q.fast` at SA 6691's 0 | 0.33 | 1.33 quarters after
day 150 (RSC2-004), with everything else S. 4281's (bill_text S4281, so the Q8 reach stays on).

| | none | mix | floor | full | fold none |
|---|---|---|---|---|---|
| change in median, 8 / 16 / 28 | +0.52 / +0.85 / +0.55 | +0.07 / +0.23 / +0.26 | +0.28 / +0.87 / +0.76 | 0 / 0 / +0.09 | +0.49 / +0.78 / +0.87 |

The narrower covered-facility list would shrink what covered-facility reach and resist touch. It cannot be measured without
code (`fleet_split` has no covered/non-covered split of the donor pool; block ST).

**Not used.** `model.bill_text: SA6691` changes the fold rows **and** turns the Q8 servicing reach off (`reach.py:82`). Those are
two things at once, so I did not use it as an SA 6691 measurement.

**Options.**
- (a) State in the ODD and the headline sentence that the M family is S. 4281, and report SA 6691 timing as a variant.
- (b) Build an M-SA6691 scenario: timing at day 150 + 30, the `.SA6691` fold rows, and Q8 reach rows for SA 6691. The last needs
  a reach table for SA 6691 (Q8's is S. 4281's only), which is research plus code.
- (c) Re-point the headline to SA 6691.

**Recommendation: (a) tonight, (b) as the next block.** The timing effect alone is under 1 month. The vehicle choice matters
mostly through D1: under SA 6691, C-B-fast is the statutory timing.

### D4 (FE6 F3). Stockpiling before the rule, and retaliation at enactment

**Question.** Should China's buying ahead (surge, pull-forward) be on by default, and should retaliation start at enactment rather
than at the US rule?

**What the text says.**
- S. 4281 itself expects stockpiling in the passage-to-rule window: 3(c)(4)(A)(ii) and (B)(i).
- The record shows one dated-window surge, the 2023 Dutch window: scanners 1.7-2.0x in units, 8486.20 +80% (B18-014, RSC-021).
- It shows none before the US rules and none in parts (RSC-021).
- MOFCOM's countermeasures came days after US measures (FE6; not re-checked).

**Measured (stockpiling)**, change in the median:

| variant | none | mix | floor | full | fold none |
|---|---|---|---|---|---|
| surge | -0.54 / -0.86 / -1.09 | -0.11 / -0.38 / -0.55 | -0.03 / -1.18 / -1.50 | -0.05 / -0.01 / -0.12 | -0.45 / -0.91 / -0.91 |
| pullforward | -0.06 / -0.26 / -0.68 | -0.01 / -0.10 / -0.68 | 0.00 / -0.57 / -0.90 | 0 / 0 / -0.10 | -0.03 / -0.23 / -0.46 |
| both | -0.59 / -1.13 / -1.72 | -0.11 / -0.50 / -1.08 | -0.03 / -1.73 / -2.47 | -0.05 / -0.01 / -0.12 | -0.49 / -1.18 / -1.52 |

Paired band for both at 16 q (none): -2.5 to -0.4.

**Measured (retaliation at enactment).** Composite: China's delay at q less the West's delay at q + L, from the same draws. L = 2
quarters is about t.us_rule's central (enactment to the US rule).

| | none | fold none |
|---|---|---|
| change in median, 8 / 16 / 28 | -0.07 / -0.02 / +0.03 | -0.06 / 0.00 / +0.05 |
| paired 5-95% at 8 q | -0.9 to +0.1 | |

L = 1 gives about half that. Caveat: the composite treats the West block as time-invariant after the cut; calendar-dependent
demand growth is ignored.

**Options.**
- (a) Keep both off; report surge, pullforward and both beside the headline.
- (b) Surge on by default for the scanner and track groups only, on the 2023 Dutch analogue. This needs a per-group surge switch,
  which is a code change: the existing variant also surges parts, against RSC-021.
- (c) Move retaliation to enactment (code).

**Recommendation: (a) now, and (b) as a structural change for Quinn's decision.** The text and the one dated-window episode support a
scanner surge. Measured with the over-broad existing variant, the surge alone moves the headline by 0.5-1.1 months (none) and
1.2-1.5 under floor, below the headline's own spread. **No change for retaliation timing:** it does not move the headline (0.1
months or less). Say that once in the ODD.

### D5 (FE6 F4). Is the truce collapse the bill's?

**Question.** Every headline draw charges the full truce collapse (TC) to the bill. The suspensions (Ann. 70 to 10 Nov 2026, Ann. 72
to 27 Nov 2026, per FE6) may lapse without any bill. Should the headline carry TC in full, or only the bill's increment over a
truce state drawn with P(lapse | no bill)?

**Measured.**
- The bill's retaliation share is the change from M x TC to M x R0 (China's side unchanged):

  | | none | mix | floor | full | fold none |
  |---|---|---|---|---|---|
  | change in median, 8 / 16 / 28 | +0.51 / +0.91 / +0.59 | +0.14 / +0.70 / +0.32 | +0.28 / +0.93 / +0.87 | +0.01 / +0.01 / +0.29 | +0.29 / +0.46 / +0.42 |

- A truce-state mixture (with probability π the truce lapses anyway; those draws take the R0 pair, since the bill adds no
  retaliation), median under none at 8 / 16 / 28:

  | π | median |
  |---|---|
  | 0 (as now) | 1.56 / 9.38 / 27.08 |
  | 0.3 | 1.71 / 9.69 / 27.18 |
  | 0.5 | 1.84 / 9.78 / 27.33 |
  | 0.7 | 1.94 / 9.90 / 27.48 |

- Side finding: `M x R3NL` equals `M x R0` to two decimals at every quarter. The EU-node cut moves nothing, which bears on FE6 F7.

**Options.**
- (a) Keep TC in every draw and state in the headline sentence that the bill is charged with the whole truce collapse.
- (b) A drawn truce state (a code change: a draw that switches the retaliation pair).
- (c) Report the R0 pair beside the headline as "if the truce lapses anyway".

**Recommendation: (a) plus (c).** The effect is 1 month or less at every quarter and policy, and the direction is known: charging TC
understates the bill's relative effect. A drawn truce state adds a probability with no base rate for a sub-month change.

### D6 (FE7 F2). TC's cascade: a constant 1.0 or drawn?

**Question.** Should TC (and TCf) draw `retal.cascade` (0 | 0.5 | 1) as R1, R2 and R2w do, instead of the constant 1.0?

**Record.** No enforcement of the 0.1% rule is on record (RSC-018); Ann. 61 was suspended before use (RSC-003).

**Measured** (`TCcd`, `TCfcd`; change in the median):
- none: +0.01 / +0.05 / +0.10;
- mix: +0.01 / +0.02 / +0.04;
- floor: 0.00 / +0.05 / +0.07;
- full: 0 / 0 / +0.05;
- fold: +0.01 / +0.03 / +0.03.
- Paired 95th percentile: +0.6 at 28 q.

**Recommendation: draw it.** It is consistent with every other retaliation, it is one config line, and the effect is 0.1 months or
less. That makes it a definition consistency fix rather than a substantive choice. It is still a scenario definition, so it needs
Quinn's sign-off.

### D7 (FE7 F2). retal.TC.depth.ree: central 0.9 (stress label) or 0.75 (deepest sustained on record)?

**Background.** D-HC-42 kept 0.9 as a stress case. SC set out the two options (SC.md part 2, section 3).

**Measured.**
- `ree75` (0.25 | 0.75 | 1), change in the median:
  - none: +0.24 / +0.38 / +0.13;
  - mix: +0.05 / +0.27 / +0.06;
  - floor: +0.03 / +0.47 / +0.21;
  - full: 0 / 0 / +0.08;
  - fold: +0.06 / +0.19 / +0.13.
- The canonical run's fixed-depth slice (hcdepth, depth 0.75 against drawn, hold none) gives +0.22 / +0.40 / +0.28.
- The S. 4281 decision flips only for M-full x TC at 16 q, at depth 0.897 (depth_flip.csv). The flip sits at the 0.9 central, so
  0.75 keeps "enact" there too.

**Recommendation.** The effect is 0.4 months or less. Choose on defensibility, not on the number.
- I recommend **0.75 with the label "truce collapse at the deepest sustained depth on record"**, together with D6. Both move the
  headline the same way, by at most about 0.5 together.
- Then keep 0.9-1 as the depth slice. As things stand, an expert can say "your central retaliation is deeper than anything China
  has sustained" (FE7) and be right.

## 4. Parameter items (proposals.csv)

| param | current | proposed | action | basis | measured effect on M x TC (none, 8/16/28) |
|---|---|---|---|---|---|
| ally.leakage.JP | 0.2\|0.6\|1.0 | 0.6\|1\|1 | move central (definition correction) | NL's formula, share / (1.34 / 4), on B17-032 (0.2, 0.9) with RS1-002 (A) | -0.13 / -0.14 / -0.14 (with KR) |
| ally.leakage.KR | 0.45\|0.7\|0.9 | 0.6\|1\|1 | move central (definition correction) | NL's formula on B17-027's low (0.2) and Q7-P25's central (0.7) | (with JP) |
| west.nd_magnet.outbid | 0\|0.3\|1 | keep | keep, re-based | no row measures it; the 2025 episode replay shows zero disruption at every outbid value | 0.3\|0.8\|1: 0.00 (every draw) |
| west.dy_magnet.outbid | 0\|0.3\|1 | keep | keep, re-based | as above | as above |
| scenario.cut_effectiveness.tool | 0.2\|0.85\|1 | keep | keep, reason amended | range rule; the reach argument (RSC-014) is dropped; the stale "not read by the headline" is corrected (leak_scope class is the default) | 0.5\|0.9\|1: +0.03 / +0.03 / +0.04 |
| etch.rf_gen.lever | US | US | flag | AE makes its generators mainly in PH, MY, MX and CN (RSC2-005, A) | SG lever: +0.03 / +0.02 / +0.03; never cut: 0.00 |

Notes.

1. **JP and KR (FE7 F3).**
   - JP's evidence is a licensing regime with no window. So the conversion formula's premise is not literally what B17-032
     measured: it assumes the year's leakage all fell inside the window.
   - The analogy SC drew gives the same answer. Inside a grandfather window a mirror passes at least what case-by-case licensing
     passes (0.9), and the one measured denial window passed the flow uncut (NL: 1).
   - KR: Q7-P25's own ends both convert to 1 (0.45 / 0.335 and 0.9 / 0.335 are both above 1). I kept NL's low of 0.6 so the
     width is not narrowed on grade-D evidence.
   - `apply_rederive.range_rule` passes both rows mechanically because RS1-002 is grade A. The honest basis is the definition
     correction, so pass them under `--definition-correction` as NL was.
   - Caution, as for NL: with leak 1, the JP and KR mirrors have zero bite inside the window, and `ally.leakage.window_q` carries
     all of the in-window uncertainty.
2. **outbid (FE6 F8).**
   - FE6's 2025 pattern (Ford stopped, data centres did not) is reproduced by the model at any outbid value. The magnet episode
     replay (`validation/results/episode_magnets.parquet`) shows zero disruption in all 1,000 draws, because stock cover and lead
     times absorb a one-quarter cut.
   - So the record does not identify the row, and the range rule forbids FE6's 0.3 | 0.8 | 1.
   - It also does not matter for the headline: zero change in every draw. The magnet inputs do not bind the West in the headline
     pairs.
3. **cut_effectiveness.tool (FE6 F10).**
   - The double count is real in the reason text (RSC-014 is a reach argument) and I removed it.
   - The values stay: nothing measures the binding share, and RSC-007 is a grade-C upper bound (the verifier's ruling of
     2026-10-26).
   - The headline does not care: +0.03 months.

## 5. FE6 F9: US-firm parts made abroad

**The text** (as ST found for tools):
- The countrywide limb, 3(c)(1)(A), reaches covered SME "produced in the United States". "Covered SME" includes "a component
  therefor" (3(g)(10)(A)).
- The covered-facility limb, 3(c)(1)(B), reaches applicable items wherever made (de minimis and foreign direct product).

**The record.**
- Advanced Energy: "We manufacture our products primarily in the Philippines, Malaysia, Mexico, and China" (RSC2-005, A, FY2024
  10-K). It also announced the closure of its Zhongshan plant in 2025.
- MKS's 10-K property tables list power-solutions plants in the US (Rochester NY, Milpitas) and abroad. I did not size its China
  shipments by origin.
- A generator made inside China and sold there is an in-country transfer. It is reached only if it is subject to the EAR.

**Code.**
- `rf_gen` is on `etch.rf_gen.lever` (US) for the whole etch fleet (one pool).
- The chucks follow the etch vendors (`esc_follow_vendors`).
- The HBM kits follow their vendors (`follow_vendors`). Moving them means moving the vendor maps, which ST measured (at most 0.2
  months even at its outer bound).

**Measured.**
- rf_gen on the SG lever (the allied clock): +0.03 / +0.02 / +0.03 months (none); at most +0.04 under any policy.
- rf_gen on no lever (never cut): 0.00 at every quarter and policy. The RF generator never binds the headline.

**Conclusion.** As for whole tools, the US lever's reach on parts matches the text at covered facilities, where the headline reads,
and overstates it only on the donor pool's non-covered fabs. That has no measurable effect on the headline.

**Recommendation.** Add one sentence to ST's ODD paragraph: "the same holds for US-firm parts (RF generators, chucks, HBM kits); the
RF generator does not bind the headline (block SC2)". No row or code change.

## 6. Other findings for the lead

1. **The existing `surge` variant also surges parts** (china.py 598; bchina.py 1134). The record says parts never surged
   (RSC-021). Any default-on decision (D4 b) needs a groups switch.
2. **`M x R3NL` = `M x R0` exactly** in the base run. The Netherlands-targeted retaliation has no effect on the headline as built.
   This supports FE6 F7 (R3NL cuts the EU node's magnets and gallium, not Nexperia-type discretes).
3. **`west.*_magnet.outbid` has zero effect on the headline pairs**, so the magnet rows are not where the West's delay comes from.
   That may be worth a look by whoever owns the West block: TC cuts magnets at 0.9.
4. **The working tree moved during the night.** Measurements by different blocks tonight may sit on different parameter states.
   I exported HEAD 9b21165c and ran from it. Other blocks may want to do the same.
5. **The stale sentence in `scenario.cut_effectiveness.tool`'s reason** ("not read by the headline unless leak_scope class becomes
   the default") is wrong since block MT; fixed in the proposal. `scenario.cut_effectiveness` (the goods row) is now the one not
   read by the default.

## 7. Not done

- **SA 6691's narrower covered-SME and covered-facility scope.** Not expressible with existing knobs: it needs a split of the donor
  pool between covered and non-covered fabs, which `fleet_split` lacks.
- **A drawn implementation probability for resist** (D2 c) and **a drawn truce state** (D5 b). Both need code.
- **A surge for tools only** (D4 b). Needs code.
- **MKS's and AE's China-bound generator volumes by origin** (China customs 8504.40 / 8543 by partner): not pulled. The run shows
  they cannot move the headline.
- **FE6's suspension expiry dates (Ann. 70, 72):** not re-captured. FE6 cites Jones Day and Pillsbury; a primary MOFCOM capture
  would make D5's premise evidence.
