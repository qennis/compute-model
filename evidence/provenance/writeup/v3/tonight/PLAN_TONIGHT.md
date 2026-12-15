# PLAN_TONIGHT: research and rebuild, night of 12-13 Nov 2026 (revision 2)

Planner's plan. Revision 1 was written at about 20:20 on 12 Nov; this revision (about 20:35) applies the critique in
`tonight/plan_critique.md` (sec. 9 below maps each finding to its change). I ran no model, edited no code and made no git
change. I wrote nothing outside `docs/writeup/v3/tonight/`. I checked the critique's code claims myself before applying
them: `west._retaliation` reads `end_q`/`relief`/`relief_u` (west.py l.40-60); copula group `fold` holds `retal.TC.depth`
and `fold.prob` (toy.yaml l.2104-2112); `robust_draws` asserts that a variant's retaliation texts equal the base's
(bseries.py l.845); `relative = 3(dz - dw)` (bseries.py l.890); rows are seeded with `crc32(name)` (core.py l.215); the
yttrium turbine path already exists behind `west_gas_inputs` (toy.yaml l.1049, l.1287); the gap runner is
`docs/writeup/v3/stage_b/runners/gaprun.py`.

---

## Plan in brief (one page, for Quinn)

**Where things stand.** It is about 20:35. You are still at the Mac, so the night runs in two modes:
- **Quinn-here mode (now until you sign off):** at most 2 agents. No rebuild, no gap items, no 10k runs, no full test suite.
- **Night mode (from your sign-off, "S"):** up to 8 light agents, and one heavy model process at a time under the guard.

**What runs tonight, in order.**
1. **Now (Quinn-here, 2 agents):**
   - MOD-W starts the optics and yttrium code (W0 audit, then W1, the `west.v4` switch).
   - ING ingests, in a 30-minute micro-batch, the dozen facts the new default rows cite. It then moves on to RA1, the event
     table of US actions and Chinese counters for 2022-26, with a column for China revenue at risk.
   - The lead does the phase 0 checks (disk, briefs, snapshots), all light.
2. **S to S+3h (8 agents):**
   - Five research agents work in parallel. RA2: fold discretion in SA 6691 and RASA. RA4: the targeting record. RA5:
     coercion of allies and service staff. RA7: the 9-10 Jan cliff and the deal case. RA3: the AI board stack, shrunk.
   - Code and rows: MOD-W finishes optics (fix A plus `optics_parts`) and yttrium in turbines. A rows agent writes their
     derivation rows. MOD-R writes the retaliation variants **without touching `model/`**: deal duration (`TCd`/`R4d`,
     config only); a per-draw post-processing script for "who pays" (`retal_by_bill`); and the RASA fold path as a
     params-table transform in a copy of the gap runner.
3. **Merge gate at S+3h45 or 02:00, whichever is earlier.** Then a serial heavy phase: `make check`, then **one rebuild**
   (`make reproduce`, about 20 min), then equality checks.
4. **Gap items on the new run, R4 items first.** Then R4 at 10k, then the "who pays" post-processing.
5. **From about 04:30, writing (up to 6 agents).** Re-derive the article numbers (the R4 family moves by design). Redo
   f13 and add a new f15, "Who pays for retaliation". Update OUTLINE_FINAL and LEDGER. Red team at 05:30. Final
   `make check` at 06:30. Commit by 07:30.

**Cut now, before any result.** Fab yttria (it stays a separate estimate, 1.6 months), `ai_board` in the model, retaliation
targeting, node pass-through, the tool gate, the fold-pain logistic, and coupling of ally/compliance to depth. The existing
`allyfold` and `service_compliance` variants are reported instead. Each has a separate estimate or a sentence in the text.

**Decisions for you.** The 20:00 slot has passed. These matter **before you leave the Mac**:
1. **Required: tell the lead when you are away**, and quit Chrome and Zoom. Nothing heavy starts before that.
   - If there is no sign-off by **00:30**, there is no rebuild tonight. The lead then delivers tested code, research, the
     post-processing and the writing on run p6-423ef162465e, and the rebuild moves to the next night.
   - Gap items also wait for sign-off.
2. **Optional: three scenario-definition changes** (yours under the refinement rules). The lead will make them under the
   decide-autonomously rule unless you say otherwise. Each is a one-line config reversal.
   - **P1:** the optics fix becomes the default inside R4.
   - **P2:** R4 also cuts optics parts and yttrium.
   - **P7:** the deal-duration conditions `TCd`/`R4d` join the reported sets.
   - Reply "ok", or "variants only". Silence means ok.
3. **Optional: the 22 untracked run folders (3.0 GB).** Default: keep them. Disk is fine without a worktree (17 GB free;
   the night stops at 6 GB).
4. **Not tonight:** sending expert questions (Dan Kim, a toolmaker contact) and Wayback archiving. Drafts will be ready in
   the morning; nothing waits on them.

**What you will have in the morning** (`tonight/MORNING_NOTE.md` first):
- **The lead's three scenario changes, listed first**, with the R4 months **old and new side by side**. Old: 0.9 median at
  year 2, 6.2 at p95. If the new R4 falls outside the analysts' 0.8-3.4-month band, that is flagged at the top. The new
  R4 is pre-registered: the lead will not revert it tonight after seeing it.
- **A new canonical run.** It carries the optics fix, optics parts and yttrium in R4. Every TC, TCf and headline number is
  bit-identical to p6-423ef162465e, and `make check` passed.
- **"Who pays"**: paired months by bill when retaliation follows the record, beside "cancels in every pair" (now labelled
  an assumption). f15 is labelled "derived from the run's per-draw outputs".
- **Deal against lasting cut in months** (`TCd`, `R4d`), next to the dollar split already done.
- **f13 redone. The article's R4 sentences are drafted with both numbers and a marker.** No sentence prints the new R4 as
  settled until you have read the note.
- **Research files** (events and fold record, fold discretion, targeting, coercion, the January cliff, the board stack),
  with verified claims ingested.
- **RASA**: the DePue line, the `fu_1k` reading, the IFP slice, the OVERWATCH remote-access item, freed compute, and
  smuggling's labelling rule.
- **Also:** LEDGER updated, red-team log, expert-question drafts, and a list of what was cut.

---

## 0. Read first: six facts that shape the plan

