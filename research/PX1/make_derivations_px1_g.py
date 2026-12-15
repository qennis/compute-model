"""Lane PX1, D-RS-PX1-09 (the adversary round, restructure/adv-claims 0fdf297a): text, labels and evidence ids in
evidence/tables/derivations.csv; no formula, value or grade changes.

- AC-01 / AC-09, west_core.sales.2022-27: move_basis names the other designers' rows and states the two parts separately (NVIDIA's
  unit statements B, not A); the reason's opening and the 2027 PERT sentence say B; a segment states the year's non-NVIDIA share;
  the anchored price rows PX1-P-211..-218 are read through their -g1 rows (notes corrected), with the census rule's record.
- AC-08, west_core.n3_eff: NVIDIA's 40K Rubin GPUs in 100 MW (PX1-P-240..-242) added to the evidence, the reason and the grade-cap
  reason; central unchanged.
- AC-10: four derivations citing a superseded id of another grade are repointed to the successor, with the census rule's record.
Then: python -m pipeline.derivations.generate --write (writes params' notes and parameter_grades), --check.
Run from the repository root: python research/PX1/make_derivations_px1_g.py
"""
import csv
import json
from pathlib import Path

from pipeline.derivations.methods import formula_value

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "evidence/tables/derivations.csv"
TAG = "[lane PX1, D-RS-PX1-09]"
MARK = "Census rule (phase 8, CONVENTIONS.md section 2)"
rows = list(csv.DictReader(open(PATH, newline="", encoding="utf-8")))
cols = list(rows[0].keys())
by = {r["param_id"]: r for r in rows}
assert not any(TAG in r["reason"] for r in rows), "already applied"


def ids_replace(s, old, new):
    return ";".join(new if x == old else x for x in s.split(";") if x)


# --- AC-01 / AC-09: the sales rows --------------------------------------------------------------------------------------------
OTHERS = {"n22", "n23", "n24", "n25", "h1n", "bq1", "bq2", "bq3", "bq4"}
OTHER_IDS = {2022: ["PX1-P-040"], 2023: ["PX1-P-041"], 2024: ["PX1-P-042"], 2025: ["PX1-P-043"],
             2026: ["PX1-P-045", "PX1-P-108", "PX1-P-220", "PX1-P-221", "PX1-P-222", "PX1-P-223", "PX1-P-224-g1", "PX1-P-225"]}
OTHER_IDS[2027] = OTHER_IDS[2026]
OTHER_TXT = {y: "AMD, Google TPU and Amazon Trainium on Epoch's per-chip rows alone (B, " + OTHER_IDS[y][0] + ")" for y in range(2022, 2026)}
OTHER_TXT[2026] = OTHER_TXT[2027] = (
    "Epoch's others on its rows alone (B, PX1-P-045: H1 2026; H2 grown as NVIDIA's, the lane's step) and Broadcom's non-Google "
    "XPUs (Broadcom's guide A, PX1-P-108 / -220..-222; XPU share as Epoch relays it B, -223; HSBC's Google share C, -224-g1)")
SUPER = {f"PX1-P-{n}": f"PX1-P-{n}-g1" for n in range(211, 219)}
REWORD = [
    ("NVIDIA's own unit statements (A: the CEO at GTC Washington",
     "NVIDIA's own unit statements (B since D-RS-PX1-07, read through Investing.com's machine transcript of the keynote: the CEO at "
     "GTC Washington"),
    ("excluding China, PX1-P-201;", "excluding China, PX1-P-201-g1;"),
    ("first 3.5 quarters of production, PX1-P-202)", "first 3.5 quarters of production, PX1-P-202-g1)"),
    ("(A revenue and outlook, A unit statements)", "(A revenue and outlook, B unit statements)"),
]
cum = {}
for y in range(2022, 2028):
    r = by[f"west_core.sales.{y}"]
    a = json.loads(r["args"])
    env = {k: v[1] for k, v in a["inputs"].items()}
    zero = {k: 0 for k in env if k in OTHERS}
    share = {lvl: 1 - formula_value(f, {**env, **zero}) / formula_value(f, env) for lvl, f in a["formula"].items()}
    nv = formula_value(a["formula"]["central"], {**env, **zero})
    cum[y] = (nv, formula_value(a["formula"]["central"], env))
    for k, v in a["inputs"].items():
        if v[0] in SUPER:
            v[0] = SUPER[v[0]]
    used = [x for x in SUPER if x in r["evidence_ids"].split(";")]
    for old in used:
        r["evidence_ids"] = ids_replace(r["evidence_ids"], old, SUPER[old])
    mb = a["move_basis"]
    mb["evidence_ids"] = mb["evidence_ids"] + [x for x in OTHER_IDS[y] if x not in mb["evidence_ids"]]
    mb["independent"] = (
        "NVIDIA part: its filed Data Center compute revenue and outlook (A) over a revenue per B300e anchored on NVIDIA's own unit "
        "statements (B: the keynotes read through a machine-transcript relay, PX1-P-201-g1 / -202-g1); Epoch's prices and mix (B) "
        "only split between the unit anchors. Other designers, " + f"{share['central']:.0%}" + " of the year's units: "
        + OTHER_TXT[y] + ". Neither part rests on TrendForce, CTS's base; the other designers' part rests on one B secondary "
        "(D-RS-PX1-09: the range rule applied per component, an open item for the lead)")
    for o, n in REWORD:
        r["reason"] = r["reason"].replace(o, n)
    assert "unit statements (A" not in r["reason"] and "A unit statements" not in r["reason"], y
    sh = (f"{share['central']:.1%}" if y < 2027 else
          f"{share['low']:.1%} / {share['central']:.1%} / {share['high']:.1%} at low / central / high, through 2026's ratio")
    r["reason"] += (
        f" {TAG} Basis, stated (adversary AC-01 / AC-09): with the other designers' inputs set to zero the formula gives NVIDIA "
        f"{nv:,.0f} B300e, so the other designers are {sh} of the value: " + OTHER_TXT[y] + ". That part rests on one B secondary, "
        "while west_core.cn_sales, us_share and allies_share keep CTS's values because one B secondary cannot move a central; the "
        "difference relied on is that CTS gives no designer split to keep for this component, and the rule's reading per component is "
        "an open item for the lead (D-RS-PX1-09 item 1). NVIDIA's unit statements are B (PX1-P-201-g1 / -202-g1), not A as this "
        "reason's opening said before. " + MARK + ": reads "
        + "; ".join(f"{SUPER[o]}, which supersedes {o} (QAG: notes only, 'NVIDIA's unit statements (A)' -> (B); values unchanged)"
                    for o in used) + ".")
    r["args"] = json.dumps(a, ensure_ascii=False)
