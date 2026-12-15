# Phase 8b, block EV8B: readings

## Section 1.1: the Q8 ingest
- **The claims file's schema.** research/Q8/claims.csv is not in the template's schema (subject/topic, free-text value, provenance
  and verifier status as prose, reading_type). `pipeline/evidence/q8_claims.py` converts it to evidence/phase8b/q8_claims.csv, which
  went through `python -m pipeline.evidence.ingest --collection Q8` (239 rows, 0 errors; 53 new sources archived in raw/sources, 47
  fetched live, one blocked (HTTP 403, DNB) and four eCFR versioner API URLs refused (HTTP 406)). A value that is not a number moves
  into `quantity` ("<quantity> = <value>"); 61 R2 rows with no `quantity` take their `topic`.
- **Reading labels.** Each row's notes open with "reading: plain text|interpretation|contested." (215 / 17 / 7), and the ingest now
  stores the full input row in `legacy_fields` (its docstring always said so; it stored only the template's columns), so
  `reading_type` and Q8's own columns (q8_subject, q8_topic, q8_value, q8_url, q8_provenance, q8_verifier_status) are kept verbatim.
  Earlier ingests are unchanged (the evidence table is append-only).
- **The verifier's grades** are the merged file's (the Japanese statutory points already capped at C; the seven upgrades in). The
  verifier's corrections applied: the URLs of Q8-R1-044 and Q8-R1-045 (cited as 50 USC 4821; the quotes are 4812(a)(1) and
  4813(a)(14)); Q8-R3-045's quote replaced by the verifier's verbatim METI text (the paraphrase kept in the notes). Every
  verification_log row's match and correction is in `verifier_notes`. Status: "verified: corrected/upgraded" -> corrected; other
  "verified" -> accepted; "not re-opened" -> unverified.
