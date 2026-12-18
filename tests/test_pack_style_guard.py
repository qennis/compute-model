"""Pack style guard (PILZ-MERGE prep, 18 Dec 2026): no internal ids in what a reader sees.

Checks a generated article pack dir (env MATCH_PACK_DIR, default $MATCH_COMMS_DIR/outbox/article_pack_2026-12-18; skipped when absent)
for library entry / combo / key names (retal_*, realloc_*, ndaa_fy27*, match_*, *_tc / *_tcf, stock_def) and "draft" (any case),
with the rules of validation/restructure/artfig2/src/style_guard.py (whole identifiers only; hits inside URLs such as
github.com/... not counted).

What is scanned:
  - every caption block of captions*.txt (the merged captions.txt and the captions_* side files);
  - every text drawn in figures/*.svg (title, subtitle, axis and tick labels, source line), read from the comments matplotlib writes
    before each text's glyphs; the *_data.csv files carry no titles, and figures/_v1, _superseded_* are not scanned.
What is not: footnotes*.txt. They are the methods appendix and name library entries, keys and files on purpose so a reader can find
them (captions_final.clean(names=False); in the 9 Dec pack: match_ndaa10323, ndaa_fy27_final, realloc_cost_usd_y2_*, realloc_none,
retal_v2, and "July-draft text" for the July draft bill), so the rule would only flag intended citations there.

On the 9 Dec pack (article_pack_2026-12-09) it fails on 8 hits, all "match_data" in a local path cited in captions.txt
(build_pack's A1, A8, A9, A13, A15, A18, A22 and A26: "per-run export ~/match_data/qexport/grid-..." and A22's
"~/match_data/captures_2026-12-09_artfig"): a path on the builder's machine is no use to a reader, so these are kept as hits. The
artfig2 side files (captions_A2_..., captions_A5_..., captions_A14_A25.txt) and every figure's SVG text are clean.

As a script, on any dir:  python tests/test_pack_style_guard.py PACK_DIR   (exit 1 and the hits when any)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation" / "restructure" / "artfig2" / "src"))
import style_guard as G  # noqa: E402

PACK = Path(os.environ.get("MATCH_PACK_DIR") or "$MATCH_COMMS_DIR/outbox/article_pack_2026-12-18").expanduser()


def _pack() -> Path:
    if not PACK.is_dir():
        pytest.skip(f"no pack dir at {PACK} (set MATCH_PACK_DIR)")
    return PACK


def test_pack_has_reader_text():
    texts = G.pack_texts(_pack())
    assert any(k.startswith("captions") for k in texts), f"no captions*.txt in {PACK}"


def test_no_internal_ids_in_captions_or_figures():
    hits = G.scan(_pack())
    assert not hits, f"{len(hits)} internal ids in {PACK}:\n" + "\n".join(f"  {s} [{r}] {m!r}: ...{c}..." for s, r, m, c in hits)


@pytest.mark.parametrize(
    "text,rules",
    [
        ("the package (ndaa_fy27_final+retal_tc) run", ["retal_", "ndaa_fy27", "_tc"]),
        ("Sec. 10323 alone (match_ndaa10323)", ["match_"]),
        ("key realloc_cost_usd_2030_mix", ["realloc_"]),
        ("manifest stock_def all", ["stock_def"]),
        ("DRAFT figure", ["draft"]),
        ("Code and data: github.com/qennis/match_tools and https://x.org/retal_tc.", []),
        ("unmatched pattern; etc_tcx; contract_tcp; prerealloc_x; redraft", []),
        ("A2. China's calendar delay, frontier-usable installed basis", []),
    ],
)
def test_rules(text, rules):
    assert sorted({r for r, _ in G.internal_ids(text)}) == sorted(rules)


if __name__ == "__main__":
    d = Path(sys.argv[1] if len(sys.argv) > 1 else PACK).expanduser()
    if not d.is_dir():
        raise SystemExit(f"no pack dir at {d}")
    hs = G.scan(d)
    for s, r, m, c in hs:
        print(f"{s}\t[{r}]\t{m}\t...{c}...")
    print(f"{len(hs)} internal ids in {d}")
    sys.exit(1 if hs else 0)