stock = sum(cum[y][0] for y in range(2023, 2027)) + cum[2022][0] / 4, sum(cum[y][1] for y in range(2023, 2027)) + cum[2022][1] / 4
print("non-NVIDIA share of 2022Q4-2026 sales (2022 at a quarter): %.1f%%" % (100 * (1 - stock[0] / stock[1])))

# --- AC-08: west_core.n3_eff --------------------------------------------------------------------------------------------------
r = by["west_core.n3_eff"]
a = json.loads(r["args"])
r["evidence_ids"] += ";PX1-P-240;PX1-P-241;PX1-P-242"
a["grade_cap"]["reason"] += ("; NVIDIA's own at-scale figure (40K Rubin GPUs in 100 MW with MaxLPS, PX1-P-240..-242) implies 2.76-3.51 "
                             "on an unstated power basis")
r["args"] = json.dumps(a, ensure_ascii=False)
r["reason"] += (
    f" {TAG} Adversary AC-08: NVIDIA's own Vera Rubin page, the source of the 17.5 PFLOPS, also gives '40K NVIDIA Rubin GPUs with "
    "MaxLPS' and 'GPUs in 100 MW 40K GPUs' (PX1-P-240): 2.5 kW of factory power a Rubin GPU (PX1-P-241). Against the model's GB300 "
    "base that is 2.76 (100 MW read as IT power, 142 / 72 = 1.97 kW a GPU) to 3.51 (read as facility power, west_core.kw_per_b300e "
    "2.51) compute per kW (PX1-P-242, B); Lenovo's MaxQ rack (187 kW) gives 2.66. It lies inside 1.5 | 2.2 | 3.5 and is not used for "
    "the central: MaxLPS is a power-managed operating point, the page does not say what the 100 MW includes, so the reading is a "
    "range on an unstated basis rather than a like-for-like point, and 2.2 compares maximum rack power with maximum rack power. Under "
    "the range rule it neither moves the central nor widens the range; the central may be low (a move to about 2.8 would be of the "
    "order of +2% on US powered H100e in 2027Q4, D-RS-PX1-03's scaling; not run).")

# --- AC-10: superseded ids of another grade -----------------------------------------------------------------------------------
FIX = {"west_core.ship_growth_yr": ("USC1-SUPPLY-005", "USC1-SUPPLY-005-c1", "USC1: grade B -> C, Goldman Sachs's figure relayed by "
                                    "TrendForce News, one secondary relaying another; TrendForce is also CTS's base"),
       "west_core.hbm_spare": ("USC1-SUPPLY-002", "USC1-SUPPLY-002-c1", "USC1: grade B -> C, TSMC's remarks relayed by TrendForce News"),
       "west_core.wafer_spare": ("USC1-SUPPLY-002", "USC1-SUPPLY-002-c1", "USC1: grade B -> C, TSMC's remarks relayed by TrendForce News"),
       "west.yttrium.sub_end_yr": ("PW-YTT-047", "PWX-015", "MINI: grade C -> B, the report's full text captured in place of a search "
                                   "snippet")}
for pid, (old, new, why) in FIX.items():
    r = by[pid]
    assert old in r["evidence_ids"].split(";") and new not in r["evidence_ids"].split(";"), pid
    r["evidence_ids"] = ids_replace(r["evidence_ids"], old, new)
    assert old not in r["args"], pid
    r["reason"] += (f" {TAG} Adversary AC-10: the row cited {old}, superseded by {new} at another grade (its collection is not one the "
                    f"census rule carries, so the rule's check did not catch it). {MARK}: reads {new}, which supersedes {old} ({why}; "
                    "values unchanged). Judgement row: value and grade unchanged.")

with open(PATH, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print("derivations written")
