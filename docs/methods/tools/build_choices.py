#!/usr/bin/env python3
"""Builds docs/methods/CHOICES.csv: every modelling choice (each key of the canonical run's `model:` block, plus the structural
choices in choices_manual.csv), its options, where it is set and read, its records, and the y4 headline under each alternative
that some existing output computed.

Run from anywhere:  python3 docs/methods/tools/build_choices.py [--run runs/p6-4199c1bd08bb] [--review <runs_review dir>]
Reads only (nothing is run). Needs pandas + pyarrow for the robustness draws (the repo's uv environment has them):
    uv run --offline python docs/methods/tools/build_choices.py

Flag rows:
  default        the canonical value
  options        values seen in the code (.get(flag, d) defaults and ==, !=, in (...) comparisons on lines naming the flag) and in
                 the config's variants
  where_set      runs/<run>/config.yaml model.<flag> (line) + the first model/*.py lines that read it
  rationale_ids  decision / deviation / fix ids in comments within 4 lines of where the code reads it, and the deviation ids of
                 analysis_plan/deviations.yaml whose flag_or_variant or change names the flag
  variants       config variants that set the flag to another value, and which of them the canonical run ran (ROBUSTNESS.csv specs),
                 plus counsel readings (counsel_readings8b.csv settings) that set it

Result columns (the headline basis: relative delay, installed compute, months, median over the run's 1,000 draws, M vs TC, hold,
no reallocation, p central, SMIC op defect, C-B-slow, bottleneck rule min, 16 quarters after the draw's cut = y4):
  y4_default                 the default's y4 median (p6_robustness_draws.parquet, spec default, bottleneck min)
  y4_alternatives            "name=value: median (paired median change vs default)" for each alternative an output computed:
                             robustness specs (same draws, same basis); bottleneck rules; certification scenarios and BIS
                             responses (cert_headline8b.csv); held-row slices (held_slices.csv); TC depth slices; counsel readings
                             whose settings set the flag; side runs in the runs_review folder (stated basis; different draws/basis
                             where noted)
  y4_default_mix, y4_alternatives_mix   the same robustness-spec numbers on M-mix (the AI fabs reprioritise their other lines), where
                             reallocation flags act (on M they move nothing by construction)
  y4_source                  the files the numbers come from
  alternative_computed       yes | no (alternative defined, no output) | n/a (no alternative exists)
"""

import argparse
import csv
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--repo", default=str(HERE.parents[2]))
ap.add_argument("--run", default="runs/p6-4199c1bd08bb")
ap.add_argument(
    "--review",
    default=str(HERE.parents[3] / "MATCH_notes" / "runs_review"),
    help="side-run folder with round1..3/RESULTS.csv (outside the repo; skipped if absent)",
)
ap.add_argument("--out", default=str(HERE.parent / "CHOICES.csv"))
a = ap.parse_args()
REPO = Path(a.repo)
RUN = REPO / a.run
RUN_ID = RUN.name
ID = re.compile(r"\b(D-HC-\d+|D\d{3}|FIX-\d{3}[a-z]?|FX\d+|MOD-W\d|decision \d+|Q\d{1,3}\b|AR\d+ [FM]\d+|FE\d+-\d+|ADJ-\d+)")

cfg_text = (RUN / "config.yaml").read_text()
cfg = yaml.safe_load(cfg_text)
model = cfg["model"]
variants = cfg["variants"]
lines = cfg_text.splitlines()
cfg_line = {}
in_model = False
for i, ln in enumerate(lines, 1):
    if re.match(r"^model:", ln):
        in_model = True
        continue
    if in_model and re.match(r"^\S", ln):
        break
    m = re.match(r"  (\w+):", ln)
    if in_model and m and m.group(1) not in cfg_line:
        cfg_line[m.group(1)] = i
var_line = {}
in_var = False
for i, ln in enumerate(lines, 1):
    if re.match(r"^variants:", ln):
        in_var = True
        continue
    if in_var and re.match(r"^\S", ln):
        break
    m = re.match(r"  (\w+):", ln)
    if in_var and m:
        var_line.setdefault(m.group(1), i)

