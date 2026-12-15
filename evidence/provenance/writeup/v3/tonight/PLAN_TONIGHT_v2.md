# PLAN_TONIGHT_v2: research redesigned around Quinn's article draft v4

Written 2026-11-13 01:10 by the lead, at Quinn's request ("redesign the night research to work towards this").
**This supersedes the ordering in `PLAN_TONIGHT.md`.** Its standing rules, file ownership, tests, equality checks and
commit plan (secs. 2 intro, 2B ownership, 4, 7) still apply. Addenda 2 (two paths) and 3 (MATCH ladder) are folded in here.
Article text: `ARTICLE_DRAFT_v4.md`. Fills go to `ARTICLE_FILL.md`.

## 0. What changed and why

- **The target is now the draft, not the West model's depth.** Every bracket and every X/Y/Z in the draft gets a fill with
  a file, a grade and a sentence that can be pasted. Research that fills no bracket is cut or deferred.
- **No rebuild tonight unless Quinn signs off by 03:00.** It is 01:10, past the old 00:30 cutoff. The West v4 code
  (optics, yttrium) is tested and stays behind its default-off flag. Its months already exist as separate estimates
  (optics about 1.8, fab about 1.6, yttrium under 0.3 at year 2 if the cut lasts), and that is all the draft needs. P1, P2
  and P7 are **deferred, not reversed**; they go into the next rebuild.
- **Everything numeric tonight comes from post-processing the canonical run `p6-423ef162465e`** (per-draw outputs already
  on disk) plus separate estimates. Variant gap items (light model runs, `MATCH_WORKERS=4 nice`, one at a time) start only
  after sign-off.
- **Retaliation is organized by Quinn's two paths** (path 1: pressure the US and allies until they fold; path 2: cut the
  Western compute build-out), plus their combination and the fold.
- **The test that decides MATCH's ending is written down now, before any result** (sec. 2).

## 1. Draft brackets mapped to work

Status: **HAVE** = a number exists on disk (re-derive and phrase only). **CHECK** = exists, but the draft's wording or
quantity disagrees. **NEW** = research or computation tonight.

