# ChinaTalk compute model

A stock-and-flow Monte Carlo model of how much the FY27 NDAA's chip and chipmaking-tool provisions (among them the MATCH Act, Sec.
10323) delay China's installed AI compute, net of China's response (reallocating tools to its AI fabs, domestic substitution) and of
Chinese retaliation on the West's inputs. Every parameter is derived from captured evidence (`evidence/`), every modelling choice is
a numbered decision (`analysis_plan/decisions.yaml`), and every result is per run: each scenario is run 10,000 times (seeds 1-5 x
2,000) and figures report the median and the 5th-95th percentile. This repository is release 1.0.0: the model, its evidence base,
the final results grid (run `grid-20261209-bb59b233`, re-built here as `grid-20261214-v1.0.0`), and the code and inputs that make
every number and figure of the ChinaTalk article. The code and folders keep the working name MATCH.

**Headline.** The FY27 NDAA package alone delays China's installed AI compute by a median 8.4 months at end-2030 (5-95%: 3.0 to
15.6 months; key `delay_ndaa_2030` in `outputs/ARTICLE_NUMBERS.csv`). Sec. 10323 alone: 7.4 months (2.1 to 14.5).

## Quick start

Needs [uv](https://docs.astral.sh/uv/) (it installs the pinned packages from `uv.lock` into `.venv-uv`), Python 3.12 (uv fetches
it), `make`, and 16 GB of memory for the grid. Tested on macOS (Apple silicon).

```sh
make setup        # the environment from the lockfile, and grid/GRID.csv unpacked from grid/GRID.csv.gz
make params       # every parameter file regenerates from its derivation, byte for byte (about a minute)
make test         # the test suite (about 30 minutes on a 4-core machine; see below)
make reproduce    # the article from this tree, compared with outputs/ (about 45-50 minutes with JOBS=3)
make help         # every target
```

`make reproduce` (`tools/reproduce.sh`) writes everything under `build/reproduce/` and changes nothing in the tree:

1. the results grid and its per-run export: `grid/build.py`, every scenario at 10,000 runs, from the parameters, the shock library
   and the inputs in `data/` (about 20-25 minutes and 4.5 GB with `JOBS=3`);
2. the rebuilt `GRID.csv` against the shipped `grid/GRID.csv.gz`, every value column, row by row (`tools/compare_grid.py`);
3. the figure lanes' own model runs (`validation/restructure/artfig2/src`: the per-provision runs of A2/A4/A7, A23, A27, the A23
   series, the reallocation fill, A5/A6, A16's sensitivity and value of information; about 15 minutes), compared with the shipped
   run outputs in `validation/restructure/artfig2/data/final/`;
4. every figure, from 1-3 and the shipped inputs;
5. `ARTICLE_NUMBERS.csv`, assembled as the final pack was (`tools/assemble_numbers.py`);
6. every article number and every figure's `*_data.csv` against `outputs/`, cell by cell (`tools/compare_outputs.py`; labels that
   name a run or a build are listed as notes, every value must be equal exactly).