canon_specs = set()
with open(RUN / "ROBUSTNESS.csv") as f:
    for r in csv.DictReader(f):
        canon_specs.add(r["spec"])
counsel = defaultdict(set)
counsel_y4 = {}
with open(RUN / "counsel_readings8b.csv") as f:
    for r in csv.DictReader(f):
        try:
            s = json.loads(r["settings"] or "{}")
        except json.JSONDecodeError:
            s = {}
        for k, v in s.items():
            counsel[k].add(f"{r['question']}:{r['reading']}={v}")
            if (r["regime"], r["policy"], r["allied"], r["retaliation"], r["q_since_cut"]) == ("hold", "none", "M", "TC", "16"):
                counsel_y4[(k, r["question"], r["reading"])] = (json.dumps(v) if isinstance(v, (dict, list)) else str(v), float(r["p50"]), r["held"])

# ---- the y4 numbers -------------------------------------------------------------------------------------------------------------
import pandas as pd  # noqa: E402

COL = "M|TC|installed|16"
COLMIX = "M-mix|TC|installed|16"  # the same, with the mix reallocation (reallocation flags act only where a policy reallocates)
d = pd.read_parquet(RUN / "p6_robustness_draws.parquet", columns=["draw", "bottleneck_mode", "spec", COL, COLMIX])
pv = d.pivot_table(index="draw", columns=["bottleneck_mode", "spec"], values=COL)
pvx = d[d.bottleneck_mode == "min"].pivot_table(index="draw", columns="spec", values=COLMIX)
base = pv[("min", "default")]
Y4_DEFAULT = float(base.median())
Y4_DEFAULT_MIX = float(pvx["default"].median())
SPEC = {s: (float(pv[("min", s)].median()), float((pv[("min", s)] - base).median())) for s in sorted({c[1] for c in pv.columns})}
SPECX = {s: (float(pvx[s].median()), float((pvx[s] - pvx["default"]).median())) for s in pvx.columns}
BN = {m: (float(pv[(m, "default")].median()), float((pv[(m, "default")] - base).median())) for m in ("min", "ces", "yield")}
SRC_R = f"{a.run}/p6_robustness_draws.parquet"


def rows_of(name):
    with open(RUN / name) as f:
        return list(csv.DictReader(f))


CERT = {
    (r["response"], r["cert"]): float(r["p50"])
    for r in rows_of("cert_headline8b.csv")
    if (r["regime"], r["policy"], r["allied"], r["retaliation"], r["q_since_cut"]) == ("hold", "none", "M", "TC", "16")
}
HELD = defaultdict(list)
for r in rows_of("held_slices.csv"):
    if (r["regime"], r["policy"], r["allied"], r["retaliation"], r["q_since_cut"]) == ("hold", "none", "M", "TC", "16") and r["setting"] != "drawn":
        HELD[r["block"]].append((r["setting"], float(r["p50"]), float(r["paired_median_change"])))
DEPTH = [
    (r["setting"], float(r["p50"]))
    for r in rows_of("depth_slices.csv")
    if (r["regime"], r["policy"], r["allied"], r["retaliation"], r["q_since_cut"]) == ("hold", "none", "M", "TC", "16") and r["setting"] != "drawn"
]
SLICES = {}
for r in rows_of("headline_grid6.csv"):
    if (r["regime"], r["policy"], r["allied"], r["retaliation"], r["series"], r["q_since_cut"], r["cert"]) == (
        "hold",
        "none",
        "M",
        "TC",
        "relative_installed",
        "16",
        "C-B-slow",
    ):
        SLICES[(r["p"], r["smic_op"])] = float(r["p50"])

REVIEW = {}
rv = Path(a.review) / "round3" / "RESULTS.csv"
if rv.exists():
    for r in csv.DictReader(open(rv)):
        if r["basis"].startswith("S4281") and r["year"] == "4" and r["measure"] == "installed" and r["fab_response"] == "none":
            REVIEW[(r["item"], r["clock"], r["retaliation"])] = float(r["median"])