- **Re-keyed bill texts.** Claims citing `inputs/bill_*.txt` (the researchers' re-keyed copies, not in the repository) cite the
  published texts they were keyed from (govinfo S. 4281 and H.R. 8170, the House substitute PDF, the Congressional Record for SA 6691),
  so they share the sources already archived; the original citation is in the notes.
- **No source.** Q8-R3-051 cites Reg 2021/821 (the verifier opened Art 2(19) there); Q8-R3-052 (CJEU cases from memory, grade D)
  has a title-only source.
- **The automatic quote check** (build/quote_checks.csv) on the 237 Q8 rows with a quote: 49 exact, 124 normalised, 42 fuzzy, 4
  mismatch (Q8-R2-008, R2-053, R2-068, R3-043: the live pages differ from what the verifier read, or Japanese text not opened), 18 not
  checkable (EUR-Lex served no extractable text; the eCFR API refused; DNB blocked). The verifier's own matches stand; nothing is
  regraded on the automatic check.
- **The raw manifest** regenerated (raw/manifests/sources.csv): besides the 53 new sources it picks up three existing sources
  (S-095c209e45, S-0a0f85812a, S-0b4406bd11) that a retry on 2026-10-22 00:44 gave Wayback copies in the shared raw layer without the
  manifest being updated; six old quote checks (W2-049..054) became checkable as a result. The SMIC backtest Parquet that build_db
  rewrites from this sparse checkout was left as committed.

## Timing rows
The names block CERT maps onto the timing machinery (section 4). All in **quarters** (the model's unit), converted from Q8's months
by months / 3 (research/Q8/timing.csv; model_handoff.md section 3), grade C (judgement on Q8's rows; their A grades are for the
statutory dates only). They go in a new file, params/china_phase8b_q8.csv (block `phase8b_q8`); EV8B sets the values, CERT decides
which scenario reads each one (none is read by the model until CERT wires it).

| param | quarters (low / central / high) | Q8 (months) | measured from | existing counterpart (left as it is: the old variant) |
|---|---|---|---|---|
| `t.us_rule` | 1.633 / 2 / 4 | 4.9 / 6 / 12 | enactment, to the (c)(1) US rule in effect | none as such: scenario.cut_start_q dates the cut in calendar quarters; surge.window_q (0.5 / 2.5 / 3) assumed the 90-day waiver applies, which Q8 finds names only the certification |
| `t.cert` | 1.633 / 1.833 / 2.633 | 4.9 / 5.5 / 7.9 | enactment, to the (c)(2) certification | day 150 plus scenario.waiver_q (0 / 0 / 1 q after day 150) |
| `t.allied_rule` | 0 / 1.3 / 6.3 | 4.9 / 9 / 24 from enactment | **after day 150** (the certification deadline), given a (B) filing: the (c)(3) allied-item rules in effect | scenario.impose_lag_q (0 / 1 / 6 q after the certification deadline) |
| `t.NL_measure` | 1 / 2.333 / 6 | 3 / 7 / 18 | enactment, to a new Dutch measure in force, given NL acts | ally.cert_q (0 / 1 / 4.9 q after the US cut) |
| `t.JP_measure` | 1.333 / 2 / 4 | 4 / 6 / 12 | enactment, to a new Japanese measure in force, given JP acts | ally.cert_q |
| `t.apa_overlay` | 0 / 0 / 0.333 | +0 / +0 / +1 | added to t.us_rule and t.allied_rule where the APA applies (contested: counsel Q6) | none (Q5's legal_ceiling row 1 assumed ECRA 1762 removes APA review) |

- `t.allied_rule` is the lag after day 150, not months from enactment (Q8: 9 months = 3 q, minus day 150 = 1.64 q, is 1.36 q; Q8 and the
  phase prompt round it to 1.3; 24 months = 8 q, minus 1.64 = 6.36, rounded 6.3). It is separate from the certification delay (fold.cert_extra_q).
- fold.cert_extra_q (0 / 1 / 4) and its S. 4281 row stay: Q8 confirms the low and the central (one 90-day waiver = 1 q, certification only);
  their derivations add Q8's claim ids.
- **For block CERT (scenario windows).** Q8's scenario table puts C-B-fast's allied rules at about 9 months from enactment (5-10)
  and C-B-slow's at 12-24: within t.allied_rule that is 0-1.7 quarters after day 150 (the prompt-issuance reading) and 2.4-6.3
  quarters (the no-date reading). t.allied_rule keeps the full span (section 5.2); whether a scenario truncates it is CERT's
  machinery. The 90-day waiver reaches the certification only (Q8-R2-044), so surge.window_q's "150 days plus the 90-day waiver"
  (0.5 / 2.5 / 3) reads the waiver into the US-rule window; it is left as it is (it may stand for the allied window) and noted here.
- **t.cert and t.allied_rule against their counterparts (section 5.3).** Expressed after day 150, t.cert is 0 / 0.2 / 1 quarter
  against scenario.waiver_q's 0 / 0 / 1, and t.allied_rule 0 / 1.3 / 6.3 against scenario.impose_lag_q's 0 / 1 / 6: the widen-only
  unions are Q8's ranges, and the existing centrals (the waiver unused; a placeholder) have no stronger support, so Q8's centrals are
  the modes. The existing rows stay as they are, as the old variant the chain steps through; the t.* rows are what the new machinery
  reads. ally.cert_q (quarters after the US cut at which an aligned ally's controls begin) is not t.NL_measure or t.JP_measure (from
  enactment, given the ally acts): no union is taken; CERT decides what the C-A scenario reads.
- **t.allied_rule's rounding.** Q8's handoff and the prompt state the lag as 0 / 1.3 / 6.3 quarters; months / 3 gives 1.367 / 6.367
  (9 and 24 months less day 150). The stated values are used (section 5.1: as given); the difference is under a week.

## Section 1.2: grades
- Every value EV8B sets is a judgement on Q8's rows (method judgement, function stated_rule or judgement): grade C, though most of the
  claims they cite are A (the statutory dates), because Q8's ranges are its own proposal. No weighting across scenarios enters any
  value. The rows Q8 confirms keep their values and cite Q8's ids; fold.cert_extra_q, a judgement with no evidence row, goes from
  "none" to C; no other grade moves (the ids added to computed rows are A, so their weakest-evidence grade is unchanged).

## Section 5.4: Q5's legal_ceiling.csv
- Q5's legal_ceiling.csv rows are not evidence rows; what reads them is the Q5 handoff's proposals (Q5-P11 and Q5-P37 for row 1,
  Q5-P16 and Q5-P42 for row 3, Q5-P22 for row 4). Q8's verdicts are ingested as rows Q8-LC-01 to -06 (evidence/phase8b/
  q8_legal_ceiling.csv, collection Q8): -01 to -04 supersede the four proposals with the same values and Q8's reading; -05 (row 2)
  and -06 (row 6) supersede nothing, because no evidence row or parameter carries those rows (their content is implemented by
  CERT's scenarios and SVC's grandfathered-fab reach factor), and they are cited there.
- pipeline.validation.census_rule's collections gain Q8, and `apply` repointed the four derivations to Q8's rows (values unchanged:
  adopt_claim on the same numbers; grades C as before). Its record, validation/census/rule_phase8_effects.csv, gains the four rows;
  the rest of the file is left as phase 8 wrote it (a re-run rewrites every row with the current functions, which would overwrite
  phase 8's record), and parameter_rows.csv was left in its committed formatting (the re-run's rewrite changed only the quoting).
- pipeline.evidence.proposals' check now accepts a derivation that reads an adopted proposal through the row that supersedes it.
- Row 1's values stand although its basis is now contested: the non-enforcement high (0.7) rests also on there being no remedy for a
  missed date, and a contested reading never narrows a range. Row 3: the relief values (the review standard) stand; the reach is SVC's.
- Confirmed rows with Q8's ids added: row 4 (fold.cert_extra_q and its S. 4281 row), row 5 (allyfold.reimpose_prob, _lag_q: the
  reimposition follows only an (e)(1) termination or modification, so it cannot catch an ally certified under (A); a structural
  point for CERT's C-A scenario), row 7 (fold.relief_goods.S4281: the exceptions power), rows 10, 17 and 24 (the servicing relief
  rows of SA 6691, the House substitute and H.R. 8170, and the House substitute's concession row). Rows 9, 16 and 23 (the other
  texts' allied rows) are read by no parameter.
- **surge.window_q (the lead's decision on EV8B's question).** The window is the time from passage to the cut that triggers the
  ordering ahead; the waiver covers the certification only, so it is t.us_rule's window: the widen-only union of 0.5 / 2.5 / 3 and
  1.633 / 2 / 4, with Q8's central as the mode: 0.5 / 2 / 4 (the judgement's values, citing the Q8 timing claims).
