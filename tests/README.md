# tests/

The test suite (pytest; `make test`, or as part of `make check`: `-n auto --dist loadgroup`, about 12 minutes on ten cores).
Model tests, property tests (hypothesis), pipeline and report checks, and regression snapshots (`snapshots/`: the reference run's
file hashes, small arrays, the 40-draw replicate headline). `evkit/`: the evidence kit's tests.

Some tests read committed run folders (`runs/README.md` lists which); the ones that need gitignored per-draw outputs
(`runs/*/outputs/`) skip where those are absent. `MATCH_BATCH_SWEEP=1` runs the batch engine's full sweep (an hour or more);
`EVKIT_BROWSER=1` the Playwright tier. A test that changes a pinned value states why in its docstring (`CONVENTIONS.md`).
