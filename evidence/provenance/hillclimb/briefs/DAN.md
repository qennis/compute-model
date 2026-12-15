# Blocks after Dan Kim's reply (2026-10-28 night): RASA and the other measures, executive non-enforcement, the Ascend facts, the
search audit. Research and designs; the lead writes the code.

Quinn (2026-10-28): "the biggest thing is that we need to research and incorporate as a variant RASA and all the other measures he
referred to. be thorough in checking. also note that he seemed to pull some of his answers from existing public sources, not inside
info, which means that you missed something in your previous searching. That can't happen." Also: "be thorough and deep and robust."

## Dan Kim's reply (former TechInsights; an expert's email, weight it as expert judgement, not a primary source)
- Two assumptions any simulation makes: (1) MATCH, RASA "and all of these measures" pass Congress, likely as part of the NDAA, with a
  veto-proof majority; "RASA is a critical part of the compute power equation, particularly if you get into training capacity";
  (2) the President actually enforces the mandates. "I wonder what happens if the executive simply ignores it."
- Ascend 950PR: one die; 950DT: a chiplet with two dies (his reading of the announcement). Dies fairly small, SMIC N+2 (~7nm), yields
  hard as dies grow; "we have yet to see an AI chip made at that node" (his words; check against teardowns).
- Ascend 960: googling says one die; he doubts it; may need chiplets for yield and die size; expected late 2027 or 2028.
- TSMC dies: teardowns he knows of found no SMIC-made 910B/910C samples; recently shipped 910B/C assumed from the stockpile of
  TSMC-fabbed dies; unsure whether TechInsights has identified the 950's foundry; a non-SMIC foundry now would be extraordinary.
- Shipments: estimates "around ~0.7 million" for 2025 and "~0.5 million" for H1 2026; the range is wide for good reason.
- SMIC capacity and yield: don't trust SMIC's figures; third-party estimates are defensible; bound with a yield calculator (die size,
  N+2 yield curve). TechInsights has a proprietary one.
- "One question you didn't ask was about memory capacity." (HBM supply for Ascend.)
Quinn's note: several answers look like public sources, so our earlier searches missed them.

## Read first
docs/hillclimb/briefs/REDERIVE_COMMON.md (tools, the claims and proposals format with verbatim quotes, what you must not do);
docs/history/SOURCING_LEADS.md (what earlier searches found; grep it for your topic); docs/evkit/README.md and RESEARCHER.md (the
fetch tools); the model's rows on your topic (grep params/*.csv and configs/toy.yaml; key names below). The corpus index
(pipeline.corpus.index) searches what is already stored.

## Rules
- Web: WebSearch and WebFetch freely. The evkit unblock tier costs credits: at most 15 unblock fetches per block, only for a primary
  source you cannot reach otherwise. No sign-ins, no credentials, no Wayback submissions, no CNKI.
- Today is 2026-10-28; your training data is older. Establish every bill's status from sources dated as late as you can find (congress.gov
  actions, govinfo text, committee reports, the FY2027 NDAA texts in both chambers and any conference text, news through October 2026).
- Every number or status a proposal uses must be a claim with a verbatim quote from a source you opened (REDERIVE_COMMON format), date,
  URL, grade. Say what you could not find and where you looked.
- Do not edit model code, configs, params or evidence tables. Write only your output files. Small Python only, under `nice -n 10`.
- Output: docs/hillclimb/readings/<BLOCK>.md (findings, the design with the model keys it touches, open questions) and
  docs/hillclimb/rederive/<BLOCK>/claims.csv and proposals.csv (`PYTHONPATH=. .venv/bin/python -m pipeline.evidence.ingest ... --dry-run`
  with 0 errors, as REDERIVE_COMMON says). Final message: a summary under 300 words with the proposals' keys and values.
