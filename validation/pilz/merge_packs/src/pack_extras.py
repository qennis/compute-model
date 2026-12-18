"""PILZ merge article pack extras (BLOB-PILZ-MERGE item (a)): what the RUNBOOK pipeline does not write.

  figures_ndaa/        the NDAA article's figures (copies of figures/): A1 (four files), A2-A10, A14-A17, A23-A27. No retaliation or
                       truce collapse in their results: US = no new controls (grid_levels: us_ndaa = us_b), China = the package with
                       static China (its arrays equal the no-retaliation export ndaa_fy27_final bit for bit); A17 keeps the
                       retaliation row of the model diagram.
  figures_companion/   the retaliation companion's with-retaliation set: A11, A12, A13, A14, A19, A20, A21, A22, A25 (A14 and A25
                       are in both).
  figures/             every rendered file, as the 9 Dec pack (A18 withdrawn: rendered, not used).
  TBS_NUMBERS.csv      TB/s as the second output beside H100e (bandwidth lane run, validation/pilz/merge_packs/bandwidth/RESULTS.csv,
                       model.nonhbm_count tier = default; full = the named sensitivity).
  STOCK_DEFINITIONS.csv  the ONE headline definition and the other definitions as named sensitivities (China:
                       validation/pilz/merge_allc/STOCK_DEFINITIONS.csv; mirrored US: validation/pilz/merge_mirror/RESULTS.csv).
  INVENTORY.csv        every file of the pack with its doc and role; A28 (never built) as a row.
Usage: python pack_extras.py PACK_DIR REPO_ROOT ARTICLE_NUMBERS_CSV"""

from __future__ import annotations

import hashlib
import os
import shutil
import sys
from pathlib import Path

import pandas as pd

PACK, REPO, AN = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
HEADLINE = "installed AI chips (H100-equivalents), all cluster sizes"
NDAA = ["A1_china", "A1_china_log", "A1_us", "A1_us_log", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "A14", "A15", "A16a",
        "A16b", "A17", "A23", "A24", "A25", "A26", "A27"]
COMP = ["A11", "A12", "A13", "A14", "A19", "A20", "A21", "A22", "A25"]
assert "2026-12-09" not in str(PACK)


def copy_set(ids, sub):
    d = PACK / sub
    if d.exists():
        shutil.rmtree(d)
    d.mkdir()
    n = 0
    for i in ids:
        for ext in (".png", ".svg", "_data.csv"):
            p = PACK / "figures" / f"{i}{ext}"
            if p.exists():
                shutil.copy2(p, d / p.name)
                n += 1
    return n


n_ndaa, n_comp = copy_set(NDAA, "figures_ndaa"), copy_set(COMP, "figures_companion")

# ---- TB/s beside H100e
R = pd.read_csv(REPO / "validation/pilz/merge_packs/bandwidth/RESULTS.csv")
rows = []
for arm, lab in (("base", "no new controls"), ("ndaa", "FY27 NDAA package (static China, no retaliation)")):
    for y in ("2026", "2027", "2028", "2029", "2030"):
        for var, vlab in (("old", "default (model.nonhbm_count tier)"), ("new", "sensitivity (model.nonhbm_count full)")):
            h = R[(R.key == f"cn_installed_h100e_{arm}_{y}") & (R.variant == var)]
            t = R[(R.key == f"cn_installed_tbs_{arm}_{y}") & (R.variant == var)]
            if h.empty or t.empty:
                continue
            h, t = h.iloc[0], t.iloc[0]
            rows.append(dict(quantity=f"China installed, end-{y}", state=lab, variant=vlab,
                             h100e_text=f"{h.p50:.1f}M ({h.p05:.1f}-{h.p95:.1f}) H100e", tbs_text=f"{t.p50:.0f}M ({t.p05:.0f}-{t.p95:.0f}) TB/s",
                             h100e_p05=h.p05, h100e_p50=h.p50, h100e_p95=h.p95, tbs_p05=t.p05, tbs_p50=t.p50, tbs_p95=t.p95,
                             definition=HEADLINE + "; memory bandwidth of the same chips (pipeline.levels.bandwidth)", n_draws=int(h.n_draws),
                             run=h.run_or_sha))
