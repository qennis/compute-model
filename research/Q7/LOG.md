# Q7 log

## 2026-10-15

**Setup (21:15 UTC).**
- Read `Q7_PROMPT.md`, `sourcing/B21.md` + `B21_tools.csv`, the `hbm` rows of `ASSUMPTIONS.md` and `params/china_hbm.csv`, the head of `TEXT_DIFF.csv` and `sourcing/B1.md`, and Q3's brief, verifier protocol and shared thread (Q3 is running; it already found CXMT's prospectus silent on HBM and the CXMT Beijing/XMC/SiEn equipment tables redacted).
- Wrote `work/BRIEF.md` (schema with `team`, `step`, `model_group`, `bill_text`, `controlled`, `readiness` fields; grades; tools; ids), `work/team{A,B,C}/ASSIGN.md`, `work/VERIFY.md`. Copied `append_cand.py` from Q3. Shared channel `shared/THREAD.md`, `shared/{A,B,C}_posts.md`.
- Team: nine Sonnet researchers (A1 process/throughput/consumables, A2 tool counts by fab, A3 capacity/headroom/customs; B1 bill reach, B2 current controls + servicing, B3 US content + vendor China exposure; C1 TSV-side substitutes, C2 thinning/bonding substitutes, C3 metrology/test + cross-step readiness), three Opus verifiers (one per team). Team A's verifier role and the synthesis are held by the orchestrator plus an Opus synthesis pass.

**Round 1 researchers (21:20-21:55 UTC).** Nine Sonnet researchers ran in parallel; 273 candidates (A1 29, A2 19, A3 42, B1 34, B2 28, B3 26, C1 28, C2 31, C3 36). Headline leads to verify: Tongfu Nantong HBM EIA table (100 tools incl. 5 TCB bonders; no vendor column, A2); CXMT prospectus says packaging outsourced vs Bloomberg relay of an RMB 17.1bn Shanghai HBM packaging plant (A2); China's tariff schedule has no line isolating TC bonders, TSV etch or device-wafer grinders (A3); TSV etch/dep sit in the bill floors of S4281/SA6691/HR8170, other back-end tools only via the facility layer or the sufficiency test (B1); 3B993 has no back-end entries, CXMT not on the Entity List, Korea not in the SME FDP exclusion list (B2); no public US-content trace for Hanmi/DISCO/SEMES/Hanwha/Besi (B3); no filing names CXMT/XMC as buyer of any domestic back-end tool (C1-C3). B3 reports one navigate() to a suss.com download URL that may have triggered a browser download (not intended; flagged to Quinn). Baidu/DDG CAPTCHAs blocked some searches (not solved).

**Round 1 verification (21:57-22:30 UTC).** Three Opus verifiers re-opened every numeric/legal row. Team A: 91 verdicts (46 accepted, 37 corrected, 7 rejected; Q7-A-001..085). Team B: 97 verdicts (73/15/0 + 9 added; Q7-B-001..097; `reach_matrix_r1.csv`). Team C: 103 verdicts (51/44/8 + 8 added; Q7-C-001..095; `readiness_r1.csv`). Key corrections: Tongfu table is incomplete (etch/PECVD/plating steps lack rows) and its "TC bonders" may be flux-reflow placers; CXMT 30k/55k wafer-start figures are one SemiAnalysis story; ChosunBiz yield parts multiply to 21% not 25%; Korea's 848640 exports are ~85% handling gear (not a bonder proxy); B2's "Korea outside Supp. 4 pulls Korean tools in" overstated; bonders may sit in 3B991.b.3.b; Korea's list effective 1 Sep 2026; Quick's TCB is still sampling (listicle rejected).
- Wrote `research/Q3/shared/FROM_Q7.md` (checkpoint 1) from the verifiers' items.

**Round 2 (22:35-23:55 UTC).** Nine Sonnet researchers on the verifiers' GAPS_r1 assignments: 118 candidates (A1 8, A2 9, A3 14, B1 12, B2 25, B3 9, C1 15, C2 13, C3 13). WebSearch budgets ran out; Naver blocked; Baidu/DDG CAPTCHAs not solved; DART rate-limited a bulk loop (stopped). Verified by the same three Opus verifiers (context kept): Team A 32 verdicts (Q7-A-086..115; 18/11/2 + 1 added), Team B 49 (Q7-B-098..144; 38/6/2 + 3), Team C 41 (Q7-C-096..135; 28/12/1). New load-bearing finds: Tongfu's 2026-06-01 SZSE inquiry reply gives planned equipment by brand country for four packaging projects (JP 42.4%, CN 18.0%, US 11.6%, SG 11.6%, TW 6.2%, KR 4.1%; not HBM-specific); Tongfu Nantong's 5 bonders sit ahead of a reflow oven (not TC-NCF); Hanmi→CXMT 2024 deliveries (SemiAnalysis via Ajunews) vs Hanmi's denial (The Bell), both single stories, kept; CXMT-linked Pudong entity 芯浦天英 (RMB 17.141bn) outside the listed company; Supp. 2 to part 734 narrows "controlled" US content only in the House texts; Korea's Sept 2026 list does not control bonders; ACM Shanghai and Hwatsing Beijing/Guangzhou subsidiaries on the Entity List; Hwatsing thinning backlog 39 + >60 intent, ~72/yr capacity, XMC validating; Piotech first-tool lag 6-24+ months, repeat 3-24; Hwatsing CMP China share 1.05→6.12→12.64% (2018-20). All three verifiers judge desk research saturated; remaining gaps need interviews or paid sources.