def f2(x):
    return f"{x:.2f}"


def spec_txt(s, v=None, table=None):
    m, c = (table or SPEC)[s]
    return f"{s}{'=' + v if v is not None else ''}: {f2(m)} (paired {c:+.2f})"


# alternatives reported by other steps of the canonical run or side runs, by flag
def other_results(flag):
    out, src = [], []
    if flag == "bottleneck_mode":
        out += [f"{m}: {f2(BN[m][0])} (paired {BN[m][1]:+.2f})" for m in ("ces", "yield")]
        src.append(SRC_R)
    if flag == "cert_scenario":
        out += [f"{c}: {f2(CERT[('unspecified', c)])}" for c in ("C-A", "C-B-fast", "C-B-partial", "C-none") if ("unspecified", c) in CERT]
        src.append(f"{a.run}/cert_headline8b.csv")
    if flag == "bis_response":
        out += [f"{r} (C-B-slow): {f2(CERT[(r, 'C-B-slow')])}" for r in ("R-direct", "R-component", "R-slow") if (r, "C-B-slow") in CERT]
        src.append(f"{a.run}/cert_headline8b.csv")
    if flag == "setup_p":
        out += [f"p {p}: {f2(SLICES[(p, 'defect')])}" for p in ("low", "high") if (p, "defect") in SLICES]
        src.append(f"{a.run}/headline_grid6.csv (slices, never averaged)")
    if flag == "smic_op":
        out += [f"litho (p central): {f2(SLICES[('central', 'litho')])}"] if ("central", "litho") in SLICES else []
        src.append(f"{a.run}/headline_grid6.csv (slices, never averaged)")
    if flag == "fade_floor":
        out += [f"held {s}: {f2(m)} (paired {c:+.2f})" for s, m, c in HELD.get("fade_floor", [])]
        src.append(f"{a.run}/held_slices.csv")
    if flag == "rented_rule" and REVIEW:
        k1, k0 = ("MATCH alone, no rule anywhere", "calendar 16 Nov 2026", "R0"), ("MATCH alone (given the rule)", "calendar 16 Nov 2026", "R0")
        if k1 in REVIEW and k0 in REVIEW:
            out.append(f"none (side run, calendar clock, R0, China side; default on that basis {f2(REVIEW[k0])}): {f2(REVIEW[k1])}")
            src.append("MATCH_notes/runs_review/round3/RESULTS.csv (outside the repo; canonical tree, 1,000 draws, central/defect)")
    for (k, q, rd), (v, m, held) in sorted(counsel_y4.items()):
        if k == flag:
            out.append(f"counsel {q} '{rd[:40]}' ({flag}={v}{'; held ' + held if held else ''}): {f2(m)}")
            src.append(f"{a.run}/counsel_readings8b.csv")
    return out, sorted(set(src))


src = {}
for p in sorted((REPO / "model").glob("*.py")):
    src[p.name] = p.read_text().splitlines()

devs = yaml.safe_load((REPO / "analysis_plan" / "deviations.yaml").read_text())["deviations"]


def code_refs(flag):
    pat = re.compile(r"[\"']" + re.escape(flag) + r"[\"']")
    refs, opts, ids = [], set(), set()
    for name, ls in src.items():
        for i, ln in enumerate(ls):
            if pat.search(ln):
                refs.append(f"model/{name}:{i + 1}")
                m = re.search(r"get\(\s*[\"']" + re.escape(flag) + r"[\"']\s*,\s*([^)]+)\)", ln)
                if m:
                    opts.add(m.group(1).strip().strip("\"'"))
                for m in re.finditer(r"(?:==|!=)\s*[\"']([\w\-+]+)[\"']", ln):
                    opts.add(m.group(1))
                for m in re.finditer(r"\bin\s*\(([^)]*)\)", ln):
                    opts |= {x.strip().strip("\"'") for x in m.group(1).split(",") if x.strip().startswith(("'", '"'))}
                for j in range(max(0, i - 4), min(len(ls), i + 5)):
                    ids |= {x for x in ID.findall(ls[j])}
    return refs, opts, ids


