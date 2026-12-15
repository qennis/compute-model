# NDA: the NDAA vehicle (SA 6691 sec. 6040) as a full scenario (block NDA, 2026-10-27)

Brief: `docs/hillclimb/briefs/NDA.md`. Research and a design only. No code, config, parameter or evidence file was edited, and
nothing was run except small parsers and the claims dry-run.

Files:
- this reading;
- `docs/hillclimb/rederive/NDA/claims.csv`: RNDA-001..027 (ingest `--dry-run`: 27 valid, 0 errors, 3 warnings: two negative
  findings with no quote, one unit kept as text);
- `docs/hillclimb/rederive/NDA/clause_matrix.csv`: 26 elements, S. 4281 against SA 6691, each with the section and words of both
  texts, the difference, the reading type, the model input, and its effect;
- `docs/hillclimb/rederive/NDA/proposals.csv`: 22 rows. 12 new `.SA6691` rows, 8 keep, 2 flag (structural).

New evkit captures (all plain http, `--no-unblock`):

| what | capture |
|---|---|
| S. 4784 BILLSTATUS, updated 2026-10-27 | C-ae36caa0346f12da |
| H.R. 8800 BILLSTATUS | C-153326b30904e946 |
| H.R. 8800, engrossed in House | C-605753f0ed49bd62 |
| S. 4784, as reported | C-375861fc0512eae2 |
| CREC 2026-07-13, SA 6585 | C-3f9615858e1d7426 |
| CREC 2026-07-14, SA 6691 | C-d953f9bf2a790429 |
| S. 4281, as introduced | C-2807e29ac9514cf5 |
| eCFR 772.1 at 2026-01-01 | C-5ae9e1a77befcac7 |
| eCFR 774 Supp. 1 at 2026-01-01 | C-f22a9753c4cf8542 |
| eCFR 744.6 at 2026-01-01 | C-6fdb72027152b18c |
| FR 2024-28267 (Entity List, Dec 2024) | C-4fa77e45687665e7 |
| congress.gov SA 6585 page | C-b50f37071a092fd8 (HTTP 403, not used) |

## Summary for the lead

1. **Status.** No NDAA text with MATCH language has passed either chamber.
   - The Senate NDAA (S. 4784) failed cloture on the motion to proceed, 50-46, on 14 Jul 2026. It has not been taken up since:
     the last action is a motion to proceed on 27 Jul, and the record is current to 2026-10-27 (RNDA-001).
   - SA 6691 has only been "submitted". None of S. 4784's 884 amendments has any further action (RNDA-002).
   - The House NDAA (H.R. 8800) passed 216-212 on 22 Jul and was received in the Senate on 14 Sep (RNDA-003). It has **no**
     MATCH-type section (RNDA-004).
   - There is no conference text.
   - The NDAA text is SA 6691 sec. 6040. It is word-for-word identical to SA 6585, which the S. 4281 sponsors (Ricketts and Kim)
     filed the day before (RNDA-006).
   - **Certainty.** That SA 6691 sec. 6040 is the NDAA's MATCH text: high. It is the only MATCH text in either NDAA record, it is
     in the SASC chairman's manager's package, and it is the sponsors' own language. That it will be enacted, and unchanged:
     unknown. A final NDAA would be negotiated text, and the House side has no counterpart.
2. **Differences that change a model input** (`clause_matrix.csv`):
   - The allied rules are dated. They are due with the certification at day 150, with a 30-day deferral and a 90-day waiver, so
     C-B-fast's timing is the statutory one. C-B-slow becomes a breach reading.
   - The jurisdiction route is direct only (no "essential components" route), and the servicing licence drops "also subject to
     the jurisdiction of the allied supplier country". Both raise the cb reach cells.
   - (A) certification needs presumption-of-denial licensing and servicing licences at covered facilities, with no
     same-practical-effect escape. C-A therefore reads the mirror layer, not "own".
   - The APA does not apply (ECRA 1762), so the overlay is 0.
   - A fold can lawfully slip the allied rules by 1.33 q at most, not 4.
   - Servicing is a separate, conjunctive part of "countrywide controls", under a presumption-of-denial standard.
   - The covered-SME floor is narrower: no "licensable today" clause, and of 3B993 only f.1. This matters only off the AI
     subfleet.
   - The covered-facility tail is narrower.