| # | Draft bracket / placeholder | Status | Item | Source / output |
|---|---|---|---|---|
| 1 | "a Commerce without Lutnick" | CHECK | N1 | Lutnick is still in post (White House: "complete confidence"; Axios/Reuters report the stalling). Propose rewording |
| 2 | "With the Jensen news, all are more likely to get passed" | CHECK | N1 | 8-K (A) for the exit; the causal link is SemiAnalysis's guess (D). Semafor: Thune "high probability". Mini's X scan (sec. 5) adds lawmakers' own words |
| 3 | [need to mention NDAA integration path] | NEW | N1 | SA 6691 holds MATCH (sec. 6040), CSA, OVERWATCH; RASA filed as SA 6211, not in the package; Semafor 12 Nov "no deal yet" on CSA/OVERWATCH/MATCH. Latest conference reporting to print time |
| 4 | OVERWATCH "floor against loosening" | CHECK | N1 | It codifies the 15 Jan 2026 rule, under which H200 licences continue: the floor is at H200. Remote-access language status (C) |
| 5 | CSA: X GW from XXXX-YYYY, X-Y% of added compute | HAVE/CHECK | C1 | `five_checks/smuggling.md` ("1.5 GW" labelling rule); model imported share about 18% (smuggled about 14%). Fix the quantity: stock vs added, frontier-usable vs all |
| 6 | CSA: X% of Nvidia's XXXX revenue | HAVE | C1 | `smuggling.md`; RA1 `revenue.csv` (Nvidia FY26 China $19.7bn) |
| 7 | [whether RASA/MATCH buy "a large lead" given CSA] | NEW | C2 | Paired add-ons from existing per-draw files: CSA, RASA, MATCH(given RASA), at years 1/2/4, all three responses; months per $bn from LEDGER |
| 8 | RASA "a quarter of added compute in 2027" | CHECK | R1 | Our figure: about a third of frontier-usable compute controlled at start-2027 is rented (stock, grade D, middle half 20-51%). Compute the flow version if the draft keeps "added" |
| 9 | "Chinese fabs are already using" | CHECK | (wording) | Should be "labs". DePue line per OUTLINE_FINAL's rule |
| 10 | RASA re-leasing [historical backtest/analog] | NEW | R2 | Analogs: the 2022 Ethereum Merge GPU release and how fast it was re-absorbed; 2023-25 H100 rental prices and utilisation; the AI Diffusion rule rescission; plus the **financing chill** (Nanos): GPU-backed debt covenants, lender notes. Existing: freed compute 0.5-1% of US, about $1.5bn/yr net (`rasa_freed/`, `rasa_cost.md`) |
| 11 | RASA "drive Chinese innovation" [needs work] | HAVE | R3 | `five_checks/substitution.md` (Ascend 910B, LongCat, C). One paragraph |
| 12 | MATCH X (fabs change nothing) / Y (within fab) / Z (across fleet) at year 4 | HAVE | M1 | NUMBERS (upper reference about 16; AI work first about 4; first call less). Re-derive from `final_numbers.py`. Wording: "ceiling", never "cement" |
| 13 | X% of MATCH's effect from allied controls | HAVE/CHECK | M2 | OUTLINE_FINAL l.3913 region (allies' share of the long race); re-derive |
| 14 | Toolmaker lost sales $X US / $Y NL / $Z JP over four years | HAVE | M3 | `us_cost/`, ally cost files; AN5 diff check |
| 15 | "lost sales alone might be enough to cause the allies to fold" | NEW | P1c | RA5 (ally coercion): Nexperia timeline, Dutch/Japanese statements on MATCH, Japan's 2026 bans, Korean fabs in China; existing `allyfold.*` variant numbers |
| 16 | "FDPR" | CHECK | (wording) | Sec. 6040(c)(2)(A)(i): direct assertion of jurisdiction; 1980i is "the closest precedent" |
| 17 | Retaliation "all but eliminates any gained compute gap" [check if true] | NEW | **T** | The pre-registered test, sec. 2 |
| 18 | Path 1 [add more detail here?] | NEW | P1a-c | P1a: outbidding evidence, including the 2025 record (no visible dip in US vehicle assembly; Honda made up its loss). P1b: US-firm China revenue at risk (RA1: $171bn across 12 firms, $59bn at firms already probed). P1c: ally pressure |
| 19 | "costs much in dollars but little in compute" | CHECK | P1a | The outbidding cushion is the weakest-evidenced West input (15/15 rows ungraded). Grade it tonight or hedge the sentence |
| 20 | Path 2 [Article 4, Chinese-owned plants abroad] | NEW | P2a-c | P2a: targeting record (Skydio, Art. 4 uses, orders to Chinese-owned plants abroad, Nexperia). P2b: AI board stack. P2c: combined path-2 add-on (optics + fab + boards + targeting multiplier) |
| 21 | "the direct financial burden is lower" (path 2) | NEW | P2c | Dollar column for path 2 beside path 1's ($40bn hold TC, $103bn R4 by year 2 from `retaliation_holds/`) |
| 22 | [paragraphs on what folding costs] | NEW | F1-F3 | F1: fold odds by pain (RA1: both 2025 folds came at the first visible stoppage plus a pending summit). F2: what gets traded, lasting vs revocable (RA7: H200 stock, Jan cliff). F3: fold-weighted months for each bill |
| 23 | RASA smooth vs MATCH chunky; RASA less likely to draw retaliation | HAVE/NEW | L1, RA1 | L1: MATCH ladder from existing variants; RASA reach curve (about 10 months per unit reach, N17c). RA1: 0/6 rental-or-licensing vs 4/14 tools-or-entities (Fisher p = 0.21: suggestive, not established) |
| 24 | "Free-ish democracies can't win pain contests" | CHECK | F1 | 2025 record supports "Washington folded early"; Beijing also suspended Ann. 61. Propose a defensible line |
| 25 | Policy: RASA as titration | HAVE | L1 | Titration costs months roughly in proportion to reach; reconcile with OUTLINE's ask (dated "shall", ceiling on the threshold) |
| 26 | Policy: MATCH options 1-3; "Beijing has the initiative" | NEW | L1, T | Ladder numbers per step; the test's result decides how options 1-2 are framed |
| 27 | Policy: domestic build-out, permitting (BAAJA?), specifics | NEW | D1 | Identify the bill Quinn means (name unverified); lame-duck permitting and grid bills; specifics from the Mac mini power-side brief (morning zip) |

