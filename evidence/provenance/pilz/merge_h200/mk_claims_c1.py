"""PILZ-MERGE h200: PMH200-D04-c1 (supersedes PMH200-D04) after the independent check (D-PILZ-MERGE-H200-01a)."""

import csv
from pathlib import Path

HERE = Path(__file__).parent
rows = list(csv.DictReader(open(HERE / "claims_pmh200.csv")))
r = [x for x in rows if x["claim_id"] == "PMH200-D04"][0]
c = dict(r)
c.update(
    claim_id="PMH200-D04-c1",
    supersedes="PMH200-D04",
    high="0.675",
    quantity="Gap between the reported Hong Kong H200 stock and the H200s NVIDIA billed to Chinese buyers but did not deliver (not established as licensed, unbilled stock physically in HK)",
    derivation=r["derivation"].replace(
        "high 0.6 (Reuters) - 0.025 = 0.575",
        "high 0.7 (the row's own high) - 0.025 = 0.675 (D-PILZ-MERGE-H200-01a: was 0.6 - 0.025 = 0.575, inconsistent with h200.hk_stock_m)",
    ),
    notes=(
        "D-PILZ-MERGE-H200-01a (independent check, CHECK.csv 3c, 5c). Robust part: NVIDIA billed at most about 0.165M H200 to China "
        "whatever the price (0.5M would need about USD 6.6k a chip). Not established: that the remaining ~0.41M sit in HK as licensed "
        "unbilled stock. Each HK figure is one anonymous report (C); Reuters does not say they are US-licensed ('approved' is CTS's "
        "gloss); FT says the buyers' stock; chips billed to intermediaries headquartered outside China would not show as China "
        "revenue. " + r["notes"]
    ),
)
assert "0.675" in c["derivation"]
with open(HERE / "claims_pmh200_c1.csv", "w", newline="") as f:
    w = csv.DictWriter(f, list(r.keys()))
    w.writeheader()
    w.writerow(c)
