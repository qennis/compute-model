"""Fetch US HTS line descriptions (hts.usitc.gov REST) for the headings used; cached.

Writes clean/us_hts10_desc.csv: hs_code (10-digit, no dots), full hierarchical description, units.
"""
from __future__ import annotations

import json
import re

import pandas as pd

from common import CLEAN, cached_get

HEADINGS = ["8504", "8537", "8507", "8505", "2805", "2846", "8112", "8534", "8532", "8473", "8471",
            "8536", "8414", "8413"]


def heading(h: str) -> list[dict]:
    txt = cached_get("hts", "https://hts.usitc.gov/reststop/search", {"keyword": h}, min_gap=1.0)
    rows, stack = [], {}
    for r in json.loads(txt):
        no = (r.get("htsno") or "").replace(".", "")
        desc = re.sub(r"<[^>]+>", "", r.get("description") or "").strip()
        ind = int(r.get("indent") or 0)
        stack = {k: v for k, v in stack.items() if k < ind}
        stack[ind] = desc
        if len(no) == 10 and no.startswith(h):
            rows.append({"hs_code": no, "desc": " > ".join(stack[k] for k in sorted(stack) if k >= 1)[:400],
                         "units": "/".join(r.get("units") or [])})
    return rows


def main():
    d = pd.DataFrame([r for h in HEADINGS for r in heading(h)]).drop_duplicates("hs_code")
    d.to_csv(CLEAN / "us_hts10_desc.csv", index=False)
    print(len(d))


if __name__ == "__main__":
    main()
