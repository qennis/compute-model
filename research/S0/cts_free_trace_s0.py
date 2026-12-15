"""Lane S0 (D-RS-S0-02d): traces every input of levels.stock0_share's legs (Q4's vintage rows for the domestic, smuggled and licensed
streams, research/Q4/vintage_stock.csv, plus the S0 rows), with their depends_on closure, and flags any whose source, url, quote, notes or
derivation names CTS, IFP or TrendForce (source = the row is from them; mention = names them as a cross-check). Q4-D-001-c1 is
not expanded: its stock legs are the vintage rows traced here (its rented-abroad rows are outside the split). Writes validation/restructure/stock0/cts_free_trace_s0.csv; asserts none are flagged."""
import csv
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
E = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
V = list(csv.DictReader((ROOT / "research/Q4/vintage_stock.csv").open()))
PAT = re.compile(r"(?i)\bCTS\b|Center for Technology|China's AI chips|Institute for Progress|\bIFP\b|TrendForce|集邦")
S0_IDS = ["S0-D-001", "S0-D-002", "S0-D-003", "S0-D-004", "S0-P-001", "S0-P-003"]


def closure(ids):
    seen, st = [], list(ids)
    while st:
        i = st.pop().strip()
        if not i or i in seen:
            continue
        seen.append(i)
        if i in E.index and i != "Q4-D-001-c1":     # Q4's whole table (incl. the rented-abroad rows the split excludes): its stock legs
            st += [x for x in re.split(r"[;, ]+", E.loc[i, "depends_on"]) if x]
    return seen


rows, used = [], {}
for n, r in enumerate(V, start=2):
    if r["stream"] not in ("domestic", "smuggled", "licensed"):
        continue
    for i in [x.strip() for x in r["claim_ids"].split(";") if x.strip()]:
        used.setdefault(i, []).append(f"vintage row {n} ({r['stream']})")
for i in S0_IDS:
    used.setdefault(i, []).append("S0 row")
for i in closure(list(used)):
    if i not in E.index:
        rows.append(dict(id=i, in_evidence="no", grade="", source_title="", used_by=";".join(used.get(i, ["dependency"])), flag="not an evidence id"))
        continue
    x = E.loc[i]
    text = " ".join(x[c] for c in ("source_title", "url", "quote", "notes", "derivation"))
    rows.append(dict(id=i, in_evidence="yes", grade=x["grade"], source_title=x["source_title"][:120],
                     used_by=";".join(used.get(i, ["dependency"])), flag=("source is CTS/IFP/TrendForce" if PAT.search(x["source_title"] + " " + x["url"]) else
                           "mentions (cross-check text)" if PAT.search(text) else "")))
out = ROOT / "validation/restructure/stock0/cts_free_trace_s0.csv"
pd.DataFrame(rows).sort_values("id").to_csv(out, index=False, lineterminator="\n")
ev = [r for r in rows if r["in_evidence"] == "yes"]
flagged = [r["id"] for r in rows if r["flag"].startswith("source")]
mention = [r["id"] for r in rows if r["flag"].startswith("mentions")]
print(f"{len(ev)} evidence ids traced; source flagged {flagged}; mentions only {mention}; non-evidence citations {[r['id'] for r in rows if r['in_evidence'] == 'no']}")
assert not flagged
