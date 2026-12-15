"""Lane FADEREACH (D-RS-FADE-06d item 4): the second batch of superseding rows <id>-c1, for the FADEEV2 rows that gained a capture
when Quinn's capture folder was complete (manifest_retry*, manifest_archive, ...). Reads the mechanical check's result
(validation/restructure/fadereach/FADEEV2_CAPTURES.csv, research/FADEEV2/quote_check_manifest.py): a row gets a -c1 here only if it has
none yet, its capture's sha256 was recomputed equal and its quote was found mechanically. Copies the committable captures (not PDFs,
not private) into sourcing/captures_2026-12-06/. Writes research/FADEEV2/claims_fadeev2_c1b.csv.
Run from the repository root:  <py> research/FADEEV2/make_claims_fadeev2_c1b.py"""
import csv
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(os.path.expanduser("$MATCH_COMMS_DIR/inbox/captures_2026-12-06"))
UNV = (" UNVERIFIED (not captured by this lane through evkit, or the capture does not hold the quote by evkit's locator; quote as read "
       "by Quinn; awaits the sourcing/captures_2026-12-06 manifest): cannot move a value or support a tier.")
cap = {r["base"]: r for r in csv.DictReader(open(ROOT / "validation/restructure/fadereach/FADEEV2_CAPTURES.csv", encoding="utf-8"))}
done = {r["supersedes"] for r in csv.DictReader(open(ROOT / "research/FADEEV2/claims_fadeev2_c1.csv", encoding="utf-8"))}
rows = list(csv.DictReader(open(ROOT / "research/FADEEV2/claims_fadeev2.csv", encoding="utf-8")))
out = []
for r in rows:
    c = cap[r["claim_id"]]
    if r["claim_id"] in done or c["sha_ok"] != "True" or not c["status"].startswith("found") or c["in_unverified_md"] == "True":
        continue
    git = c["in_git"] == "True"
    if git:
        shutil.copy2(SRC / Path(c["capture"]).name, ROOT / c["capture"])
    n = dict(r, claim_id=r["claim_id"] + "-c1", supersedes=r["claim_id"])
    n["notes"] = (r["notes"].replace(UNV, "") + f" Capture (note 216): {c['capture']}{'' if git else ' (private, not in git)'}, sha256 "
                  f"{c['sha256']} (recomputed); quote {c['status']} mechanically ({c['extractor']}). Supersedes {r['claim_id']}: adds the "
                  "capture path and sha256 only.")
    out.append(n)
with open(ROOT / "research/FADEEV2/claims_fadeev2_c1b.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(rows[0].keys()))
    w.writeheader()
    w.writerows(out)
print(len(out), "rows:", " ".join(r["claim_id"] for r in out))
