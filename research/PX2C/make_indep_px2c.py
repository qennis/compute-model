"""Lane PX2c (D-RS-PX2C-01): research/PX2/indep_px2c.csv, read last by research/PX2/make_independence.py (whole rows replace the
earlier rounds'). Starts from the rows CTS_INDEPENDENCE_px2.csv holds now (lane PX2b's) for litho_cn.vintage.2021-24 and litho.N_W0.
Status, grade, basis and cts_ifp_sets unchanged. Run from the repository root, then python research/PX2/make_independence.py."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "validation/restructure/px/CTS_INDEPENDENCE_px2.csv"
cur = {r["param_id"]: r for r in csv.DictReader(open(SRC, newline=""))}
cols = list(next(iter(cur.values())).keys())
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline=""))}
LOCREP = {"PT-P-109, PT-P-110 (A)": "PT-P-109, PT-P-110-l1 (A)", "PT-P-112, PT-P-111 (A)": "PT-P-112, PT-P-111-l1 (A)",
          "PT-P-112, PT-P-102 (A)": "PT-P-112, PT-P-102-l1 (A)", "PT-P-118 (B)": "PT-P-118-l1 (B)"}
out = []
for y in ("2021", "2022", "2023", "2024"):
    p = f"litho_cn.vintage.{y}"
    r = dict(cur[p])
    e = ev[f"PX2C-D-OWN-{y}"]
    before = f"{r['our_low']}|{r['our_central']}|{r['our_high']}"
    r.update(our_low=e["low"], our_central=e["value"], our_high=e["high"])
    pe = r["primary_evidence_ids"].replace(f"PX2-D-OWN28-{y} (C)", f"PX2C-D-OWN-{y} (C; supersedes PX2-D-OWN28-{y})")
    for a, b in LOCREP.items():
        pe = pe.replace(a, b)
    r["primary_evidence_ids"] = pe
    r["method"] += ("; the total carried at its inputs' precision (D-RS-PX2C-01): 20-F unit counts exact, Table 8 shares whole percents "
                    "(+/- 0.5 point), the FY2021 chart reading +/- 1 unit; low = total's low - (P90s, j 1.00), high = total's high; one decimal")
    r["diff_and_why"] += (f" [D-RS-PX2C-01: {before} -> {e['low']}|{e['value']}|{e['high']}. {e['derivation']}. Table 8 is printed p. 30 (PDF p. 31), "
                          f"Table 7 printed p. 29 (PDF p. 30): the totals' rows are re-pointed to their locator-corrected -l1 successors.]")
    out.append(r)
r = dict(cur["litho.N_W0"])
b = ev["PX2C-D-NW0-4"]
fx = ev["PX2C-D-NW0-CTSFIX3"]
r.update(our_low=str(round(float(b["low"]))), our_central=str(round(float(b["value"]))), our_high=str(round(float(b["high"]))))
r["primary_evidence_ids"] = (r["primary_evidence_ids"].replace("PX2-D-NW0-3 (C; supersedes PX2-D-NW0-2, AC-11)", "PX2C-D-NW0-4 (C; supersedes PX2-D-NW0-3, which superseded PX2-D-NW0-2)")
                             .replace("PT-P-102/110/111", "PT-P-102/110/111-l1")
                             .replace("PX2-SC-DRY/ALL-2022..2024", "PX2-SC-DRY/ALL-2022..2024-l1")
                             .replace("PX2-D-OWN28-2021..2024, PX2-D-NW0-CTSFIX2 (C)", "PX2C-D-OWN-2021..2024, PX2C-D-NW0-CTSFIX3 (C)"))
assert "PX2C-D-NW0-4" in r["primary_evidence_ids"] and "PX2C-D-NW0-CTSFIX3" in r["primary_evidence_ids"], r["primary_evidence_ids"]
r["method"] = r["method"].replace("2022 0.77 / 0.95 / 1.00, 2023-26 0.90 / 0.95 / 1.00; the pre-2019 high and the 2022 low widened to the CTS-relayed province cross-check, D-RS-PX2-05)",
                                  "2022-26 0.90 / 0.95 / 1.00; the pre-2019 high widened to the CTS-relayed province cross-check, D-RS-PX2-05; 2022's low 0.77 (Table 37's value share) replaced by 0.90 on the Table 28 basis, D-RS-PX2C-01)")
assert "D-RS-PX2C-01" in r["method"], r["method"]
r["diff_and_why"] += (f" [D-RS-PX2C-01: our bracket 328 | 377 | 444 -> {r['our_low']} | {r['our_central']} | {r['our_high']} (PX2C-D-NW0-4): 2022's "
                      f"owner-share low 0.77 came from Table 37's value share of all lithography; on Table 28 the multinational provinces took no "
                      f"immersion-priced imports in 2022 (share 1.00; 2023 0.955, 2024 0.981), so 2022 takes the 2023-26 band 0.90 / 0.95 / 1.00. "
                      f"The CTS-corrected cross-check with 2021-24 at their inputs' precision: {fx['value']} ({fx['low']}-{fx['high']}) "
                      f"(PX2C-D-NW0-CTSFIX3). litho.N_W0 unchanged at 325|383|445; own-central pin 383 vs 377 unchanged.]")
out.append(r)
with open(ROOT / "research/PX2/indep_px2c.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, lineterminator="\n")
    w.writeheader()
    w.writerows(out)
for r in out:
    print(r["param_id"], r["our_low"], r["our_central"], r["our_high"])
