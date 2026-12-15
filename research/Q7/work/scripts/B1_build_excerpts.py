#!/usr/bin/env python3
"""Build work/sources/B1-###.txt from passages (B1_passages.py) per mapping lines in scripts/B1_map.txt:
   B1-001: S_g10, S_g5 | optional free-text note after '|'
Line 1 of each excerpt: URL(s) and access date. Run: python3 work/scripts/B1_build_excerpts.py [cand_id ...]"""
import sys, os, re
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import B1_passages as bp
root = os.path.dirname(here)
mp = os.path.join(here, "B1_map.txt")
only = set(sys.argv[1:])
n = 0
for line in open(mp, encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#"): continue
    cid, rest = line.split(":", 1)
    cid = cid.strip()
    if only and cid not in only: continue
    keys, _, note = rest.partition("|")
    keys = [k.strip() for k in keys.split(",") if k.strip()]
    urls = []
    for k in keys:
        u = bp.P[k][0]
        if u not in urls: urls.append(u)
    out = [" ; ".join(urls) + "  | accessed 2026-10-15 (Chrome: get_page_text / pdf.js text)"]
    for k in keys:
        u, label, text = bp.P[k]
        out.append(f"\n=== {label} ===\n{text}")
    if note.strip():
        out.append(f"\n=== Note (B1) ===\n{note.strip()}")
    with open(os.path.join(root, "sources", cid + ".txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    n += 1
print("wrote", n)