for y in ("2026", "2030"):
    for who in ("us", "west"):
        h = R[(R.key == f"ratio_{who}_cn_h100e_{y}") & (R.variant == "old")]
        t = R[(R.key == f"ratio_{who}_cn_tbs_{y}") & (R.variant == "old")]
        if h.empty or t.empty:
            continue
        h, t = h.iloc[0], t.iloc[0]
        rows.append(dict(quantity=f"{who.upper() if who == 'us' else 'West'} / China installed, end-{y} (per run)", state="no new controls",
                         variant="default (model.nonhbm_count tier)", h100e_text=f"{h.p50:.1f}x ({h.p05:.1f}-{h.p95:.1f})",
                         tbs_text=f"{t.p50:.1f}x ({t.p05:.1f}-{t.p95:.1f})", h100e_p05=h.p05, h100e_p50=h.p50, h100e_p95=h.p95,
                         tbs_p05=t.p05, tbs_p50=t.p50, tbs_p95=t.p95, definition=HEADLINE + " on both sides (mirror factor 1)",
                         n_draws=int(h.n_draws), run=h.run_or_sha))
for y in ("2028", "2030"):
    for var, vlab in (("old", "default (model.nonhbm_count tier)"), ("new", "sensitivity (model.nonhbm_count full)")):
        h = R[(R.key == f"delay_ndaa_{y}") & (R.variant == var)]
        t = R[(R.key == f"delay_ndaa_tbs_{y}") & (R.variant == var)]
        h, t = h.iloc[0], t.iloc[0]
        rows.append(dict(quantity=f"China's delay under the package, end-{y}, months", state="FY27 NDAA package (static China, no retaliation)",
                         variant=vlab, h100e_text=f"{h.p50:.1f} ({h.p05:.1f}-{h.p95:.1f}) months (H100e basis)",
                         tbs_text=f"{t.p50:.1f} ({t.p05:.1f}-{t.p95:.1f}) months (TB/s basis)", h100e_p05=h.p05, h100e_p50=h.p50,
                         h100e_p95=h.p95, tbs_p05=t.p05, tbs_p50=t.p50, tbs_p95=t.p95, definition=HEADLINE, n_draws=int(h.n_draws),
                         run=h.run_or_sha))
pd.DataFrame(rows).to_csv(PACK / "TBS_NUMBERS.csv", index=False)

# ---- stock definitions: headline (this grid) + named sensitivities (lane runs, with their run labels)
A = pd.read_csv(AN).set_index("key")
SD = pd.read_csv(REPO / "validation/pilz/merge_allc/STOCK_DEFINITIONS.csv")
MR = pd.read_csv(REPO / "validation/pilz/merge_mirror/RESULTS.csv")
out = []


def t3(a, b, c, nd=1):
    a, b, c = float(a), float(b), float(c)
    return f"{b:.{nd}f} ({a:.{nd}f}-{c:.{nd}f})"


for arm, lab in (("nnc", "no new controls"), ("ndaa", "FY27 NDAA package")):
    for y in ("2028", "2030"):
        r = A.loc[f"china_installed_{arm}_{y}"]
        out.append(dict(definition_id="headline", role="HEADLINE", name=HEADLINE, arm=lab, quantity=f"China installed, end-{y}, M H100e",
                        text=t3(r.p05, r.p50, r.p95), us_basis="US: every chip installed in the US (mirror factor 1)",
                        source=f"ARTICLE_NUMBERS china_installed_{arm}_{y}", run=str(r.run_id)))
for k, lab in (("multiple_nnc_2030", "no new controls"), ("multiple_ndaa_2030", "FY27 NDAA package")):
    r = A.loc[k]
    out.append(dict(definition_id="headline", role="HEADLINE", name=HEADLINE, arm=lab, quantity="US / China installed, end-2030, x",
                    text=t3(r.p05, r.p50, r.p95, 0) + "x", us_basis="all chips both sides", source=f"ARTICLE_NUMBERS {k}", run=str(r.run_id)))
