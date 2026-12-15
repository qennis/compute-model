"""WF corpus pull for the `west:` firms of configs/corpus_firms.yaml (window 2019-01-01 to today).

    nice -n 15 python -m pipeline.corpus.west edgar   [--firms a,b]   # SEC EDGAR filings and earnings exhibits
    nice -n 15 python -m pipeline.corpus.west edinet  [--firms a,b]   # EDINET 有報 / 四半期 / 半期 (PDF)
    nice -n 15 python -m pipeline.corpus.west ir      [--firms a,b]   # IR-site documents per configs/corpus_ir_west.yaml
    python -m pipeline.corpus.west coverage                          # docs/corpus/coverage_west.csv from the manifest
    python -m pipeline.corpus.west status                            # bytes, rows, disk

Resumable: the manifest (raw/manifests/filings_west.csv) and raw/filings/west/_state/ are the checkpoint; a re-run skips what
is stored. Stops cleanly (exit 3) when free disk falls under 6 GB or payloads reach the 4 GB budget.
"""

from __future__ import annotations

import argparse
import sys

import yaml

from .west_common import ROOT, StopPull, bytes_used, firms_west, free_gb, read_manifest, wait_for_load

CFG = ROOT / "configs" / "corpus_ir_west.yaml"


def load_cfg() -> dict:
    """The IR-site configuration (configs/corpus_ir_west.yaml)."""
    return yaml.safe_load(CFG.read_text())


def ordered_firms(cfg: dict, only: list[str] | None) -> list[dict]:
    """Tier 1 in the brief's order, then tier 2 in the firm list's order."""
    firms = {f["id"]: f for f in firms_west()}
    # extra_firms (configs/corpus_ir_west.yaml): firms pulled for the model's West rows that are not in corpus_firms.yaml
    firms |= {f["id"]: {**f, "group": "extra"} for f in cfg.get("extra_firms") or [] if f["id"] not in firms}
    order = [x for x in cfg.get("tier1_order", []) if x in firms]
    order += [x for x in firms if x not in order]
    out = []
    for fid in order:
        if only and fid not in only:
            continue
        out.append({**firms[fid], **(cfg["firms"].get(fid) or {})})
    return out


def cmd_edgar(args) -> None:
    """Pull EDGAR filings for the firms that file with the SEC."""
    from .west_common import Http, Manifest
    from .west_edgar import load_done, pull_firm

    cfg = load_cfg()
    http, man = Http(), Manifest()
    load_done(man)
    for f in ordered_firms(cfg, args.firms):
        if not f.get("cik"):
            continue
        wait_for_load()
        print(f"[edgar] {f['id']} free={free_gb():.1f}GB used={bytes_used() / 1e9:.2f}GB", flush=True)
        pull_firm(http, man, f, int(f["cik"]), log=lambda s: print(s, flush=True))


def cmd_edinet(args) -> None:
    """Pull EDINET filings for the Japanese firms."""
    from .west_common import Http, Manifest
    from .west_edinet import pull

    cfg = load_cfg()
    firms = [f for f in ordered_firms(cfg, args.firms) if f.get("edinet")]
    pull(Http(), Manifest(), firms, log=lambda s: print(s, flush=True))


def cmd_ir(args) -> None:
    """Pull documents from the firms' IR sites."""
    from .west_common import Http, Manifest
    from .west_ir import pull_firm

    cfg = load_cfg()
    http, man = Http(), Manifest()
    for f in ordered_firms(cfg, args.firms):
        src = (cfg.get("ir") or {}).get(f["id"])
        if not src:
            continue
        wait_for_load()
        print(f"[ir] {f['id']} free={free_gb():.1f}GB used={bytes_used() / 1e9:.2f}GB", flush=True)
        pull_firm(http, man, f, src, log=lambda s: print(s, flush=True))