## 2. The pre-registered test for MATCH's ending (item T)

Written before any result. The lead set it under Quinn's delegation; Quinn can override it in the morning.

- **Quantity:** MATCH's months, measured as the NDAA as written given RASA minus RASA alone (`match_given_rasa`, already on
  disk), at year 4 and year 2, AI work first. Report all three responses.
- **Combined case** (Quinn's paths 1 + 2):
  1. **Path 2 charge:** subtract the separate path-2 supply add-on (P2c: optics + fab + boards, with the targeting
     multiplier) **only in the share of draws where retaliation is charged to MATCH**: `p_MATCH` from RA1 (0.21-0.29,
     range 0.08-0.50), net of baseline retaliation that comes whatever Congress does (`p0`, RA7).
  2. **Path 1 fold:** with fold odds from F1, replace MATCH's months by its fold-path months. Fold relief comes from the
     existing `TCf` and `allyfold`/`service_compliance` variants; servicing continues under a fold.
  3. Sum of medians is not a median of sums, so compute per draw where per-draw files exist and say which steps are
     medians.
- **Rule:**
  - Combined-case MATCH at year 4 below **1 month** in the median: the draft's "MATCH is a costly gamble" framing holds.
    Write "all but eliminates" only if it is also below 1 month at the 75th percentile.
  - At or above **2 months**: the "need both, with MATCH run as a ladder" framing holds, and "all but eliminates" is cut.
  - In between: print both readings and their conditions.
- **Never** quote the combined case alone. Print it beside its odds: the joint chance of a lasting cut and Washington
  holding.

## 3. Work blocks

Agent limit: 2 while Quinn is at the Mac; up to 8 light agents after sign-off. One model process at a time. Research agents
use the template, the burner User-Agent, Bright Data under the cap (log credits), Python `-I`, scratchpad subfolders.
Each research block goes to an other-model verifier before anything is ingested or quoted.

| Block | Items | Owner | Inputs on disk | Output (`tonight/v2/<block>/`) | Est. h | Order |
|---|---|---|---|---|---|---|
| **VER-RA1** | Verify RA1's 35 claims and odds; then ING | VER, ING | `research/RA1/` | `verify.md`; claims ingested | 1 | **now** (Quinn-here slot 1) |
| **AN-T0** | C2 + M1 + M2 + M3 + R1: re-derive the HAVE numbers into fill lines; build the paired-add-on table | AN | `night/bruns/both/`, LEDGER, `final_numbers.py`, `smuggling.md`, `us_cost/` | `fill_have.md`, `pairs.csv` | 1.5 | **now** (Quinn-here slot 2) |
| **N1** | Why-now, NDAA path, OVERWATCH floor, Lutnick, conference news to 07:00 | RA | `five_checks/news.md` | `NEWS2.md`, claims | 1.5 | S |
| **P2a** | Targeting record (old RA4) | RA | RETALIATION_MAP X2 | `TARGET.md`, `targeting.csv`, claims | 2 | S |
| **P2b** | AI board stack (old RA3), plus the optics refresh since September calls | RA | X1; nearby OpticalTransceivers folder (a month old) | `BOARD.md`, `board.csv`, claims | 2.5 | S |
| **P1c** | Ally coercion and service staff (old RA5) | RA | X23, X24 | `COERCION.md`, claims | 2 | S |
| **P1a** | Outbidding and essentiality evidence: 2025 car record, 2021-22 shortage, who gave way to whom; grade `outbid`, `essential`, `supply_ratio0` | RA | `dampers.md`, `retaliation_holds/` | `CUSHION.md`, proposed grades and ranges | 2 | S |
| **F2** | Jan cliff, deal case, H200 stock in model units (old RA7 + AN1) | RA + AN | RA1, news.md | `CLIFF.md`, `h200.md` | 2 | S |
| **R2** | Re-leasing analogs and the financing chill | RA | `rasa_freed/`, `rasa_cost.md`, Nanos note | `RELEASE.md`, claims | 1.5 | S |
| **D1** | Domestic build-out policy: identify "BAAJA"; lame-duck permitting and grid bills; three concrete asks | RA | Mac mini brief scope | `BUILD.md` | 1 | S, light |
| **P2c** | Combined path-2 add-on, by lasting cut / truce collapse / deal, with the targeting multiplier and dollar column | AN | P2a, P2b, `retaliation_gaps/` | `path2.md`, `path2.py` | 1.5 | after P2a/P2b |
| **F1/F3** | Fold odds by pain (two episodes: a range, grade D, no logistic); fold-weighted months per bill | AN | RA1 fold table, TCf/allyfold variant files | `fold.md`, `fold.py` | 1.5 | after VER-RA1 |
| **L1** | MATCH ladder from existing variants (goods only / + scanners country-wide / + parts / + servicing full and partial); RASA reach curve beside it. Missing steps become gap items after sign-off | AN, then RUN | `night/final/final_checks.csv`, N17c, B4/N64 | `ladder.md`, `ladder.csv` | 1.5 | after AN-T0 |
| **T** | The test (sec. 2) | AN | `retal_by_bill.py` (R2 of v1, structure only), F1/F3, P2c | `TEST.md` | 1.5 | after P2c, F1/F3 |
| **RT** | One red-team pass on `ARTICLE_FILL.md` (hostile trade economist, ex-BIS official, Chinese-industry analyst; other model) | RT | | `rt.md`; fix every fatal/major | 1 | 05:30 |
| **WR** | `ARTICLE_FILL.md` (one section per draft paragraph: paste-ready line, number, file, grade, the strongest attack); MORNING_NOTE | WR | everything above | | 1.5 | 06:00 |

**Cut or deferred from v1:** the rebuild (unless sign-off by 03:00); the WID audit beyond its top 10; CM1/CM2 margin path;
magnets, electronics and hardware-mineral refreshes; HBM/fab beyond `fab.md`; back-end (X3), bullwhip, tool gate; f13
redo and f15 (replaced by tables in `ARTICLE_FILL.md`; figures are footnotes now); the RASA fold transform (R3) and
`rasa_counter` (R5) as model variants (F3 covers them as post-processing).

**If Quinn signs off by 03:00:** one rebuild with P1/P2/P7 and West v4 optics + yttrium, then only the R4 family and the
missing ladder steps as gap items. Otherwise these go to the next night with the Mac mini's power-side zip.

## 4. Morning deliverables

1. `ARTICLE_FILL.md`: every row of sec. 1 filled (or marked "not found" with what was tried); proposed rewordings for the
   CHECK rows; the test's result and which ending it selects; ranges, not point numbers, in main-text lines; model detail
   in footnote lines.
2. `MORNING_NOTE.md`: no decisions left for Quinn except overriding the test rule, if they want to.
3. Updated `five_checks/LEDGER.md` (path 1 / path 2 dollar and month columns).
4. Mini zips to ingest: `match_power_*.zip` (power side) and `x_lawmakers_*.zip` (lawmakers on X).
5. Commit per v1 sec. 7 (`make secrets` first; no evidence/parquet, no build logs; the Gemini notes file stays out).

## 5. Night run as executed (lead, 13 Nov ~01:30; Quinn away until 08:30, machine ours)

Quinn: "add following through on the things the mini didnt do bc of api keys or whatever to tonights docket and execute
everything ... remember goals of getting west side to same place as china side." So the West-depth blocks cut in sec. 3
are back in, and the rebuild runs.

- **Research workflow** (`night-research-v2`, 14 blocks, each followed by an other-model verifier), output in `v2/<id>/`:
  N1, P2a, P2b (boards + optics refresh), P1c, P1a (cushions), F2 (cliff/H200), R2 (re-leasing), D1 (build-out, BAAJA),
  MINI (the mini's blocked items: Comtrade from here, blocked pages via evkit/Bright Data, EDGAR with the burner UA,
  Baudouin/Jereh re-check; the Census API redirects without a key and registering is out of bounds, and DataWeb needs a
  login: both are skipped), HW (hardware inputs), MAG (magnets, electronics), CM1 (chip-vs-power margin), RA2 (fold
  discretion), WID (top-12 West widened rows).
- **N1 finished outside the workflow first** (`v2/N1_first/`). Main correction: Ann. 72's suspension ends **27 Nov 2026**,
  not 9-10 Jan. EO 14420 is a misnumber; EO 14421 covers both grid equipment and BESS/UPS.
- **MOD-W:**
  - append the optics and yttrium rows;
  - turn on the `west_v4: [optics, yttrium]` default (P1/P2);
  - mini power-row updates under the range rule;
  - `power2` channel (default off).
- **MOD-R:**
  - TCd/R4d (P7);
  - R4t targeting variant;
  - `retal_by_bill.py`, `fold_weight.py`;
  - ladder items, `items_tonight.json`.
- **ING:** the mini's 411 PW claims, then each verified block.
- **Gate ~04:15:** merge check, `make check`, `make reproduce` (CORES=4 MEM_MB=10000), equality checks (TC/TCf/headline
  bit-identical; only R4 family moves), then gap items (R4 family, tonight's items, ladder), 10k R4.
- **Then:**
  - post-processing (retal_by_bill, fold_weight, ladder, test T);
  - cushion rows from P1a and WID rows go to a second rebuild only if time allows (otherwise next round, listed);
  - ARTICLE_FILL, red team, MORNING_NOTE, commit by 08:00.

## 6. Pre-registration before the rebuild (lead, 01:55, before any result on the new rows)

MOD-W's power-row updates (D-HC-66, from the mini's evidence) change West rows that TC reads. So **TC, TCf and the
headline will move**, not just the R4 family; MOD-R saw TC's West delay differ in 6 of 20 draws by up to 0.82 months.
- **Revised equality checks:**
  - With the new rows reverted (a copy of params at HEAD) and `west_v4: []`, the new code must reproduce p6-423ef162465e
    exactly. This proves the code.
  - The new run is then compared with p6-423ef162465e, and every headline number is printed old and new side by side.
- **Acceptance:** the new rows stay if an independent audit finds each change allowed by CONVENTIONS.md's range rule and
  traced to a verified claim. A row the audit rejects is reverted before the rebuild, whatever its effect.
- **No reverting on results.** After seeing results, no row is reverted because of the direction it moves the headline.
  A bug found after the rebuild is fixed and logged in FIX_LOG, with its effect shown.
- **Morning:** the morning note leads with old vs new headline numbers and the reason for each move.

## 7. One rebuild, not two (lead, 02:30, after all 14 research blocks were verified; no new run seen)

The verifiers' ACCEPT/ADJUST row values go into a single rebuild at about 03:45, together with MOD-W's rows. The fallback
is the canonical run p6-423ef162465e. Each row takes exactly the verifier's value (its `verify.md`), and the range rule is
applied as the verifier states it. Sources:
- **P1a:** outbid unions; `inp.supply_own` (B); new `optics_module.supply_own` 0.6/0.77/1.0 (B).
  - `nd_magnet.supply_own` and `dy_magnet.supply_ratio0` (unions).
  - `power_electronics.essential` (union).
- **P2b:** the optics rows as ADJUSTed; `ai_board` rows (10 ACCEPT, 10 ADJUST unions).
- **HW:** hf and tungsten rows (ACCEPT/ADJUST); `inp.pre_cut` 0.05/0.2/0.9; `inp.dc_share` 0.2/0.55/0.9; the
  `tungsten.stock_months` note fix.
- **MAG:** `nd_magnet.dc_share` 0.002/0.01/0.1 and `dy_magnet.dc_share` 0.001/0.005/0.1. The electronics re-centring
  applies only because `ai_board` is adopted (below).
- **MINI:**
  - `goes.china_share` 0.05/0.16/0.35; `pv.china_share` 0.01/0.5/0.9; `transformer.china_share` central 0.035;
  - `gate_growth` -0.02/0.04/0.13;
  - `hvcable.china_share` high 0.12 (power2);
  - battery kept.
  - `supply_slack` stays at HEAD 1/1.5/2 (the audit's REVERT stands; MINI and P1a "endorse" it, but those notes compared
    against a stale value).
- **D1:** `gtpart.supply_growth` 0.02/0.045/0.09; `gtpart.resp_lag_q` 4/8/16.
- **CM1:** `west.chip_margin` PERT -0.32/-0.08/+0.20 (C). WID's widening is superseded, since CM1's range contains it.
  `chip_margin_drift` is a default-off variant (code).
- **N1:** `nonfab.rented.rule_prob` 0.03/0.2/0.5 (verifier's ADJUST; handoff-clause mode move; C).
- **P1c:** `scenario.service_compliance.imposed` 0.2/0.6/1 (range kept, mode moved). `scenario.service_denial.imposed` is
  recorded as comonotonic and same-range, so it moves with it, and that is logged.
- **Not in the default; post-processing or variants:**
  - `retal.p0` 0.08/0.2/0.6 and `concession.release_prob` 0.1/0.3/0.6 (F2);
  - `fold.relief_allied.*` and `fold.rasa_relief` 0.3/0.8/1.0 (RA2) as variant `fold_statute`;
  - P2a's `path2.target.*` (reach 0.2/0.7/0.95, ai_share 0.3/0.8/0.95, outbid 0 while targeted, erode_q 1/4/8,
    `retal.sub_block` 0/0.5/2 quarters) in R4t and P2c.

**Lead's decision (under the decide-autonomously rule, not Quinn's):** channels `ai_board` and `power2` join the R4
default, by the same reasoning Quinn okayed for P2: R4 is labelled a sustained broad cutoff, and leaving out inputs China
controls contradicts that label. Both are cut in R4/R4d only, never in TC. The same no-reversal rule applies (sec. 6).