`make test` runs about 3,900 tests. Tests that need what the release does not ship (the pre-release run folders, the capture store,
the project's git history, withheld files) skip and say why (`tests/conftest.py`, `RELEASE_SKIPS`). One property test fails on a
known edge case: `tests/test_properties.py::test_a_deeper_allied_cut_never_raises_china_compute` (in one generated draw a deeper
allied cut lifts China's compute by about 0.65% in a late quarter, above the test's 0.5% tolerance; the model is unchanged).

A22 and A24 read third-party web captures that are not redistributed (see below); `make reproduce` skips those two figures unless
the captures are in `data/captures_2026-12-09_artfig/` with the sha256 listed in `raw/MANIFEST_MANIFEST_ONLY.csv`.

## What is in the repository

| Path | What |
|---|---|
| `outputs/` | the article pack: `ARTICLE_NUMBERS.csv` (every number the article uses, with its run and source column), `captions.txt`, `footnotes.txt`, `NDAA_PROVISIONS.csv`, and `figures/` (PNG, SVG and the data of each figure, `<figure>_data.csv`) |
| `model/` | the model (`python -m model.run`) |
| `grid/` | the results grid: `build.py`, the final `GRID.csv.gz` (long format, one row per scenario x side x axis x line x horizon, with p05-p95 over 10,000 runs), `GRID_MANIFEST.json` (how it was built), `GRID_NOTES.csv`, `GRID_TIERS.csv`, `CTS_COMPARISON.csv`, `GRID_CTS_PROBE.csv` |
| `library/` | the shock library: one YAML per policy, retaliation and response |
| `params*/`, `configs/` | parameter tables, **generated** from `evidence/tables/derivations.csv` (`make params`), and the model configs |
| `evidence/` | the evidence base: `tables/` (sources, evidence rows, derivations, parameter rows: the source of truth), `parquet/` (exports), `provenance/` (records of how cited numbers were derived) |
| `analysis_plan/` | the frozen analysis plan, the deviations from it, and the decision register (`decisions.yaml`) |
| `econ/`, `draws/`, `pipeline/` | the West's dollar-loss engine, the shared draw index, and everything around the model (raw layer, evidence, derivations, runs, validation, reports) |
| `validation/restructure/artfig`, `artfig2`, `rgnum` | the figure and article-number scripts (captions cite them by these paths) |
| `raw/` | the raw layer: `bills/` (bill texts), `sources/` and `trade/` (the archived sources and trade-data responses that can be redistributed), `legacy/`, `manifests/` (every raw file with its SHA-256, shipped or not), and the release manifests below |
| `data/` | the inputs the grid and the figures read that are not model code: the B1 per-run cuts, the West step-draw files of the dollar runs (`a2-rv2-floor002-lfp237-05c8907d14ad`, build 98a6372d), the per-run arrays of A11/A12/A21, the FY27 NDAA text capture, the A3/A20 retaliation evidence rows, the A22/A24 captures that can be redistributed |
| `tests/` | the test suite |
| `docs/` | methods, ODD, model card, data dictionary, assumption register, gap list |
| `research/`, `sourcing/`, `pair*/`, `_shared/`, `trade_data/` | the research behind the evidence, and the trade-data scripts |
| `tools/` | the release's reproduction and comparison scripts |

`pipeline/paths.py` resolves the data root to `data/` (or `$MATCH_DATA_DIR`). Records written during the project name the
maintainer's data root `~/match_data`: read it as `data/`. Paths such as `$MATCH_COMMS_DIR` or `~/match_wt/...` in older records
name the maintainer's working folders, which are not part of the release.

## What ships, what is linked, what is withheld

**Shipped** (`raw/MANIFEST_SHIPPED.csv`, 2,757 files: path, bytes, SHA-256, category, URL, Wayback link, retrieval time): the
2,736 raw-layer files that can be redistributed (government documents, company filings and disclosures, statistics, open-licence
pages; about 0.95 GB in `raw/sources/` and `raw/trade/`), and the 21 captures and statistics the figures read that can be redistributed (US government documents, GACC
statistics, ChinaTalk's own article; `data/`, `raw/trade_v2/gacc/`).

**Linked, not rehosted** (`raw/MANIFEST_MANIFEST_ONLY.csv`, 4,895 files: URL, SHA-256, Wayback link where known, retrieval time):
third-party copyrighted pages and documents (news, company pages that are not filings, broker research, transcripts, licensed
papers), the research agents' source excerpts and the saved copies of sources inside provenance records, archived pages that embed a
site's own client-side API key or a session token, and two public sources: the website of the pseudonymous source "Lithos" (Lithos Graphein, 'The
Lithography War', lithowar.com) and the Center for Technology & Statecraft's report 'DUV Immersion Lithography: The Foundation of the
US AI Advantage' (Brown and Khan, Sep 2026; techstatecraft.org). Also listed by URL and hash only, in `raw/manifests/`: the company
filings of the systematic corpus pull (`filings_cn.csv`, `filings_west.csv`: about 10,400 files, 11.3 GB; too large for the
repository) and the papers, theses and saved pages the evidence cites. The evidence kit's capture store (`evidence/evkit/`) is not
shipped either.

**UN Comtrade.** Comtrade's terms allow re-dissemination of at most 100,000 records; the project pulled about 1.5 million distinct
records. No Comtrade response and no record-level table derived from them ships. `raw/COMTRADE_QUERIES.csv` lists every query
(549, with the file's SHA-256 and retrieval time), and `trade_data/scripts/` re-pulls them with your own API key (`.env.example`);
the aggregated series the evidence cites (`trade_data/out/`) ship.

**Withheld** (not shipped, not listed):
- paid SemiAnalysis reports and excerpts, and the SemiAnalysis newsletter captures (paid and free pages could not be told apart);
- a private interview of 4 Dec 2026 with a practitioner, its transcript and claims files;
- an unpublished internal brief on the FY27 NDAA provisions' history (its capture manifest row stays, marked).

The evidence rows that cite withheld material keep their ids, values, units, grades and source titles, so every derivation and every
parameter reproduces; their quoted and paraphrased text is replaced by `[withheld: private or paid source text]` (100 rows), and 19
cells of the deviation, derivation and open-question tables that paraphrased the interview (and a clause of one more derivation
reason) read `[withheld: internal content]`. Verbatim quotes of the interview left in decision, deviation and review records
read `[withheld: private interview quote]` (every span of eight or more words of the transcript was searched for).

**Secrets.** No API key or credential is in the repository (keys go in a local `.env`, see `.env.example`). Cookie and session
header values in the web-archive (WARC) files were replaced by `[REDACTED]` (109 shipped files; the archived documents are unchanged, and
the manifest's SHA-256 is of the redacted file, with the original's in its note). The tree and the commit were scanned with gitleaks
8.30 (`gitleaks dir .`, `gitleaks git .`: no leaks; `.gitleaks.toml` lists the reviewed false positives, all site tokens embedded in
archived third-party pages or words the generic rule misreads).

## How the outputs map to the article

| Figure | Script (validation/restructure/...) | Data |
|---|---|---|
| A1 (x4), A9, A26 | `artfig/src/grid_levels.py` | `outputs/figures/A1_*_data.csv`, `A9_data.csv`, `A26_data.csv` |
| A2, A4, A7 | `artfig2/src/a2_a4_a7.py`, `fig_a23_a27_a4_a7.py` | `A2_data.csv`, `A4_data.csv`, `A7_data.csv` |
| A3 | `artfig/src/a3_timeline.py` | `A3_data.csv` |
| A5, A6, A16a, A16b | `artfig2/src/a5_a6_fleet.py`, `a16_sensitivity.py`, `fig_a5_a6_a16.py` | `A5_data.csv`, `A6_data.csv`, `A16a_data.csv`, `A16b_data.csv` |
| A8, A13, A15, A18 | `artfig/src/grid_figs.py` | `A8_data.csv`, `A13_data.csv`, `A15_data.csv`, `A18_data.csv` |
| A10 | `artfig2/src/fig_a10.py` (GRID.csv) | `A10_data.csv` |
| A11, A12 | `artfig/src/a11_a12_truce.py` (dollar runs, build 98a6372d) | `A11_data.csv`, `A12_data.csv` |
| A14, A25 | `artfig2/src/grid_a3.py`, `fig_a14_a25.py` | `A14_data.csv`, `A25_data.csv` |
| A17 | `artfig/src/a17_methods.py` (model-size counts of this tree) | `A17_data.csv` |
| A19 | `artfig/src/a19_magnets.py` (GACC data in `raw/trade/gacc/`) | `A19_data.csv` |
| A20, A21, A22, A24 | `artfig/src/a20_packages.py`, `a21_options.py`, `a22_concessions.py`, `a24_approvals.py` | `A20_data.csv` ... `A24_data.csv` |
| A23, A27 | `artfig2/src/a23_series.py`, `a23_a27_states.py`, `fig_a23_a27_a4_a7.py` | `A23_data.csv`, `A27_data.csv` |

Every number in the text is a row of `outputs/ARTICLE_NUMBERS.csv` (key, quantity, scenario, date, unit, p05-p95, runs, run id,
source column). The captions (`outputs/captions.txt`) name the script and data file of each figure.

## Changes since the published article pack (9 Dec 2026)

- Two small model corrections, approved for 1.0.0 (decision `D-RS-RCREG-02`, results in `-02a`): a level below everything the
  no-new-controls path showed is dated from the path's start (LAGFIX-06 fix B), and the start of the `overwatch_ndaa10321_tighten`
  state (Sec. 10321 thresholds lowered from month 18) is counted from the rounded cut, so it falls within half a quarter of the
  statutory date. Only that named state's grid rows move (268 rows); no article number and no figure changes.
- A10's grey bars (what the package's servicing cut removes from China's non-AI fleet) are the paired reading against the same package
  with no service fade on the same runs, in place of the capped upper reading (decision `D-RS-A10PAIR-01`;
  `validation/restructure/a10pair/`): 2028 $0-6.1bn and 2030 $2.0-11bn (5th-95th percentile; was $0-7.3bn and $3.7-17bn). The grid's
  `fade_loss` rest-fleet cells of the headline package (4 rows) carry the same reading.
- A1 and A15 show the FY27 NDAA package alone, with no retaliation (decision `D-RS-NORETAL-01`; retaliation is the companion
  article's subject): the US line is the US's no-new-controls path, which the package does not change. China's numbers are
  unchanged; the end-2030 US/China multiple under the package moves from 45.2x to 45.5x (5-95%: 23-89) and US installed compute at
  end-2030 from 509 to 513 million H100e (median). A17 stays the full model diagram.
- The 32 evidence rows quoting primary legal text (S. 4281, H.R. 8170 and its House substitute, the Congressional Record of 14 Jul
  2026), ungraded before, are graded A. No derivation cites them: no parameter's grade or value changes.
- A17 counts the model as released (tests and decisions of this tree).
- The parameter generator sorts duplicate parameter rows stably (`sort_values(kind="stable")`), so `make params` gives the same
  bytes on Linux and macOS.

## Licences

- **Code** (everything that runs: `*.py`, `*.sh`, `Makefile`, configs): MIT, see `LICENSE`.
- **Data, documentation and figures** made by the project (parameter tables, evidence tables and their derivations, the grid,
  `outputs/`, `docs/`, `analysis_plan/`, the manifests): Creative Commons Attribution 4.0 International, see `LICENSE-DATA`.
- **Third-party material** in `raw/` and `data/` (government documents, filings, statistics, web captures) keeps its own terms; it is
  included as archived evidence, and each file's origin is in the manifests. US government works are in the public domain.

## Citation

Quinn Ennis (ChinaTalk), *ChinaTalk compute model*, version 1.0.0, released 9 December 2026. See `CITATION.cff`.
