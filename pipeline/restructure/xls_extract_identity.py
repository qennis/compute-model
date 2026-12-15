"""D-RS-XLS-01 2: evkit's extract before and after the .xls reader, over every payload in a capture store.

For each payload: the Document (kind, segments with their locators, warnings) from pipeline/evkit/extract.py at a base commit
(read with `git show`, never checked out) and from the working tree; identical means kind, every segment (text, locator, page)
and the warnings are equal. Only legacy Excel payloads may differ.

Output: validation/restructure/xlscheck/EXTRACT_IDENTITY.csv (one line per payload).
Usage: python -m pipeline.restructure.xls_extract_identity --store DIR [--base 9b26e530]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import types
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "xlscheck" / "EXTRACT_IDENTITY.csv"


def old_module(base: str) -> types.ModuleType:
    """pipeline.evkit.extract as it was at a base commit, loaded in memory."""
    src = subprocess.run(["git", "show", f"{base}:pipeline/evkit/extract.py"], cwd=ROOT, check=True, capture_output=True, text=True).stdout
    m = types.ModuleType("extract_base")
    sys.modules["extract_base"] = m  # dataclasses look their module up there
    exec(compile(src, f"{base}:pipeline/evkit/extract.py", "exec"), m.__dict__)
    return m


def digest(doc) -> str:
    """A short digest of an extracted document."""
    return hashlib.sha256(json.dumps([doc.kind, [(s.text, s.locator, s.page) for s in doc.segments], doc.warnings], ensure_ascii=False).encode()).hexdigest()[
        :16
    ]


def main() -> None:
    """Compare the old and current extractor on every XLS capture."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--base", default="9b26e530")
    a = ap.parse_args()
    from pipeline.evkit import extract as new

    old = old_module(a.base)
    rows = []
    for cj in sorted(Path(a.store).glob("*/C-*/capture.json")):
        cap = json.loads(cj.read_text())
        pays = sorted(cj.parent.glob("payload.*"))
        if not pays:
            continue
        data = pays[0].read_bytes()
        ct, url = cap.get("content_type", "") or "", cap.get("final_url", "") or cap.get("url", "") or ""
        res = {}
        for name, mod in (("old", old), ("new", new)):
            try:
                d = mod.extract(data, ct, url)
                res[name] = (d.kind, digest(d))
            except Exception as e:  # an extractor that raises: recorded, compared by the exception's type
                res[name] = ("raised", type(e).__name__)
        rows.append(
            dict(
                capture_id=cap["capture_id"],
                payload=pays[0].name,
                content_type=ct,
                kind_old=res["old"][0],
                kind_new=res["new"][0],
                digest_old=res["old"][1],
                digest_new=res["new"][1],
                identical=res["old"] == res["new"],
            )
        )
    R = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    R.to_csv(OUT, index=False)
    diff = R[~R.identical]
    print(
        f"{len(R)} payloads: {int(R.identical.sum())} identical, {len(diff)} differ "
        f"({diff.payload.str.rsplit('.', n=1).str[-1].value_counts().to_dict()}; kinds new {diff.kind_new.value_counts().to_dict()})"
    )


if __name__ == "__main__":
    main()