SS = REPO / "validation/pilz/merge_packs/stock_sens/RESULTS.csv"  # packs2 (D-PILZ-MERGE-PACKS-02): the FINAL model, mirrored no-retaliation US
if SS.exists():
    S = pd.read_csv(SS)
    meta = __import__("json").loads((SS.parent / "meta.json").read_text())
    run = (f"stock_sens.py, seeds {','.join(map(str, meta['seeds']))} x {meta['n']} draws (10,000, paired; the grid's own draws) at model "
           f"code {os.environ.get('MATCH_BUILD', meta['head'])} defaults (run at {meta['head']}); US = {Path(meta['qexport']).name}/ndaa_fy27_final "
           "us_installed_baseline (no retaliation, as A15) x the definition's mirror factor")
    src = "validation/pilz/merge_packs/stock_sens/RESULTS.csv"
    UQ = [("us_installed_2030", "US", "US installed (mirrored on this definition), end-2030, M H100e", 0, " M H100e"),
          ("multiple_nnc_2030", "no new controls", "US / China installed (both on this definition), end-2030, x", 1, "x"),
          ("multiple_pkg_2030", "FY27 NDAA package", "US / China installed (both on this definition), end-2030, x", 1, "x"),
          ("lead_years_nnc_2030", "no new controls", "years behind the US (both on this definition), end-2030", 1, " years"),
          ("lead_years_pkg_2030", "FY27 NDAA package", "years behind the US (both on this definition), end-2030", 1, " years"),
          ("lead_years_added_pkg_2030", "FY27 NDAA package", "years the package adds, paired per run, end-2030", 1, " years")]
    for _, r in SD[SD.role.str.startswith("SENSITIVITY")].drop_duplicates("definition_id").iterrows():
        d = S[S.definition == r.definition_id]
        g = lambda k: d[d.key == k].iloc[0]
        for ak, lab in (("nnc", "no new controls"), ("pkg", "FY27 NDAA package (ndaa_fy27_final, static China)")):
            for y in ("2026", "2030"):
                x = g(f"china_installed_{ak}_{y}")
                out.append(dict(definition_id=r.definition_id, role=r.role, name=r["name"], arm=lab, quantity=f"China installed, end-{y}, M H100e",
                                text=t3(x.p05, x.p50, x.p95), us_basis="", source=src, run=run))
        nm = d[d.key == "mirrored_us_metrics"]
        if len(nm):
            out.append(dict(definition_id=r.definition_id, role=r.role, name=r["name"], arm="US", quantity="US mirrored on this definition",
                            text="not computed", us_basis=nm.iloc[0].status, source=src, run=run))
            continue
        us_b = "US x its large-cluster share (west_core.mirror_factor)" if r.definition_id != "stock_in_china" else "US: every chip installed in the US (mirror factor 1)"
        for k, lab, qn, nd, suf in UQ:
            x = g(k)
            out.append(dict(definition_id=r.definition_id, role=r.role + " / mirrored US", name=r["name"], arm=lab, quantity=qn,
                            text=t3(x.p05, x.p50, x.p95, nd) + suf, us_basis=us_b, source=src, run=run))
else:  # the first 18 Dec pack: lane runs at older commits
    for _, r in SD[SD.role.str.startswith("SENSITIVITY")].iterrows():
        for y in ("2026", "2030"):
            out.append(dict(definition_id=r.definition_id, role=r.role, name=r["name"], arm=r.arm, quantity=f"China installed, end-{y}, M H100e",
                            text=r[f"end{y}_text"], us_basis="", source="validation/pilz/merge_allc/STOCK_DEFINITIONS.csv", run=r.run))
    for _, r in MR[(MR.basis == "mirrored") & MR.key.isin(["multiple_nnc_2030", "multiple_pkg_2030", "us_installed_2030"]) & (MR.us_basis == "b")
                         & (MR.variant != "all")].iterrows():  # 'all' = the headline, given on this grid above
        out.append(dict(definition_id=f"mirror_{r.variant}", role="SENSITIVITY (mirrored US)", name=f"stock definition '{r.variant}', US mirrored on China's definition (mirror lane run on the 9 Dec grid's China and US)",
                        arm="no new controls" if "nnc" in r.key else "FY27 NDAA package" if "pkg" in r.key else "US",
                        quantity=r.key, text=t3(r.p05, r.p50, r.p95, 1 if "multiple" in r.key else 0) + ("x" if "multiple" in r.key else " M H100e"),
                        us_basis="US x its large-cluster share (validation/pilz/merge_mirror)", source="validation/pilz/merge_mirror/RESULTS.csv",
                        run=r.run_or_sha))