**03:10, lead.** MOD-W2's per-draw check found that power2 and ai_board move TC in 22 of 1,000 draws (max 0.26) and TCf in
10, through the same catch-up mechanism D284 records for optics: a new in-gate input with short own supply has no spare
capacity to catch up after another input's cut. **Accepted (option a) and logged with D284's wording.** It is a real supply
constraint, and the decision does not depend on which way it moves the headline. `test_model::...ratios...` was fixed by
the lead by setting every other v4 in-gate input's own supply ample, which keeps the test's "only transformers are short"
intent; no assertion was changed.

## 8. What moved, and the rule_prob caveat (lead, ~04:10, after results)

AN-NUM (`v2/AN-NUM/NUMBERS_OLD_NEW.md`): almost every TC move comes from one row, `nonfab.rented.rule_prob` 0.03/0.1/0.35 ->
0.03/0.2/0.5 (N1's C-graded report that a Commerce remote-access rule "could be announced this month", accepted by the N1
verifier under the handoff clause). The headline goes 5.9 -> 5.6 at year 2 (8.6 at year 4), and coverage of "over a month
under all three responses" goes 91% -> 85% at year 2. The West rows move TC by at most 0.08; under R4 they dominate (West R4
delay 0.9 -> 1.4 at year 2).
**Not reverted** (sec. 6: no row reverts for the direction of its effect). But the move rests on one C-graded relay, so the
morning note prints the old-central reading beside it (coverage at fixed rule_prob 0.1 is 92.8%) and says what it means for
the article: part of RASA's add-on is a rule Commerce may write anyway, and the evidence for that rose this week.
