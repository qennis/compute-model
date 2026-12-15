"""Lane FADEDEFAULT, D-RS-FADE-07 item 1 (main's note 219, the condition): check 1 (grid's tier test against dose's) and check 2
(rows in tier O with a verified fab-run quote; listed, never moved). Each quote is re-checked by code: verbatim in its committed
capture (sha256 recomputed; the text read as research/FADEEV2/tier_f_verified.py reads it) and the evidence row citing that capture
and holding the quote (tier_f_verified.check_row). Rows whose evidence has no committed capture are listed with capture 'none'.
D-RS-FADE-07i item 2 (Fable FB-FD-09): regenerated on the final tier ruling (07e / 07f: grid in O; F = dose, handling, the
coupling loop term), citing the verified successor rows in force (FADE-212-10-c3, FADE-212-45-c1, QS-RW-010/016/013-v1,
FADE-216-R02-c2). Writes validation/restructure/fadedefault/CONDITION_CHECKS.csv. Run from the repository root."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/FADEEV2"))
import tier_f_verified as tfv  # noqa: E402

CAP = "sourcing/captures_2026-12-06/54fd098a01a5aa6b.html"
SHA = "54fd098a01a5aa6b086f6abf5008efcedbef3c56279970b82278cc20f19e9e55"
OUT = ROOT / "validation/restructure/fadedefault/CONDITION_CHECKS.csv"
# (check, row, map tier, evidence id, quote (the part read), capture, sha256, verdict, note)
ROWS = [
    ("1 grid tier test", "dose", "F", "FADE-212-10-c3", "定期完成 Overlay、CD、Focus、曝光能量等关键光学参数校准", CAP, SHA,
     "reference: meets the strict test",
     "The test dose met (D-RS-FADE-06k/06l): verbatim in a committed capture, sha256 matching, the evidence row citing that capture "
     "and holding the quote, and the quote saying the fab runs the row's calibration (exposure energy = dose). B, unnamed 12-inch "
     "foundry, mixed fleet; verified (FADE-212-10-c3, independent quote-vs-capture review, D-RS-FADE-07f; recurring, 07e)."),
    ("1 grid tier test", "grid", "O", "FADE-212-09-c2", "工件台精度标定", CAP, SHA,
     "O (D-RS-FADE-07e): the quote passes the capture leg, the row is not Q1's residual class",
     "Same capture and section as dose ('（二）预防性维护 PM 与设备校准管理'), grade B; no verified successor of FADE-212-09 exists "
     "(unverified). Round 1 placed grid in F on this capture leg; the final ruling (D-RS-FADE-07e, main via debate) puts it in O: "
     "'工件台精度标定' sits in a calendar PM list, the in-situ class (a) that Q1's grid row already nets; the residual escapes to the "
     "complete grid calibration with machine-matched wafers (QS-RW-021), condition-triggered, ASML-gated. Grid in F is the state "
     "grid_in_F (FADEDEFAULT_STATES.csv)."),
    ("1 F basis", "handling", "F", "FADE-212-45-c1", "包含工件台、光学模组、真空系统、激光光源、曝光控制系统、载片传输系统全模块日常点检、异常实时响应抢修", CAP, SHA,
     "F: verified successor in force",
     "Daily inspection and emergency repair of every scanner module by the fab-side engineer; verified (independent quote-vs-capture "
     "review, D-RS-FADE-07f; recurring, 07e). B, weak."),
    ("1 F basis", "coupling (loop term)", "F", "QS-RW-010-v1", "现有的机台监控方法（例如bmmo基础量测模型优化监控）通常无法清楚、直观地反映晶圆在该特定位置的套刻精度情况", "", "",
     "F: verified successor in force",
     "The coupling loop term's basis (D-RS-FADE-07f): fab-run machine monitoring (BMMO) by the fab; verified by the lead's "
     "independent quote-vs-capture review (227 lens 5, 6 Dec); A, official."),
    ("1 F basis", "coupling (loop term)", "F", "QS-RW-016-v1", "Path 658 represents the decision to scrap a worn out monitor substrate", "", "",
     "F: verified successor in force",
     "Monitor substrates are reused and scrapped by the fab when worn (the loop's wafers); verified (227 lens 5); A, vendor."),
    ("1 F basis", "coupling (loop term)", "F", "QS-RW-013-v1", "The wafer is re-used a set number of times (e.g., 10-20 times)", "", "",
     "F: verified successor in force",
     "Monitor-wafer reuse (US9177219B2, ASML's patent); verified (227 lens 5); A, vendor. The same page as FADE-216-R02-c2."),
    ("1 F basis", "coupling (loop term)", "F", "FADE-216-R02-c2", "The wafer is re-used a set number of times (e.g., 10-20 times)", "", "",
     "F: verified successor in force",
     "Supersedes FADE-216-R02-c1 (provenance official -> vendor, D-RS-FADE-07g); evkit capture C-4673dbd96c200470; verified "
     "(227 lens 5)."),
    ("2 reachability", "table", "O", "FADE-212-09-c2", "工件台精度标定", CAP, SHA,
     "listed (not moved): the same quote as grid (capture leg passes; FADE-212-09-c2 unverified)",
     "Row 'wafer stage: wafer table and burls' (drift: table flatness, burl wear, clamp-to-table overlay). The quote names the wafer "
     "stage (工件台) as directly as for grid; by the letter of the test table has grid's evidence. Against: accuracy calibration "
     "removes positioning error, not burl wear / flatness, which needs cleaning or a table swap (FADE-216-R01: ASML-grade recovery)."),
    ("2 reachability", "table", "O", "FADE-212-45-c1", "包含工件台、光学模组、真空系统、激光光源、曝光控制系统、载片传输系统全模块日常点检、异常实时响应抢修", CAP, SHA,
     "listed (not moved): fab-run upkeep naming the stage",
     "Daily inspection and emergency repair of every module, the stage named; the basis of handling (verified, FADE-212-45-c1, "
     "D-RS-FADE-07f). Upkeep, not a calibration."),
    ("2 reachability", "clamp", "O", "FADE-212-09-c2", "真空检漏", CAP, SHA,
     "listed (not moved): weak",
     "Row 'clamp ancillaries (CTC wafers, E-pins, edge vacuum)'; vacuum leak checks are fab-run PM in the same ad (and 真空系统 "
     "upkeep, FADE-212-45-c1). Not a clamp calibration. The row's drift_q central is 0 (0|0|0.002): no headline weight."),
    ("2 reachability", "lens_ageing", "O", "FADE-212-09-c2", "完成镜头清洁、光路校准", CAP, SHA,
     "listed (not moved): weak",
     "Lens cleaning and optical-path calibration are fab-run PM in the same ad. The row is 'projection lens: ageing and "
     "manipulators': the lens set-up / manipulator calibration is ASML-run (note 212; the same ad sends major faults and upgrades "
     "to the OEM, FADE-212-11-c1)."),
    ("2 reachability", "level; alignment; reticle", "O", "FADE-212-31-c1", "Current scanner tool health monitoring methods include running BaseLiner to ensure proper tool stability on a periodic basis",
     "sourcing/captures_2026-12-06/ffb60ef452e0c258.html", "ffb60ef452e0c258da526364f32f0bea9e6d2dfce48ac406b9778702f119a2ac",
     "not listed as reach: stability-loop evidence (06m item 2)",
     "Fab-run loop / APC evidence (also W1-199-c1, alignment-shift focus monitoring; W1-250, SMIC overlay feedback to the alignment "
     "system): these rows' drift_q is residual drift AFTER the loop (Q1 bracket 1b), so it cannot move them again (double count)."),
    ("2 reachability", "lens_ageing", "O", "W1-247", "本实用新型的目的在于提供一种镜头清洁工具", "", "",
     "not listed as reach: no committed capture",
     "HLMC utility model (A, verified): in-situ lens cleaning tool, fab-made; also W1-246 (lens haze monitoring reticle, HLMC). "
     "Fab-run lens-contamination upkeep, but no committed capture: fails the strict test's capture leg."),
    ("2 reachability", "lens_ageing", "O", "QS-CAL-025-l1", "lens Zernike control with image tuner", "", "",
     "not listed as reach: CV, C, unverified",
     "A former Intel engineer's LinkedIn profile (captured: efc4a9b9dc66bbf3.html, evkit C-fc08274d2239c2a0; no note-216 capture "
     "line, so not checked here): lens Zernike control by APC (a fab-side correction loop, as 06m item 2); a CV, grade C."),
]


def main():
    out = []
    for chk, row, tier, eid, quote, cap, sha, verdict, note in ROWS:
        if cap:
            r = dict(row=row, tier=tier, evidence_id=eid, quote=quote, capture=cap, capture_sha256=sha)
            prob = tfv.check_row(r)
            ok = "verbatim in capture; evidence row cites it" if not prob else f"FAIL: {prob}"
        else:
            e = tfv.evidence_row(eid)
            ok = "no note-216 capture line on the row (not checked against a capture)" + ("" if e and quote in e["quote"] else f"; quote not in {eid}")
        e = tfv.evidence_row(eid)
        out.append(dict(check=chk, row=row, map_tier=tier, evidence_id=eid, grade=e["grade"] if e else "",
                        verification_status=e["verification_status"] if e else "", quote=quote, capture=cap, capture_sha256=sha,
                        quote_check=ok, verdict=verdict, note=note))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(r["check"], r["row"], r["evidence_id"], r["quote_check"], "|", r["verdict"])


if __name__ == "__main__":
    main()
