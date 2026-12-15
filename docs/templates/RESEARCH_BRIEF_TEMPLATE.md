# Research brief: <QN>, <one-line question>

*Template for every future research brief (CONVENTIONS.md, rule 1). Copy it to `research/<QN>_PROMPT.md` and fill in the angle
brackets. Delete nothing in the "Rules" and "Deliverables" sections: they are binding.*

## Question
<The question in one or two sentences, and why the model needs it: the parameters or structures it should inform, by name
(e.g. `svc.scanner_q1.*.drift_q`, `allyfold.NL.solo_prob_fold`). Say what result would change a model range, and what would not.>

**Priority from the value-of-information ranking.** <Paste the rows of `validation/results/worth_learning.csv` (and of
`docs/gap_list.csv`) this brief targets, with their value of information for the analysis plan's decisions and their grade, so the
effort follows what is worth learning.>

## Scope
- In: <topics, entities, years, languages (search in Chinese and Japanese where relevant)>
- Out: <what not to research, and why>
- Local sources first: `evidence/` (query the database: `duckdb evidence/match.duckdb`, table `evidence_full`), `raw/`, `trade_data/out/`,
  earlier `research/` folders. Do not re-collect a claim the evidence table already holds; cite its id in `depends_on` instead.

## Process
1. **Researchers** collect candidate claims (rounds as needed). Each claim is one quantity from one source.
2. **A verifier** who did not collect them re-opens every source and marks each claim accepted / corrected / rejected, with notes.
3. **A checker** who did neither reads the deliverables, traces numbers to claims and re-opens a sample of high-weight sources.

## Rules (binding; CONVENTIONS.md)
- **Every claim goes into the evidence table through the ingest script**, with its source archived:
  `python -m pipeline.evidence.ingest research/<QN>/claims.csv --collection <QN> --extractor "<QN> researchers" --verifier "<QN> verifier"`.
  Findings that exist only in markdown do not count and will not be used by the model.
- **Claims file schema:** exactly the columns of `docs/templates/claims_template.csv` (example rows inside). One row per claim.
  Numbers in `value`/`low`/`high` (text goes in `notes`); the unit in `unit` (it is checked against the project's pint registry);
  the verbatim quote in `quote` (original language) with `quote_en` for a translation; `page_or_figure` as precise as possible.
- **Grades:** A primary, recent and specific (filings, regulations, official data, bill text); B credible secondary citing primary data;
  C weak, vague, old or inferred; D an assumption or judgement (say what it rests on in `depends_on` and `derivation`).
- **Every A or B claim with a URL needs a verbatim quote.** The ingest script refuses it otherwise, and re-checks the quote against the
  archived copy automatically.
- **Provenance:** official / independent / third-party commercial / unclear or leaked.
- **Corrections append, never edit:** a corrected claim is a new row with `supersedes` naming the old id.
- **Never edit** `params/`, `configs/`, `model/`, `evidence/tables/` by hand, or anything outside `research/<QN>/`, except through the ingest script.
- **Secrets:** API keys live in `.env` (gitignored). Read them from the environment; never print, log, commit or write them anywhere.
- **No prior.** Record evidence that cuts against the brief's expectation with the same care as evidence for it.

## Deliverables (in `research/<QN>/`)
1. `claims.csv` in the template schema, ingested (the ingest log pasted into `LOG.md`).
2. `SUMMARY.md` (under 1,500 words): what was found, with claim ids for every number.
3. `derivation_proposals.csv`: for each parameter the brief informs, a proposed derivation, **not** an edit:
   `param_id, method (transformation / bounding / pooling / elicitation / judgement), function (pipeline.derivations.methods), evidence_ids, args (JSON), reason`.
   The modelling session adopts it by editing `evidence/tables/derivations.csv` (CONVENTIONS.md, rule 2), logs a deviation if the analysis
   plan is affected, and regenerates the parameter files.
4. Any derived table with the script that builds it from the claims (no hand-built tables).
5. `interview_questions.md` for what documents cannot settle (these feed the elicitation package, `docs/elicitation/`).
6. `LOG.md`: sources opened, dead ends, the checker's findings and their dispositions.