def dev_ids(flag):
    out = []
    for dv in devs:
        text = f"{dv.get('flag_or_variant', '')} {dv.get('change', '')}"
        if re.search(r"\b" + re.escape(flag) + r"\b", text):
            out.append(f"{dv['id']}({dv.get('status_now', '')})")
    return out


def fmt(v):
    return json.dumps(v) if isinstance(v, (dict, list)) else str(v)


rows = []
for flag, default in model.items():
    refs, opts, ids = code_refs(flag)
    alt = [(v, vv[flag]) for v, vv in variants.items() if isinstance(vv, dict) and flag in vv and vv[flag] != default]
    vals = sorted({fmt(x) for _, x in alt} | {o for o in opts if o not in ("None", "")} | {fmt(default)})
    ran = [f"{v}={fmt(x)}" for v, x in alt if v in canon_specs]
    notrun = [f"{v}={fmt(x)}" for v, x in alt if v not in canon_specs]
    cn = sorted(counsel.get(flag, []))
    has = "yes" if ran or cn else ("config only (not run in canonical)" if notrun else "NO")
    # results: robustness specs that set this flag (single-flag variants first; multi-flag variants say how many flags they set)
    res, resx = [], []
    for v, x in alt:
        if v in SPEC:
            nflags = len(variants[v]) if isinstance(variants[v], dict) else 1
            res.append(spec_txt(v, fmt(x)) + ("" if nflags == 1 else f" [variant sets {nflags} keys]"))
            resx.append(spec_txt(v, fmt(x), SPECX))
    oth, osrc = other_results(flag)
    res += oth
    rows.append(
        dict(
            kind="model flag",
            choice=f"model.{flag}",
            options_available=" | ".join(vals),
            default=fmt(default),
            where_set=f"{a.run}/config.yaml:{cfg_line.get(flag, '')} (model.{flag}); read at "
            + ", ".join(refs[:4])
            + (f" (+{len(refs) - 4} more)" if len(refs) > 4 else ""),
            rationale_ids="; ".join(sorted(ids) + dev_ids(flag)),
            variant_in_canonical_run="; ".join(ran + [f"counsel {c}" for c in cn]),
            variant_defined_not_run="; ".join(notrun),
            variant_exists=has,
            notes="" if refs else "flag not read by name in model/*.py (dead, or read via a computed key)",
            y4_default=f2(Y4_DEFAULT),
            y4_alternatives="; ".join(res),
            y4_default_mix=f2(Y4_DEFAULT_MIX),
            y4_alternatives_mix="; ".join(resx),
            y4_source="; ".join(sorted(({SRC_R} if any(v in SPEC for v, _ in alt) else set()) | set(osrc))),
        )
    )

# Flags whose alternatives the canonical run reports outside ROBUSTNESS.csv (other steps of the same run)
OTHER_STEPS = {
    "bis_response": "p8bheadline: cert_headline8b.csv, every BIS response (R-direct, R-component, R-modify, R-slow, unspecified) x certification scenario",
    "cert_scenario": "p8bheadline: cert_headline8b.csv (C-A, C-B-fast, C-B-slow, C-B-partial, C-none); p6 cert_report rows of headline_grid6.csv",
    "setup_p": "p6: slices slice_p-{low,central,high}_op-* and headline_grid6.csv (never averaged)",
    "smic_op": "p6: slices slice_p-*_op-{defect,litho} and headline_grid6.csv (never averaged)",
    "fade_floor": "hcheld: held_slices.csv block fade_floor (fade_floor: row, svc.scanner_q1.floor held at 0, 0.3, 0.6)",
    "bottleneck_mode": "p6robust: ROBUSTNESS.csv bottleneck_mode min | ces | yield (robustness.bottleneck_modes), every spec",
}
_MENTIONS = None


