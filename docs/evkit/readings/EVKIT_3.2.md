# EVKIT 3.2: numbers not in their own quote (evkit prompt section 3, item 2)

R2, 22 October 2026. Worktree branch `worktree-agent-a7300385dd60e38fd`, from main at 5a6fe2c (phase 8b finished; canonical run
p6-8b51de7f305a).

## What was done
1. **Port.** The kit's trial `trials/t1b_value_in_quote_strict.py` is now `python -m pipeline.evkit.value_check`, tested in
   tests/evkit/test_value_check.py. It applies evkit's strict rules: exact numbers, no tolerance, and one declared scale that must fit
   every number. Three things differ from the trial:
   - By default it lists only the evidence in force (rows no later row supersedes).
   - It names the derivations that read each row.
   - The id a correction supersedes no longer counts as a "declared input". Ingest copies that id into depends_on, so under the
     trial's rule any superseding row passed simply by superseding.
2. **Regenerated worklist** (evidence table at 5a6fe2c). 845 rows in force have a quote and a number; 153 of them are `absent`
   (neither in the quote nor declared derived). The kit's snapshot had 131.
   - The difference: 21 rows are new since the snapshot (mostly phase 8b's Q8 rows), and 7 earlier census corrections (`-c1`) were
     listed only because their supersedes id counted as an input.
   - 6 of the 131 kit rows have since been superseded and drop out.
   - Without the in-force filter the table has 159 absent rows.
3. **Ownership.** 6 of the 153 rows read an R1 source: W2-102, W4-021, Q2-3-005, Q6-2-001 and Q7-B-130 (SEC fetch failures) and
   W3-018-c1 (a truncated capture). R1's source set is the kit's two lists plus their regeneration: evkit's completeness check over
   every archived HTML copy, and sec.gov sources with no copy. **147 rows are R2's.**
4. **Tracing.** Every row was traced in the archived copy (raw/sources, or the research agent's saved excerpt in
   raw/legacy/research_excerpts). Nothing was fetched. The work was split into nine groups, each checked with the strict check and
   with both quote checks (the project's and evkit's locator).
5. **Corrections.** 134 superseding rows (claim ids `EVK32-<old id>`, collection EVK32) were ingested from
   evidence/evkit3/evk32_claims.csv.
   - Each row's `notes` opens `Corrects <id>: ...`. `verifier_notes` say which archived file was read.
   - Each row keeps its old source and URL. Each keeps its old cand_id, so the project's quote check still finds the research excerpt.
6. **Census-correction rule.** `python -m pipeline.validation.census_rule apply`, with a `corrections:` decision in
   validation/census/rule_phase8.yaml for each of the 32 corrected rows that reach a derivation the code does not recompute. The rule
   reached 44 derivations, which now read the EVK32 rows.
   - **No value changed.** The parameter-table version is unchanged (9123261098f9) and `census_rule check` holds.
   - Making the rule run took machinery fixes (FIX-048 in docs/reorg/FIX_LOG.md, four commits with tests), listed under "Machinery"
     below.

## Counts
- **147 rows owned:** 134 corrected, 13 left (12 with no usable archived copy, 1 whose source cannot be kept; listed below).
- **Of the 134 corrections**, by their status under the strict check afterwards:
  - **56 are "in quote"**: the quote now holds the number.
  - **78 are "derived"**, with an explicit formula. These are unit conversions (万元 to RMB million, 万片 to thousands, 만장),
    date arithmetic, counts of listed items, number words ("three to six", "a quarter"), midpoints, and codings of a stated "none" or
    "first unit" as 0 or 1.
  - The quote changed in 94 rows; a derivation was added in 81.
- **After the corrections:** 19 absent rows remain in force table-wide: R2's 13 and R1's 6. None of them is an EVK32 row.
- **Quote checks on the 134 new rows** (project check, build/quote_checks.csv):
  - 83 exact, 40 normalised, 3 fuzzy (Q7-A-074 spacing, Q8-R2-052 " ," spacing, Q5-R1-009). evkit's locator reads all three as
    exact.
  - 7 not checkable, because the source has no archived text: W1-172, W1-173, W1-183, Q2-2-041 and three title-only census rows. Their
    numbers are readings of words in their own quote.
  - None is "not a verbatim quote". Q7-B-098's first draft began with the law page's own "[시행 ...]" header, which the check reads as
    a bracketed note; that bracket was dropped before ingest.
  - Q6-2-036-c1's group draft elided some 15,000 characters that hold a negation. Before ingest the lead cut its quote to the one
    unbroken passage on the bill's status, and moved the rest to quote_en.
- **Old rows for comparison:** 91 exact, 20 normalised, 9 fuzzy, 7 mismatch, 7 not checkable.
- **evkit's locator** rejects some new quotes that the project check finds:
  - Two-column or two-page PDF text: W1-169, Q2-1-039, Q7-B-056/123/132.
  - CJK PDF spacing: several Q3-I rows.
  - DART and other viewer frames whose body is only in the excerpt: Q7-A-112, Q7-C-119.
  - An elision whose cut text holds an unrelated negation: Q2-2-010, the same cut as the old quote.

  These are extraction noise in R3's area, not quote errors.

## Corrections that change a grade (no value changed anywhere)
- **Q2-2-012, B -> C.** The source states F = 16.0 nm; the 15.8-16.2 band is the researcher's. No derivation or proposal reads the row.
- **Q8-R2-049, A -> B.** The 31 days run from the announcement date 2023-10-17, which comes from the Q8 brief (B) and is not in this
  source. The cross-check from the FR filing (Q8-V-009) gives 30. The row is read by surge.window_q and t.us_rule, both judgements;
  their database grade does not change.

**No correction moved a central** (by more than 25% or at all): every value, low and high is as before, and the decision script checks
this row by row.

## Not corrected (13), and why
| Row | Grade | Why | What would fix it |
|---|---|---|---|
| W1-140 | C | mdpi.com HTTP 403; nothing archived | capture https://www.mdpi.com/1424-8220/24/9/2756/html |
| W1-181 | A | SPIE: the archived copy is an 83-character Incapsula block page (the 2 nm figure is in the abstract) | capture https://doi.org/10.1117/12.879291 |
| W1-189 | A | IEEE: the archived copy is a 27-character block page (values in Table I) | capture https://ieeexplore.ieee.org/document/5898173 |
| W4-089 | D | xueqiu: the archived copy is a WAF challenge page | capture https://xueqiu.com/1785441490/356837849 |
| Q2-2-021 | C | WikiChip unreachable; a Wayback capture exists but was never copied | copy the Wayback capture of https://en.wikichip.org/wiki/N7 |
| Q2-2-028 | C | ASAP7 PDF HTTP 403; Wayback capture not copied | copy the Wayback capture of the asap.asu.edu PDF |
| Q5-R3-012 to -016 | A | Metaculus 45414, 44880, 41343, 45415, 43119: HTTP 403, no archived copy. The numbers survive only in raw/legacy/research_excerpts/Q5/metaculus_reads_20261015.txt, which the quote check never reads (its name is not a cand_id). Q5-R3-012 and -013 feed adopted proposals Q5-P01/P02 (fold.prob, fold.prob.HSUB) | capture the five question pages (the forecast is dynamic, so a capture gives today's number, not 15 October's), or decide that the transcription file counts as the excerpt |
| Q5-R3-038 | A | the archived federalregister.gov executive-orders index is the generic page; the count of 4 TikTok orders came from the FR API, whose response was not archived | capture the FR API query or the pages of EO 14166, 14258, 14310, 14350 |
| Q7-A-051 | C | the source is the local CTS file L-81b655d020, and its url field holds no URL, so a correction would be registered on a new title source (T-f1cee460a8) instead of keeping L-81b655d020. No ingested row has ever cited an L- source. The number (80, backend yield; Table 21 '[70, 80, 90]', fn 132) is in raw/legacy/documents/CTS_DUV_2026.pdf p.85 | an ingest path for local sources (or the lead's call to accept the title source) |

These are archive gaps: the brief gives them to R1 or the lead. The rows are unchanged.

**Archive gaps under corrected rows.** For these rows the quote rests on the research excerpt only, because the archived page lacks the
body. A re-capture would let evkit see them:
- S-55cae54925 (W4-056, SCMP, 1.5k characters: the article's opening only);
- S-59c977c64d (Q7-A-112, DART viewer frame);
- S-38cf9f8547 (Q7-C-088), S-f06ac6d83e (Q7-C-119), S-65e8e18227 (Q7-B-098, law.go.kr);
- S-198600bb81 and S-715274fb57 (eCFR).

## Machinery (own commits, tests)
- ad85da4: `pipeline.evkit.value_check`, the port.
- 1fde3b1: the census rule carries any collection named EVK*.
- 3ded91b: the census rule repoints a `stated_rule` derivation like a judgement, and a decision on an earlier link of a correction chain
  stays reached.
- 399e748: the census rule is applied again to a derivation it rewrote for an earlier correction when a later correction reaches a row
  it reads. Before this, a derivation once marked kept reading superseded rows (for example west.optics_module.china_share reading
  B10-002-c1).
- 720ffd1: the phase-7 links (`pipeline.derivations.links`, checked by tests/test_evidence.py) follow later corrections of their rows.
  Without it the links check fails on 7 derivations once the EVK32 rows are read.
- The decision for Q5-P11, whose absence had stopped `apply` since phase 8b, is the lead's commit 41077dd, cherry-picked.
- validation/census/rule_phase8_effects.csv: phase 8's 386 rows are kept as they were. Only the 92 rows for the EVK32 corrections are
  added (a full `apply` rewrites every row; EV8B section 5.4).
- The collection prefix EVK* in census_rule.py will conflict trivially with R3's EVK33 entry on main.

## For the lead and Quinn
- **evkit's word parser.** `locate.words()` reads "between seven and eight" as one number (15) and misses "three" in "three to six
  months". The strict check therefore lists ranges written in words as absent, and these rows got a declared derivation instead. A fix
  to the parser belongs to the machinery, not to R2's rows.
- **Q7-B-098.** Its low/high (101, 2026) are the two halves of notice number 2026-101, not a range. They were kept as entered and the
  quote now states them. Quinn may prefer them blanked. Adopted proposal Q7-P02 cites the row.
- **Grade calls the forks made** that Quinn may judge differently:
  - Q5-R1-023 kept A: "shall not take any action to enforce" coded as 1.0.
  - Q8-R2-054 kept A: year arithmetic.
  - Q8-R3-055 could rise to A: the primary statute text is archived.
  - Q2-2-012 lowered to C; the alternative is B with low = high = 16.0.
- **Q5-R3-008 and -009 (Manifold).** The probabilities are only in the archived page's embedded JSON, not its visible text. They are
  declared as derived from those fields. If embedded data does not count as archived, the two rows join the unresolved list.

## Per-row notes (from the nine groups; before -> after for every row)

### Group 1 (W1 rows): notes

16 input rows: 13 corrections written (claims_g1.csv), 3 left unresolved for R1 because the source has no usable archived copy. No value
changes, no grade changes. None of the 16 rows is read by a derivation (the `derivations` column of mine.csv is empty for all of them).
Four are cited by proposals, all `deferred` (none adopted): W1-098 (Q1-P05, svc.scanner.immersion.recal), W1-144, W1-169, W1-189
(Q1-P01, svc.scanner_q1.loop_stop.overlay_mult). No values change, so nothing carries.

| old id | grade | category | before -> after |
|---|---|---|---|
| W1-020 | A | 1 | quote gave the 5-7% transmission drop; now the test-run passage "amounting up to about 4.5% ... amounting to only about 0.5%" (low 0.5, high 4.5 in quote). |
| W1-098 | A | 2 | quote unchanged; derivation: 1 hour = "only an hour". |
| W1-135 | C | 2 | quote unchanged; derivation: once per day = 1 day, once per year = 365 days. |
| W1-136 | A | 2 | quote unchanged; derivation: 1/15 = 0.0667 (rounded 0.067), 1/10 = 0.1. |
| W1-140 | C | R1/unresolved | S-a60d931d0a (https://www.mdpi.com/1424-8220/24/9/2756/html) has no archived copy (HTTP 403, fetch.json only). The 0.67 nm / <1 nm numbers are in the paper's introduction, per the verifier, not in the quote; cannot be re-read. |
| W1-144 | A | 1 | quote extended to the whole sentence: "≤ 1.6 nm single-machine ... and a ≤ 2.5 nm matched-machine ...". |
| W1-148 | C | 1 | quote extended with the lead paragraph's "overlay error milestone of 1 nanometer" (low end) joined to the old sentence (3 -> 1.4 nm). |
| W1-155 | A | 1 | quote extended with "M may be 10 or more and 50 or less" (description). |
| W1-156 | A | 1 | quote extended with the specification table rows SMO ≤ 1.7 nm, MMO ≤ 2.3 nm. |
| W1-169 | A | 2 | quote shortened to the cadence sentence; derivation: "one or two times a week" = 1-2 per week. Project quote check: normalised. evkit's locator does not find it: its PDF extractor interleaves the two columns of this page (the sentence is split across column text at offsets 15085-15464); extractor noise, not a quote problem (for R3/extractor). |
| W1-172 | A | 2 | quote unchanged; derivation: "approximately twice per month" = 2. Quote not re-checkable: S-5ebda5ff09 (https://www.mdpi.com/1424-8220/26/12/3650) has no archived copy (HTTP 403; a Wayback capture exists, 2026-08-04, not copied) -> also for R1. |
| W1-173 | C | 2 | quote unchanged; derivation: "once per day" = 1. Quote not re-checkable: S-ca6097d0b2 (https://research.tue.nl/files/199487046/Cai_Y..pdf) has no archived copy (HTTP 403) -> also for R1. |
| W1-181 | A | R1/unresolved | Value 2 nm is from the abstract ("To achieve the 2 nm overlay"), not in the quote; the archived copy of S-775a887304 (https://doi.org/10.1117/12.879291) is an 83-character Incapsula block page. Fix once archived: extend the quote with that sentence. |
| W1-183 | A | 2 | quote unchanged; derivation: "once or twice per week" = 1-2. Quote not re-checkable: archived copy of S-6ad7d69182 (https://ieeexplore.ieee.org/document/5551449) is a 27-character block page -> also for R1. |
| W1-189 | A | R1/unresolved | Values 1.5-8.2 nm are from Table I (OVres/OVmvar), not in the quote; the archived copy of S-3dd26a3613 (https://ieeexplore.ieee.org/document/5898173) is a 27-character block page (paywalled IEEE; read through an institutional licence). Fix once archived: quote the Table I rows. |
| W1-229 | A | 1 | quote replaced by "优选地，所述边缘真空值为-40kpa至-60kpa，其优选为50kpa。" (Summary; also claim 5), which states the low/high (-60/-40 kPa). The old Background sentence (-74 vs -50 kPa) moved to quote_en as context: joining the two with an ellipsis made evkit reject the quote (the elided text contains a negation, 无法调节). |

Nothing for Quinn.

### R2 group 2 (W2, W3, W4): 16 rows

No row in this group is read by a derivation or appears in evidence/tables/proposals.csv. No value changes and no grade changes.
Claims: claims_g2.csv (15 rows); built by make_g2.py.

| old id | grade | cat | before -> after |
|---|---|---|---|
| W2-079 | B | 2 | Quote says 'nearly 1,4000 units' (a typo); value 1400. Quote unchanged. Added a derivation: 1,4000 read as 1,400, resting on W2-080 ('接近1400台'); depends_on W2-080. |
| W2-118 | C | 2 | Range 1000-1400. The quote has 1000 only; 1400 comes from the Nov 2023 interview, a different source (W2-080). The quote is now the full Q5 sentence, and the derivation declares the high end from W2-080 (depends_on). |
| W2-119 | C | 1 | Quote extended to 'planning to recruit about 300 people in China this year ...'. |
| W3-021 | C | 1 | Same source as W2-119: quote extended to the 300 sentence (two fragments joined with ' ... '). |
| W2-122 | C | 1 | Quote extended to '如今，ASML在中国大陆的员工总人数已达到1,900人。' |
| W2-124 | A | 2 | Quote extended to 'an average five percent productivity increase over 12 months'. Derivation added: 5 = 'five' written as a word. |
| W2-186 | A | 2 | Value 1 is a count of the China offices on the list. Derivation added: 1 of the 8 listed offices is in China. Quote now shows the list context. |
| W3-089 | A | 1 | Quote extended to 'Work experience 0-1 year' (the job box). |
| W4-027 | D | 1 | Quote extended to the counter '40,000 + 60,000 equipment Accumulated sales volume'. |
| W4-051 | C | 1 | Quote extended in one contiguous passage to '...双工件台累计发货 4 台...'. |
| W4-056 | C | 1 | Quote replaced by 'It was within months of a deadline to kick off full-scale production of some 60,000 wafers a month'. Note: the archived copy (1.5k chars) holds only the article's opening and lacks the old quote 'Expansion work halted ...'. The verifier had already flagged it as WebFetch-only. Possibly a truncated capture, so R1 may want to look. |
| W4-058 | C | 2 | Quote extended in one contiguous passage to '2025年营收7.53亿，净利2.47亿'. Derivation added: 753 = 7.53亿 x 1e8 / 1e6. |
| W4-060 | D | 2 | Derivation added: 1 year = 'after only a year'. Quote unchanged. |
| W4-061 | C | 1 | Quote extended to 'declared the import of 16 items of ASML equipment'. |
| W4-068 | C | 2 | Derivation added: 6 (million) = 'over six million microchips'. Quote's final full stop dropped: the archived sentence goes on ('companies, including ...'), and the stop made the match fuzzy. |
| W4-089 | D | R1/unresolved | https://xueqiu.com/1785441490/356837849. The archived payload (raw/sources/S-95734e071d/payload.html) is a WAF challenge page (`{"_waf_...":...}` plus an encoded blob), with no article text and no research excerpt. Neither the 5-7% yield figure nor the old quote can be checked. No correction written. |

Nothing for Quinn to decide.

### R2 group 3 (Q2 rows and three census -c1 rows): notes

18 input rows: 16 corrections written (claims_g3.csv), 2 left for R1 (no archived copy). No value changes. One grade change
(Q2-2-012 B -> C). None of these ids appears in evidence/tables/proposals.csv. Rows read by derivations: B13b_subsystems-007.1-c1
(svc.scanner.stages.drift_q; svc.scanner.stages.node_x), B13b_subsystems-007.2-c1 (svc.scanner.stages.recal), B10-002-c1
(west.optics_module.china_share): for all three only a derivation text is added (values, grade and quote unchanged), so nothing
reaches a parameter.

| old id | grade | cat | before -> after |
|---|---|---|---|
| Q2-1-016 | A | 2 | quote unchanged; derivation added: 7 = 'seven', 8 = 'eight'. **Machinery note:** evkit `locate.words()` reads "between seven and eight" as one compound number (15), so the strict check misses a range written in words. Not fixed here (evkit machinery). |
| Q2-1-018 | C | 2 | derivation: 0.33 = 'about one-third', rounded |
| Q2-1-033 | A | 1 | quote "Overlay (3 sigma) (nm)" (label only) -> year header ... logic row "Overlay (3 sigma) (nm) [A} 3.6 3.0 2.4 2.0 1.6 1.6 1.6" (IRDS 2020 LITH-1) |
| Q2-1-034 | A | 1 | quote (label only) -> year header ... DRAM half pitch row ... DRAM "Overlay (3 sigma) (nm) [A] 3.6 3.5 3.4 2.8 2.2 1.68 1.5" |
| Q2-1-035 | A | 1 | quote (one label) -> Metal LWR, Metal CD control, Gate LER, Gate CD control rows. Range 0.7-2.7 = min/max of those rows over the 2018 and 2020 columns (noted in verifier_notes). |
| Q2-1-039 | A | 1 | quote (a paraphrase of note [B]: "relative to") -> LITH3a CD control row (3.7 in 2010) ... LITH3b row (1.9 in 2016) ... note [B] verbatim ("compared to mean linewidth target"). Project check exact; evkit's locator returns "not found" only because the fragments lie on two PDF pages (pp.16-17) and it locates within one page. |
| Q2-2-008 | D | 2 | derivation: 4.5 = midpoint of 4 and 5 exposures |
| Q2-2-010 | C | 1 | quote extended with "allows even going down to 19 nm" (the low). Project check exact; evkit flags "elision drops a negation": the 1,900 elided characters contain 'not too complex', 'without constraining', 'not simultaneously', none bearing on the numbers (the old quote had the same elision). |
| Q2-2-012 | B -> **C** | 3 | quote made verbatim ('(F=18.0nm)'); derivation: low/high 15.8/16.2 are the researcher's +/-0.2 band around the stated 16.0. **Grade B -> C** by the judgement rule. Alternative for Quinn/lead: keep B with low = high = 16.0 (the source states a point). Not read by any derivation. |
| Q2-2-018 | C | 2 | derivation: 6 = 'six', 8 = 'eight' |
| Q2-2-021 | C | R1/unresolved | https://en.wikichip.org/wiki/N7 : no archived copy (unreachable, ConnectionError; Wayback capture 20250809080913 exists, not copied). High 57 (poly pitch) is not in the quote and cannot be located. No correction written. Already verifier-"corrected" (cite CTS fn 108 / Q2R2-034 instead). |
| Q2-2-024 | C | 2 | derivation: 0.25 = 'roughly a quarter'. verifier_status kept **rejected** (duplicate of Q2R1-006) so the correction does not revive it. |
| Q2-2-027 | D | 1 | quote "用 DUV + 多重曝光" -> "長鑫 買不到 EUV ，用 DUV + 多重曝光 ——同一層電路分 2—4 次 曝光拼出來" (2-4 exposures per layer is in the archived body text). Old verifier status was rejected because the figure could not be located; now located, status set to corrected. Grade left D (anonymous blog post); Quinn may regrade to C. |
| Q2-2-028 | C | R1/unresolved | https://asap.asu.edu/wp-content/uploads/sites/47/2021/11/iccad17_asu_asap7_171115c.pdf : no archived copy (HTTP 403; Wayback capture 20250316123551 exists, not copied). Values 40/24/44 not in quote. Already verifier-rejected. No correction written. |
| Q2-2-041 | C | 2 | derivation: 3 = 'three', 4 = 'four'. Source has no archived copy (https://www.ednasia.com/?p=23565, ReadTimeout): the quote itself is unchecked; listed for R1. |
| B13b_subsystems-007.1-c1 | D | 3 | derivation: judgement (own engineering reasoning), 0/0.01/0.04 per quarter; grade already D. Title-only source. |
| B13b_subsystems-007.2-c1 | D | 3 | derivation: judgement, 0.4/0.7/0.9; grade already D. |
| B10-002-c1 | C | 3 | derivation: inference from Cignal AI's ~60% Chinese-HQ share (and PhotonCap 61.7%); grade already C. Title-only source, no archive. |

For R1: S-7cc0976264 (WikiChip N7), S-3feee1a3f3 (ASAP7 PDF), S-4ee13ad350 (EDN Asia) have no archived copy.

### R2 group 4 (Q3 rows): notes

16 input rows, 16 correction rows written (groups/claims_g4.csv). **No value changes and no grade changes.** Nothing unresolved.
Built by groups/build_g4.py.

**Extra column `cand_id`.** quote_check finds a research excerpt only through `legacy_fields.cand_id`, and ingest copies extra input
columns into legacy_fields. So each correction carries the old row's cand_id. Without it, quotes that exist only in an excerpt
(the archived payload is a block page, a search page or a PDF with no CJK text layer) would come out "not checkable" or "mismatch".
Two rows point at a different excerpt: Q3-I-012 uses I2-002, the excerpt that covers its pages, and Q3-D-051-c1 uses D2-017. Every
quote is exact or normalised in its excerpt or in the archived payload.

Derivations and proposals that read these rows: Q3-D-032 (realloc.consumables.ceiling; 5 proposal mentions), Q3-D-053
(idle.warehoused.share; 6), Q3-I-035 (idle.logic.share; 6), Q3-I-065-c1 (realloc.tools.lag_q), Q3-D-051-c1 (litho.tau_D_rel),
Q3-D-020 (3 proposal mentions) and Q3-D-058 (1). None of these corrections changes a value or a grade, so the census rule has nothing
to recompute.

| old id | grade | cat | before -> after |
|---|---|---|---|
| Q3-D-020 | A | 1 | The quote lacked the 3-year cycle. It now includes '本项目建设周期为 3 年' (p.363). Value 3 in quote. |
| Q3-D-032 | C | 2 | 3-6 is 'three to six months' written in words, and the strict check counts a number word only before a count noun. Derivation declared. The quote is also now one contiguous passage: the old ellipsis dropped 'Without steady supplies', and evkit flagged that as an elided negation. Values unchanged. |
| Q3-D-044 | A | 1 | High 4.5 nm was not in the quote. Added 'it is the first dry system to achieve on-product overlay better than 4.5 nm' (archived page). |
| Q3-D-053 | C | 2 | 1-2 quarters computed from 'negotiated in Q4 of 2024 and completed in Q1 of 2025': low 1 is the difference, high 2 counts both quarters inclusively. |
| Q3-D-055 | C | 2 | 0 is the coding of 集微网's 'none found' (no stalled project officially taken over). The quote exists only as an excerpt (D3-007). |
| Q3-D-058 | C | 1 | The high of 90 days was missing. Added s.10(c) 'ninety (90) days from shipment' (excerpt D3-010). |
| Q3-D-096 | C | 1+2 | Added 'resume production in one month' (value and low 1). High 3 is computed: from 2021-03-30 to 'after June', about 3 months, a lower bound. |
| Q3-I-011 | A | 2 | Values are in thousand wafers/month: 4万片/月 gives 40, and the p.116 stage acceptance of 20000片/月 (2020-03-13) gives low 20. The quote now includes the p.116 passage (excerpt I2-002; the PDF has no CJK text layer). As the earlier verifier noted, low (N1's 2020 stage capacity) and value (the 40k design) mix two quantities: possibly worth a scope look, but this is not a transcription error. |
| Q3-I-012 | A | 2 | 107 counts the numbered rows of 表1.1-6, not tools. The old quote was only the stamp text. The new quote is the excerpt line recording the stamp. Derivation declared. |
| Q3-I-025 | A | 2 | 13.85 = 138,504.36 万元 / 10,000, in RMB 100m. Derivation declared. |
| Q3-I-035 | A | 2 | 0 codes '无重大的暂时闲置的固定资产' (a materiality statement). Derivation declared. Read by idle.logic.share; value unchanged. |
| Q3-I-084 | A | 1 | Low 21.05 is the 2019 clause, which comes just before the old quote. The quote now includes it. |
| Q3-I-085 | C | 1+2 | High 90 is strip '90%以上', which the old quote omitted. Low 0 codes lithography's '预计将有零的突破' (no domestic tools yet). The quote is now the full list (excerpt I1-136). |
| Q3-I-094 | A | 2 | 16 counts the excerpt's permit version histories: 17 listed, minus the SMIC Lingang mask shop, which is not a fab. The old quote was a reformatted line, not verbatim. It is replaced by the excerpt's verbatim CXMT Beijing history line. The archived payload is only the search page. |
| Q3-I-065-c1 | A | 2 | High 24 months = '1-2年' x 12. Derivation declared. |
| Q3-D-051-c1 | A | 1 | Low 175 wph was missing. The quote is now 'This system delivers wafer throughput of 175 wafers per hour ... Several extensions are offered enabling 200 wafers per hour ...' (excerpt D2-017; the payload is an Incapsula block page). |

For the lead:
- **Locator false negative (Q3-D-032).** evkit's `words()` does not count 'three' in 'three to six months'. This is a strict-check
  false negative and does not need a correction.
- **evkit cannot read the CJK PDFs.** evkit's locator returns "not found" on several CJK PDFs that the project check reads as
  normalised (Q3-I-035, Q3-I-084, Q3-I-065-c1 'fuzzy'). The cause is evkit's PDF extraction, not the quotes.

### R2 group 5 (Q6 / Q4 rows): notes

14 rows in, 14 corrections out (claims_g5.csv). Category 1: 12; category 2: 2 (Q6-1-019, Q6-2-037). No value changes, no grade
changes, nothing unresolved. Every number was found in the source's own archived copy (raw/sources/<sid>/payload.html).
Script: g5/build.py (writes claims_g5.csv from prefill_g5.csv).

Cited by: derivations.csv names Q6-1-028 (conv.rent_stock0) and Q4-2-010 (in text); proposals.csv names Q4-2-010, Q4-4-015,
Q6-1-013, Q6-1-019, Q6-1-028, Q6-2-024, Q6-2-037. None changes a value or grade, so the census rule has nothing to recompute
(quote-only and derivation-only corrections).

| old id | grade | cat | before -> after |
|---|---|---|---|
| Q6-1-013 | B | 1 | quote: advisory-opinion sentence only -> key takeaways sentence "could boost China's compute access by at least 60 percent in 2026" + the advisory sentence (contiguous; the endnote's "about 60 percent" is named in the locator, not quoted, since an elided quote dropped a negation for evkit). Value 60 unchanged. |
| Q6-1-017 | C | 1 | quote extended back one sentence: "...to the tune of 20,000 Nvidia GPUs". Value 20000 unchanged. |
| Q6-1-019 | C | 2 | derivation added: 50 = "more than half" coded as its lower bound (percent). Quote unchanged. Grade C kept (mechanical coding of a stated floor). |
| Q6-1-027 | D | 1 | quote extended to the next sentence: "roughly 200 billion yuan (about $30 billion )". Value 30e9, high 70e9 unchanged. |
| Q6-1-028 | C | 1 | quote: latency sentence -> "median estimate of roughly 1,026,000 H100e ... between 600,000 and 1,800,000 H100e" ... latency sentence. Values unchanged. (Read by conv.rent_stock0; no value change.) |
| Q6-2-014 | D | 1 | quote extended to the same article's "a total Nvidia inventory of roughly 700,000 units" (the high was thought to come only from another relay; it is in this article). Values unchanged. |
| Q6-2-020 | C | 1 | quote extended to "foreign suppliers' share is set to fall to 21 percent in 2026 from 34 percent last year". Values 0.21/0.34 unchanged (percent->fraction). |
| Q6-2-024 | C | 1 | quote replaced by "AI data centre projects in China have drawn over $100 billion in state funding since 2021 ..." (the guidance sentence stays in the superseded row Q6-2-024; joining both with an ellipsis drops "did not respond", which evkit rejects). Locator names both. Value 100 unchanged. |
| Q6-2-031 | B | 1 | quote: the 1% takeaway -> the contiguous Key Takeaways span from "less than 4% of Nvidia's compute output this year" to "only about 16% of Nvidia's". Values 4/1/16 unchanged. |
| Q6-2-037 | C | 1+2 | quote extended to "Chinese firms ordered over 2 million H200 chips ..."; derivation declared because 2,000,000 ("2 million", as written) and 400,000 are written at different scales and no one declared scale fits both. Values unchanged. |
| Q4-2-010 | A | 1 | quote: abstract (12,288 only) -> introduction "Our largest AI cluster has over 10,000 GPUs. ... on 12,288 GPUs". Values unchanged. |
| Q4-2-025 | D | 1 | quote extended back: "...a very concrete number attached to it: 20,000." Value unchanged. |
| Q4-2-051 | C | 1 | quote extended: "从招标文件来看，预估采购规模为4175台。" (quote_en added). Value 4175 unchanged. |
| Q4-4-015 | A | 1 | quote: abstract "over 50%" + section 4 "Overall, we achieve over 52% Model FLOPs Utilization (MFU) ...". Values 52 / low 50 unchanged. |

Nothing for Quinn.

Final check output:
```
EVK32-Q6-1-013: value in quote (none); project=exact; evkit=normalised
EVK32-Q6-1-017: value in quote (none); project=normalised; evkit=normalised
EVK32-Q6-1-019: value derived; project=normalised; evkit=normalised
EVK32-Q6-1-027: value in quote (as-written); project=normalised; evkit=normalised
EVK32-Q6-1-028: value in quote (none); project=normalised; evkit=normalised
EVK32-Q6-2-014: value in quote (none); project=normalised; evkit=exact
EVK32-Q6-2-020: value in quote (percent->fraction); project=exact; evkit=normalised
EVK32-Q6-2-024: value in quote (none); project=exact; evkit=exact
EVK32-Q6-2-031: value in quote (none); project=normalised; evkit=normalised
EVK32-Q6-2-037: value derived; project=exact; evkit=exact
EVK32-Q4-2-010: value in quote (none); project=normalised; evkit=exact
EVK32-Q4-2-025: value in quote (none); project=normalised; evkit=exact
EVK32-Q4-2-051: value in quote (none); project=exact; evkit=exact
EVK32-Q4-4-015: value in quote (none); project=normalised; evkit=normalised
```

### R2 group 6 (Q7-A, 13 rows): notes

All 13 rows corrected (claims_g6.csv). No value changes, no grade changes. Category 1: 7; category 2: 5; category 3: 1;
R1/unresolved: 0. Build script: groups/build_g6.py.

Derivation/proposal links (read before ingest): Q7-A-032 is read by derivation hbm.bond.share_jp and cited by adopted proposals
Q7-P09..P12 (Q7-P13 rejected); Q7-A-081 is read by hbm.headroom and cited by Q7-P26; Q7-A-058 is cited by Q7-P06, Q7-P07;
Q7-A-115 by Q7-P03. None of them changes value or grade, so the census rule needs no decision for them.

| old id | grade | cat | before -> after |
|---|---|---|---|
| Q7-A-032 | C | 2 | low 2 not written. Quote unchanged; derivation: 2 = lower bound of 복수 (multiple). |
| Q7-A-041 | C | 2 | Quote had only 42만. Quote now holds 35만 (SemiAnalysis), 42만 and 26.5만 (Hana p.3); derivation declares 만 = x10,000 (265,000 / 350,000 / 420,000). Check finds the values under 'as-written' anyway. evkit: fuzzy (PDF spacing). |
| Q7-A-047 | C | 2 | high 150 not written. Quote extended with 'a hundred set ... in March'; derivation 150 = 50 in use + 100 expected order. |
| Q7-A-048 | C | 2 | 25 and 14 not in quote. Quote adds 'yield of only about 25%'; derivation: 14 = (100-80)/100 x 70%, from TechNews's 80-of-100 failure (Q7-A-050, grade C, depends_on) times the 70% here. |
| Q7-A-051 | C | 1 | Quote (fn 132 only) replaced by Table 21 CXMT backend '[70, 80, 90]' + fn 132, from the research excerpt (the PDF raw/legacy/documents/CTS_DUV_2026.pdf p.85 has the same table). **Ingest problem:** the row's source is the local L-81b655d020; its url field ('local: sourcing/CTS_DUV_2026.pdf ...') holds no URL, so ingest would register a new title source T-f1cee460a8 instead. No ingested row has ever cited an L- source. Lead: decide (ingest anyway on the title source, or drop this row and keep Q7-A-051 listed). Not R1's S-be3e39e356. |
| Q7-A-058 | A | 2 | low 1 not written. Quote unchanged; derivation: 1 = smallest configuration implied by 'Up to 8'. Kept A (logical implication, not a judgement). |
| Q7-A-060 | C | 3 | low 90 not written: the researcher's reading of 'nearly 100'. Declared as a judgement; already C, stays C. |
| Q7-A-074 | A | 1 | Quote extended with the '3.5 to 5 times of the current level' sentence. Project check fuzzy on the payload (spacing around 'HBM*2'), evkit exact. |
| Q7-A-081 | C | 1 | Quote now the continuous passage from 'a jump of 20 percent to 50 percent' to the HBM shortage sentence (an elided version dropped a 'not public' negation by evkit's rule, so the passage is unbroken). |
| Q7-A-099 | C | 2 | high 600 not in quote and both values in kwspm. Quote adds the 600,000 sentence; derivation /1,000. Archived text is the research excerpt only (no payload). |
| Q7-A-102 | A | 2 | value 0 (pages mentioning HBM) is a count, not quotable. Re-counted 2026-10-22 on the archived PDF (372 pages, pypdf): 0 pages for HBM, TSV, 硅通孔, 高带宽存储, 高带宽内存. Derivation declares it; kept A. Quote set to the proceeds table as the archived text has it (row numbers); project check normalised; evkit says 'meaning differs' because its layout extraction splits '开发项\n目' across lines in the table (extractor artefact, R3's area). |
| Q7-A-112 | C | 1 | Quote (the omission sentence, slightly differently worded from the excerpt) replaced by the product table with total 576,685 and the omission sentence, both from the research excerpt. **Archive gap:** raw/sources/S-59c977c64d/payload.html is only the DART viewer frame without the report body, so evkit cannot see it (DART blocked the verifier's re-open too). Worth a re-capture of the report body (DART's viewer loads it from a separate URL) for R1/the lead; grade C stays. |
| Q7-A-115 | C | 1 | low 1000 not in quote. Quote adds 'UPH >1000 is still possible during bonding with a dual head machine.' |

Nothing for Quinn beyond the lead's call on Q7-A-051's source id.

### R2 group 7 (Q8 rows): notes

21 rows in, 21 corrections out (claims_g7.csv, built by make_g7.py). I recomputed every day count from the dates; **all 21 values
are right and unchanged**. There is **one grade change**: Q8-R2-049 goes from A to B. The `derivations` column says which
parameters read each row. All of those parameters are judgements or stated_rule rows (Q8's timing table / 3). None computes
from these numbers, so no census decision is needed for values. The one grade change reaches the derivations that cite Q8-R2-049,
surge.window_q and t.us_rule, through grades.grade_of. Both are judgements, and their grade is probably C already: check when
grades are regenerated. None of the 21 ids appears in evidence/tables/proposals.csv.

Ingest order: none of the depends_on fields names another EVK32 row (they name Q8-V-009, Q8-V-006, Q5-R1-018 and Q8-R3-035,
which are all already in the table). `ingest --dry-run`: 21 valid, 0 errors, 2 unit warnings (text units, as before).

| old id | grade | cat | derivations | before -> after |
|---|---|---|---|---|
| Q8-R1-021 | A | 1 | concession.relief_goods.S4281; fold.relief_goods.S4281; surge.window_q; t.us_rule (and others) | The quote was (c)(1)(A) only. Now it starts at "Not later than 150 days after the date of the enactment ... shall issue regulations that-- (A) ...". 150 is in the quote. |
| Q8-R1-080 | A | 2 | none | The quote was finding (ii) only. Now it covers all of sec. 6040(b)(3)(B), findings (i) to (iii). Derivation: 3 = count of the findings. |
| Q8-R2-048 | A | 2 | surge.window_q; t.us_rule | The old quote's "Sec." form of b and c is not in the archived copy. The header's Dates Text stops after a. The new quote uses the body's DATES a to c (§ form) and the line "Filed 10-7-22; 11:15 am". Derivation: 5 = Oct 12 - Oct 7; low 0 = Oct 7 - Oct 7; high 14 = Oct 21 - Oct 7. |
| Q8-R2-049 | **A -> B** | 2 | surge.window_q; t.us_rule | 31 = 2023-11-17 (effective, quoted) - 2023-10-17 (announcement). The announcement date comes from the Q8 brief (B). It is not in this source, and no evidence row holds it. The grade is capped at B by that input. Cross-checks are in the derivation: from the filing on 2023-10-18 (quoted; Q8-V-009, now in depends_on) it is 30 days; from FR publication it is 23. |
| Q8-R2-050 | A | 2 | surge.window_q; t.us_rule | The quote now runs through the compliance paragraphs (contiguous, so that evkit does not reject an elided "not"). Derivation: 29 = Dec 31 - Dec 2; low 0 = Dec 2 - Dec 2 (2024). |
| Q8-R2-051 | A | 2 | surge.window_q; t.us_rule | The quote adds "Industry and Security Bureau on 09/02/2025". Derivation: 120 = 2025-12-31 - 2025-09-02. |
| Q8-R2-052 | A | 2 | surge.window_q; t.us_rule | Quote unchanged. Derivation: 42 = 2025-11-10 - 2025-09-29. The start date is the Affiliates Rule's effective_on in Q5-R1-018 (A; now in depends_on), not in this source. This source gives the rule's publication, Sep 30, which would give 41. The project's check reads the quote as fuzzy because the archive has " ," spacing; evkit reads it as exact. |
| Q8-R2-053 | B | 2 | cert.rule_q.fast; cert.rule_q.slow; t.allied_rule | **The old quote, from 50 U.S.C. 4817(b)(1), is not in this source**: it was the statute's page. It is replaced by the ANPRM's "on 11/19/2018" and its ECRA paragraph (Pub. L. 115-232). Derivation: 98 = 2018-11-19 - 2018-08-13. The enactment date is a stated input that is not archived. Grade stays B. |
| Q8-R2-054 | A | 2 | none | The quote adds "FOR IMMEDIATE RELEASE \| February 12, 2026". The year counts are a derivation: 4 = 2026 - 2022, 5 = 2026 - 2021, low 3 ≈ end-2022 to Feb 2026 (3.1 years). The archived release is dated **Feb 12** while as_of says 2026-02-11. This does not affect a year count. Grade kept A: mechanical year arithmetic, with the imprecision in the range. The original note called the derivation B, so this is a possible downgrade if the lead prefers. |
| Q8-R2-066 | A | 2 | surge.window_q; t.us_rule | The quote is now the whole DATES block, "This rule is effective January 13. 2025" (the source's typo kept) through May 15, 2025. Derivation: 122 = May 15 - Jan 13. |
| Q8-R2-067 | A | 2 | surge.window_q; t.us_rule | Quote unchanged. Derivation: 775 days / 30.44 = 25.46, rounded to 25.5 months. |
| Q8-R2-068 | A | 2 | none | **The old quote, the public-inspection API's filed_at string, is not in the archived copy.** The PI URL redirected to the published rule. The new quote is "This rule is effective December 31, 2025. ... Filed 8-29-25; 8:45 am". Derivation: 124 = Dec 31 - Aug 29 (2025). |
| Q8-R3-001 | A | 2 | none | Quote unchanged. Derivation: 2 = count of the prongs (i) and (ii). |
| Q8-R3-029 | A | 1 | none | quote_en added (1.50 / 2.40 nm). The Dutch quote writes them with decimal commas, which the strict check misreads. |
| Q8-R3-033 | A | 2 | t.NL_measure | The quote adds the news item date and "vrijdag 6 september bekendgemaakt in de Staatscourant". Derivation: 1 = Sep 7 - Sep 6 (2024). quote_en added. |
| Q8-R3-034 | A | 2 | t.NL_measure | The quote adds the Staatscourant header "15-01-2025 09:00 Ministerie van Buitenlandse Zaken Staatscourant 2025, 1894". Derivation: 76 = 2025-04-01 - 2025-01-15. quote_en added. |
| Q8-R3-035 | A | 2 | t.NL_measure | The quote adds "van 23 juni 2023". Derivation: low 70 = Sep 1 - Jun 23; high 177 = Sep 1 - Mar 8 (2023). The high's start date is from Q8-V-006 (A; depends_on). quote_en added. |
| Q8-R3-048 | B | 2 | ally.cert_q; t.JP_measure | The quote is now the schedule line "今後のスケジュール • 施行 令和7年10月9日（金）". Derivation: 6 months = 2025-10-09 - 2025-04-09. The start date is from the cover (令和7年４月) and the day from the file name 20250409. evkit does not find the cover and the schedule line together, so the cover is cited in the derivation. Grade stays B. |
| Q8-R3-049 | C | 2 | ally.cert_q; t.JP_measure | The quote adds CSIS's "issued ... on May 23, 2023. They take effect on July 23, 2023." Derivation: low 61 = Jul 23 - May 23; high 114 = Jul 23 - Mar 31 (2023). The Mar 31 input is the AMT bulletin relayed by A3, not opened: a stated input that is not archived. Grade stays C. |
| Q8-R3-055 | C | 1 | none | The quote is now the whole sentence of FEFTA Art 10(2), and quote_en gives "within 20 days" (the source writes 二十). **The archived copy, raw/sources/S-781c424fd5/payload.json (e-Gov law data), is the primary statute and contains this text.** The original grade cap at C, "primary could not be opened", may no longer hold. I did not upgrade it. **For Quinn/lead: possible upgrade to A.** The source_title still says "as relayed by adversary A3". |
| Q8-R3-057 | A | 2 | ally.cert_q; t.NL_measure | Neither count is in the blog. Derivation from Q8-R3-035 (70) and Q8-V-006 (177), both A and both in depends_on. The quote is extended to the Kamerbrief sentence the blog cites. |

Unresolved (R1): none. Category counts: 1 = 3 (Q8-R1-021, Q8-R3-029, Q8-R3-055); 2 = 18; 3 = 0; 4 = 0; 5 = 0.

### R2 group 8 (Q5 rows + Q6-2-036-c1): notes

14 input rows: 8 corrections written (claims_g8.csv), 6 not corrected (category 4). No value changes, no grade changes.
Built by groups/make_g8.py. Derivation/proposal reach from evidence/tables/derivations.csv and proposals.csv.

| old id | grade | cat | before -> after | reach |
|---|---|---|---|---|
| Q5-R1-009 | C | 2 | quote unchanged (Ross: "no 'specific licenses being granted for anything'"); value 0 now declared: derivation codes the statement as zero licences granted | proposals Q5-P01/P02/P03/P04/P35 (fold.prob, fold.prob.HSUB, fold.q, fold.q_fast, concession.q), all adopted |
| Q5-R1-014 | C | 1 | quote extended with the NPR lead "The U.S. government will take 15% of the revenue ..." + the old Trump quote; 0.15 in quote (percent->fraction) | proposals Q5-P01/P02/P03/P04/P35 |
| Q5-R1-023 | A | 2 | quote unchanged (EO 14352 Sec. 3(a)); value 1.0 declared as coding "shall not take any action to enforce the Act" as full non-enforcement. Grade kept A: borderline (the "share of statute bite" construct is the researcher's; the reading of the text is mechanical). Quinn may prefer C. | proposals Q5-P03/P04 (fold.q, fold.q_fast) |
| Q5-R3-008 | A | 2 | quote extended with the visible header "... resolved May 2 Resolved NO"; 0.01 declared as derived from the archived page's embedded JSON ("probability":"1.0%", "resolutionProbability":0.010192677504605313); not in the visible text | none |
| Q5-R3-009 | A | 2 | quote unchanged; 0.279 declared as derived from embedded JSON "prob":0.2792281079259996 (meta description "28% chance"); not in the visible text | none |
| Q5-R3-012 | A | R1/unresolved | Metaculus Q45414 (https://www.metaculus.com/questions/45414/...): no archived copy (live fetch blocked, HTTP 403; raw/sources/S-b403a04f58 has only fetch.json). "43.7% CHANCE" survives only in the researcher's transcription raw/legacy/research_excerpts/Q5/metaculus_reads_20261015.txt, which quote_check does not link (its stem is not a cand_id). | proposals Q5-P01/P02 (fold.prob, fold.prob.HSUB) |
| Q5-R3-013 | A | R1/unresolved | Metaculus Q44880: same (S-400b1cc163, 403, no copy); "9.9% CHANCE" only in the same transcription | proposals Q5-P01/P02 |
| Q5-R3-014 | A | R1/unresolved | Metaculus Q41343: same (S-c07c617d10, 403); "RESOLVED No" only in the transcription | none |
| Q5-R3-015 | A | R1/unresolved | Metaculus Q45415: same (S-af8a65b67e, 403); "30% CHANCE" only in the transcription | none |
| Q5-R3-016 | A | R1/unresolved | Metaculus Q43119: same (S-c7025f878e, 403); "13% CHANCE" only in the transcription | none |
| Q5-R3-033 | A | 2 | quote replaced by the 12 sponsor/cosponsor entries of the BILLSTATUS XML (+ the referral action); derivation 12 = 1 sponsor + 11 cosponsors, low 11 = cosponsors | none |
| Q5-R3-038 | A | R1/unresolved | the archived copy of https://www.federalregister.gov/presidential-documents/executive-orders (S-b84581ccc3) is the generic Executive Orders index page; it contains no TikTok order and not even the quoted title "Further Extending the TikTok Enforcement Delay". The count 4 came from the FR API (documents.json, term TikTok), never archived. Needs the API response (or the four EO pages: EO 14166, 14258, 14310, 14350) archived. | none |
| Q5-R3-042 | A | 1 | quote extended with the visible header "seraphim 1 Ṁ100 Ṁ116 2028 50% chance" + the resolution criterion; 0.5 in quote (percent->fraction) | none |
| Q6-2-036-c1 | C | 3 | quote unchanged; value 0 (revocations enacted) declared as an inference from the bill's pending status. Grade stays C. Note: evkit's locator rejects this (unchanged) quote with "elision drops a negation" (the ~15k characters elided between fragments contain a negation somewhere); the fragments themselves are verbatim and the meaning is not changed. | derivation nonfab.licensed.fill_prob (via proposal Q6-P10, widen_only_union) |

#### For the lead / Quinn
- Two Manifold rows (Q5-R3-008, -009) are fixed as derived from the archived page's embedded JSON, which the quote checks cannot
  see; if the project would rather treat embedded data as not archived text, they become category 4 too.
- Q5-R1-023 keeps grade A with a coding derivation (borderline between category 2 and 3).
- The five Metaculus rows rest only on a researcher transcription; two of them (Q5-R3-012, -013) feed adopted proposals for fold.prob.

### R2 group 9 (Q7-B / Q7-C): notes

19 rows in, 19 corrections out (claims_g9.csv). No value changes, no grade changes, no R1/unresolved rows. One unit-text
correction (Q7-B-133). Derivation/proposal links: the counts below are `grep -c` hits of the id in evidence/tables/derivations.csv /
proposals.csv (none of these rows is in mine.csv's `derivations` column). Since no value or grade changes, none of them needs a census
decision.

| old id | grade | cat | before -> after | der / prop |
|---|---|---|---|---|
| Q7-B-043 | A | 2 | value 0 = coding of "there is no de minimis level"; derivation added; quote unchanged | 0 / 1 |
| Q7-B-056 | B | 1 | quote: +"半導体製造装置 23 品目を貨物等省令に追加する改正案を公表し" (p.1) ahead of the 160-country Q2 answer; 23 also = 3+11+1+4+3+1 on p.2 | 0 / 0 |
| Q7-B-092 | A | 1 | quote: +"(ii) A memory density greater than 0.20 gigabits per square millimeter" (772.1 (3)(ii), research excerpt) | 0 / 1 |
| Q7-B-098 | A | 1 | quote: +header "[산업통상부고시 제2026-101호, 2026. 8. 31., 일부개정]". **Flag:** low/high = 101 / 2026 are the two halves of the notice number 2026-101, not a numeric range; kept as entered (not an error that moves anything) but Quinn may prefer them blanked | 0 / 2 |
| Q7-B-123 | A | 1 | quote: +"The number of employees in terms of financial reporting was 1,964 full-time equivalents at December 31, 2025." | 0 / 1 |
| Q7-B-124 | A | 2 | value 0 = term count (出口管制 0, 实体清单 0, HBM 0, 高带宽 0) over the archived full text; recounted, confirmed; derivation added | 0 / 0 |
| Q7-B-131 | A | 2 | value 0 = term count (出口管制 0, 实体清单 0, 制裁 0; HBM 0, 高带宽存储 1 = the quote); recounted; derivation added | 0 / 0 |
| Q7-B-132 | A | 2 | value 0 = term count (HBM, 先进封装, TSV, 硅通孔, 出口管制, 实体清单, 制裁 all 0; 高带宽 2, not HBM); recounted; derivation added | 0 / 0 |
| Q7-B-133 | A | 5 (unit) + 1 | **unit corrected**: "RMB billion" -> "RMB 100 million (亿元)": the filing says 108.00 亿元 = RMB 10.8bn, so 108 "RMB billion" was 10x too large in its unit text (value 108 kept as written); quote: +"项目总投资金额 108.00 亿元 建设周期 37 个月" | 0 / 0 |
| Q7-C-022 | A | 2 | value 1 = 首台 (first unit); derivation added | 4 / 5 |
| Q7-C-032 | A | 2 | 30.13 = 3,012.83 万元 x 10^4 / 10^6 = 30.1283, rounded; derivation added; quote: +table unit header "本期发生额 上期发生额 （万元） （万元）" | 0 / 0 |
| Q7-C-039 | A | 2 | 2 = 两年 (Chinese numeral; stated); 5 = 2026 (H1 2026 report: "顺利通过多家客户工艺验证并全面量产") - 2021 ("自2021 年起"); quote: +the full-volume sentence; derivation added | 0 / 0 |
| Q7-C-060 | C | 2 | value 1 = 首台 (first unit); derivation added | 0 / 0 |
| Q7-C-076 | C | 1 | quote: +"三期工厂最受行业关注的突破，是国产设备的采购占比首次超过50%。" (the value 50 = Fab 3 lower bound) | 0 / 0 |
| Q7-C-077 | C | 2 | 45 = midpoint of 40-50%; derivation added | 2 / 2 |
| Q7-C-088 | C | 2 | quote: +"本轮5亿元融资的用途..." ; 500 = 5亿元 x 100 (RMB million); derivation added. Rests on the research excerpt: the archived payload is an empty script shell (3 chars of text) | 0 / 0 |
| Q7-C-097 | A | 2 | 121.002 = 12,100.20 万元 (2025 column) x 10^4 / 10^6; quote: +unit and column header of the revenue table; derivation added | 0 / 1 |
| Q7-C-119 | A | 1 | quote: +"目前在海外最先进逻辑客户已经累计交付约 800个反应台" (Q3 answer). Rests on the research excerpt: the archived payload is the eastmoney page frame without the notice body | 5 / 5 |
| Q7-C-125 | C | 1 + 2 | quote: +25% headline sentence; low 21 = 30% x 70% (both stated) declared; derivation added | 0 / 1 |

#### For the lead / R1
- Archived payloads without the article text (quotes rest on raw/legacy/research_excerpts): S-38cf9f8547 (Toutiao, Q7-C-088: 3 chars),
  S-f06ac6d83e (eastmoney AMEC IR record, Q7-C-119: page frame only), S-7c1ce924bf (HK01, Q7-C-077: body missing from payload but the
  quote is exact there, so fine), S-65e8e18227 (law.go.kr: body tab only; the reason text is in the excerpt), S-198600bb81 and
  S-715274fb57 (eCFR XML not archived as text; excerpt only). Candidates for a re-capture.
- evkit's strict locator does not find several quotes the project check finds (normalised): Q7-B-056 (fragments on two PDF pages;
  each alone is fuzzy, CJK spacing), Q7-B-123 (Besi AR, 1 MB PDF: evkit finds no fragment, the old quote neither), Q7-B-132 and
  Q7-B-133 (CJK spacing in the PDF; the old quotes fail the same way), Q7-C-032 (the unit header line; the data row alone is
  normalised). Q7-C-022 and Q7-C-097 are evkit-fuzzy (CJK letter-spaced PDF text). Extraction noise, not quote errors; R3's area.

#### Final check output
```
EVK32-Q7-B-043: value derived; project[B2-009.txt]=exact
EVK32-Q7-B-056: value in quote (none); project[payload.pdf]=exact; evkit=not found
EVK32-Q7-B-092: value in quote (none); project[VB-004.txt]=exact
EVK32-Q7-B-098: value in quote (none); project[B1-101.txt]=exact (payload.html mismatch); evkit=not found
EVK32-Q7-B-123: value in quote (none); project[payload.pdf]=normalised; evkit=not found
EVK32-Q7-B-124: value derived; project=exact; evkit=exact
EVK32-Q7-B-131: value derived; project=exact; evkit=exact
EVK32-Q7-B-132: value derived; project=normalised/exact; evkit=not found
EVK32-Q7-B-133: value in quote (none); project=normalised; evkit=meaning differs (CJK table label)
EVK32-Q7-C-022: value derived; project=normalised; evkit=fuzzy
EVK32-Q7-C-032: value derived; project[payload.pdf]=normalised; evkit=not found
EVK32-Q7-C-039: value derived; project[payload.pdf]=normalised; evkit=normalised
EVK32-Q7-C-060: value derived; project=exact; evkit=exact
EVK32-Q7-C-076: value in quote (none); project=exact; evkit=exact
EVK32-Q7-C-077: value derived; project=exact; evkit=exact
EVK32-Q7-C-088: value in quote (none) [via quote_en "RMB 500m"; derivation also declared]; project[C2-004.txt]=exact; evkit=no text
EVK32-Q7-C-097: value derived; project=normalised; evkit=fuzzy
EVK32-Q7-C-119: value in quote (none); project[C1-114.txt]=exact; evkit=not found (payload frame)
EVK32-Q7-C-125: value derived; project=exact; evkit=exact
```

(Q7-A-051 in group 6 and Q6-2-036-c1's quote in group 8 were changed by the lead before ingest, as described above.)

## The lead's decisions on R2's questions (2026-10-22; Quinn: "do whatever evidence and logic supports")
- **Q7-B-098:** 101 and 2026 are the halves of notice number 2026-101, not a range: low and high blanked by the superseding row
  EVK32L-Q7-B-098 (no derivation reads the row; the adopted proposal Q7-P02 cites it for the notice, not for a number).
- **Q5-R3-008 and -009 (Manifold):** a number in the archived page's embedded data is in the archived, hashed bytes, so it is archived
  evidence; the corrections stand. The quote check reads visible text only, so the rows say where in the bytes the number is.
- **Grade calls:** R2's stand (Q5-R1-023 and Q8-R2-054 at A, Q8-R3-055 not raised, Q2-2-012 at C): none moves a parameter's grade.
