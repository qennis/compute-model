"""Lane FADEREACH, D-RS-FADE-06l items 2, 4, 5: rows that state their tier role (the basis of a scanner_q1 row's tier-F membership,
research/FADEEV2/tier_map.csv) and cite the committed capture the map verifies:
- FADE-212-10-c2 (dose) supersedes -c1: the same quote and capture (hewa.cn, C-25af365b0d8a60e8), its tier role stated;
- FADE-212-25-c2 (matching, matching_up) supersedes -c1: the committed sourcing/captures_2026-12-06/9da73a51df0824da.html (Quinn's
  capture of the same URL, put into evkit as external capture C-8622b9dec5e80f7c with its original sha256), its tier role stated;
- FADE-212-45 / -46 (handling, new): the hewa.cn ad's sentences naming the wafer-handling system and handler (robot) faults.
Writes research/FADEEV2/claims_fadeev2_c3.csv. Run from the repository root."""
import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CAP = {"hewa": ("C-25af365b0d8a60e8", "sourcing/captures_2026-12-06/54fd098a01a5aa6b.html",
                "54fd098a01a5aa6b086f6abf5008efcedbef3c56279970b82278cc20f19e9e55"),
       "bebee": ("C-8622b9dec5e80f7c", "sourcing/captures_2026-12-06/9da73a51df0824da.html",
                 "9da73a51df0824daf61e4d7cc72f9007152081587316c96d0e52b1c122cd3460")}
for _cid, f, sha in CAP.values():
    assert hashlib.sha256((ROOT / f).read_bytes()).hexdigest() == sha
ROLE = ("Tier role (D-RS-FADE-06l): the BASIS of svc.scanner_q1 tier-F membership for row(s) {rows} in research/FADEEV2/tier_map.csv "
        "(main's per-row rule: a captured quote says the fab runs that row's calibration or upkeep); the tier decides which rows "
        "svc.scanner_q1.reach_F.* reaches. It narrows no range and moves no central of its own.")


def capnote(k):
    cid, f, sha = CAP[k]
    return f" evkit capture {cid}. Capture (note 216): {f}, sha256 {sha} (committed)."


src = {r["claim_id"]: r for f in ("claims_fadeev2_c2.csv", "claims_fadeev2_c1.csv")
       for r in csv.DictReader(open(ROOT / "research/FADEEV2" / f, encoding="utf-8"))}
out = []
r = dict(src["FADE-212-10-c1"], claim_id="FADE-212-10-c2", supersedes="FADE-212-10-c1", capture_id=CAP["hewa"][0])
r["notes"] = ("Lane FADEREACH, D-RS-FADE-06 (note 212; Quinn's asml_calibration_who_can_run.md section 5). B (one unnamed 12-inch "
              "foundry; mixed ASML / Nikon / KrF / i-line fleet): weak. " + ROLE.format(rows="dose") + capnote("hewa")
              + " Supersedes FADE-212-10-c1: its tier role stated.")
out.append(r)
r = dict(src["FADE-212-25-c1"], claim_id="FADE-212-25-c2", supersedes="FADE-212-25-c1", capture_id=CAP["bebee"][0])
r["notes"] = ("Lane FADEREACH, D-RS-FADE-06 (note 212; Quinn's asml_calibration_who_can_run.md section 4). A (the fab's own job ad). "
              + ROLE.format(rows="matching, matching_up") + capnote("bebee")
              + " Supersedes FADE-212-25-c1: cites the committed capture the tier map verifies (the -c1's raw-layer evkit payload, sha "
              "7d5747a9..., is another capture of the same URL holding the same quote), and states its tier role.")
out.append(r)
base = dict(src["FADE-212-10-c1"], supersedes="", capture_id=CAP["hewa"][0])
for cid, quote, en, what in (
        ("FADE-212-45", "包含工件台、光学模组、真空系统、激光光源、曝光控制系统、载片传输系统全模块日常点检、异常实时响应抢修",
         "including the wafer stage, optical modules, vacuum system, laser source, exposure control system and wafer-handling (load / "
         "transfer) system: daily inspection of every module and real-time emergency repair of faults",
         "Fab-side scanner duties: daily inspection and emergency repair of every module, the wafer-handling system named"),
        ("FADE-212-46", "机械手报错等软硬件故障，完成根因分析、维修闭环",
         "hardware and software faults such as handler-robot errors: root-cause analysis and closed-loop repair",
         "Fab-side scanner duties: handler (robot) faults diagnosed and repaired by the fab")):
    out.append(dict(base, claim_id=cid, quote=quote, quote_en=en, quantity=what, item="fab-run wafer-handling upkeep (qualitative)",
                    notes=("Lane FADEREACH, D-RS-FADE-06l item 2. B (the same unnamed-foundry headhunter ad as FADE-212-09/10/11; "
                           "weak, as dose). " + ROLE.format(rows="handling") + capnote("hewa"))))
with open(ROOT / "research/FADEEV2/claims_fadeev2_c3.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(out[0]))
    w.writeheader()
    w.writerows(out)
print(len(out), "rows")