def doc_mentions(names):
    """name -> up to 2 files under docs/ and validation/ (md, csv, txt) that name it, from one grep over all names."""
    global _MENTIONS
    if _MENTIONS is None:
        allnames = sorted({x.split("=")[0] for r in rows for x in r["variant_defined_not_run"].split("; ") if x})
        pat = HERE / ".variant_names.txt"
        pat.write_text("\n".join(allnames))
        r = subprocess.run(
            ["grep", "-rowF", "-f", str(pat), "--include=*.md", "--include=*.csv", "--include=*.txt", str(REPO / "docs"), str(REPO / "validation")],
            capture_output=True,
            text=True,
            timeout=900,
        )
        _MENTIONS = {}
        for line in r.stdout.splitlines():
            f, _, n = line.rpartition(":")
            fs = _MENTIONS.setdefault(n, [])
            f = f.replace(str(REPO) + "/", "")
            if f.startswith("docs/methods/"):
                continue
            if f not in fs and len(fs) < 2:
                fs.append(f)
        pat.unlink()
    return [f"{n}: " + ", ".join(_MENTIONS[n]) for n in names if n in _MENTIONS]


for r in rows:
    flag = r["choice"].split(".", 1)[1]
    if flag in OTHER_STEPS:
        r["variant_in_canonical_run"] = "; ".join(x for x in (r["variant_in_canonical_run"], OTHER_STEPS[flag]) if x)
        r["variant_exists"] = "yes"
    if flag in ("west_grid_inputs", "west_gas_inputs"):
        r["notes"] = "read as cfg['model'].get(f'west_{k}_inputs') at model/west.py:288 (and bwest twin)"
    if flag == "west_gas_inputs":
        r["notes"] += "; effectively true in the canonical run: core.v4_cfg sets it for the yttrium and power2 v4 channels (MATH.md 12.3)"
    if r["variant_exists"].startswith("config only"):
        names = [x.split("=")[0] for x in r["variant_defined_not_run"].split("; ") if x]
        m = doc_mentions(names[:3])
        r["notes"] = (r["notes"] + " " if r["notes"] else "") + (
            "reported outside the canonical run (earlier run or side check; not on the canonical tree, so not a y4 result here): " + " | ".join(m)
            if m
            else "no output found"
        )
        r["variant_exists"] = "NOT IN CANONICAL RUN (variant defined)"
    elif r["variant_exists"] == "NO":
        r["variant_exists"] = "NO VARIANT"

# ---- manual (structural) rows ---------------------------------------------------------------------------------------------------
MANUAL_RESULTS = {  # choice (prefix) -> (alternatives text, source)
    "Number of draws": None,
    "Distribution family of judged rows": ("draws_uniform", None),
    "Comonotone ties": ("tc_depth_fold", None),
    "Cut start date": None,
    "Reallocation policy": ("realloc", None),
    "Fold path": ("fold", None),
    "Retaliation cases": ("retal", None),
    "TC depth: drawn vs held": ("depth", None),
    "Held rows beside the drawn headline": ("held", None),
    "Counsel readings": ("counsel", None),
    "Lag basis": ("lag_basis_level", None),
    "Headline measure": ("measure", None),
    "West compute per watt growth": ("westperf", None),
    "Range rule": ("range", None),
}


