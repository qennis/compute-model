# archive/

Nothing in the reorganisation was deleted. This folder holds what was moved out of the way or recovered:

- `PATH_MAPPING.csv`: every file the reorganisation moved, copied, superseded or recovered, old path to new, with the commit and
  the reason. No tracked file was renamed or deleted (`git diff --name-status -M dbec2a2 HEAD` lists none); the moves are of
  gitignored files (the raw trade responses, the API key files, whose values are now in `.env`).
- `recovered_scratchpad/` (agents' scratchpad files recovered from session transcripts) is not part of the release.

## Cleanup of 2026-11-16 (D-HC-71, deviation D296)

`PATH_MAPPING.csv` gains a row for every path the cleanup moved or removed (commit column `pre-cleanup-20261116`, the tag of the
last commit before it): `moved` (in the repository: `docs/writeup/...` and `docs/hillclimb/...` records to `evidence/provenance/...`,
pre-registrations to `analysis_plan/prereg/`, `docs/hillclimb/DECISIONS.md` to `analysis_plan/decisions.yaml`), `moved to owner
notes (outside repo)` (drafts, notes, briefs, article figures: `[internal notes (not shipped)]/...` on the owner's machine) and `deleted
(superseded; in git history)` (152 runs, write-up v2, superseded run outputs). Unlike the reorganisation, this cleanup deleted
tracked files: `git show pre-cleanup-20261116:<path>` brings any of them back.