3. **The narrower facility list does not touch the AI fabs' AI-chip or HBM production.** Limb (A) covers any PRC-owned facility
   that produces advanced-node ICs. That limb is the same in both texts, and 772.1 counts HBM (more than 3000 TSVs per die) and
   14 nm-class logic. Two cases are contested under SA 6691 alone:
   - the Huawei-linked Shenzhen fabs (PXW, SwaySure, PST) and JHICC, for capacity that does **not** make advanced-node ICs. BIS
     lists them as "contributing to the efforts of Huawei", not as affiliates (RNDA-022). This is 6 of B14's 79 AI-class
     scanners (8%; 3-22 of 55-115). It is about 26 of the model's ~129 AI-subfleet scanners (about 20%) if PST and JHICC, which
     B14 rates "ambiguous", are counted.
   - Tongfu's HBM stacking for CXMT. It is covered only on the reading that stacking is "production" (RNDA-020).

   XMC is under common control with YMTC, so it is covered by name (RNDA-024/025). For the headline (policy none) the answer is
   **none**. The list matters for the reallocation policies (the rest of the fleet), the resist-facility variant, and the
   facility-scope variants.
4. **Design: M-NDAA as a config variant `vehicle_sa6691`** (section 6). It needs:
   - 12 new `.SA6691` rows;
   - text-suffix lookups in `model/cert.py` (RULE_Q, APA) and `model/reach.py` (on, cell, check);
   - optionally, a rest-only facility scope in `china._groups` / `bchina`, as a variant.

   Fold and concession rows need no code: `core.derived` already reads `<row>.<bill_text>`.
5. **Expected direction** (not run). The default certification route is C-B-slow, S. 4281's own reading. Moving to SA 6691's
   statutory C-B-fast timing is the large term. On SC2's measurements, which were taken on an earlier model state: C-B-fast
   against C-B-slow is +3.2 months at 16 q (none), and SA 6691's own dates add +0.85. The higher cb reach adds a little. Taking
   the APA overlay to 0 is negligible. **M-NDAA should come out several months above the S. 4281 headline at 16 q.** A run is
   needed to say how much.

## 1. Status of the vehicle (task 1)

| record | what it shows | evidence |
|---|---|---|
| S. 4784 (Senate NDAA FY27) | reported 2026-06-15 (S. Rept. 119-127); cloture on the motion to proceed not invoked 50-46 on 14 Jul; motions to proceed 20, 23 and 27 Jul; nothing after 27 Jul (record updated 2026-10-27) | RNDA-001 |
| SA 6691 (Wicker), Division E | submitted 14 Jul, "ordered to lie on the table"; no action; sec. 6040 is in title LX (general provisions) | RNDA-002 |
| SA 6585 (Ricketts for himself and Kim) | submitted 13 Jul; sec. 1094 = SA 6691 sec. 6040 word for word (difflib on the two CREC texts: only the header and section number differ) | RNDA-006 |
| S. 4784 as reported | no MATCH section | RNDA-005 |
| H.R. 8800 (House NDAA FY27) | passed House 216-212 on 22 Jul; received in Senate 14 Sep; engrossed text has no MATCH section, no covered-SME or covered-facility rule | RNDA-003, RNDA-004 |
| S. 4281 / H.R. 8170 | S. 4281 in Banking, no action; H.R. 8170 ordered reported (ANS) 36-8 on 22 Apr, no floor action | RSC-026 |

**What the model should treat as "the NDAA vehicle": SA 6691 sec. 6040 (Cong. Rec. 14 Jul 2026, S3971-S3972), whose words are
also SA 6585 sec. 1094.**
- It is the only MATCH text in either chamber's NDAA record.
- Certainty that this is the text: high.
- Certainty of enactment, and of enactment unchanged: low to unknown.
  - Neither chamber has adopted it.
  - The House bill has no counterpart, so any final text would be negotiated.
  - That negotiation could draw on H.R. 8170's ANS (the model's HSUB text) as the House committee's position.
- If a negotiated text appears, compare it with this matrix first. The rows that move the model are the dates, the
  jurisdiction route, the (A) limb, the facility tail and the floor.

Not checked:
- Ricketts' 24 June amendments to S. 4784 (SA 6363-6367, 6398-6400, 6428-6429). One may be an earlier MATCH text; SA 6585 of
  13 Jul supersedes it in any case.
- Anything after 2026-10-27. congress.gov amendment pages refuse plain fetches (403); govinfo bulk data and CREC pages work.

## 2. Clause matrix (task 2): the differences that change a model input

The full matrix is in `clause_matrix.csv`. The differences that move an input:

| element | S. 4281 | SA 6691 | model input and effect |
|---|---|---|---|
| allied rules' date | (c)(3): no date | 6040(c)(2)(A): "not later than the date of the submission of such certification"; (c)(2)(B) 30-day deferral; (c)(3) 90-day waiver | `cert.rule_q.fast.SA6691` 0\|0.33\|1.33 q after day 150. C-B-fast is the statutory timing; C-B-slow is a breach |
| jurisdiction route | 3(c)(3)(A): "directly controlling the equipment, indirectly restricting the end-use of essential components ..., or both" | 6040(c)(2)(A)(i): "establish United States jurisdiction over covered [SME] and applicable items ... produced in, such country" | R-component excluded by the text: `reach.cb.<cat>.SA6691` = Q8's R-direct band |
| allied servicing qualifier | 3(c)(3)(B): "applicable item that is also subject to the jurisdiction of the allied supplier country" | 6040(c)(2)(A)(ii)(II): "any applicable item located in a covered facility", presumption of denial | J1/J2 gone: same rows |
| (A) certification | 3(c)(2)(A)(ii): "... or other policies with the same practical effect"; no servicing | 6040(b)(3)(A) with (b)(1)(B): "has implemented" presumption-of-denial licences for all applicable items to covered facilities **and for the servicing** | C-A under SA 6691 = `ca_layer: mirror` (own as variant) |
| APA | no 1762 clause (contested) | 6040(h): ECRA 1762 applies | `t.apa_overlay.SA6691` 0\|0\|0 |
| fold slip | undated rules (high 4 q) | dated; waiver plus deferral is the lawful maximum | `fold.cert_extra_q.SA6691` 0\|1\|1.33 |
| concession servicing | (row S4281 exists) | no row: reads the text-free 0\|0.3\|1 | `concession.relief_service.SA6691` 0\|0.45\|0.85 |
| licence standard | "policy of denying any such license" | "presumption of denial" | `service:US` stays 1.0 (744.6(e)(3)(i)'s presumption of denial ended US service, B5-003); placeholder row as a variant |
| US-rule waiver | the waiver reaches certification only | (c)(3): "the 150-day deadline for the issuing of controls pursuant to paragraph (1) or paragraph (2)" | none: `t.us_rule`'s high (12 months) already exceeds the lawful 7.9; note in the row text |
| covered-SME floor | (B)(i) everything licensable today; (B)(iii) all 3B993 | 3B001, 3B002, 3B993.f.1 (excluding f.1.b2) as of 1 Jan 2026 | litho: none (3B993.f.1 without b2 = all ArF immersion, RNDA-018). Etch, track and HBM non-TSV: narrower for the rest of the fleet only |
| covered-facility tail | (v): JV, teaming, joint development, technology transfer, "collaboration agreement, or other similar type of arrangement" | (vii): "subsidiary or affiliate of or a successor to" | `<group>.covered_share.SA6691` (variants only, section 4) |
| in-country transfer | 3(c)(3)(C): "prohibiting the export of such items to any covered facility" | (ii)(III): "the export, reexport, or in-country transfer of an applicable item to any covered facility" | supports `resist_reach: fleet` under SA 6691: diversion inside China to a covered fab is itself prohibited |

Differences with no model input:
- confidential certifications (6040(e)). The public could not tell which limb was filed, so `cert_scenario` stays a reported
  switch;
- compliance letters (f);
- hortatory diplomacy;
- the three (B) findings in place of four;
- the carve-out naming servicing (grandfathered fabs have weight 0 in `reach.py`);
- "update" for "apply" (the same defined term);
- the 1 Jan 2026 freeze of 772.1 and the ECCN list.

## 3. Reach under the NDAA text (task 3)

Q8's cells are S. 4281's. Cell by cell for SA 6691 (`proposals.csv`):

| column.category | S. 4281 (Q8) | SA 6691 proposed | reading | clause |
|---|---|---|---|---|
| cb.us_firm | 0.6\|0.85\|1 | **0.85\|0.94\|1** (new row) | interpretation | 6040(c)(2)(A)(i), (ii)(II) |
| cb.ally_home | 0.1\|0.4\|0.9 | **0.4\|0.59\|0.9** | interpretation | same |
| cb.ally_china_sub | 0.1\|0.35\|0.85 | **0.35\|0.52\|0.85** | interpretation | same |
| cb.third_party | 0.05\|0.25\|0.7 | **0.25\|0.39\|0.7** | interpretation | same |
| cb.a5_us | 0\|0.3\|1 | keep | contested (744.6(d)(4), Readings A/C) | unchanged by the text |
| cb.remote | 0.8\|0.95\|1 | keep | plain text (US-origin software) | — |
| us.* (five) | Q8 | keep | servicing now plain text (conjunctive); Readings A/B/C open | 6040(c)(1)(A), (i)(7) |
| cur.* | Q8 | keep | today's EAR | — |
| ca (NL/JP splits, ca.a5_us) | Q8 | keep (fits SA 6691's (A) limb better) | — | 6040(b)(3)(A) |
| weights reach.w.* | placeholders | keep | text-independent | — |
| grandfathered | weight 0 | weight 0 (SA 6691 carves servicing out in plain text) | plain text | (i)(7) |

How the cb rows are built:
- Q8 coupled its R-component response to each cell's [low, central] and R-direct to [central, high].
- SA 6691's text leaves only R-direct and removes J1/J2. Readings A/B/C stay open.
- So each row is [Q8 central, image of Q8's central under `reach.py`'s R-direct map, Q8 high].
- Name: `reach.cb.<cat>.SA6691`, following the existing `<row>.<bill_text>` convention.
- Under SA 6691, `model.bis_response` should leave these cells alone: R-component contradicts the text, and R-direct would map
  the band twice.

## 4. The narrower covered-facility list and the AI fabs (task 4)

**Which fabs make up the AI subfleet.** The model's AI subfleet (`fleet.logic.ai_fab_share` 0.18|0.33|0.53 of `litho.N_W0`;
`fleet.logic.ai_hbm_share` at CXMT) is "SMIC's advanced lines, the Huawei-linked fabs, CXMT". Block B14's fab table gives the
counts (CTS immersion scanners, 2026Q1).

**How SA 6691 covers them:**

| fab | B14 class | immersion (low\|central\|high) | covered under SA 6691 by | under S. 4281 also by |
|---|---|---|---|---|
| SMIC Shanghai SN1/SN2 | ai | 25\|31\|36 | name (i); limb (A) | 5949 |
| CXMT Hefei, Beijing, Shanghai (HBM) | ai | 27\|42\|57 | name (iv); limb (A) (HBM: >3000 TSVs per die, RNDA-019) | 5949 |
| PXW, SwaySure (Guangdong allocation) | ai | 3\|6\|22 | limb (A) **when producing advanced-node ICs**; otherwise only if "operated by" or an "affiliate" of Huawei. BIS says "contributing to the efforts of Huawei" (RNDA-022): contested | collaboration tail (plain) |
| PST / Pengxinxu | ambiguous | 10\|17\|27 | as PXW (legacy 40/28 nm per CTS) | tail |
| Huawei Dongguan | ambiguous | — | owned by Huawei (iii) | same |
| Hua Hong Fab 6 / 8a | ambiguous | 7\|25\|59 | name (ii) | same |
| XMC | ambiguous | 1 | common control with YMTC: 长控集团 holds 68.19% of XMC and all of YMTC (RNDA-024, RNDA-025) | same |
| JHICC | ambiguous | 1\|3\|30 | limb (A) only, and its mature DRAM is probably under 772.1's density bar: likely **out** | tail (reported HBM consortium with Huawei) |
| SiEn | ambiguous | 0 | as PXW | tail |
| Tongfu Nantong (HBM stacking, back-end groups) | (Q7) | — (HBM back-end tools) | limb (A) only, on "production" includes assembly (772.1, RNDA-020; Q7-B-022: a court could read fab-only) | tail (works with CXMT since 2024) and limb (A) |

**Answer.**
- **No fab that makes the model's AI chips or HBM falls outside SA 6691.** Limb (A) catches it by what it makes. A covered
  facility is the whole facility, so its other products are inside too.
- What the narrower list can remove from the AI subfleet is capacity at the Huawei-linked Shenzhen fabs and at JHICC while those
  fabs make no advanced-node ICs. Measured in scanners:
  - B14's AI class only: 6 of 79 (8%; 5-19% across the ranges);
  - with the ambiguous PST and JHICC: about 26 of the model's ~129 (about 20%).
- Etch: no count by fab exists (`fleet.etch.ai_fab_share`'s note). Pro rata gives the same shares.
- One legal-reading risk remains: Tongfu's HBM stacking line under a fab-only reading of "production".

**What this means for the headline.**
- Policy none: no change. The AI subfleet is fully covered.
- Reallocation (mix, floor, full): the rest of the fleet's tools that are not covered SME, at fabs that are not covered, keep
  service and parts under SA 6691. The model's default `service_scope: fleet` overstates their loss for the NDAA text.
- The resist facility variant: a lower covered share (`litho.covered_share.SA6691` 0.45\|0.65\|0.85, from B14's fab counts).
  But SA 6691 prohibits in-country transfer of an applicable item to a covered facility, where S. 4281 says "export" only.
  That supports keeping `resist_reach: fleet` as the default.

## 5. Covered SME (task 5)

SA 6691's floor: DUV immersion, TSV deposition and etch, cryogenic etch, cobalt deposition, ECCN 3B001, ECCN 3B002, and 3B993.f.1
excluding f.1.b2. S. 4281 does not name 3B001 or 3B002 (its "licensable today" clause reaches them) and adds 3B993 whole.

| model group / item | S. 4281 countrywide | SA 6691 countrywide | at covered facilities (both) |
|---|---|---|---|
| litho (Chinese-owned immersion fleet) | yes (named) | yes (named; and 3B993.f.1 without b2 = MRF ≤ 45 nm at K 0.25 = every ArF immersion, no dry or KrF, RNDA-018) | yes |
| hbm_tsv (TSV etch and deposition) | yes (named) | yes (named; 3B001.c.3/c.4) | yes |
| etch (Western etch and deposition) | yes: 3B001.c/.d, 3B993.c/.d, and (B)(i) on the existential reading | partly: 3B001.c/.d, cryo, cobalt; **3B993.c (HAR dielectric etch, 10+ zone pulsed-RF etch) and .d (SiCN, carbon, high-k) drop out** unless BIS and State make the (A) determination | yes (applicable items) |
| track (TEL coater/developers) | (B)(i) existential; 3B993.q.2.b only for integrated metrology | no (not in the floor; an (A) determination is possible) | yes |
| hbm_bond, hbm_thin, hbm_metro, hbm_depo | ambiguous (Q7-B-007..009) | ambiguous; narrower for metrology (3B993.q gone; Q7-B-010) | yes (Q7-B-017/018) |
| parts of covered SME | components of covered SME | the same, of the narrower list | yes (applicable items) |
| ArF resist (JPX) | not covered SME (not licensable today: no US content) | not covered SME | **yes: an applicable item to covered facilities under both** ((c)(2)(A)(i), (ii)(III); "is or can be made subject to the EAR", the same words). SA 6691 adds "in-country transfer" |

**Resist stays in the bill under SA 6691**, on the same applicable-item route and with the same implementation contest ("can be
made subject to").

## 6. Design: M-NDAA (task 6)

**Form.** A model-level variant, since `bill_text` is a model setting read by `core.derived` and `reach.on`. Add to the variants
block of `configs/toy.yaml`:

```yaml
vehicle_sa6691: {bill_text: SA6691, cert_scenario: {NL: C-B-fast, JP: C-B-fast, rest: as_NL}, ca_layer: mirror}
```

Put it in phase 6's `specs` and phase 8b's set, so the robustness tables carry it. For a side-by-side headline on shared draws, as
`cert_report` does, a scenario-level key `bill_text` read before `cfg["model"]["bill_text"]` would be needed in
`core.derived`, its batch twins, `reach.on` and the new cert lookup. That is optional; the variant run gives the same numbers on
the same seeds.

**Parameter rows** (`proposals.csv`; all new, in a new `params/nda_sa6691.csv` or in the files of their base rows):
- `cert.rule_q.fast.SA6691` 0|0.33|1.33;
- `t.apa_overlay.SA6691` 0|0|0;
- `fold.cert_extra_q.SA6691` 0|1|1.33;
- `concession.relief_service.SA6691` 0|0.45|0.85;
- `reach.cb.us_firm.SA6691` 0.85|0.94|1, `reach.cb.ally_home.SA6691` 0.4|0.59|0.9, `reach.cb.ally_china_sub.SA6691`
  0.35|0.52|0.85, `reach.cb.third_party.SA6691` 0.25|0.39|0.7;
- for the variants only: `litho.covered_share.SA6691` 0.45|0.65|0.85, `track.covered_share.SA6691` 0.45|0.65|0.9,
  `etch.covered_share.SA6691` 0.55|0.8|0.95, `default.group.covered_share.SA6691` 0.6|0.85|1.

**Code changes:**
1. `model/cert.py`:
   - `apply()`: choose the rule-date and APA rows by text. Add
     `RULE_Q_TEXT = {"SA6691": {"C-B-fast": "cert.rule_q.fast.SA6691", "C-B-partial": "cert.rule_q.fast.SA6691"}}` and
     `APA_TEXT = {"SA6691": "t.apa_overlay.SA6691"}`, falling back to RULE_Q / APA. Under SA 6691, C-B-partial modifies dated
     rules, so it reads the dated row.
   - `allied_layer()`: report the same strings (reach and phase reports read them).
   - C-B-slow under SA 6691 keeps `cert.rule_q.slow`, labelled in `phase6.cert_report` as "issued late (breach of
     6040(c)(2)(A))".
2. `model/reach.py`:
   - `on()`: `bill_text in ("S4281", "SA6691")`.
   - `cell()`: for column `cb`, read `reach.cb.<cat>.<text>` when the row exists, and return it without `_cb`'s response map.
   - `check()` / `coherent()`: R-component is incoherent under SA 6691, because the text mandates direct jurisdiction.
   - Docstring: the table is S. 4281's, with SA 6691's cb rows.
3. `model/core.py` `derived()` and its twins (`bseries.derived`, `bchina._derived`, `bwest.derived`): **no change**.
   `fold.cert_extra_q.SA6691` and `concession.relief_service.SA6691` are read "where the text has a row of its own". The
   `p["_rows"]` table (core.py ~322) already includes every `reach.cb.` row.
4. Optional, variant `nda_rest_scope`: `model/china.py` `_groups` (the `covered` / `rest_of` lines ~527 and ~667) and the
   batch path in `model/bchina.py`. Add a service scope `facility_ai`:
   - the AI subfleet is covered = 1 (limb A);
   - the rest reads `<group>.covered_share.<bill_text>`, falling back to `<group>.covered_share` and then
     `default.group.covered_share`;
   - groups marked `countrywide` (litho; add `hbm_tsv`) lose service fleet-wide.

   The same text lookup goes in `china._parts` for `resist_reach: facility`. As the code stands, `facility` and
   `facility_named` apply `covered_share` to the AI subfleet too, which is wrong for both texts: limb (A) covers every AI fab.
   This is a mechanism finding for the facility variants, not for the default.

**What stays S. 4281's:**
- `fold.prob` (the row's own note says it stands for SA 6691);
- the existing `fold.q_fast_share.SA6691`, `fold.relief_goods.SA6691`, `fold.relief_service.SA6691` and
  `concession.relief_goods.SA6691` (Q5);
- every `reach.us.*`, `reach.cur.*`, `reach.ca.*`, `reach.w.*` and ally split row;
- `reach.cb.a5_us` and `reach.cb.remote`;
- `t.us_rule`, `scenario.waiver_q`, `cert.rule_q.slow`, `cert.modify_*`;
- the leakage rows (`ally.leakage.*`, `ally.imposed_extra.*`) and `allyfold.*`;
- the surge and stockpile rows;
- `service:US` 1.0 in M;
- `model.resist bill` with `resist_reach fleet`;
- every China, West and retaliation row.

**Variants under M-NDAA:**
- `cert_CBslow` (late issuance, a breach);
- `cert_CA` with `ca_layer: mirror`, and `nda_ca_own` (`ca_layer: own`; not supported by the text);
- `cert_none`;
- `nda_presumption` (`"service:US": scenario.service_denial.presumption` on M; a scenario key, so a `phase6.allied` entry
  `M-nda-presumption` with `base: M`);
- `nda_rest_scope` (item 4);
- `resist_facility` (now reading `litho.covered_share.SA6691`);
- `bis_r_direct` (a no-op under SA 6691) and `bis_r_component` (incoherent: `reach.check` raises).

**Report.** State the vehicle in the headline sentence ("S. 4281 as introduced; the NDAA text SA 6691 sec. 6040 in column ...").
D-HC-49 put S. 4281's own timing (C-B-slow) in the headline. Under the NDAA text the statutory timing is C-B-fast's, so the two
vehicles differ mainly through D1's route. SC2's measured gap of C-B-fast against C-B-slow at 16 q, none, is about 3 months; on
that earlier model state the order is +3 to +4 months.

## 7. What the record does not state, and what would settle it

- **Enactment and final text.**
  - Settled by: a conference or negotiated NDAA text (watch the S. 4784 and H.R. 8800 BILLSTATUS records and the Rules
    Committee site);
  - or by the Senate taking up S. 4784 with SA 6691.
- **Whether PXW, SwaySure and PST are Huawei "affiliates" or "operated by" Huawei.**
  - BIS's Dec 2024 words are "contributing to the efforts of Huawei".
  - Settled by: BIS's 6040(a) list of covered facilities (due 60 days after enactment), or company registry filings.
- **Whether HBM stacking at an OSAT is "production".**
  - Settled by: BIS's implementing rule, or the covered-facility list.
- **Approval rates under a presumption of denial for SME servicing.**
  - BIS annual reports give approvals by country, not by review policy.
- **Covered-SME share of the etch fleet by ECCN** (3B001 against 3B993 against neither).
  - No public count exists. Settled by: customs data at ECCN level (not public) or vendor disclosures.

## 8. Mechanism findings

1. **`service_scope: facility` / `facility_named` apply `covered_share` to the AI subfleet as well as the rest**
   (`china.py` ~527, ~667). Under both texts the AI subfleet is covered in full by limb (A). Only the default `fleet` is right
   for it.
2. **`reach.on()` turns the Q8 reach off for any text but S. 4281**, so `bill_text: SA6691` today silently switches to Q5's
   broad rule (SC2 noted this). The design fixes it for SA 6691. HR8170 and HSUB still fall back to the broad rule.
3. **The phase-2 `SA6691` scenario** (S4281 with presumption-of-denial servicing rows) is phase-2 only and is not the vehicle
   scenario. Its label should say so if it stays.
4. **`fold.cert_extra_q` under SA 6691** reads a text-free placeholder whose high (4 q) is S. 4281's undated rules. The new row
   fixes this.

## 9. Not done

- No run (by instruction). The expected direction in the summary is from SC2's measurements, which were taken on an older model
  state.
- Ricketts' June amendments (one may hold an earlier MATCH draft) were not opened.
- The covered-SME share of the etch group by ECCN: not researched beyond the floor's text; judged 0.2|0.5|0.7.
- A covered-facility split of the etch and HBM back-end fleets by fab: no counts exist (B14, Q7).

## Verifier

Verifier (Fable 5.1, 2026-10-27), on another model than the block agent. Outputs: `rederive/NDA/verdicts.csv` (22 rows: 16 accept,
6 amend, 0 reject), `claim_verdicts.csv` and `claims_verified.csv` (27 claims: 25 accept, 2 amend; ingest `--dry-run` on the verified
set: 27 valid, 0 errors, the same 3 warnings). Nothing outside these files and this section was written; no captures, no model runs.

**What was checked word for word.** Every bill-text quote (RNDA-007..017, 026, 027) against `raw/bills/S4281-is.htm` and
`raw/bills/SA6691-CREC-2026-07-14-pt1-PgS3947.htm` (tags stripped, hyphenation and page markers normalised): all present. Every
capture-backed quote against its evkit payload (read-only; the SA 6691 payload is byte-identical in size to the raw/bills file): all
present. The XMC prospectus quotes against the corpus text (sha 8b38e9de...): present, translations faithful. The clause matrix's
quoted words: all in the texts (the only mismatches were semicolons standing for line breaks).

**The seven points of the brief.**
1. *Vehicle status.* Reproduced from the captured BILLSTATUS XML: S. 4784 cloture on the motion to proceed not invoked 50-46 (Record
   Vote 195) on 14 Jul; latest action a motion to proceed on 27 Jul; record updated 2026-10-27T14:31Z; 884 amendments, every
   amendment's only action text "Senate amendment submitted"; SA 6691 (Wicker) two actions, both 14 Jul. H.R. 8800 passed 216-212 on
   22 Jul, received in the Senate 14 Sep; the engrossed XML has no "semiconductor manufacturing equipment", "MATCH", "3B001", "3B993"
   or "covered semiconductor" (its "covered facility" hits are 10 U.S.C. 130i and Outer Continental Shelf provisions). SA 6585 sec. 1094
   (from the Ricketts/Kim header) against SA 6691 sec. 6040: 2250 against 2249 words, the only differences the section number and a
   page separator. One addition: Thune entered a motion to reconsider the cloture vote the same day, so S. 4784 is stalled, not dead.
2. *Dates.* Confirmed: (c)(2)(A) "not later than the date of the submission of such certification"; (c)(2)(B) one-time deferral of the
   effective date, at most 30 days, conditional on a report that the ally is expected to align; (c)(3) one waiver of at most 90 days
   on "the 150-day deadline for the issuing of controls pursuant to paragraph (1) or paragraph (2)"; and (b)(3) opens "Except as
   provided in subsection (c)(3)", which is what lets the one waiver move the certification itself. C-B-fast's 0|0.33|1.33 is the
   statutory timing. Amended the row's reason: the model reads the lag after the US cut (`cert.py`: `lag:<L>` from
   `scenario.cut_start_q`, drawn from `t.us_rule` 1.633|2|4 q), not after a fixed day 150, which the definition_fit equated; under
   SA 6691 that coupling is well founded (one deadline, one waiver), but a US cut already delayed by the waiver carries the allied
   rules with it, and the high then counts the waiver twice (rules later than day 270, never earlier). Stated in the reason.
3. *Direct jurisdiction only.* Confirmed: no "essential components" words anywhere in sec. 6040; (c)(2)(A)(i) establishes
   jurisdiction over the equipment and applicable items themselves; (ii)(II) reads "any applicable item located in a covered facility"
   with no ally-jurisdiction qualifier. The four cb rows' arithmetic matches `reach.py`'s R-direct map (`c + (c-lo)(hi-c)/(hi-lo)`:
   0.94375, 0.5875, 0.5167, 0.3885; low = Q8's central, high = Q8's high). One correction to the reasons: Q8 defines R-direct as direct
   jurisdiction *plus* a servicing licence binding any servicer (Readings A/C; model_handoff.md section 4), while the proposal said
   SA 6691 leaves Readings A/B/C open and then took the R-direct band. The text fixes the route but names no licensee, so Reading B
   survives as a residual; the amended reasons say the band is R-direct's and that Reading B is why the low stays at Q8's central
   rather than above it. Grade C, as Q8's cells; the width is honest.
4. *Limb (A).* Confirmed: (b)(3)(A) requires the ally to have "implemented the controls described in subparagraphs (A) and (B) of
   paragraph (1)"; "or other policies that have the same practical effect" survives only in (b)(1)(A) (countrywide controls);
   (b)(1)(B) requires "license requirements, with a policy of presumption of denial" for exports to and servicing at covered
   facilities. Case-by-case licensing is not a presumption of denial: `ca_layer: mirror` under SA 6691 is right, own as a variant.
5. *Covered facilities.* 772.1 at 2026-01-01 verified: logic non-planar or 16/14 nm; NAND 128 layers; DRAM cell area < 0.0026 um2,
   density > 0.20 Gb/mm2, or > 3000 TSVs per die. The two DRAM criteria the block did not quote matter: CXMT's 19-17 nm DRAM is
   advanced-node on cell area alone (about 0.0017 um2), and they are the bar that puts JHICC's mature DRAM out (RNDA-019 amended to
   say so). Limb (A) wording identical in both texts; SA 6691 names SMIC, Hua Hong, Huawei, CXMT, YMTC and PRC SME makers directly;
   XMC's common control with YMTC (68.19% held by 长控集团, which wholly owns YMTC) verified in the prospectus, which also says neither
   has an actual controller (the claim rests on common ownership, correctly). The Huawei-linked fabs: FR 2024-28267 verified
   (Pengxinxu, SwaySure, Si'En listed as posing "a significant risk of contributing to the efforts of Huawei"; SiCarrier a.k.a. "Huawei
   Starlight Engineering Department"; PXW was listed in 2022 and only gained Footnote 5 here). Shares: B14's ai class is 31+32+10
   plus the Guangdong allocation 3/6/22 (sourcing/B14.csv, a CTS "broad allocation estimate") = 55|79|115, so 6 of 79 (8%) and, with
   PST 17 and JHICC 3, 26 of about 129 (0.33 x 390): the block's figures reproduce. The headline conclusion (no AI-chip or HBM fab
   falls outside SA 6691) holds on the text; the Tongfu "production" caveat is correctly flagged as interpretation.
6. *Covered SME.* 3B993.f.1 as of 2026-01-01 verified: f.1.b is "having all of the following": b.1 (MRF 45 nm or less, K = 0.25) and
   b.2 (dedicated chuck overlay > 1.50 nm and <= 2.40 nm). The block's claim RNDA-018 read as if b.1 alone defined f.1.b; it is SA 6691's
   exclusion of b.2 that makes b.1 decisive (amended). The conclusion stands: every ArF immersion scanner (NA 1.35: 35.7 nm; NA 1.2:
   40.2 nm) is in, no ArF dry (51.9 nm) or KrF (66.7 nm). Resist: "applicable item" defined in the same words (i)(3); (c)(2)(A)(ii)(III)
   prohibits "the export, reexport, or in-country transfer of an applicable item to any covered facility": still in the bill, same
   contested "can be made subject to" route. "In-country transfer" verbatim.
7. *New rows.* All twelve are new rows for a new text, so the range rule's narrowing test does not bite; each was judged on whether
   its ends rest on the text and Q8's cells as stated. The four cb rows and the three timing rows do. `concession.relief_service.SA6691`
   0|0.45|0.85 is accepted but its reason was wrong about Q5's pattern (the House substitute's servicing row keeps its fold low,
   0.3|0.7|0.95; the 0 low holds for S. 4281's servicing row and every goods row): amended. The four `covered_share.SA6691` rows are
   grade-C judgements for the facility variants only; arithmetic checked (139/343 = 0.41; s + (1-s)f = 0.56|0.825|0.955), widths
   honest, confidence low correctly stated; the etch row's covered-SME share s (0.2|0.5|0.7) has no count behind it, as the row says.

**Matrix and reading inconsistencies for the lead (not in the CSVs).**
- The matrix row "Allied rules: applicable items (incl. resist)" says M-NDAA reads `resist_reach: facility` with
  `litho.covered_share.SA6691`, "fleet as variant"; the reading (sections 4 and 6) and the design keep `resist_reach: fleet` as the
  default, on the in-country-transfer words. The reading is the better-supported choice; the matrix cell should follow it.
- The matrix row "Covered facility: tail" calls S. 4281's `litho.covered_share` "near-1"; the row is 0.3|0.8|1.
- `fold.cert_extra_q.SA6691`'s reason cites "Q5-P21", a Q5 proposal id, not an evidence row (the evidence_ids are the Q8 rows, which
  exist). RSC2-001/002/004, cited in the matrix, are block SC2's claims, not yet in evidence.csv.

**Mechanism findings confirmed in code.** `china.py:527/667` multiply the whole group's servicing loss by `covered` under
`service_scope facility`/`facility_named` (the AI subfleet included), so the facility variants understate the AI subfleet's loss under
both texts, as the block says. `reach.on()` (`reach.py:79`) is S4281-only, so `bill_text: SA6691` silently drops to Q5's broad rule
today. `core.derived` already reads `fold.cert_extra_q.<text>` and `concession.relief_service.<text>` where they exist (core.py
340-345): the two rows need no code.

**Systemic.** The block's text work is careful: every quote verbatim, every structural claim reproducible from the captures. The
weaknesses are where a text reading is turned into a number: two reasons misstated their own basis (Q8's R-direct definition; Q5's
concession pattern) and one definition_fit glossed the model's clock (US cut, not day 150). None changes a value. Legal experts will
press on three things the block has rightly left as interpretation: who holds the servicing licence under (c)(2)(A)(ii)(II)
(Readings A/B/C), whether "affiliate" reaches the Huawei-linked Shenzhen fabs, and whether HBM stacking is "production".