pd.DataFrame(out).to_csv(PACK / "STOCK_DEFINITIONS.csv", index=False)

# ---- TB/s rows in ARTICLE_NUMBERS.csv (the second output beside H100e; appended once, keys cn_installed_tbs_*)
an = pd.read_csv(PACK / "ARTICLE_NUMBERS.csv", dtype=str, keep_default_na=False)
an = an[~an.key.str.startswith("china_installed_tbs_")]
add = []
for arm, k2, lab in (("base", "nnc", "no new controls"), ("ndaa", "ndaa", "FY27 NDAA package (static China, no retaliation)")):
    for y in ("2026", "2027", "2028", "2030"):
        t = R[(R.key == f"cn_installed_tbs_{arm}_{y}") & (R.variant == "old")].iloc[0]
        add.append(dict(key=f"china_installed_tbs_{k2}_{y}", quantity=f"China installed AI-chip memory bandwidth, end-{y} (the same chips as the "
                        f"H100e stock: {HEADLINE}; second output beside H100e)", scenario_state=lab, date=f"end-{y}", unit="M TB/s",
                        p05=t.p05, p25="", p50=t.p50, p75="", p95=t.p95, n_draws=int(t.n_draws), run_id=t.run_or_sha,
                        source_column=f"validation/pilz/merge_packs/bandwidth/RESULTS.csv cn_installed_tbs_{arm}_{y} (variant old = model.nonhbm_count tier, the default)",
                        status="final; bandwidth lane rerun (RUNBOOK 1b)"))
pd.concat([an, pd.DataFrame(add).astype(str)], ignore_index=True).to_csv(PACK / "ARTICLE_NUMBERS.csv", index=False)

# ---- scenario labels of the NDAA article's rows: the package cells are read from ndaa_fy27_final+retal_tc, whose China and US arrays
# equal the package-alone run's (no retaliation) on this export; checked here array by array, then the label says so
import os  # noqa: E402

import numpy as np  # noqa: E402

QX = Path(os.environ["MATCH_QEXPORT"])
PKG, PKGR = "ndaa_fy27_final", "ndaa_fy27_final+retal_tc"
gap = 0.0
for sd in sorted((QX / PKG).glob("s*.npz")):
    a, b = np.load(sd), np.load(QX / PKGR / sd.name)
    ks = [k for k in a.files if k.startswith(("china_", "us_")) or k in ("delay_china_installed", "cut", "draw_ids")]
    assert ks and all(k in b.files for k in ks), sd
    gap = max(gap, max(float(np.nanmax(np.abs(np.nan_to_num(a[k].astype(float)) - np.nan_to_num(b[k].astype(float))))) for k in ks))
if gap != 0.0:
    sys.exit(f"{PKG} and {PKGR} China/US arrays differ (max {gap}): keep the +retal_tc labels")
an = pd.read_csv(PACK / "ARTICLE_NUMBERS.csv", dtype=str, keep_default_na=False)
west = an.key.str.contains(r"west|net_gap|relative|^tc_", regex=True) | an.quantity.str.contains(r"West|truce|retaliat", regex=True)
m = (an.scenario_state == PKGR) & ~west
an.loc[m, "scenario_state"] = (f"{PKG} (the package alone, no retaliation; read from the {PKGR} cells, whose China and US arrays are "
                               "identical on this export, max difference 0)")
# Sec. 10323 alone: no no-retaliation twin in the export, but the artfig2 A2 lane runs it under R0 (no retaliation) and checks every
# draw's China delay against these export cells (A2_A4_A7_meta.json qexport_checks_max_abs; footnote A2.1)
import json  # noqa: E402