def cmd_reclass(args) -> None:
    """Re-read the class of EDGAR exhibits with a bare description (6-K, 'EX-99.1') from their own text. Manifest metadata
    only (payloads are untouched); run when no pull is writing the manifest."""
    import csv
    import re

    from .west_common import MANIFEST, MANIFEST_FIELDS, read_text_head
    from .west_edgar import classify_by_text
    from .west_ir import rule_class

    rows = read_manifest()
    irs = load_cfg().get("ir") or {}
    changed = 0
    for r in rows:
        if r["source"] == "ir" and irs.get(r["firm_id"], {}).get("class_rules"):
            new = rule_class(f"{r['url']} {r.get('title') or ''}", irs[r["firm_id"]])
            if new and new != r["doc_class"]:
                r["doc_class"], changed = new, changed + 1
            continue
        if r["source"] != "edgar" or not r.get("text_path") or r["doc_class"] in ("annual", "quarterly", "prospectus"):
            continue
        if r["doc_type"].startswith("6-K") or re.fullmatch(r"(EX-99[.\d]*|6-K|)", (r.get("title") or "").strip(), re.I):
            new = classify_by_text(read_text_head(r["text_path"]), r["doc_class"])
            if new != r["doc_class"]:
                r["doc_class"], changed = new, changed + 1
    tmp = MANIFEST.with_suffix(".csv.tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(MANIFEST)
    print(f"reclassified {changed} rows")


def cmd_coverage(args) -> None:
    """Write the coverage record."""
    from .west_coverage import write_coverage

    cfg = load_cfg()
    n = write_coverage(ordered_firms(cfg, None), cfg)
    print(f"coverage rows: {n}")


def cmd_summary(args) -> None:
    """Markdown tables for the reading: files and bytes by firm and source; coverage found/expected by firm and class."""
    import csv
    from collections import defaultdict

    from .west_coverage import OUT

    rows = read_manifest()
    by: defaultdict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        k = (r["firm_id"], r["source"])
        by[k][0] += 1
        by[k][1] += int(r["size"] or 0)
        by[k][2] += int(r["stored_size"] or 0)
    print("| firm | source | files | bytes served | bytes stored |\n|---|---|---:|---:|---:|")
    for (f, s), (n, b, st) in sorted(by.items()):
        print(f"| {f} | {s} | {n} | {b / 1e6:.1f} MB | {st / 1e6:.1f} MB |")
    tot = sum(v[2] for v in by.values())
    print(f"\nTotal stored payload: {tot / 1e9:.3f} GB in {len(rows)} files.\n")
    if OUT.exists():
        cov = list(csv.DictReader(open(OUT, encoding="utf-8")))
        classes = ["annual", "quarterly", "interim", "results_release", "results_slides", "call_text", "investor_day", "prospectus"]
        agg: defaultdict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
        for c in cov:
            if c["doc_class"] in classes and not c["reason"].startswith("not yet published"):
                agg[(c["firm_id"], c["doc_class"])][0] += int(c["found"])
                agg[(c["firm_id"], c["doc_class"])][1] += 1
        firms = sorted({c["firm_id"]: c["tier"] for c in cov}.items(), key=lambda x: (x[1], x[0]))
        print("| firm | tier | " + " | ".join(classes) + " |\n|---|---|" + "---|" * len(classes))
        for f, t in firms:
            cells = [f"{agg[(f, c)][0]}/{agg[(f, c)][1]}" if agg[(f, c)][1] else "-" for c in classes]
            print(f"| {f} | {t} | " + " | ".join(cells) + " |")


def cmd_status(args) -> None:
    """Print the manifest size, stored bytes and free disk."""
    rows = read_manifest()
    print(f"manifest rows {len(rows)}; payload bytes on disk {bytes_used() / 1e9:.3f} GB; free {free_gb():.1f} GB")


def main(argv: list[str] | None = None) -> int:
    """Command line for the WF corpus pull."""
    ap = argparse.ArgumentParser(prog="pipeline.corpus.west")
    ap.add_argument("cmd", choices=["edgar", "edinet", "ir", "coverage", "status", "reclass", "summary"])
    ap.add_argument("--firms", type=lambda s: [x.strip() for x in s.split(",") if x.strip()], default=None)
    args = ap.parse_args(argv)
    try:
        {
            "edgar": cmd_edgar,
            "edinet": cmd_edinet,
            "ir": cmd_ir,
            "coverage": cmd_coverage,
            "status": cmd_status,
            "reclass": cmd_reclass,
            "summary": cmd_summary,
        }[args.cmd](args)
    except StopPull as exc:
        print(f"STOP: {exc}", flush=True)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
