# Campaign brief: allies (leakage, certification) (c6-allies)

Parameters chosen by `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` on the value of information of the current canonical run (p6-6fa8548e7d22, hill-climb round 1).

### `ally.leakage.decay_q`
- current: 0.5 | 2 | 20 quarters
- grade C, method bounding; value of information 0.056 (measure: own); copula group ally (up)
- definition: Phase 4. Time constant with which that leakage runs off. B17: under a grandfather window it was gone in 1.3 quarters (B); under case-by-case licensing it did not run off in eight quarters (A), hence the high end.
- current derivation: B17-034 puts the quarters for leakage to run off at 1|4|12: under a ban with a grandfather window it was gone in 1.3 quarters (3.3 from the announcement); under licensing it did not run off in 8. The range, 0.5-20, covers these; the central, 2, is below the row's 4 (phase-7 review, 2026-10-16).
- evidence rows now: B17-034
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `ally.leakage.JP`
- current: 0.2 | 0.6 | 1.0 share
- grade C, method bounding; value of information 0.026 (measure: own); copula group ally (up)
- definition: Phase 4. As ally.leakage.NL, for Japan. B17, grade C: listed items cannot be separated in customs data; Japan-origin tools ran 1.5 times their pre-control level in the two years after Japan's 2023 controls (0.2/0.9/1.0 under those controls). Central lowered to 0.6 for a mirror with a policy of denial (own reasoning).
- current derivation: B17-032 puts the share of Japan's 2023 tool controls that still reached China at 0.2|0.9|1.0 (Japan-origin tools ran 1.5 times their pre-control level), and B17-033 servicing leakage at 0.9|1.0|1.0 (Japan has no servicing rule). The range covers both; the row's note lowers the central to 0.6, by its own reasoning, for a mirror with a policy of denial (phase-7 review, 2026-10-16).
- evidence rows now: B17-032;B17-033
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `ally.leakage.NL`
- current: 0.1 | 0.45 | 0.9 share
- grade C, method judgement; value of information 0.025 (measure: own); copula group ally (up)
- definition: Phase 4. Aligned = an exact mirror of the US rules (A0c.2). Share of the Dutch lever's cut, goods and servicing, still reaching China at the start: grandfathered contracts, licences approved case by case, servicing under existing agreements. B17: it depends on the form of control. A ban with a grandfather window (NXT:2050i/2100i) let through about 0.45 of a year's flow in the first 1.3 quarters, then nothing (B; 0.2-0.75 C); case-by-case licensing (NXT:1980i) 0.88-0.9 with no run-off (A); servicing 1.0, no refusal known (B). A mirror carries a policy of denial, nearer the first. Draws jointly with certification timing (stochastic.common.ally).
- current derivation: Explicit judgement by Phase 4. Informed by evidence rows B17-026. Cited without a row-level link: B17.
- evidence rows now: B17-026
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `ally.leakage.KR`
- current: 0.45 | 0.7 | 0.9 share
- grade D, method transformation; value of information 0.017 (measure: own); copula group ally (up)
- definition: Phase 7 (Q7-P25; research/Q7/model_handoff.md section 3). model.hbm_kr_sg: as ally.leakage.NL, for the Korean lever on the HBM bonders; the Singaporean lever reads it too (the handoff proposes no SG row, and its reason for this one, that enforcing the EAR extraterritorially against non-US firms has no precedent in B17, holds for Singapore). Read only in the scenarios marked hbm_kr_sg (phase6.allied.M and those based on it). Drawn with the ally group (stochastic.common.ally).
- current derivation: Adopted from the Q7 handoff (Q7-P25, research/Q7/model_handoff.md, section 3 (a KR/SG lever at covered facilities); Quinn's decision 10): between B17's reference points, 0.45 (the run-off under a ban, B17-027) and 0.88-0.9 (case-by-case licensing, B17-029/030); the central sits between them because enforcing the EAR extraterritorially against non-US firms has no precedent in B17 (the handoff's correction of an earlier 0.4 central, below both); grade D. Read for the SG lever too (no SG row proposed). Values in the phase-6 canonical run: none (a new row).
- evidence rows now: Q7-P25
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)
