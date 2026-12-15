# Audit protocol: re-checking evidence rows against their archived sources

**Purpose.** Estimate how often a row of the evidence table misstates its source, by grade, so that the database's grades and the
model's ranges can be read with a known error rate. The audit is done by someone other than the original extractor and verifier,
working only from this protocol, the sample file and the archived sources.

**Sample.** `validation/audit/sample.csv`, drawn by `python -m pipeline.validation.audit_sample draw`: 15 rows from each stratum
(grades A, B, C, D, and ungraded) among evidence rows that cite a source (seed 20261016; rejected, retracted and superseded rows
excluded; derived-table rows excluded because they are computed, not extracted). Each row gives the claim (`item`, `quantity`,
`value_text`, `unit_text`, `as_of`), the `quote` and its `locator` where the extractor gave one, the `grade_text`, the source
(`source_title`, `source_url`), the archived copy (`archived_copy`, a path under `raw/sources/`; `access_status` says whether the live
page was archived, blocked or unreachable), the research agent's saved excerpt where one exists (`research_excerpt`), and the
result of the automatic quote check (`automatic_quote_check`: exact / normalised / fuzzy / mismatch / not checkable).

## What to check, in order
1. **Source identity.** Open the archived copy (or, if there is none, the URL; or, if that fails too, the saved excerpt). Is it the
   source the row names (title, publisher, date)? If the archived copy is an error page, a cookie wall or the wrong document, say so.
2. **Quote.** If the row has a quote: does it appear in the source, verbatim or with trivial differences (whitespace, quote marks,
   case, a cut marked by an ellipsis)? Use the locator. For a translated quote, check the original-language text (`quote`); judge
   the translation (`quote_en`) only for meaning.
3. **Value.** Does the source support the value, unit and date in `value_text`, `unit_text` and `as_of`, as the row states them?
   Recompute any simple arithmetic the row implies (a sum, a ratio, a unit conversion). For a range, check both ends.
4. **Grade.** Is the grade consistent with the project's scale? A: primary, recent and specific (a filing, a regulation, an
   official dataset, the bill text); B: a credible secondary source (reputable press or analyst citing primary data); C: weak,
   vague, old or an inference; D: an assumption or a judgement with no direct source.

## Verdicts (one per row; write them to `validation/audit/verdicts.csv`, columns as in `verdicts_template.csv`)
- **correct**: the source is right, the quote is there, the value, unit and date are supported, and the grade fits.
- **minor error**: the claim is supported in substance, but something is off that would not change a model range: a wording slip
  in the quote, a wrong page or table number, a rounding difference, a date off by less than a year, a unit label, or a grade one
  step too high.
- **major error**: the source does not support the claim as stated: a wrong number, a misread unit or scale, a value from a
  different entity or year, a quote not in the source, a source that says something else, or a grade two or more steps too high.
- **unverifiable**: no copy of the source can be read (blocked, paywalled, dead, image-only) and the excerpt does not settle it.

In `what_was_checked`, say which copy you read (archived payload, Wayback copy, live URL, excerpt) and which of steps 1-4 applied.
In `finding`, quote the passage you relied on (at most 40 words) and say what differs, if anything. In `corrected_value`, give
the value the source supports when it differs. Do not correct the evidence table; the audit only measures.

## Scoring
`python -m pipeline.validation.audit_sample score` reports, by stratum and overall (unweighted, and weighted by stratum size):
the error rate = (minor + major errors) / verifiable rows, and the major-error rate, each with a Wilson 95% interval. Unverifiable
rows are counted and reported, not treated as errors. The results go to `validation/audit/results.csv` and the status file (`docs/history/REORG_STATUS.md` for the first audit; `PHASE7_STATUS.md`, from `validation/audit_phase7/results.csv`, for phase 7's).

## Independence
The auditor must not consult the original extractor's or verifier's notes beyond what the sample file shows (the `notes` column is
context, not evidence), nor any run log. The first audit (2026-10-16) was done by a fresh agent that had not worked on the project.
