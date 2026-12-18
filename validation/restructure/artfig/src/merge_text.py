"""Generate the pack's captions.txt and footnotes.txt as the LAST step (one source of truth per block).

captions.txt  = build_pack's own caption blocks (build_pack.CAPTIONS) + every block of every captions_*.txt side file, verbatim,
                sorted by figure number.
footnotes.txt = build_pack's own footnotes (build_pack.FOOTNOTES) + every footnotes_*.txt side file, verbatim, appended whole.

Nothing is hand-copied: a figure that another script renders has no entry in build_pack.py. The script asserts that
  - every figure id A1-A27 has a caption, and each caption block id (A1, A16a, ...) appears exactly once;
  - build_pack's caption ids and the side files' caption ids do not overlap, and no footnote id (e.g. A3.6) appears twice;
  - every side-file block (caption paragraph; footnote file) is byte-identical in the merged file (after the tail below);
  - every caption block ends with the item-12 caption tail (packenv MATCH_CAPTION_TAIL) exactly once: the tail is applied
    here, idempotently (packenv.with_tail), to build_pack's blocks and to every side-file block. Empty tail = old text.

usage: python merge_text.py <pack dir>
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_pack as B  # noqa: E402
from packenv import public_paths, with_tail  # noqa: E402

CAP_ID = re.compile(r"^(A(\d+)[a-z]?)\. ")


def cap_blocks(text):
    """The blank-line-separated blocks of a captions file."""
    return [p for p in text.strip("\n").split("\n\n") if p.strip()]


def cap_id(block):
    """(figure id, figure number) of a caption block."""
    m = CAP_ID.match(block)
    assert m, f"caption block without a figure id: {block[:60]!r}"
    return m.group(1), int(m.group(2))


def main(pack: Path):
    """Merge the captions and footnotes into the pack, with the checks above."""
    mine = [B.caption(k, t, b) for k, (t, b) in B.CAPTIONS.items()]
    side_caps = sorted(pack.glob("captions_*.txt"))
    # every caption ends with the item-12 tail exactly once: with_tail is idempotent, so a side file written with or without it
    # gives the same block (MATCH_CAPTION_TAIL empty = the side blocks verbatim)
    side = [with_tail(blk) for p in side_caps for blk in cap_blocks(p.read_text())]
    mine_ids = {cap_id(b)[0] for b in mine}
    side_ids = {cap_id(b)[0] for b in side}
    assert not mine_ids & side_ids, f"caption ids in both figA and a side file: {sorted(mine_ids & side_ids)}"
    blocks = sorted(mine + side, key=lambda b: (cap_id(b)[1], cap_id(b)[0]))
    ids = [cap_id(b)[0] for b in blocks]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    assert not dup, f"caption ids more than once: {dup}"
    nums = {cap_id(b)[1] for b in blocks}
    missing = sorted(set(range(1, 28)) - nums)
    assert not missing, f"figures without a caption: {['A%d' % n for n in missing]}"
    extra = sorted(n for n in nums if not 1 <= n <= 27)
    assert not extra, f"caption ids outside A1-A27: {extra}"
    caps = "\n\n".join(blocks) + "\n"
    for b in side:
        assert b in caps, f"side-file caption block not byte-identical: {b[:60]!r}"
    tail = B.packenv.CAPTION_TAIL.strip()
    if tail:
        bad = [cap_id(b)[0] for b in blocks if not b.rstrip().endswith(tail) or b.count(tail) != 1]
        assert not bad, f"caption tail not exactly once at the end of: {bad}"

    lines = []
    for k, ns in B.FOOTNOTES.items():
        lines += [f"{k}.{i} {n}" for i, n in enumerate(ns, 1)] + [""]
    side_fn = sorted(pack.glob("footnotes_*.txt"))
    mine_fn = {f"{k}.{i}" for k, ns in B.FOOTNOTES.items() for i in range(1, len(ns) + 1)}
    side_fn_keys = [m.group(1) for p in side_fn for ln in p.read_text().splitlines() if (m := re.match(r"^(A\d+[a-z]?\.\d+) ", ln))]
    dupk = sorted({k for k in side_fn_keys if side_fn_keys.count(k) > 1} | (mine_fn & set(side_fn_keys)))
    assert not dupk, f"footnote ids more than once (figA and side files): {dupk}"
    fns = "\n".join(lines) + "\n" + "\n\n".join(p.read_text().strip("\n") for p in side_fn) + "\n"
    for p in side_fn:
        assert p.read_text().strip("\n") in fns, f"side footnote file not byte-identical: {p.name}"

    (pack / "captions.txt").write_text(caps)
    (pack / "footnotes.txt").write_text(public_paths(fns))  # MATCH_PUBLIC_DATA: local data paths as the public repo's (no-op unset)
    print(
        f"captions: {len(blocks)} blocks ({len(mine)} figA, {len(side)} from {[p.name for p in side_caps]}); "
        f"footnotes: {len(B.FOOTNOTES)} figA figures + {[p.name for p in side_fn]}"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
