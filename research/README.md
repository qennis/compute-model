# research/

The phase 1-8b research behind the evidence (2026-10): one folder per research block (`Q1` drift, `Q2` yield curves, `Q3`, `Q4`
fleet and retirement (`Q4/Q6`), `Q5` legal ceiling and timing, `Q7` tools by fab step, `Q8` servicing reach, `DUVi`), each with
its prompt (`Q*_PROMPT.md`), `SUMMARY.md`, `model_handoff.md` (the parameter proposals), `claims.csv` and working files.

**Read-only legacy evidence.** Its claims were migrated into `evidence/tables/evidence.csv` (each row keeps its source row verbatim;
`tests/test_evidence.py` checks it); derivations and code cite the handoffs and data files here (`pipeline.evidence.proposals`,
`pipeline.evidence.research_lists`). New research goes through `pipeline.evidence.ingest`, not here.