def manual_results(choice):
    key = next((k for k in MANUAL_RESULTS if choice.startswith(k)), None)
    if key is None or MANUAL_RESULTS[key] is None:
        return "", ""
    tag = MANUAL_RESULTS[key][0]
    hg = rows_of("headline_grid6.csv")

    def grid(allied, ret, regime="hold", policy=None, series="relative_installed"):
        for r in hg:
            if (r["allied"], r["retaliation"], r["regime"], r["series"], r["q_since_cut"], r["p"], r["smic_op"], r["cert"]) == (
                allied,
                ret,
                regime,
                series,
                "16",
                "central",
                "defect",
                "C-B-slow",
            ) and (policy is None or r["policy"] == policy):
                return float(r["p50"])
        return None

    out, srcs = [], set()
    if tag in SPEC:
        out.append(spec_txt(tag))
        srcs.add(SRC_R)
    elif tag == "realloc":
        for al in ("M-mix", "M-floor", "M-full"):
            v = grid(al, "TC")
            if v is not None:
                out.append(f"{al}: {f2(v)}")
        srcs.add(f"{a.run}/headline_grid6.csv")
    elif tag == "fold":
        for al, rt, rg in (("M-fold", "TCf", "fold"), ("M-fold-allies", "TCf", "fold"), ("M-NLsolo", "TC", "hold")):
            v = grid(al, rt, rg)
            if v is not None:
                out.append(f"{al}/{rt} ({rg}): {f2(v)}")
        srcs.add(f"{a.run}/headline_grid6.csv")
    elif tag == "retal":
        for rt in ("R0", "TCf"):
            v = grid("M", rt) if rt == "R0" else grid("M-fold", rt, "fold")
            if v is not None:
                out.append(f"{rt}: {f2(v)}")
        srcs.add(f"{a.run}/headline_grid6.csv")
    elif tag == "depth":
        out += [f"held {s}: {f2(m)}" for s, m in DEPTH]
        srcs.add(f"{a.run}/depth_slices.csv")
    elif tag == "held":
        for b, xs in HELD.items():
            out += [f"{b} {s}: {f2(m)} (paired {c:+.2f})" for s, m, c in xs]
        srcs.add(f"{a.run}/held_slices.csv")
    elif tag == "counsel":
        rs = [
            r
            for r in rows_of("counsel_readings8b.csv")
            if (r["regime"], r["policy"], r["allied"], r["retaliation"], r["q_since_cut"]) == ("hold", "none", "M", "TC", "16")
        ]
        out += [f"{r['question']} '{r['reading'][:30]}': {f2(float(r['p50']))}" for r in rs]
        srcs.add(f"{a.run}/counsel_readings8b.csv")
    elif tag == "measure":
        for s in ("used_trend", "used_flat"):
            c = f"M|TC|{s}|16"
            x = pd.read_parquet(RUN / "p6_robustness_draws.parquet", columns=["bottleneck_mode", "spec", c])
            x = x[(x.bottleneck_mode == "min") & (x.spec == "default")][c]
            out.append(f"{s}: {f2(float(x.median()))}")
        srcs.add(SRC_R)
    elif tag == "westperf":
        out += [spec_txt(s) for s in ("west_no_perf_growth", "west_perf_embodied", "west_perf_fleet") if s in SPEC]
        srcs.add(SRC_R)
    elif tag == "range":
        out += [spec_txt(s) for s in ("p_low", "p_high") if s in SPEC]
        srcs.add(SRC_R)
    return "; ".join(out), "; ".join(sorted(srcs))


manual = HERE / "choices_manual.csv"
if manual.exists():
    with open(manual) as f:
        for r in csv.DictReader(f):
            r = {k: (v.replace("{RUN}", a.run) if isinstance(v, str) else v) for k, v in r.items()}
            alt, s = manual_results(r["choice"])
            r.update(y4_default=f2(Y4_DEFAULT), y4_alternatives=alt, y4_source=s)
            rows.append(r)

for r in rows:
    has_alt = r["variant_exists"] not in ("NO VARIANT", "n/a") and not r["variant_exists"].startswith("NO VARIANT")
    r["alternative_computed"] = "yes" if r["y4_alternatives"] else ("no" if has_alt else "n/a (no alternative)")

cols = [
    "kind",
    "choice",
    "options_available",
    "default",
    "where_set",
    "rationale_ids",
    "variant_in_canonical_run",
    "variant_defined_not_run",
    "variant_exists",
    "alternative_computed",
    "y4_default",
    "y4_alternatives",
    "y4_default_mix",
    "y4_alternatives_mix",
    "y4_source",
    "notes",
]
with open(a.out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
from collections import Counter  # noqa: E402

print(len(rows), "rows; y4 default", f2(Y4_DEFAULT), "; alternative_computed:", dict(Counter(r["alternative_computed"] for r in rows)))
print("variant_exists:", dict(Counter(r["variant_exists"] for r in rows)))
