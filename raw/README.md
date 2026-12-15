# Raw layer

The rawest material the project holds, exactly as received, hashed. **Immutable:** nothing downstream edits a file here;
new material is only ever added. `python -m pipeline.raw.verify` checks every file against its recorded SHA-256 (part of
`make check`), and the pipeline's first rule fails if any hash differs.

| Folder | What | How it got here | In git? |
|---|---|---|---|
| `bills/` | The bill texts the scenarios read: S. 4281 and H.R. 8170 as introduced (govinfo USLM XML, PDF, HTML), SA 6691 in the Congressional Record of 14 Jul 2026, the House substitute to H.R. 8170 (committee documents; no reported print exists), and the bill-status records | `python -m pipeline.raw.bills` (2026-10-16), each with a WARC capture | yes (small) |
| `sources/<source_id>/` | Every source cited by an evidence row with a URL: `payload.*` as served, `capture.warc.gz` (request and response), `fetch.json` (URL, final URL, HTTP status, content type, size, SHA-256, UTC retrieval time, the latest Wayback capture with HTTP status 200); where the live page could not be retrieved, a copy of that capture (`wayback.*`, `wayback.warc.gz`) | `python -m pipeline.raw.fetch_sources`, then `python -m pipeline.raw.wayback_pass` (2026-10-16) | no (about 1-2 GB); the manifest is |
| `trade/<api>/` | Raw trade-data API responses cached by `trade_data/scripts` on 2026-10-08 (Comtrade, Census, Comext, e-Stat, HTS, ECB; GACC downloaded by hand) | moved from `trade_data/raw/` (hashes verified after the move) | no (1 GB); the manifest is |
| `legacy/` | Documents held locally before the reorganisation: the CTS DUV report (2026) and the research agents' saved source excerpts | copied from `sourcing/` and `research/*/work/sources/` | yes |
| `intake/` | Licensed documents as the owner saved them by hand before they are copied into the layer (CNKI theses: `pipeline.corpus.theses` copies `intake/cnki_manual_*/*.pdf` to `filings/theses/`) | saved by hand | no (licensed; gitignored) |
| `manifests/` | `sources.csv`, `trade.csv`, `legacy.csv`, `bills` (in `bills/MANIFEST.csv`): path, SHA-256, size, origin URL, retrieval time, access status | written by the scripts above | yes |

**Not done here, and why.** Nothing was submitted to the Wayback Machine (Save Page Now would publish a capture; that is
Quinn's call). Paywalled, blocked and dead pages are recorded as such in `manifests/sources.csv` with whatever is held
locally (a research agent's excerpt in `legacy/`, or a Wayback copy). The trade responses are `requests`' decoded text
(`r.text`), as the 2026-10-08 pull cached them, not the byte stream. Source payloads are the bytes as served: 15 were sent
gzip-encoded and are stored compressed (their WARCs record `Content-Encoding: gzip`; the quote check decompresses them). 84 pages
that could not be retrieved have a Wayback capture that is not copied yet: the archive began refusing requests (HTTP 429) after
the lookups. Once it serves again, `python -m pipeline.raw.wayback_pass --workers 1 --copy-gap 60` copies them (it stops at the
first refusal), then `python -m pipeline.raw.manifest`; then Save Page Now for the sources with no capture,
`python -m pipeline.raw.save_page_now` (one request a minute at most, stopping at the first refusal; Quinn's decision 4). On 16 October
2026 the archive answered a lookup but refused the first copy (HTTP 429), so neither has run (docs/phase7/READINGS.md). **The large payloads (`sources/`, `trade/`) exist only on
this machine until they are backed up** (see Backup below).

## Backup

`sources/` and `trade/` (4,351 files, 2.33 GB) are not in git. `pipeline/raw/backup.py` bundles them into one tarball and copies it with
[rclone](https://rclone.org) to any rclone remote (set up with `rclone config`, which keeps credentials in `~/.config/rclone/`, outside the
repository) or to a local directory:

    make backup REMOTE=<remote:path>     # bundle (every hash checked against the manifests), then rclone copy
    make restore REMOTE=<remote:path>    # rclone copy back to build/backup/pulled, then restore and verify
    make restore FROM=<directory>        # restore from a bundle already on disk (INTO=<dir> restores elsewhere)

`bundle` writes `build/backup/raw_payloads.tar.gz` (members sorted, mtime 0, uid/gid 0, mode 0644, gzip without a timestamp: the same
files give the same bytes), `raw_payloads.manifest.csv` (the tarball's SHA-256, then every member's path, size, SHA-256, original
modification time and the raw manifest that records its hash) and `raw_payloads.json` (hash, size, file count, git commit, date). It
refuses to bundle if a payload is missing or differs from its manifest. `restore` checks the tarball's SHA-256, extracts without ever
replacing a file whose content differs (it reports it), gives each file its original modification time (the trade manifest's retrieval
times are file modification times), and checks every file against the bundle manifest and the raw manifests; it exits non-zero on any
mismatch. No committed manifest hashes the WARCs or the `fetch.json` records (2,641 files), so for those the bundle manifest is the
only record of their hash. Where the backup goes is Quinn's call (phase 7, decision 5); nothing has been uploaded. A pushed bundle
replaces the one at REMOTE; put a date in REMOTE to keep older ones. Fifteen archived pages carry their sites' own public browser keys
(map embeds and the like) in the page bodies, as served; none is a project key, but whoever picks the destination should know.