1. **Disk, not memory, is the tightest limit, and no worktree is needed.**
   - `df`: 17 GB free (96% used). `runs/` holds 23 GB; a canonical run is about 1.3 GB.
   - **No worktree tonight, full or sparse.** MOD-R touches nothing under `model/` (fact 2), and even a sparse tree is
     several GB (`evidence/evkit` alone is 4.3 GB).
   - Every heavy step checks that at least 8 GB is free. Stop at 6 GB. Delete the 10k item's large npz/parquet files
     after the checks read them.
   - 22 run folders (3.0 GB) are untracked. The other 174 are tracked and stay. The untracked ones are deleted only on
     Quinn's word (decision 3); they are not needed.
2. **Every retaliation variant can be built without model code.**
   - `bseries.west_delays` computes the West delay per retaliation text, independent of the allied text, and the series
     is `relative = 3(dz - dw)`. The gap runner saves `delay_china_installed` and `delay_west_installed` per draw. So
     bill-dependent retaliation is post-processing of saved files:
     `gap_by_bill[draw, arm] = dz[draw, arm] - 1[p0 <= u[draw] < p_arm] * dw_TC[draw]`. Here `u` is seeded as
     `core.sample` seeds rows (`default_rng([seed, crc32("retal.u")])`).
   - `TCd`/`R4d` are config only (`end_q: deal.q`, `relief: 1`; `relief_u` is optional).
   - The RASA fold path is a per-draw transform of the params table inside a copy of the gap runner (it already applies
     `apply_overrides` per item). The transform is conditioned on the drawn `sample.fold.factor`.
   - Rule 3: none of these is a "model output". The scripts live in `tonight/` and name the run id, and every figure
     says "derived from the run's per-draw outputs".
3. **The fold is already coupled to the bills and to depth.**
   - `fold_cert: fold` delays allied certification in fold draws (`fold.cert_extra_q.SA6691` 0 / 1 / 1.33 q).
   - Copula group `fold` (toy.yaml l.2104-2112) draws `retal.TC.depth`, `fold.prob`, `fold.relief_*` and
     `fold.cert_extra_q` "up", and `fold.q*` "down", with `sample.fold.corr` 0 / 0.5 / 0.9. So **the fold odds already
     rise with depth.**
   - What is missing:
     - (a) RASA has no fold path;
     - (b) the slow-walk is capped near 1.33 quarters;
     - (c) the odds do not respond to **realised pain** (weeks of stoppage). In the 2025 record the folds came *before*
       the pain.
   - Revision 1's claim that "`fold.prob` does not depend on depth" was wrong and is struck. D6 must not write "drawn
     independently of depth".
4. **`electronics` is very likely read in the default R4.**
   - `sites_p3.site` lists it and `in_gate` holds it (toy.yaml l.1279, l.1286). So the note "Used only with
     model.west_subtier" on `west.electronics.china_share` looks stale.
   - MOD-W confirms this in W0. The note fix goes to FIX_LOG, with no value change.
   - The `R4b` board variant (if built) must not double count it.
5. **Gap items are cheap; rebuilds and 10k runs are not.**
   - Gap items take 41 s to 7 min each and use 0.5-1.9 GB.
   - A rebuild takes about 20 min, plus `make check` at about 11 min.
   - A 10k robustness run takes about 45 min and peaks near 6 GB.
   - So: **one rebuild** for the new code and defaults; everything else is a gap item or post-processing on that run.
6. **Retaliation is charged identically to every bill today.** "Cancels in every pair" and the 44% line are
   assumptions (LEDGER sec. 4). The largest change to the *argument* tonight is the bill-dependent variant reported
   beside the default.

---

## 1. Default policy (fixed now, before any result)

The rule: everything new goes behind a flag or a named variant and is reported beside the default, never averaged
(CONVENTIONS rule 4). With every new flag off, defaults stay bit-identical. Three changes move R4 and are logged as
deviations before rebuild 1. They are **scenario-definition changes, which the refinement rules keep as Quinn's**. The lead
makes them under the decide-autonomously rule because each is reversible in one line. The morning note lists them first.

| # | Change | Default? | Why (the lead's decision) |
|---|---|---|---|
| P1 | **Optics fix A**: `west.optics_module` reads `supply_own` (0.5 / 0.85 / 1.1, C) in `in_gate`, in place of supply copied from Faraday x slack (about 80% spare) | **Yes, in R4.** Deviation D284, logged before the rebuild | The base value was a **copied placeholder** with no source, so there is no evidenced range to narrow; the census rule is not the right citation. The new row is grade C on the evidence (market about 30% short, F12) that already sets `west.inp.supply_own` the same way. Two inputs in one layer should read their supply the same way. The four other twins (`sub_cover`, `outbid`, `stock_months`, `reroute`) take the handoff union, which rule 2 allows. **Departs from MODEL_PLAN sec. 6 and verify.md H1** (variant first, default after the `R4opt` diagnostic). The lead overrules that and **pre-registers no reversal**: whatever R4 comes out, the default stays tonight. If R4 at year 2 falls outside the analysts' 0.8-3.4-month band, both are reported and that goes at the top of the morning note. Checked against the replicate snapshot's texts (R0/TC/TCf only, 883 rows): only R4 reads `optics_module`, so TC, the headline and E1 cannot move. |
| P2 | **R4 cuts every input on a fixed list**: `optics_module` (fix A), `optics_parts`, `yttrium` (turbines) | **Yes, for R4.** List fixed now; no evidence-clock rule | R4 is labelled "sustained broad cutoff (stress test)". Leaving out inputs China controls contradicts the label. `yttria_fab` is not built tonight (cut). `ai_board` is a variant (`R4b`) whatever RA3 finds. The R4 label note adds "the board stack and fab materials are reported beside R4, not in it". If yttrium misses the merge gate (a code cut, not a result), rebuild 1 goes without it, and the label and the morning note say so. |
| P3 | `yttrium.pre_cut` central 0.7 to 0.45 | **On the base row** (census rule, binding: an evidence correction shows 0.7 has no support, F26, A) | It moves only the existing variant `west_grid_gas_inputs`. That variant is not in the robustness specs (l.2130-2134) or the snapshot, so **nothing printed moves**. The D-HC entry says so. |
| P4 | `optics_parts` in TC (reopens DECIDED B4) | **No**, variant `west_v4_optics_tc` | No parts squeeze is on record, and the depth is D. B4 stands, so "TC leaves out Chinese-made optics" stays true. Reopening DECIDED items is Quinn's. |
| P5 | Yttrium and yttria in TC | **No**, variant | Small effect (0.06 / 0.24 months, separate estimates); depth is D; TC is defined by the Oct 2025 package. |
| P6 | **Bill-dependent retaliation** (X20 baseline cliff p0, X21 odds by bill) | **No**, variant `retal_by_bill` (post-processing), reported beside every pair in print | The odds come from about 4-6 episodes (D). The article changes its *wording* instead: "retaliation cancels in the pair **by assumption**; if it follows the record (tools and named firms, not rentals), MATCH carries X of it." |
| P7 | Deal duration (`TCd`, `R4d`: the cut ends at `deal.q`) | **Added to `report.headline` and `report.west`** (deviation; scenario definition, see above) | The "deal vs cut lasts" split is already in the dollars, and the months need the same split. No existing number changes. |
| P8 | RASA fold path and slow-walk past 1.33 q (X17a/b) | **No**, variant `fold_statute`, as a params-table transform in the gap-runner copy, conditioned on `sample.fold.factor` | Calibration is C/D. Because it is a post-sampling transform with no copula-group membership, the robustness trap cannot bite. Ally and compliance coupling (X23/X24) is **cut tonight**: the existing `allyfold` and `service_compliance` variants are reported, and RA5's findings go in the text. |
| P9 | `fu_threshold` T2k to T1k (DePue: frontier runs on 500-3,000 GPUs) | **No**, unless a second A/B source for a sub-2,000-GPU frontier run is found tonight (pre-registered). Run the existing `fu_1k` on the headline either way | DePue is one report (C), however good. T2k rests on documented runs. |
| P10 | Tool gate, `retal.target`, `sub_block`, `backend`, fold-pain logistic, depth decay | **No.** Not built tonight | D-graded or awaiting research. The tool gate keeps LITHO's separate estimate. Depth decay gets one sentence (D6). |
| P11 | New variants join the p6 robustness set (f11, the 90% test) | **No** | Joining would move f11's "71 alternatives" and the 90% test on mechanisms graded D. They are reported as named conditions. |
| P12 | Freed RASA compute to the West | **Note, not model** | 0.5-1% of US compute, about a week of build-out (FREED.md, C). One line in the RASA section and the ledger. |
| P13 | IFP rented pool 2.83M vs model 1.8M | **No central move.** Ingest IFP and report a conditional slice | One secondary source cannot move a central (rule 2). The range (`nonfab.rented.share` 0.17 / 0.55 / 1.5) already covers it. |
| P14 | White House remote-access language in AI OVERWATCH | **Gap item only** (`rented_rule: enacted`, reach scaled to covered ICs and D:5-HQ parties, its own clock) | A reported ask (C), with no text yet (news.md 2c). |