## 2026-10-16

**Synthesis (Team A verifier).** Inputs:
- verdicts r1 + r2 of all three teams;
- Team B `reach_matrix.csv`;
- Team C `readiness.csv` and `projection.csv`;
- shared posts, THREAD and GAPS_r2;
- `sourcing/B21*`, `params/china_hbm.csv` and the HBM rows of `ASSUMPTIONS.md`.

Outputs written in `research/Q7/`:
- `claims.csv`: 394 claims from every non-rejected verdict, built by `work/scripts/VA_build_claims.py`. By team and grade:
  - A: A 45, B 7, C 58, D 5;
  - B: A 85, B 7, C 51, D 1;
  - C: A 85, B 13, C 37.
  Cross-team relays of one story (Hanmi-CXMT; the ChosunBiz yield, Q7-A-092 = Q7-C-125) keep their own claim_ids and are flagged as one story in the text files.
- `process_flow.md`: steps and tool types by model group; China-observed (Tongfu, XMC, SJ Semi, CXMT) vs analogue; bottleneck table with evidence for and against.
- `tools_by_fab_step.csv` (31 rows; script `VA_tools.py`): observed Tongfu rows (A), XMC planned (B), SJ Semi purchase mix, Tongfu planned brand-country value split, disputed Hanmi row, customs bounds, and derived national counts per model group with steps.
- `capacity.csv` (27 rows; script `VA_capacity.py`): each wafer-start story once; total DRAM; stacking capacity by site; headroom evidence rows.
- `reach_matrix.csv`: Team B's 152 rows plus a `scope_note` column.
- `domestic_substitutes.csv` (43 rows; script `VA_domestic.py`): Team C readiness joined to its step projection, plus verifier bands `VA_*` and flags. Changes to Team C's +1 yr centrals:
  - lowered or widened: TSV etch 0.6 → 0.4 (no HBM/CXMT qualification on record), deposition 0.6 → 0.5, TSV fill 0.7 → 0.6, thinning 0.5 → 0.3, dicing 0.5 → 0.3, hybrid 0.3 → 0.2, test 0.2 → 0.15;
  - CMP, temp bond, TC bonder, metrology and MR-MUF kept.
- `model_handoff.md`: proposed N_W0 per group (bond 10|30|150, thin 1|5|20, metro 20|90|580, TSV 2|5|15 D, depo 3|8|20 D); vendor/lever shares (bond KR 0.4|0.6|0.85 etc.); new KR/SG levers at covered facilities timed by the ally trigger; hbm.headroom kept 0.15|0.6|1.6 with the caveat that wafer allocation and front-end yield, not back-end tools, look binding; A_rel/alpha/lag rows; donor reach; hbm.pre_cut.US 0.3|0.7|1.0. The model was not edited.
- `interview_questions.md`: 14 questions mapped to model rows.
- `SUMMARY.md`.
- Updated `research/Q3/shared/FROM_Q7.md` (checkpoint 2).

Reference check: every Q7-/Q3- claim_id cited in the output files exists in `claims.csv` or Q3's verdicts (script check, 0 missing).

**Check response (2026-10-16).** I addressed all 23 findings in `work/CHECK.md`; dispositions are in `work/CHECK_RESPONSE.md` (22 fixed, 1 partly).

- **Current-law reach:** no parameter control outside TSV etch/reveal, but FN5 FDP, de minimis, 744.23 and 744.6 are fact-dependent channels. The handoff gets an FN5 sub-case instead of "leave hbm_bond/hbm_thin uncut".
- **Korean imports and Hanmi:** Korean imports are now an upper bound only (40-190, adequacy unknown). The Hanmi delivery is reworded to one unnamed firm, with the dispute and its dates.
- **Generic vs HBM:** the 76% foreign share is restricted to generic, non-HBM Tongfu plans.
- **Removed from evidence:** Ascend prices are dropped as back-end evidence. The Pudong plan and the Reuters "existing" facility are now unlinked.
- **Model rows:** the KR bond share is now 0.1|0.4|0.85, grade D. `hbm_bond.N_W0` is recomputed to 6|25|90. Leakage KR is now 0.45|0.7|0.9. The `growth_q` central of 0.12 vs 0.16 is flagged.
- **Legal readings:** the roster of HBM stacking sites is limited to Tongfu (observed) and XMC (planned). The floor-clause reading (Q7-B-097) is added.
- **Files:** `SUMMARY.md` is rewritten (~1,240 words). `capacity.csv` now has one row per date. `FROM_Q7.md` gets a correction note.

**Close (orchestrator).** Independent Sonnet check (`work/CHECK.md`, 23 findings: 9 high, 12 medium, 2 low; 10 A-grade quotes re-opened and confirmed) → all addressed by the synthesis owner (`work/CHECK_RESPONSE.md`: 22 fixed, 1 partly). Final outputs in `research/Q7/`. The model was not edited. Writes outside `research/Q7/` were limited to `research/Q3/shared/FROM_Q7.md`.
