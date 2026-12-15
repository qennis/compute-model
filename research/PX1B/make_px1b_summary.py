"""Lane PX1b (D-RS-PX1B-01 item 6; main's note 199): the per-row before / after table and the status counts across all px files.
Before = restructure/integration 3ca1e868 (the round's base), after = the tree. Writes validation/restructure/px/px1b_rows.csv and
validation/restructure/px/px1b_status_counts.csv. The headline effect is validation/restructure/px/px1b_effect.csv
(pipeline.restructure.pt_headline). Run from the repository root: python research/PX1B/make_px1b_summary.py
"""
import collections
import csv
import io
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "3ca1e868"
PX = ROOT / "validation/restructure/px"
DEC = {"west_core.cn_sales.2024": "D-RS-PX1B-02", "west_core.cn_sales.2025": "D-RS-PX1B-02", "west_core.cn_sales.2026": "D-RS-PX1B-02"}


def show(path):
    return subprocess.run(["git", "show", f"{BASE}:{path}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def rows(text, key):
    return {r[key]: r for r in csv.DictReader(io.StringIO(text))}


old_p, new_p = rows(show("params/west_core.csv"), "param"), rows((ROOT / "params/west_core.csv").read_text(), "param")
old_g = rows(show("evidence/tables/parameter_grades.csv"), "param_id")
new_g = rows((ROOT / "evidence/tables/parameter_grades.csv").read_text(), "param_id")
old_i = rows(show("validation/restructure/px/CTS_INDEPENDENCE_px1.csv"), "param_id")
new_i = rows((PX / "CTS_INDEPENDENCE_px1.csv").read_text(), "param_id")
scope = [r["param_id"] for r in csv.DictReader(open(ROOT / "research/PX1B/indep_px1b.csv", encoding="utf-8"))]
v = lambda r: "|".join(r[k] for k in ("value_low", "value_central", "value_high"))  # noqa: E731
out = [dict(param_id=p, before=v(old_p[p]), after=v(new_p[p]), status_before=old_i[p]["status"], status_after=new_i[p]["status"],
            grade_before=old_g[p]["grade"], grade_after=new_g[p]["grade"], decision=DEC.get(p, "D-RS-PX1B-03 (kept)"),
            value_changed=v(old_p[p]) != v(new_p[p])) for p in scope]
with open(PX / "px1b_rows.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(out)
cnt = []
for tag, get in (("before " + BASE, lambda n: show(f"validation/restructure/px/{n}")), ("after", lambda n: (PX / n).read_text())):
    c = collections.Counter()
    for n in ("CTS_INDEPENDENCE_px1.csv", "CTS_INDEPENDENCE_px2.csv", "CTS_INDEPENDENCE_px3.csv"):
        c.update(r["status"] for r in csv.DictReader(io.StringIO(get(n))))
    cnt.append(dict(state=tag, independent=c["independent"], cts_as_one_of_several=c["cts_as_one_of_several"],
                    cts_only_no_primary_found=c["cts_only_no_primary_found"], total=sum(c.values())))
with open(PX / "px1b_status_counts.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(cnt[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(cnt)
for r in out:
    print(r)
print(cnt)
