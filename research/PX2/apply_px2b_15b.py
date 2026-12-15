"""Lane PX2b, D-RS-PX2-15b (Fable F-02, F-04, F-05, F-06): text-only edits to evidence/tables/derivations.csv. Appends correction tags
to the reasons of litho_cn.vintage.2021-26 and re-points PX2-SC-SCOPE-2 / -3 to their locator-corrected successors (-q1). No args,
values or methods change. Run once from the repository root."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "evidence/tables/derivations.csv"
rows = list(csv.DictReader(open(P, newline="")))
cols = list(rows[0].keys())
TAG = "[lane PX2b, D-RS-PX2-15b, 2026-12-06: "
F05 = ("F-05: 'sales to PRC-based semiconductor facilities' (PX2-SC-SCOPE-1, printed p. 15) is the committee's wording for the toolmakers' "
       "revenue charts, not for the Table 7 / Table 8 unit series, which say 'to China' / 'to the PRC'. That the unit series cover all of China, "
       "multinational fabs included, is our reading (SCOPE-2's 36% equal to ASML's China region, W2-002; SCOPE-3's 'sales specific to China'), "
       "not the committee's words. F-06: SCOPE-2 / -3 re-pointed to their locator-corrected successors (-q1: printed p. 30; endnote 113, printed p. 49). Values unchanged.]")
ADD = {
    "litho_cn.vintage.2025": ("F-02: the cross-check above used CTS Table 37's value share (0.97), the basis D-RS-PX2-15 replaced. On Table 28 the "
                              "multinational provinces took 0 (0-1) immersion-priced imports in 2025 (Jiangsu 0/0/1; Shaanxi, Liaoning 0), so the "
                              "Chinese-owned cross-check is about 94.6 (71-118), not 92. F-04: the route is a cross-check, not a second input; the "
                              "status is cts_only_no_primary_found (the value reads CTS alone). Value 94 unchanged.]"),
    "litho_cn.vintage.2026": ("F-02: the 0.968 above is CTS Table 37's value share, the basis D-RS-PX2-15 replaced. On Table 28 the multinational "
                              "provinces took 0 in 2026Q1, so the Chinese-owned cross-check is about 55.7 (37-80), not 53.9. Value 58 unchanged.]"),
}
for y in ("2021", "2022", "2023", "2024"):
    ADD[f"litho_cn.vintage.{y}"] = F05
REPOINT = {"PX2-SC-SCOPE-2": "PX2-SC-SCOPE-2-q1", "PX2-SC-SCOPE-3": "PX2-SC-SCOPE-3-q1"}
n_t = n_e = 0
for r in rows:
    if r["param_id"] in ADD and TAG not in r["reason"]:
        r["reason"] += " " + TAG + ADD[r["param_id"]]; n_t += 1
    ids = r["evidence_ids"].split(";")
    new = [REPOINT.get(i, i) for i in ids]
    if new != ids:
        r["evidence_ids"] = ";".join(new); n_e += 1
        if r["param_id"] == "litho.N_W0" and TAG not in r["reason"]:
            r["reason"] += " " + TAG + "F-06: SCOPE-2 / -3 re-pointed to their locator-corrected successors (-q1). Values unchanged.]"
with open(P, "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, quoting=csv.QUOTE_ALL, lineterminator="\n"); w.writeheader(); w.writerows(rows)
print("reasons tagged", n_t, "evidence_ids re-pointed", n_e)