M23R = "match_ndaa10323+retal_tc"
meta = Path(os.environ.get("MATCH_A2_META", Path.home() / f"match_data/pack_{os.environ['MATCH_GRID_RUN']}/artfig2/a2a4a7/A2_A4_A7_meta.json"))
chk = json.load(open(meta))["qexport_checks_max_abs"]
g23 = [v for k, v in chk.items() if k.startswith("match_ndaa10323 ")]
m2 = (an.scenario_state == M23R) & an.key.str.startswith("delay_match10323_")
if len(g23) == 5 and max(g23) == 0.0:
    an.loc[m2, "scenario_state"] = ("match_ndaa10323 (Sec. 10323 alone, no retaliation: the A2 lane's R0 run equals these "
                                    f"{M23R} cells draw for draw, max difference 0; footnote A2.1)")
else:
    m2 &= False
# packs3 (independent check NEW02): rows read from this grid run (all chips) still said 'frontier-usable' in their quantity text
FU = "frontier-usable installed AI compute"
m3 = (os.environ.get("MATCH_PACK_FIX3") == "1") & (an.run_id.astype(str) == os.environ["MATCH_GRID_RUN"]) & an.quantity.astype(str).str.contains(FU, regex=False)
an.loc[m3, "quantity"] = an.loc[m3, "quantity"].str.replace(FU, HEADLINE, regex=False)
print(f"quantity text: {int(m3.sum())} rows of {os.environ['MATCH_GRID_RUN']} relabelled '{FU}' -> '{HEADLINE}'")
an.to_csv(PACK / "ARTICLE_NUMBERS.csv", index=False)
print(f"relabelled {int(m.sum())} ARTICLE_NUMBERS rows {PKGR} -> {PKG} (China/US arrays identical, max diff {gap}); "
      f"{int(m2.sum())} rows {M23R} -> match_ndaa10323 (R0 lane check)")

# ---- inventory
DOC = {}
for i in NDAA:
    DOC.setdefault(i, set()).add("NDAA article")
for i in COMP:
    DOC.setdefault(i, set()).add("retaliation companion")
inv = [dict(path="(layout)", kind="layout", doc="both",
            note="figures/ = every rendered figure (as the 9 Dec pack); figures_ndaa/ = the NDAA article's set; figures_companion/ = the retaliation "
                 "companion's with-retaliation set (A14 and A25 in both). No .md files.", sha256="")]
inv.append(dict(path="figures/A28.*", kind="figure", doc="none",
                note="A28 was never built ('not cheap on this export'; merge_text asserts A1-A27): nothing to regenerate, no file", sha256=""))
inv.append(dict(path="figures/A18.*", kind="figure", doc="none", note="A18 withdrawn (BLOB-A3): rendered for the record, caption not used", sha256=""))
for p in sorted(PACK.rglob("*")):
    if p.is_file() and p.name != "INVENTORY.csv":
        rel = p.relative_to(PACK)
        fid = p.name.split("_data")[0].split(".")[0]
        kind, note = ("figure" if rel.parts[0].startswith("figures") else "text/data"), ""
        if rel.parts[0].startswith("figures") and fid not in DOC:  # packs3 (final check C04): label the non-figure files by what they are
            import re as _re
            base = _re.match(r"(A\d+)", fid)
            if p.name.startswith("log_"):
                kind, note = "build log", "figure script log (not published)" + (" (empty)" if p.stat().st_size == 0 else "")
            elif base and base.group(1) in DOC and base.group(1) != fid:
                kind, note = "figure data", f"{base.group(1)} caption statistics (read by captions_final.py)"
                fid = base.group(1)
        doc = ", ".join(sorted(DOC.get(fid, []))) if rel.parts[0].startswith("figures") else "both"
        if not doc:
            doc = "none (A18 withdrawn)" if fid.startswith("A18") else "none (not published)"
        inv.append(dict(path=str(rel), kind=kind, doc=doc, note=note, sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
pd.DataFrame(inv).to_csv(PACK / "INVENTORY.csv", index=False)
print(f"figures_ndaa {n_ndaa} files, figures_companion {n_comp} files, TBS_NUMBERS {len(rows)} rows, STOCK_DEFINITIONS {len(out)} rows, INVENTORY {len(inv)} rows; ARTICLE_NUMBERS + {len(add)} TB/s rows")
