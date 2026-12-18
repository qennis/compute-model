# The ChinaTalk compute model (working name MATCH): checks and the one-command reproduction of the article's numbers and figures.
# Needs uv (https://docs.astral.sh/uv/); everything else comes from uv.lock.
# The model's environment is pinned to the one the canonical runs were made with (pyproject.toml), in .venv-uv.
export UV_PROJECT_ENVIRONMENT ?= .venv-uv
UV := uv run --frozen
PY := $(UV) python
# greedy scheduler: the ILP scheduler's bundled CBC solver is an x86 binary that does not run on Apple silicon
# CORES: the cores the pipeline may use (every job uses the cores it declares; workflow/Snakefile, "threads and memory").
# MEM_MB: its memory budget in MB (Snakemake resource mem_mb): jobs whose estimates add up to more do not run at once, and the model's
# pools are cut to fit it. 12000 leaves ~4 GB of a 16 GB Mac to the system and open apps; `make reproduce CORES=4 MEM_MB=10000`
# on a busy machine.
CORES ?= all
MEM_MB ?= 12000
SNAKE := $(UV) snakemake -s workflow/Snakefile --scheduler greedy --rerun-triggers mtime --resources mem_mb=$(MEM_MB) --cores $(CORES)

.PHONY: help setup grid-csv check release-check lint types secrets raw params plan forecasts test replicate reproduce pipeline replication report db retal backup restore warcprox warcprox-install

help:           ## list the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | sed 's/:.*## /\t/'

setup:          ## create the environment from the lockfile and unpack grid/GRID.csv
	uv sync --frozen
	$(MAKE) grid-csv

grid-csv:       ## grid/GRID.csv from grid/GRID.csv.gz (shipped compressed: GitHub's 100 MB per-file limit)
	@test -f grid/GRID.csv || { gunzip -c grid/GRID.csv.gz > grid/GRID.csv.tmp && mv grid/GRID.csv.tmp grid/GRID.csv && echo "grid/GRID.csv unpacked"; }

check:          ## every check, in parallel (pipeline.checks): lint, types, secrets, raw, params, plan, forecasts, tests on every core
	$(PY) -m pipeline.checks

release-check:  ## make check with the internal-content check required (MATCH_RELEASE=1): fails where the private files are not configured
	MATCH_RELEASE=1 $(PY) -m pipeline.checks

lint:           ## ruff on the model, the pipeline, the tests and the restructure packages (library, draws, grid)
	$(UV) ruff check model pipeline tests library draws grid

types:          ## mypy on the model and the pipeline
	$(UV) mypy model pipeline library draws grid

secrets:        ## no API key in the working tree or in any object of the git history (about a minute)
	$(PY) -m pipeline.audit.secret_scan --history

raw:            ## the raw layer against its manifests (payloads that are present)
	$(PY) -m pipeline.raw.verify

params:         ## the params files regenerate from their derivations, byte for byte
	$(PY) -m pipeline.derivations.generate --check

plan:           ## the analysis plan matches its frozen hash
	$(PY) -m pipeline.plan check

forecasts:      ## the registered forecasts are frozen and reproduce from the model
	$(PY) -m pipeline.validation.forecasts --check

test:           ## the test suite, on every core (pytest-xdist; the modules that build files run in one worker)
	$(PY) -m pytest -q -n auto --dist loadgroup

replicate:      ## the small replication run alone (about 15 seconds)
	$(PY) -m pipeline.runs.replicate --check

reproduce: grid-csv ## the article from this tree: the grid and its export, the figure lanes' runs, every figure and number, compared with outputs/ (about 45 min, JOBS=3)
	JOBS=$(or $(JOBS),3) bash tools/reproduce.sh

pipeline:       ## the pre-release Snakemake pipeline (canonical single-model runs, backtests, report); needs the run folders the release does not ship
	$(SNAKE)

replication:    ## the reduced-draw replication of the canonical run on this platform, compared and registered (phase 7, E.1 and E.2)
	$(SNAKE) register_replication

db:             ## the evidence database (evidence/match.duckdb) and what it needs
	$(SNAKE) evidence/match.duckdb

report:         ## the report (docs/report/report.html) and what it needs
	$(SNAKE) docs/report/report.html

retal:          ## the retaliation build's dollar step, v1 and v2 side by side, both methods, 1,000 draws (validation/results/retal/v1, v2; D323)
	$(SNAKE) -- validation/results/retal/v1/MANIFEST.csv validation/results/retal/v2/MANIFEST.csv \
	  validation/results/retal/variance/v1/variance_share.csv validation/results/retal/variance/v2/variance_share.csv

backup:         ## the raw payloads (raw/sources, raw/trade) bundled, checked against their manifests, and copied with rclone: make backup REMOTE=remote:path
	@test -n "$(REMOTE)" || { echo "make backup needs REMOTE=<rclone remote:path, or a directory>"; exit 2; }
	$(PY) -m pipeline.raw.backup bundle
	$(PY) -m pipeline.raw.backup push --remote "$(REMOTE)"

restore:        ## the raw payloads back from a bundle, every hash verified: make restore FROM=<bundle directory> | REMOTE=remote:path [INTO=<root>]
	@test -n "$(FROM)$(REMOTE)" || { echo "make restore needs FROM=<bundle directory> or REMOTE=<rclone remote:path>"; exit 2; }
	$(if $(FROM),,$(PY) -m pipeline.raw.backup pull --remote "$(REMOTE)" --out build/backup/pulled)
	$(PY) -m pipeline.raw.backup restore --from "$(or $(FROM),build/backup/pulled)" $(if $(INTO),--into "$(INTO)")

# evkit's recording proxy (docs/evkit/README.md). warcprox is GPL and runs as its own process, so it is a uv tool, not a dependency.
# urlcanon builds only with setuptools<58, but warcprox's rethinkdb needs a newer setuptools at run time for distutils on Python
# 3.12, hence the build constraint and the run-time pin. The CA (certificate and private key) lives in ~/.evkit, never in the repo.
WARCPROX_PORT ?= 8765
EVKIT_HOME ?= $(HOME)/.evkit

warcprox-install: ## install warcprox as a separate uv tool (once)
	@mkdir -p build
	printf 'setuptools<58\n' > build/warcprox-build-constraints.txt
	uv tool install --python 3.12 --with "setuptools<70" --build-constraints build/warcprox-build-constraints.txt warcprox

warcprox:       ## start evkit's recording proxy on 127.0.0.1:$(WARCPROX_PORT): WARCs in raw/crawl/<UTC date>/, CA in ~/.evkit/
	@mkdir -p "$(EVKIT_HOME)/certs" && chmod 700 "$(EVKIT_HOME)"
	@d=raw/crawl/$$(date -u +%Y-%m-%d); mkdir -p $$d; echo "warcprox: 127.0.0.1:$(WARCPROX_PORT), WARCs in $$d, CA $(EVKIT_HOME)/warcprox-ca.pem"; \
	exec warcprox --address 127.0.0.1 --port $(WARCPROX_PORT) --dir $$d --gzip --prefix evkit --rollover-idle-time 60 \
		--cacert "$(EVKIT_HOME)/warcprox-ca.pem" --certs-dir "$(EVKIT_HOME)/certs" --dedup-db-file /dev/null --stats-db-file /dev/null
