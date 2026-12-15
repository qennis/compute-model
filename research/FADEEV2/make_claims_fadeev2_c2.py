"""Lane FADEREACH, D-RS-FADE-06k item 2: superseding rows FADE-212-09/-10/-11-c1 that cite Quinn's hewa.cn re-capture of the Shanghai
headhunter ad (the liepin locators are dead). The capture is committed at sourcing/captures_2026-12-06/54fd098a01a5aa6b.html (listed
in manifest_recapture.csv with its sha256) and put into the evkit store as an external (manual-tier) capture with the same bytes and
sha256, C-25af365b0d8a60e8; the ingest re-checks each quote against it by evkit's locator. The UNVERIFIED flag is dropped.
Writes research/FADEEV2/claims_fadeev2_c2.csv. Run from the repository root."""
import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F = ROOT / "sourcing/captures_2026-12-06/54fd098a01a5aa6b.html"
SHA = "54fd098a01a5aa6b086f6abf5008efcedbef3c56279970b82278cc20f19e9e55"
URL = "https://hewa.cn/positionDetails/lWyjyfKQHx2rWXi_hw1_q_hw1_F1RA_hw2_.html"
CID = "C-25af365b0d8a60e8"
assert hashlib.sha256(F.read_bytes()).hexdigest() == SHA
UNV = " UNVERIFIED ("
rows = [r for r in csv.DictReader(open(ROOT / "research/FADEEV2/claims_fadeev2.csv", encoding="utf-8"))
        if r["claim_id"] in ("FADE-212-09", "FADE-212-10", "FADE-212-11")]
out = []
for r in rows:
    n = dict(r)
    n["claim_id"] = r["claim_id"] + "-c1"
    n["supersedes"] = r["claim_id"]
    n["url"] = URL
    n["source_title"] = r["source_title"].replace("(liepin)", "(hewa.cn re-posting of liepin 78484389)")
    notes = r["notes"].split(UNV)[0]
    n["notes"] = (notes + f" evkit capture {CID} (external capture, manual tier: Quinn's re-capture of 6 Dec, agent-browser outerHTML, "
                  f"2026-12-06T15:27:42-0500). Capture (note 216): sourcing/captures_2026-12-06/54fd098a01a5aa6b.html, sha256 {SHA} "
                  "(manifest_recapture.csv; identical JD to the dead liepin locators 78484389 / 78105383). Supersedes "
                  f"{r['claim_id']}: the capture, its sha256 and the live URL; the UNVERIFIED flag dropped (D-RS-FADE-06k).")
    n["capture_id"] = CID
    out.append(n)
with open(ROOT / "research/FADEEV2/claims_fadeev2_c2.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(out[0]))
    w.writeheader()
    w.writerows(out)
print(len(out), "rows")
