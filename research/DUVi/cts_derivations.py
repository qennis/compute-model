"""Which of our parameter derivations read evidence that comes from the CTS report (Brown and Khan 2026)?

Writes research/DUVi/cts_derivations.csv, one row per derivation that cites CTS, with a tier:
  direct  : an evidence row it reads has the CTS report itself (the PDF, its text, or its web version) as its source;
  relayed : an evidence row it reads names CTS in its source title, item or locator (CTS relayed from a news source,
            CTS cited beside other sources, or our own reasoning that leans on a CTS note);
  text    : no cited evidence row names CTS, but the derivation's reason text does.
Agreement between our value and the report's on any parameter in this file is not independent.
"""

import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CTS_SOURCES = [
    "L-47085e986e",  # sourcing/CTS_DUV_2026.txt
    "L-5a0123c546",  # research/Q3/work/CTS_DUV_2026.txt
    "L-81b655d020",  # sourcing/CTS_DUV_2026.pdf
    "S-5cdfb0ec5e",  # CTS web version, techstatecraft.org/duv
    "S-9c30a34692",  # rows citing CTS Appendix E beside CSIS
    "S-d74cdd3c6e",  # rows citing CTS Appendix E beside Digitimes
    "T-b181872d3d",
    "T-a7d8ab0fc1",
    "T-2ed89d1138",  # transcribed CTS tables
]
NAMED = re.compile(r"\bCTS\b|Brown|CTS_DUV|Statecraft")


def tier_of_evidence(e: pd.DataFrame) -> pd.Series:
    def one(r: pd.Series) -> str:
        src = " ".join(str(r[c]) for c in ["source_id", "source_ids_extra"])
        if any(s in src for s in CTS_SOURCES):
            return "direct"
        named = " ".join(str(r[c]) for c in ["source_title", "locator", "item"])
        return "relayed" if NAMED.search(named) else ""

    return e.apply(one, axis=1)


def main() -> None:
    e = pd.read_csv(ROOT / "evidence/tables/evidence.csv")
    d = pd.read_csv(ROOT / "evidence/tables/derivations.csv")
    tier = dict(zip(e.evidence_id, tier_of_evidence(e), strict=True))
    grade = dict(zip(e.evidence_id, e.grade, strict=True))
    rows = []
    for _, r in d.iterrows():
        ev = [x for x in str(r.evidence_ids).split(";") if x and x != "nan"]
        hit = [(x, tier.get(x, "")) for x in ev if tier.get(x, "")]
        text = bool(re.search(r"\bCTS\b|Brown|CTS_DUV", str(r.reason)))
        if not hit and not text:
            continue
        t = "direct" if any(k == "direct" for _, k in hit) else ("relayed" if hit else "text")
        rows.append(
            {
                "param_id": r.param_id,
                "method": r.method,
                "tier": t,
                "n_evidence": len(ev),
                "cts_evidence_ids": ";".join(x for x, _ in hit),
                "cts_evidence_grades": ";".join(grade.get(x, "") for x, _ in hit),
            }
        )
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "research/DUVi/cts_derivations.csv", index=False)
    print(len(out), "derivations cite CTS;", out.tier.value_counts().to_dict())


if __name__ == "__main__":
    main()