**The effect bar for structural variants**, fixed now (memory: 0.2 months at the median or 0.5 at p95, at year 2): a
variant that moves its target by less than that is reported as **one caption line, not a figure panel**. This applies to
`fold_statute`, `rasa_counter`, `R4b`, the OVERWATCH item and every `west_v4_*` TC variant.

**Quinn's in the morning (outward-facing; nothing waits on them):**
1. Whether to send expert questions (drafts in `tonight/expert_questions.md`). Topics: tool-delivery slip under the
   2025 Sm/Dy/Tb licensing; whether 1,000-GPU clusters train frontier models; how deep a statutory fold goes.
2. Whether to archive new sources to the Wayback Machine (rule 7).
3. Whether the new R4 sentences go into the article (MODEL_PLAN: changing a published R4 sentence is outward-facing).

The morning note writes "the lead decided, under the decide-autonomously rule, reversible". It never writes "Quinn
approved", and never "per Quinn's standing delegation" for scenario definitions.

---

## 2. Work items

Owner types:
- **RA**: research agent (web plus claims CSV; never edits `evidence/`).
- **VER**: verifier of the other model.
- **ING**: the single ingester.
- **MOD-W**: West code.
- **ROWS**: West rows and records.
- **MOD-R**: retaliation config and scripts; nothing under `model/`.
- **RUN**: the lead, the only one who starts model processes.
- **AN**: analyst.
- **FIG**: figures.
- **WR**: writer.
- **RT**: red team.

Hours are design estimates. Every RA starts from `docs/templates/RESEARCH_BRIEF_TEMPLATE.md` and writes claims in
`docs/templates/claims_template.csv` form, with quotes captured. Other standing rules:
- User-Agent contact: the burner address.
- Google Patents: `/patent/` pages only, at least 30 s apart.
- evkit unblock is allowed; keep Bright Data well under the 3,000-credit cap and log credits in
  `tonight/research/credits.log`.
- Each agent works in its own scratchpad subfolder and runs Python with `-I`.

### A. Research

