"""The ONE headline stock definition and its wording (BLOB-PILZ-MERGE items 2, 7 and 10; ruling
validation/pilz/debates/pilz_merge_2026-12-18/merge_allcompute_ruling.csv = ALL CHIPS; D-PILZ-ALLCOMPUTE-03).

Captions and axes take the definition from here instead of hard-coding "frontier-usable". The definition a figure states must be
the one its numbers were built on, so the default follows the per-run export's manifest (china_sources.stock_def): an export
built under stock_def all gets the all-chips wording, an old (stock_def fu) export keeps its frontier-usable wording, and old
outputs reproduce. MATCH_STOCK_DEF (all | fu) forces it; check_export() refuses a forced definition the export contradicts.
MATCH_STOCK_LABEL overrides the long label text itself (wording only)."""

from __future__ import annotations

import json
import os
from pathlib import Path

LABELS = {
    "all": "installed AI chips (H100-equivalents), all cluster sizes",
    "fu": "frontier-usable stock (clusters of {thr}+ accelerators at frontier-class owners)",
    "fu_pen": "installed AI chips (H100-equivalents), small-cluster chips at a penalised value (conditional scenario)",
}
SHORT = {"all": "installed AI chips, all cluster sizes", "fu": "frontier-usable", "fu_pen": "penalised all-chips stock"}  # inline wording (subtitles)
UNIT = {
    "all": "installed AI chips (all cluster sizes), million H100-equivalents",
    "fu": "frontier-usable stock, million H100-equivalents",
    "fu_pen": "penalised all-chips stock, million H100-equivalents",
}
THRESHOLD = {"T1k": "1,000", "T2k": "2,000", "T10k": "10,000"}
SENSITIVITIES = {  # the other definitions, reported as named sensitivities (item 10), each mirrored on the US side (item 7);
    # names as in configs/toy.yaml variants on pilz/m-allc
    "stock_fu_t2k": "frontier-usable threshold stock: clusters of 2,000+ accelerators (China and US alike)",
    "stock_pen_s1": "penalised variant S1: inference-only offload, no island pretraining (conditional; China and US alike)",
    "stock_pen_s2": "penalised variant S2: plus island pretraining at the DiLoCo penalty (conditional on q=0; China and US alike)",
    "stock_pen_s3": "penalised variant S3: experiments offloadable too (conditional; China and US alike)",
}


def _manifest(qexport) -> dict | None:
    try:
        return json.loads((Path(qexport) / "manifest.json").read_text())
    except (OSError, ValueError, TypeError):
        return None


def _manifest_def(qexport) -> str | None:
    m = _manifest(qexport)
    try:
        return m["china_sources"]["stock_def"] if m else None
    except (KeyError, TypeError):
        return None


def _threshold(qexport) -> str:
    m = _manifest(qexport) or {}
    t = (m.get("model_overrides") or {}).get("fu_threshold") if isinstance(m.get("model_overrides"), dict) else None
    return THRESHOLD.get(str(t or "T2k"), str(t))


def headline_def(qexport=None) -> str:
    """The definition the export was built on. Fails closed: an unreadable manifest is an error for a new build (MATCH_STOCK_DEF
    overrides; the old 9 Dec build falls back to fu, its definition)."""
    import packenv  # noqa: PLC0415

    if qexport is None:
        qexport = packenv.QEXPORT
    forced = os.environ.get("MATCH_STOCK_DEF")
    if forced and forced not in LABELS:
        raise ValueError(f"MATCH_STOCK_DEF={forced!r}: expected one of {sorted(LABELS)}")
    m = _manifest_def(qexport)
    if forced:
        if m is not None and m != forced:
            raise SystemExit(f"stock definition mismatch: MATCH_STOCK_DEF={forced} but {qexport}/manifest.json says {m}")
        return forced
    if m is not None:
        if m not in LABELS:
            raise SystemExit(f"{qexport}/manifest.json stock_def {m!r} has no label in stockdef.LABELS: add one")
        return m
    if packenv.BUILD == packenv.OLD_BUILD:
        return "fu"  # the 9 Dec build's definition (its export may be absent, e.g. in a release copy)
    raise SystemExit(f"no readable {qexport}/manifest.json: cannot tell the stock definition; set MATCH_QEXPORT or MATCH_STOCK_DEF")


def check_export(qexport) -> None:
    """Refuse to label an export with a definition it was not built on (headline_def raises on a mismatch)."""
    headline_def(qexport)


HEADLINE_DEF = headline_def()
LABELS["fu"] = LABELS["fu"].format(thr=_threshold(__import__("packenv").QEXPORT))
HEADLINE_LABEL = os.environ.get("MATCH_STOCK_LABEL") or LABELS[HEADLINE_DEF]
HEADLINE_SHORT = SHORT[HEADLINE_DEF]
HEADLINE_UNIT = UNIT[HEADLINE_DEF]
