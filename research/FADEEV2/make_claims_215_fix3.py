"""Lane parts215 (D-RS-P215-01e): research/FADEEV2/claims_215_fix3.csv: superseding rows (id + "-f1") for the FADE-215 rows whose
source or quote rests only on a briefing .md (Quinn's standing rule: no .md is a data source). The source becomes the person and date
or the outlet as named; quotes not taken from a capture are dropped; every row is flagged UNVERIFIED. Values, grades and depends_on are
kept. Run from the repository root."""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
src = {r["claim_id"]: r for r in csv.DictReader(open(ROOT / "research/FADEEV2/claims_215.csv", encoding="utf-8"))}
cols = list(next(iter(src.values())))
FLAG = ("FLAG UNVERIFIED (P215-01e): no captured source; briefing only (no .md is a data source). Cannot move a value or support a "
        "suggested action. ")
NEW = {
    "FADE-215-84": ("Quinn Ennis, reading of US 2023/0384694 A1, 6 Dec 2026 (briefing; not a captured document)", False),
    "FADE-215-94": ("Quinn Ennis, reading of the U-Precision filings, 6 Dec 2026 (briefing; not a captured document)", False),
    "FADE-215-113": ("Quinn Ennis, judgement on the trade rows, 6 Dec 2026 (briefing; not a captured document)", False),
    "FADE-215-114": ("Quinn Ennis, judgement on which parts bind first, 6 Dec 2026 (briefing; not a captured document)", False),
    "FADE-215-115": ("Quinn Ennis (helper), run-out judgement, 6 Dec 2026, entered at D as main directed (briefing; not a captured "
                     "document)", False),
    "FADE-215-100": ("xunmei365.com (content farm; no URL or capture)", True),
    "FADE-215-101": ("pedaily, citing instrument.com.cn (no URL or capture)", True),
    "FADE-215-111": ("Weibo summary of Aopu's 2025 annual report (no URL or capture)", True),
}
out = []
for cid, (title, drop_quote) in NEW.items():
    r = dict(src[cid])
    n = re.sub(r"^FLAG UNVERIFIED \(P215-01[ab]\):.*?Cannot move a value or support a suggested action\. ", "", r["notes"])
    n = n.replace("Quinn's asml_spare_parts_china.md (6 Dec 2026) ", "Quinn's briefing of 6 Dec 2026, ")
    n = re.sub(r"\(asml_spare_parts_china\.md[^)]*\)", "(briefing)", n)
    assert ".md" not in n and ".md" not in title, cid
    extra = ""
    if drop_quote:
        extra = f" The quote as briefed ('{r['quote']}') is not from a capture and is not stored as a quote."
        r["quote"] = ""
        r["quote_en"] = ""
    r.update(claim_id=cid + "-f1", supersedes=cid, source_title=title,
             notes=FLAG + n + extra + f" Supersedes {cid} (D-RS-P215-01e: no .md as a source).")
    out.append(r)
with open(ROOT / "research/FADEEV2/claims_215_fix3.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader(); w.writerows(out)
print(len(out), "rows")