| ID | Question | Outputs (`tonight/research/<id>/`) | Feeds | Est. h | Slot |
|---|---|---|---|---|---|
| RA1 | **Event table 2022-26**: each US chip action against each Chinese counter within 30 days (type, target, depth, duration, what it was eased for); the 2025 fold dates against plant stoppages and lobbying letters. **Plus a "China revenue at risk" column (X19)**: Nvidia, Qualcomm, Micron, Apple suppliers, from 10-K China revenue (A); 30 min | `events.csv`, `claims.csv`, `EVENTS.md` with odds by type of US action (tools/entities vs rental vs licensing), the share of counters within 30 days, and the revenue column | `retal_by_bill` p values; fold prose (X18, X19); X22 | 3.5 | Quinn-here (after ING's micro-batch) |
| RA2 | **What a fold looks like under each text**: every point of discretion in SA 6691 sec. 6040 and RASA (certification limbs, deadlines, waivers, rule clocks, "shall" vs "may"); how deep the 2025 folds went; conference text; politics after 3 Jan | `discretion.csv`, `claims.csv`, `FOLD.md` (are `fold.relief_*.SA6691` too mild; is 1.33 q a cap the text supports; what a RASA slow-walk is) | `fold.relief_*` (widen only, unless A/B); `fold_statute` rows | 3 | S |
| RA3 | **AI board stack (shrunk)**: Chinese or Chinese-owned share of AI-grade HDI/high-layer PCB, CCL/T-glass, MLCC, power shelves, liquid-cooling parts; requalification months | `board.csv`, `claims.csv`, `BOARD.md` with proposed `ai_board.*` values | AN6 separate estimate; `R4b` only if built after the rebuild | 2 | S |
| RA4 | **Targeting record**: Skydio follow-up; any use of Ann. 61 Art. 4 or the unreliable entity list against a named Western firm; orders to Chinese-owned plants abroad; Anti-Foreign Sanctions Law (AFSL) suits (Wingtech vs Nexperia) as a model for RASA counters | `targeting.csv`, `claims.csv`, `TARGET.md` | `rasa_counter` haircut; text (targeting is not modelled tonight) | 2.5 | S |
| RA5 | **Ally coercion and service staff**: Nexperia timeline; Dutch and Japanese statements on MATCH; Japan's 11-month hold; Korean fabs in China; ASML/TEL/AMAT/Lam staff in China; AFSL or data-law cases against toolmakers; compliance with the 2022 US-persons rule | `allies_coercion.csv`, `service_staff.csv`, `claims.csv`, `COERCION.md` (prose and graded slopes for a later variant) | text; next round's X23/X24 | 2.5 | S |
| RA6+8 | **One agent**: back-end and substrates (TF-AMD, Intel Chengdu, AT&S Chongqing, Korean back-end in China) and bullwhip (2018 MLCC, 2021-22 chips: amplifier and length) | `backend.csv`, `bullwhip.csv`, `claims.csv`, one sentence each with a graded range | AN3, AN6 | 1.5 | late phase 1, if a slot is free |
| RA7 | **The 9-10 Jan 2027 cliff and the deal case**: truce working-group scope; MOFCOM statements tying the truce to MATCH/RASA; Hanwha renewal; the Lutnick story; the H200 Hong Kong stock (Reuters 5 Nov) and the Jan 2026 approval; NDAA remote-access text; second sources on sub-2,000-GPU Chinese frontier runs | `cliff.csv`, `claims.csv`, `CLIFF.md` (proposed p0 and basis; H200 facts; threshold note) | `retal.p0`; AN1; P9 | 3 | S |
| VER1-3 | Other-model verifiers: is the quote in the capture; does the grade hold; does a proposed narrowing pass the range rule. VER1 also reviews MOD-R's R0 design (0.5 h) | `verify.md` per RA; refused rows struck | all | 3 x 1 | from S+1h |
| ING | **First, micro-batch (30 min)** of only the facts the P1-P3 rows cite: optics F12; yttrium F04, F06, F07, F26; fab F22, F24, F25. Then the rest of V3G (the analysts' CSVs are not in template form, so convert them; about 100 fetches), then tonight's V3T as each VER passes. IFP's rented-pool estimate by URL. **DePue by corpus mode** (local `.txt`, sha256 payload) | `evidence.csv` appended by script only; `tonight/ingest_log.md` mapping CSV ids to evidence ids | every derivation row | 0.5 + 5.5 | Quinn-here, first |

The rebuild **does not wait for the full ingest**: grades do not move values, and D-HC-62's checker caps a stated grade at
C until its evidence is ingested. Every brief says so.

### B. Model changes

**File ownership.**
- **MOD-W** owns `model/west.py`, `model/bwest.py`, a new contiguous `core.v4_cfg`/`core.v4_rows` block in
  `model/core.py` (nobody else edits core.py), the `west:` and `model:` West flags in `configs/toy.yaml`, and
  `tests/test_west_v4.py`.
- **MOD-R** owns `variants:` and `report:` in `configs/toy.yaml`, plus everything in `tonight/rt/`:
  - `retal_by_bill.py`;
  - `gaprun_t.py`, a copy of `stage_b/runners/gaprun.py` with one `transform` step;
  - `items_tonight.json`;
  - `tests_rt.py`, run as a script.
- **ROWS** writes rows to `tonight/rows_W.csv` and `rows_R.csv` and D-HC and deviation text to `tonight/dhc_W.md` and
  `dhc_R.md`. The lead appends them to `parameter_rows.csv`, `derivations.csv`, `deviations.yaml` and `DECISIONS.md`
  and regenerates (`python -m pipeline.derivations.generate --write`).
- Both MODELERs edit `toy.yaml` in the one checkout, in separate blocks, with the Edit tool only.

| ID | Owner | Change | Flag / variant (default) | Tests | Est. h | Depends on |
|---|---|---|---|---|---|---|
| W0 | MOD-W | **Audit, 30 min, no code**: is `electronics` read in default R4 (fact 4); unread-rows map (`core.py` ~l.731, `out[row] = ...`). Writes `tonight/audit_W.md` | n/a | n/a | 0.5 | none |
| W1 | MOD-W | `west.v4` switch: `core.v4_cfg`, `core.v4_rows`, unread-rows entries, `.fcc` twin hook. **`v4_cfg` runs inside `west.simulate` and `bwest.simulate`, never at config load**: otherwise `robust_draws`' texts assert (bseries l.845) refuses any variant that changes `west_v4` | `model.west_v4: []`; `west_v4_none` | MODEL_PLAN tests 1-4 (bit-identical, rtol 0); **new test**: a robustness spec with a different `west_v4` passes the texts assert | 4 | W0 |
| W2 | MOD-W | **Optics**: config lists, `retal.TC.depth.parts` group, sets; fix A (P1) and `optics_parts` in R4; TC parts as variant | channel `optics`; `west_v4_optics_tc` | tests 5-6; diagnostic texts `R4opt`, `R4fab`, `TCw` | 4 | W1, ING micro-batch |
| W3t | MOD-W | **Yttrium in turbines** (MODEL_PLAN sec. 4): `west_gas_inputs` and the yttrium keys into the v4 channel, the Japan node, the R4 key 1.0; P3 on the base row | channel `yttrium` (R4 per P2; TC variant) | test 9; `R4y` | 2 | W1 |
| ROWS | ROWS | Rows for W2/W3t from MODEL_PLAN sec. 2.2 and 4.2 (already drafted there) with evidence ids from the micro-batch; P1's justification as written in sec. 1; the D-HC-66 and D284 text (MODEL_PLAN sec. 5.3), each with "results seen first: no"; then R rows (`deal.q` 1 / 2 / 4 q, C; `retal.p0`, `retal.p.<measure>` placeholders, then values after RA1/RA7; `rasa_fold.*`) | n/a | `test_evidence` after the lead's append | 2.5 | ING micro-batch |
| R0 | MOD-R | **Design, 30 min**: which arms, which saved files, which `u`; the transform's hook point in the gap-runner copy. VER1 reviews (30 min) | n/a | n/a | 1 | none |
| R1 | MOD-R | **Deal duration**: `TCd: {base: TC, end_q: deal.q, relief: 1}` and `R4d`; add both to `report.headline` and `report.west` (P7). Config only | new reported conditions | `deal.q` = 1e9 equals TC / R4 exactly | 0.5 | R0 |
| R2 | MOD-R | **`retal_by_bill.py`**: reads the per-draw China/West series from the new run's gap items; `u` seeded `default_rng([1, crc32("retal.u")])`; p0, p_MATCH, p_RASA, p_CSA from rows; writes paired months by bill and the share each bill carries | variant `retal_by_bill` (post-processing) | all p = 1 equals the TC pair; `p_arm = p0` gives zero paired charge; monotone in p_MATCH | 2.5 (structure now; values after RA1/RA7) | R0 |
| R3 | MOD-R | **RASA fold path and slow-walk** as a table transform in `gaprun_t.py`: in fold draws `rule_enact_q.RASA` is pushed by `rasa_fold.delay_q`, reach falls by `rasa_fold.reach_cut`, and `fold.cert_slowwalk_q` adds to the cert slip, conditioned on `sample.fold.factor` | variant `fold_statute` | zero rows equal off; the control item still equals `v3_ndaa_rasa_draws.parquet` | 2 | R0, RA2 |
| R5 | MOD-R | **RASA counters** (X22): `rule_reach` haircut under retaliation, config override only | variant `rasa_counter` | haircut 0 equals off | 0.5 | RA4 |
| R6 | MOD-R | **OVERWATCH remote-access item** (P14) and **`fu_1k` on the headline** (P9): gap items | items | control equals headline | 0.5 | none |

**Not built tonight (decided now):**
- **Fab yttria** (`layer_ess`, 6 h): separate estimate fab.md, 1.6 months.
- **W4 `ai_board` in the model**: `R4b` only if a post-rebuild slot opens, as variant code with tests and gap items; AN6
  gives the separate estimate either way.
- **W5 `retal.target`.**
- **W6 node pass-through.**
- **W7 tool gate**: LITHO separate estimate, 0.06 at year 2 and 0.68 at year 4 under R4.
- **R4 ally/compliance coupling**: the existing variants are reported instead.
- **R7 fold-pain logistic**: its premise was partly wrong (fact 3), and no three dated pairs will exist by 01:00.

Next ids: D-HC-66 / D284 (West), D-HC-67 / D285 (retaliation conditions). Bug fixes found on the way (the stale
`electronics` note) go to FIX_LOG before their effect is looked at.

### C. Separate estimates and ledger (AN; no model process; no parquet loads beside a gap item)

| ID | Work | Outputs (`tonight/an/`) | Est. h |
|---|---|---|---|
| AN1 | H200 stock in model units (X25): 600,000 H200 as installed compute at 2027Q1 and as multiples of quarterly output, against `concession.licensed_add_fill` high 0.4. If above it, propose a widened row | `h200.md`, `h200.py` | 1 |
| AN2 | **Outbidding onto non-AI industry: one paragraph** (large dollars, small compute months), citing this week's dollar files; no new estimate | `outbid.md` | 0.5 |
| AN3 | Corrected US retaliation dollars into the ledger (deal as shipped / recalibrated against holds, optics' extra price); bullwhip range from RA6+8 | LEDGER patch text | 1.5 |
| AN4 | IFP conditional slice (P13: RASA add-on in draws whose end-2027 pool is at least 2.5M); DePue ledger line | `ifp_slice.md` | 1.5 |
| AN5 | Confirm f05 carries D-HC-65 C3's `service_kept_out`: re-run `us_toolmakers.py` and `make_ally_cost_v3.py` and diff | `toolmakers_check.md` | 0.5 |
| AN6 | Board, back-end and bullwhip add-ons as separate estimates (by lasting cutoff / truce collapse / deal) | `addons.md` | 1 |

### D. Downstream (after the rebuild)

| ID | Owner | Work | Est. h |
|---|---|---|---|
| D1 | RUN | Equality checks (sec. 4) | 0.5 |
| D2 | RUN | Gap items, serially, `MATCH_WORKERS=4 nice`. **First** the R4 family that D4-D6 and f13 read (`v3f_ndaa_rasa_r4`, `v3_s4281_r4`). Then `items_tonight.json` (TCd, R4d, `fold_statute`, `rasa_counter`, OVERWATCH, `fu_1k`, `west_v4_*` TC variants, diagnostics `R4opt`, `R4fab`, `TCw`, `R4y`). Then `items_v3.json`, `items_v3_figs.json`, `night/bruns/items_both.json`, `items_night.json`. f11 is not re-run (P11) | 1 |
| D3 | RUN | **10k only where a printed number moves**: R4 as one gap item (7-10 min). `retal_by_bill` at 10k only if `night/confirm10k/gaps/` saved both series per draw for the headline arms (check; if not, skip). No `confirm10k` or robust10k re-run: TC is bit-identical | 0.5 |
| D4 | AN | `night/final_numbers.py`: re-run. **The R4 family fails by design**: N40, N41, N41b, N42s, WN5, the 44% line, f13's title "a month off the gap". Re-derive those entries; every other claim must pass unchanged. Write block Z for tonight's claims | 2 |
| D5 | FIG | **f13**: R4 with optics and yttrium; the dollar panel shows deal (as shipped / recalibrated) and holds; new title. **New f15** "Who pays for retaliation": paired months by bill, same-for-all against `retal_by_bill`, with TC / TCd / R4 / R4d, labelled "derived from the run's per-draw outputs", script and run id named. f05 only if AN5 finds a diff. f07 and f04 caption lines per the effect bar. Each figure gets `numbers.json`, `claim_check`, `title_rules`, `title_fit`, run id and SHA | 3 |
| D6 | WR | OUTLINE_FINAL; keep `OUTLINE_FINAL.pre_tonight.md`. See the D6 list below | 3 |
| D7 | WR | `five_checks/LEDGER.md` from AN1-AN6 (retaliation by piece gets a model column) | 1 |
| D8 | RT (other model, 3 personas: hostile trade economist, ex-BIS official, Chinese-industry analyst) | **One pass at 05:30**, on the retaliation section and the f13/f15 captions only. Fix every fatal and major issue | 1 |
| D9 | WR | `FINAL_STATUS.md` section and `MORNING_NOTE.md` (draft at 05:30, final after 06:45). Order: scenario changes P1/P2/P7 with old and new R4; the band flag if any; decisions taken with reasons; the outward-facing items; what was cut | 1 |
| D10 | lead | Commit (sec. 7) | 0.5 |

**D6 changes to OUTLINE_FINAL:**
1. **P2.1 retaliation section**, rewritten around the five framing points. Write "the months if Washington holds", never
   the months alone. Add:
   - "cancels in the pair by assumption; variant gives X";
   - one rung list for the escalation ladder (X27);
   - one sentence on X26: "the model holds the depth flat for four years; the record says each use speeds substitution".
2. **Every R4 sentence in P2.1c-e** carries both numbers and a marker `[R4: new, Quinn to confirm]`.
3. **RASA section**:
   - DePue, quoting his own line that Blackwell "can be rented from data centers outside China" and that the weights
     "cannot reveal who owned the chips or where they were located". Never "trained on smuggled Blackwell".
   - The `fu_1k` reading and the threshold sentence ("a rule must reach clusters of about a thousand chips").
   - The IFP slice, software risk (0.7-1.3 months), RASA cost ($3.4bn over two years), freed compute, the OVERWATCH ask.
4. **RASA/CSA beats**: smuggling.md's "1.5 GW" labelling rule and the CSA doubling (0.4 / 0.8 months).
5. **Why-now**: Jensen 8-K, Semafor, the Lutnick report (B/C), the 9-10 Jan cliff.
6. **"Do not say" additions**:
   - Taiwan and cyber are a boundary condition, not modelled (X16).
   - Escalation past the modelled rungs is not modelled (X27).
   - Never "drawn independently of depth".
   - Remove or re-derive every line quoting 44%, 6.1% or "a month off".
7. **NUMBERS**, refreshed from D4.

---

## 3. Timeline (clock runs from Quinn's sign-off, S; hard end 07:30)

**Load rules** (memory: machine load limits; rebuild speed):
- **Quinn-here mode:**
  - At most 2 agents.
  - No `make reproduce`, `make check`, gap item, 10k run or full test suite, and no headless browser.
  - MOD-W may run a single targeted test file with `-n 1`.
  - Gate each step on memory_pressure free at least 30% and flat swap.
- **Night mode:**
  - At most 8 light agents.
  - Nothing else runs during a rebuild, a full `make check` or a 10k run, except the guard and at most **one reading**
    agent. A rebuild starts only with **at most one worker running and swap flat for 2 min**.
- **Beside a gap item:** readers only. **No analyst that loads `draws.parquet`** (0.8-1.1 GB each).
- MODELERs run only targeted tests (`pytest -n 2 tests/test_west_v4.py`), never the full suite, and never while RUN is
  active.
- **Every heavy step:**
  - runs under `nice` and the guard (kill on swap growth over 1.5 GB/min or pressure level 2 or higher);
  - starts only with at least 8 GB of disk free and Zoom not running;
  - if killed, run `snakemake --unlock`, kill stray `.venv-uv` forkserver workers, move the partial `runs/<id>` aside,
    and `git checkout -- evidence/tables/runs.csv validation/results/*`.

### Phase 0, now (lead, light)
- Check `df` and `memory_pressure`. Briefs go into `tonight/briefs/` (RA1-7, VER, ING, MOD-W, ROWS, MOD-R, AN, FIG, WR,
  RT). Guard scripts go into `tonight/guard/`. Snapshot `OUTLINE_FINAL.md` and the figure folders to `*.pre_tonight`.
- `make replicate` (15 s) only after S.

### Quinn-here mode, now to S (2 agents)
- **Agent 1: MOD-W.** W0, then W1 code and tests 1-4 at `-n 1`.
- **Agent 2: ING micro-batch** (30 min), then **RA1**.
- Why these two and not RA1 and RA2 (the critic's suggestion): the rebuild's critical path is micro-batch → W1/W2 → rows
  → `make check` → rebuild. RA2 feeds only a variant.

### Phase 1, S to S+3h (night mode, up to 8 agents)
- MOD-W: W2, then W3t.
- ROWS: W rows, D-HC-66 and D284 text.
- ING: the rest of V3G.
- MOD-R: R0 (VER1 reviews), R1, R2 structure, R6.
- RA2, RA4, RA5 and RA7 at once. RA1 continues.
- As agents finish: RA3, VER2-3, AN1, AN5, RA6+8. Keep the total at 8 or fewer.

### Phase 2, S+3h to the gate (S+3h45, or 02:00 if earlier)
- MOD-R: R2 values, R3, R5. ROWS: R rows. ING: V3T as each VER passes. AN2-AN4.
- **Merge gate.** MOD-W's targeted tests pass, the W1 texts-assert test passes, and the R0 review is resolved. If W3t is
  not done, it is cut (P2 text) and the rest goes ahead.

### Phase 3, the gate to about +1h30 (serial heavy: RUN, the guard, one reader)
1. The lead appends `rows_W.csv` / `rows_R.csv`, regenerates, and adds D-HC-66/67 and D284/285 and the FIX_LOG line.
2. `make check` (about 11 min). On failure, fix and re-run; time box 45 min, then cut the failing item and re-check.
3. `make reproduce CORES=4 MEM_MB=10000` under the guard (about 20 min). **Latest start 03:30**; after that, go to the
   fallback (sec. 5).
4. D1 equality checks.

### Phase 4, about 1h15 after rebuild 1 (serial, RUN; readers only beside it)
- D2 (R4 family first), D3's R4 10k, then `retal_by_bill.py` (light, after gap items finish).
- Rebuild 2 only if D1 fails or a bug fix must be in the canonical run (logged in FIX_LOG first).

### Phase 5, from about 04:30 (light, up to 6 agents)
- D4, D5, D6, D7, AN6.
- 05:30: D8 red team on the drafts; D9 draft.

### Phase 6
- **06:30: final `make check`** (nothing else running).
- After it: red-team edits to prose files only (prose needs no re-check), `make secrets`, D9 final, D10 commit by 07:30.

**If S is late** (later cut order, in sec. 5):
- S after 22:00: drop RA3 and RA6+8 to one sentence each.
- S after 23:30: R3 becomes prose.
- S after 00:30: no rebuild (decision 1).

---

## 4. Tests and equality checks

1. **E1. Replicate snapshot unchanged** (`make check`). Checked against the snapshot's texts (R0/TC/TCf only): P1-P3
   cannot move it.
2. **E2. Flags off, bit for bit.** The rebuild's `draws.parquet` must be **identical except the R4 columns**.
   `p6_robustness_draws.parquet`, ROBUSTNESS.csv and every TC/TCf delay must equal p6-423ef162465e (max |diff| 0). The
   R4 columns must equal a gap item run with `west_v4` set to the adopted channels on the old run.
3. **E3. Gap runner control.** The control item equals `model/gaps/v3_ndaa_rasa_draws.parquet` (31,000 rows, 0.0), for
   both `gaprun.py` and `gaprun_t.py` with no transform.
4. **E4. Zero-strength identities.** `deal.q` = 1e9 equals TC; all `retal.p` = 1 equals the TC pair; `p_arm = p0` gives
   zero paired charge; every haircut or delay of 0 equals off.
5. **E5. Batch twin.** `bwest` equals `west` on 50 draws (1e-12) with every new flag on.
6. **E6. Draw stability.** New rows are seeded by name. No existing row's draw changes (compare `params_used` sample
   columns).
7. **E7. Robustness same-draws assert** passes. **E7b. Texts assert:** a spec with a different `west_v4` passes
   bseries l.845 (W1's new test).
8. **E8. Record tests** after every ingest and append: `test_evidence`, `test_phase7_q7`, `test_phase8_ev`.
9. **E9. Default changes logged** before rebuild 1: P1 and P2 as deviations, P3 as a derivation entry, P7 as a
   deviation. Each says "results seen first: no (diagnostic R4opt not yet run)" and repeats P1's no-reversal clause.

---

## 5. What to cut if time still runs short (in this order; the big cuts are already made, sec. 2B)

1. RA3 → one sentence; AN6 drops the board line.
2. RA6+8 → one sentence each.
3. R3 `fold_statute` → prose from RA2.
4. R5 `rasa_counter` → prose from RA4.
5. D3's R4 10k → 1k numbers with a 10k note.
6. W3t yttrium → separate estimate (0.26 months under R4); the R4 label says so.

**Never cut:**
- W1-W2 (optics: the largest known gap and nearly free);
- R1 deal duration;
- R2 `retal_by_bill` (it changes the argument);
- ING's micro-batch;
- the equality checks, `make check`, D4, f13, f15 and the morning note.

**Fallback (no sign-off by 00:30, or the rebuild fails twice).** Stop model work. Merge only code that passes its own
tests. After sign-off, run everything as gap items on p6-423ef162465e with overrides (`west_v4`, `TCd`) and
post-processing. Report those numbers as variants of p6-423ef162465e, and write it all down.

---

## 6. Risks

| Risk | Guard |
|---|---|
| Quinn still on the Mac late | Quinn-here mode (2 agents, nothing heavy); clock runs from S; 00:30 cut-off for the rebuild |
| Disk full | No worktree; disk check before each heavy step (stop below 6 GB); delete 10k npz/parquet after checks |
| Memory freeze (two on record) | One model process at a time; guard; one worker at most at rebuild start; readers only beside gap items; no full suite by agents |
| Conflicting edits | One owner per file group; core.py MOD-W only; MOD-R outside `model/`; rows through `tonight/rows_*.csv`, appended by the lead |
| Editing `model/` during `make reproduce` | MOD-W stops at the gate; nothing edits `model/` in phase 3 |
| Variant texts refused by `robust_draws` | `v4_cfg` inside `simulate`; E7b test |
| Post-processed numbers passed off as model output | Scripts in `tonight/rt/`, run id named, "derived from per-draw outputs" on f15 and in prose |
| A late default change after seeing results | Defaults fixed in sec. 1; P1 no-reversal clause; anything else stays a variant |
| A scenario-definition change printed as settled | Both R4 numbers plus a marker in every R4 sentence until Quinn reads the note |
| Research overreach | Other-model VER; range rule; refused rows struck |
| Killed build leaves tracked files modified | `git checkout --` `runs.csv` and `validation/results/*`; `--unlock`; kill forkserver strays; move the partial run aside |
| Restart wipes `/private/tmp` | Briefs, guard scripts and logs in `tonight/` |
| Bright Data overspend | Cap 3,000 credits; `credits.log` |

---

## 7. Commit plan

- The lead commits after the 06:30 `make check` passes and `make secrets` is clean.
- Stage files **by name**. Never `git add -A`. Never stage:
  - `evidence/parquet/`;
  - `build_*.log/.start/.time`;
  - the SemiAnalysis PDF and the Gemini meeting notes;
  - `.env`, `keys/`, and any scratch list (e.g. an untracked-runs listing).
- Commits:
  1. **Model code and tests:** `model/core.py`, `west.py`, `bwest.py`, `tests/test_west_v4.py`, `configs/toy.yaml`.
  2. **Rows and record:** `parameter_rows.csv`, `derivations.csv`, `evidence.csv`, the regenerated `params/*.csv`,
     `deviations.yaml`, `DECISIONS.md`, `FIX_LOG.md`, the `raw/` manifests the ingest added.
  3. **Canonical run registration:** `runs.csv` and the small tracked run files, as on 5 Nov.
  4. **Write-up:** `docs/writeup/v3/tonight/**` (with `rt/` scripts; no large parquet), the figures touched,
     `OUTLINE_FINAL.md`, `LEDGER.md`, `FINAL_STATUS.md`, `MORNING_NOTE.md`.
- End each message with the session's attribution lines. No push unless that is already the practice on main.

---

## 8. What the night should produce for the article (target statements, filled in by the runs)

1. **Supply months under a lasting broad cutoff with Washington holding:**
   - model R4 with optics and yttrium (replaces "0.9"; printed with the old number and a marker until Quinn reads it);
   - beside it, the separate-estimate add-ons: fab materials (1.6), board, back-end, bullwhip, tool gate (0.06 / 0.68);
   - the working expectation from this week is **2-4 months at year 2** (separate estimates, not model outputs, until
     the run).
2. **Deal vs cut lasts:** TCd and R4d next to TC and R4 in months, and in dollars (as shipped / recalibrated against
   holds).
3. **Who pays:** under `retal_by_bill`, the share of the retaliation months each bill carries, beside the same-for-all
   default. "Cancels in every pair" becomes an assumption.
4. **Does Washington hold:** the fold record (RA1, RA2, revenue at risk) beside every hold figure. The model's fold
   already rises with depth (copula, 0.5), but not with realised pain.
5. **RASA:**
   - DePue, in his own words on rental outside China;
   - `fu_1k`; the threshold sentence;
   - the IFP slice, the software-maturity risk (0.7-1.3 months), the cost to US firms ($3.4bn over two years), freed
     compute (about a week);
   - `fold_statute`, `rasa_counter` (or prose), the OVERWATCH remote-access door, smuggling's labelling rule.

---

## 9. Critique applied (plan_critique.md, item by item)

| # | Finding | Taken? | Where |
|---|---|---|---|
| 1 | About 2x over capacity; Quinn still on the Mac | **Yes.** Fab yttria, W4-W7, R4 coupling and R7 cut now. Quinn-here mode added; clock from S. A ROWS agent takes MOD-W's rows (W-path design hours 11.5 → code 10.5 + rows 2.5, split across two agents). Design total now about 64 agent-hours against about 55-60 offered at S of about 21:30. The rest is held by the sec. 5 cut order | Brief, sec. 2B, 3, 5 |
| 1 (part) | Quinn-here agents = RA1 and RA2 | **Not taken as stated**: MOD-W and ING micro-batch→RA1 instead, because they are on the rebuild's critical path and RA2 feeds only a variant | sec. 3 |
| 2 | R2 needs no hook, no model code, no worktree | **Yes** (verified bseries l.457, l.890; west l.40-60; core l.215). Worktree, hook and rebase dropped; f15 labelled as derived; scripts in `tonight/rt/` | fact 2; sec. 2B; sec. 4 E3 |
| 3 | Fact 2(c) false | **Yes** (verified toy.yaml l.2104-2112). Struck; X18 reworded; R7 cut; D6 "do not say" | fact 3; D6 |
| 4 | V3G scheduled after what it blocks | **Yes.** ING first with micro-batch; rebuild does not wait; DePue in corpus mode | sec. 2A, 3 |
| 5 | P2 a clock race | **Yes.** List fixed; `ai_board` → `R4b` variant; label note | P2 |
| 6 | P1 citation wrong; needs no-reversal | **Yes.** Justification rewritten; no-reversal pre-registered; 0.8-3.4 band rule; "checked against the snapshot's texts" | P1, E1, E9 |
| 7 | D4 wrong by design | **Yes.** 2 h; R4 family listed; R4 items first in D2; D6 lists R4 sentences | D2, D4, D6 |
| 8 | Load-rule breaks; phase 6 too tight | **Yes.** Readers only beside gap items; final `make check` at 06:30, prose after; one worker at rebuild start | sec. 3 |
| 9 | Disk: 22 untracked folders | **Partly.** Recorded, but deletion left to Quinn (decision 3): it is destructive and not needed without a worktree | fact 1; brief |
| 10 | `v4_cfg` inside `simulate`; test | **Yes** (verified bseries l.845) | W1; E7b |
| 11 | P2 and P7 are scenario definitions | **Yes.** Flagged as Quinn's; proceed reversibly; morning note leads with them and both R4 numbers; marker in R4 sentences. P1 added to the same group | sec. 1; brief; D6, D9 |
| 12 | Missing items | **Yes, all**: effect bar; X19 to RA1; X27/X16 lines; smuggling.md; DePue's own sentence; X26 sentence | sec. 1, 2A, D6 |
| 13 | Cut or shrink | **Yes**: R7, W6, W7 cut; AN2 a paragraph; RA6+8 one agent, 1.5 h; D3 conditional; D8 one pass; three VERs | sec. 2, 5 |
| 14 | Small corrections | **Yes**: ids confirmed; ~l.731; P3 moves nothing printed; E2 wording; scratch excluded from staging; morning-note wording | W0, P3, E2, sec. 7, sec. 1 |

---

## Addendum (lead, after Quinn's review, before sign-off)

Quinn: "ok" on P1, P2, P7 (decided under the decide-autonomously rule; reversible). Quinn: "yes" to the widened-rows audit.

**New items, ahead of the retaliation research in priority:**

| ID | Owner | What | Output | Slot |
|---|---|---|---|---|
| CM0 | lead (light script) | Split MOD-W's optics/yttrium R4 deltas (scratchpad/modw) by `west.chip_margin` draw: is the effect much larger in chip-bound draws? | `tonight/cm0.md` | first, Quinn-here OK |
| CM1 | RA (opus) + VER (fable) | Chips vs power, evidence: share of delivered accelerators unpowered (Nadella late-2025 "chips in inventory I can't plug in", neocloud delivery delays, trackers: SemiAnalysis, Epoch, interconnect queues) vs powered capacity waiting for chips (Nvidia/HBM/CoWoS sold out). Then sourced direction 2027-29 (CoWoS/HBM capacity growth vs grid, turbine, transformer queues). Propose: a sourced start value for the margin and a drawn drift (start, end, crossover), no exact path. | `research/CM1/`, claims | S, first wave |
| CM2 | MOD-W | `west.chip_margin` as start + drift (flag `west_margin_path`, default off until rows land; then default if CM1 supports it: a logged deviation, decided on evidence) | code + tests | after CM1 values |
| WID | RA x3 blocks + VER (other model) + mechanical apply (rederivation workflow) | Audit the 245 rows whose notes say "widened for the robustness phase": classify each as (a) later re-sourced (current range rests on later evidence) or (b) still the cycle-0 widening. Rank (b) by variance share (validation/results/variance_share.csv). Re-derive the top 15-20 (b) rows from sources under CONVENTIONS.md (range rule; widen only unless A/B evidence), chip margin first if not covered by CM1. Leave the rest flagged; report N and their variance share for the article. | `tonight/widened/AUDIT.md`, `audit.csv`, derivation rows for the re-derived set | S, parallel; derivations merged before the gate |

**Also for FIX_LOG / D-HC:** `params/west.csv` l.51-60 notes say electronics is read only under west_subtier; it is read in every run (MOD-W W0). P1's claim that TC cannot move is false: optics moves TC in 3/1,000 draws (max 0.34 months, no printed quantile); accepted and logged in D284.

**Cuts to make room** (in order, if time runs short): RA3 board stack to a sentence; RA6+8 to a sentence; RA5 to prose; R3 to prose.

## Addendum 2 (2026-11-13): retaliation framed as two paths

Quinn's framing, recorded verbatim: "I think this is less important than pressuring allies and US economically and going
after the compute build out. I think those are the two retaliation paths and likely we would see a combination of the two."
(The "this" is the slow-walk at Commerce.)

- **Path 1, economic pressure on the US and allies:** broad cuts hitting non-AI industry, action against US firms
  (SAMR, unreliable entity list, procurement), ally coercion at certification, forced servicing. It pays off as a fold.
  A slow-walk at Commerce (X17) is how a fold happens under a statute, not a separate Chinese path.
- **Path 2, going after the compute build-out:** targeting by customer, end use or plant ownership, and AI-only parts
  (boards, optics, back-end, cooling), so outbidding runs in reverse.
- **Combination:** broad early pressure plus lasting targeted AI cuts. The early-versus-late mix is the lead's
  judgement, not Quinn's and not shown by the record.

Model order (replaces the order at the end of RETALIATION_MAP.md):
1. X2 `retal.target` + X1 `ai_board` (path 2);
2. X23/X24 ally coercion and servicing tied to depth (path 1);
3. X18 fold odds rising with pain, only with a calibration source from the event table;
4. a combined scenario variant (broad early + targeted, fold path on);
5. the rest as before.

X17 slow-walk becomes the fold mechanism. Bill-design protections move to prose in the policy section.

## Addendum 3 (2026-11-13): MATCH ladder run (from Quinn's question "can match be titrated in the same way as rasa")

After the rebuild, add held runs for the steps MATCH can take, on the same draws, under all three responses:
goods refusals at covered fabs -> + immersion scanners country-wide -> + spare parts -> + servicing (full and partial
compliance). Report months at years 1/2/4 for each step, beside RASA's reach curve (about 10 months per unit of reach at
year 2). Use existing variants where they exist; any new flag stays default-off and bit-identical when off. Low priority:
after the retaliation model work, before the writing.
