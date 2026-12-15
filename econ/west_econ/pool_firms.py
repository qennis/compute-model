#!/usr/bin/env python
"""F1 (restructure lane F1, D-RS-F1-01): a copy of retal_v2 tools/d438/pool_firms.py (b4b60e9a, rv2 f6c05a1) brought into
econ/west_econ. Every edit is marked "F1:" (paths to this folder; the econ firm engine and the 38d1447b v2 engine admitted;
the allocator sigma floor compared like the other run inputs). Nothing else differs.

D438-run (3)-(4): pool the firm runs (tools/runs/run_d438_firms.sh) as pool_d435: run files keep quantiles, so each pooled
quantile is the mean of the seeds' quantiles; the seed min / max of the median and the 95th percentile are the Monte Carlo spread.

Order of work (nothing firm-level is written until (1)-(3) pass):
  (1) run checks: every run's MANIFEST carries C's frozen inputs (line-sub, SIGMA_D435, the D435r map), the frozen firm table of
      --table, its seed / draws / UNRESOLVED setting, the D435p waterfall_v2, ONE waterfall_firms module sha256 over the pool, and
      passed the (A) and tonne gates; the dummy runs give zero losses (V2_LOSSES and every V2_FIRMS loss / tonne row);
  (2) the D438-run (4) HEADLINE GATE, per state x seed x case, PER DRAW, on the per-draw arrays V2_SECTORS_DRAWS<tag>.npz: the firm
      run's block totals (block/<Tc>/<line>/<window>), their sums by country and over all countries must equal the D437 corrected
      headline's (d437/runs_c_k for S2_tolerated / S2_policed / S4_policed, d437/runs_c for the other four states; the same seed, case
      and draws) to the D438-g bar: relative 1e-9 per draw (where the headline is exactly 0, the firm run must be exactly 0); the
      user-line arrays (<Tc>/<line>/<window>) to relative 1e-9 OR absolute 1e-6 USD m per draw (D438-g (ii)). The labels (blocks,
      lines) and the reference's run inputs (seed, draws, case, line-sub hashes) must match. Written to GATE_HEADLINE_D438<sfx>.csv
      in every case; on ANY failure the pool exits 1 and writes NO firm table;
  (3) refusals (D438-j) identical across seeds and cases within a state.
Then the tables (US first, then JP, KR, NL, TW, others; <sfx> = "" for --table main, "_NO_TESLA" for notesla):
  FINAL_FIRMS_D438<sfx>.csv          per state x case x firm x block x line (level firm_line), per firm x block (firm_block), and the
                                     other-firms lines (remainder_line); Tc x line (direct / headline) x window
  FINAL_FIRM_TOTALS_D438<sfx>.csv    per firm total over its blocks (level firm_total)
  FINAL_COUNTRY_SECTOR_D438<sfx>.csv per state x case x country x sector: each named firm, "other firms", the total, and the D437
                                     headline's own country x sector total beside it (per draw sums of the firmline / line arrays,
                                     quantiles per seed, pooled)
  FINAL_FIRMS_REFUSED_D438<sfx>.csv  the refused blocks per state with the firm need at the midpoints vs the sector's central use
  FINAL_FIRMS_EMBODIED_D438<sfx>.csv FIRMS_D438_EMBODIED.csv carried beside (the embodied-not-in-U0 rows of the table's firms)
  FINAL_FIRMS_INPUT_QUESTIONS_D438<sfx>.csv  D438-k (3): for Quinn, the refused blocks AND the kept-block firms flagged "evidence
                                     range exceeds the sector's use" (identical across seeds and cases, from the run MANIFESTs)
  FIRM_TABLE_NOTES_D438<sfx>.csv     D438-k (4): the disclosures (a)-(d), each with the evidence the pool computed for it, and the
                                     flags' meaning; printed with every firm table
  MANIFEST_FINAL_FIRMS_D438<sfx>.json
D438-k: every firm row (FINAL_FIRMS, FINAL_FIRM_TOTALS and the named-firm rows of FINAL_COUNTRY_SECTOR) also carries floor_flag
("fit at the unimodal floor"), input_question ("evidence range exceeds the sector's use") and table_notes (the notes file). A
firm total / country x sector row names the blocks a flag comes from.
Every firm row carries: the share grade of the table (D), requirement_grade (C; FIRMS_D438_BUILD.csv), direct_factor (its range)
and direct_factor_grade (D: D438-h (1), "assumed"; printed beside every firm number per D438-i), fit_quality and grid_edge (the
D438-b / D438-d fit flags from the runs' fit rows; a firm total carries the worst quality and any edge of its blocks).

D438-m (3): --table m_main | m_notesla pools the firm re-run on the D438-m tables (FIRMS_D438M.csv / FIRMS_D438M_NO_TESLA.csv,
pinned by sha256, with FIRMS_D438M_FILLED.csv; runs of tools/runs/run_d438m_firms.sh in d438/runs_firms_m / runs_firms_m_notesla);
<sfx> = "M" / "M_NO_TESLA", so the files are *_D438M[_NO_TESLA]. For these tables only:
  - disclosure (a) lists exactly which fields are filled for which firms and rows (field, value, grade, source, note; from
    FIRMS_D438M_FILLED.csv, checked cell by cell against the table), and every firm row of FINAL_FIRMS / FINAL_FIRM_TOTALS carries
    filled_fields (a firm row with none reads "no firm-specific information"; a firm block / total lists its rows' fields);
  - FINAL_FIRM_TOTALS_D438M_VS_K<_NO_TESLA>.csv: each firm total's q05 / q50 / q95 / mean beside the D438-k table's (d438/runs_firms
    or runs_firms_notesla, pooled on the D438 tables), with the ratio D438-m / D438-k (blank where the D438-k value is 0) and the
    blocks each total covers, so the effect of the filled fields is visible.
D438-n (the m_* tables only; registered after the D438-m pool failed D438-run (4) where a filled field acts, legitimately per
DIAG_D438M_GATE.csv ff2a07f): step (2) is replaced by the gates G1-G5, per state x seed x case, per draw:
  - the blocks a filled field reaches = kept blocks with a named firm's line whose table row has a filled field (refused blocks:
    none); classed "G3: va_share only", "G5: a shortfall field filled" (approval / delay / cover / china_share) or other;
  - G1 (every block): the tonne gate (V2_FIRMS tonne_gate rows and the MANIFEST), firms + other firms = the sector's drawn use
    (V2_FIRMS_FIT sum_rule_max_dev <= 1e-12), the block shortfall tonnes (the engine's gate rows), the filled va shares + the
    remainder = 1 per key (1e-12); NOT gated, reported as such (the engine writes losses only and is not changed): per-draw line va
    shares where va = use share, line use vs v2 line use, sum cs_L x va_L vs the key cost share and any clip;
  - the identity (every block): firm lines = user key = block, per draw (relative 1e-9 OR absolute 1e-6);
  - G2: D438-run (4) on the blocks no filled field reaches, on the countries / all countries net of the filled blocks, and on their
    user lines; the filled blocks' rows are written, marked "reported, not gated";
  - G3 (va_share-only blocks): every key without a filled va_share = v2 per draw (user-line bar); the cut fractions are not
    written by the engine: not gated, reported;
  - G4: the D438-k control's committed GATE_HEADLINE_D438[_NO_TESLA].csv passed D438-run (4) in full (and its MANIFEST, table,
    coverage); each run pairs with its control run (same seed / draws / state / inputs / module / per-block firm seeding);
    D438-m = D438-k per draw off the filled blocks; the filled-minus-blank effect per block, key, country and all countries is
    written to FINAL_FILLED_EFFECT_D438M[_NO_TESLA].csv (q05 / q50 / q95 / mean of the per-draw difference, the relative
    difference of the means and the per-draw relative quantiles; mean of the seeds' quantiles), and every firm row of a filled
    block (FINAL_FIRMS, FINAL_FIRM_TOTALS, the reached FINAL_COUNTRY_SECTOR sectors) carries filled_effect;
  - G5: the shortfall-field blocks get only G1, the tonne gate, the identity and G4 (they are listed).
  Written to GATE_HEADLINE_D438M[_NO_TESLA].csv (G2, G3, reported rows) and GATE_D438N_D438M[_NO_TESLA].csv (G4 control, G1,
  identity, G5, classes); any gated failure: exit 1, no firm table. FIRM_TABLE_NOTES adds (e) the effect, (f)-(g) the D438-n (7)
  caveats and the gates' scope.
D438-o (registered eb89a8a; the engine's loss is own tonnes short x the key's value per tonne, va_share is exposure only,
stage-2 lines are valued on the block clock, the cost-share clip is gated):
  - run checks (1): a run whose MANIFEST carries cost_clip_gate must have passed it; for the m_* tables it must carry it (a run of
    an engine before D438-o is refused);
  - G1 (m_* tables) gains two gated rows read from the runs: the cost-share clip gate (V2_FIRMS level=cost_clip_gate per block and
    the MANIFEST: sum cs_L x va_L = the key's cost share; cs2 x VA2 = cs x U2 / Uk in mixed-clock months; relative 1e-9) and the line
    va shares (= use shares) summing to 1 per key and draw (1e-12); the exposure check on filled va_share stays;
  - FINAL_FIRMS firm_line rows carry va_exposure (the filled va_share, the firm's share of the line's VA) beside the loss, where the
    runs write it;
  - FIRM_TABLE_NOTES (m_* tables): (f) replaced by the D438-o (1) rule; (h)-(k) the D438-o (4) caveats (licences pooled across the
    key in stage 2; a firm dial replaces every class dial; the delay acts in whole months; the direct rows carrying a firm qual_m,
    removed from the headline by the SPEC 4 cap), each with the firms / rows it applies to from the filled-fields file.
--table main | notesla are unchanged (byte-identical FINAL_* outputs on runs without va_exposure).
D438-x4: --table m2_main | m2_notesla pools the M2 tables (FIRMS_D438M2.csv / FIRMS_D438M2_NO_TESLA.csv, built by
tools/d438/build_firms_m2.py: the D438-m tables with approval blank for Ford, GM and Stellantis; runs of run_d438m_firms.sh
m2_main|m2_notesla); <sfx> = "M2" / "M2_NO_TESLA". Everything the m_* tables do applies, with FIRMS_D438M2_FILLED.csv (no approval
rows) as the filled-fields file and the same D438-k control; FINAL_FIRM_TOTALS_D438M2_VS_K<_NO_TESLA>.csv. --table m_main |
m_notesla are unchanged.

usage: pool_firms.py --table main|notesla|m_main|m_notesla [--root DIR] [--out DIR] [--states A,B] [--seeds 1,2,3,4,5]
                     [--allow-partial] [--k-root DIR]
       (--root defaults to the table's pinned run root under ~/match_data/retal_v2_runs/d438; --out defaults to --root)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parent                                   # F1: econ/west_econ (was the retal_v2 root)
HERE = Path(__file__).resolve()
STATES = ["C0_S1_tolerated", "C0_S1_tolerated_origin", "C0_S4_policed", "S2_tolerated", "S2_policed", "S0q_squeezed", "S4_policed"]
SEEDS = [1, 2, 3, 4, 5]
CASES = {"lo": "_LINESUB-sub", "hi": "_LINESUB-nosub"}
DUMMY = "_DUMMY_LINESUB-nosub"
QS = ["q05", "q10", "q25", "q50", "q75", "q90", "q95", "mean"]
PCT = [5, 10, 25, 50, 75, 90, 95]
INPUTS = REPO / "states_v2/inputs"                                      # F1: the pinned copies (PINS.csv)
TABLES = {"main": ("FIRMS_D438.csv", "c28b46cdb55828d41856e94dec177db8f5b77345d67813dd2768e912a47b8ed9", ""),
          "notesla": ("FIRMS_D438_NO_TESLA.csv", "04e06ab9837342332db3a3a487708768455aad7eb807087496cb82721e7f31a9", "_NO_TESLA"),
          "m_main": ("FIRMS_D438M.csv", "be6e582e5186cc89a67d0fba60e432b3852617e2f75ccaaf5679c5c8383417aa", "M"),           # D438-m
          "m_notesla": ("FIRMS_D438M_NO_TESLA.csv", "a6ba52ad8aa79b3848204fa26407b071c3a37d54acfaa19e194f3af102e3c954", "M_NO_TESLA")}
TABLES |= {"m2_main": ("FIRMS_D438M2.csv", "6fb8609bc9b7272e1b754ad0e266709d71f5c0fbba4314a5690ac87c32076885", "M2"),         # D438-x4
           "m2_notesla": ("FIRMS_D438M2_NO_TESLA.csv", "3533c833f202e1af2c82b9688158b8823e07d08fc42c2201295a9e076b64b12a", "M2_NO_TESLA")}
D438 = Path.home() / "match_data/retal_v2_runs/d438"
ROOTS = {"main": "runs_firms", "notesla": "runs_firms_notesla", "m_main": "runs_firms_m", "m_notesla": "runs_firms_m_notesla"}
M_TABLES = {"m_main": "main", "m_notesla": "notesla"}                                  # D438-m table -> its D438-k table
FILLED = ("FIRMS_D438M_FILLED.csv", "725542d308ca04371790984adaf5fb3028ece01d3677ef2e1cedb6aed8659b72")
ROOTS |= {"m2_main": "runs_firms_m2", "m2_notesla": "runs_firms_m2_notesla"}            # D438-x4
M_TABLES |= {"m2_main": "main", "m2_notesla": "notesla"}                               # D438-x4: the same D438-k control
FILLED_M = FILLED
FILLED_OF = {"m2_main": ("FIRMS_D438M2_FILLED.csv", "35419544a2f24f4cc367d8ecbfc163254e07a93c392a108e6fa1e911103db156"),
             "m2_notesla": ("FIRMS_D438M2_FILLED.csv", "35419544a2f24f4cc367d8ecbfc163254e07a93c392a108e6fa1e911103db156")}
VSK_TAG = {"m2_main": "M2", "m2_notesla": "M2"}                                        # D438-x4: FINAL_FIRM_TOTALS_D438<tag>_VS_K (m_*: "M")
# D438-z7 / D438-z7a: the Z7 tables (the released M2 tables + Toyota's JP.heavy_re_dy_tb row; tools/d438/build_firms_z7.py), run on
# S0q_squeezed and S4_policed only (tools/runs/run_d438z7_firms.sh); same D438-k control as the M2 tables.
TABLES |= {"z7_main": ("FIRMS_D438M2_Z7.csv", "c37762f0c295b4aeab865b2e2625e04d41cc4949db61105b9152ea39ed79ea5e", "M2Z7"),
           "z7_notesla": ("FIRMS_D438M2_Z7_NO_TESLA.csv", "655c631fc64c9cab23dd622e2ba980b17863fcfadb736dab2f2752e2cc5642d1",
                          "M2Z7_NO_TESLA")}
ROOTS |= {"z7_main": "runs_firms_z7_m2", "z7_notesla": "runs_firms_z7_m2_notesla"}
M_TABLES |= {"z7_main": "main", "z7_notesla": "notesla"}
FILLED_OF |= {k: ("FIRMS_D438M2_Z7_FILLED.csv", "48c1ffaa29dc7a9df90300e679c1b19609312c2cf9430648cea3475dd97a1718")
              for k in ("z7_main", "z7_notesla")}
VSK_TAG |= {"z7_main": "M2Z7", "z7_notesla": "M2Z7"}
NO_FILL = "no firm-specific information"
OPT = ["approval_lo", "approval_hi", "delay_lo", "delay_hi", "china_share_lo", "china_share_hi", "cover_m_lo", "cover_m_hi",
       "sigma_m6_lo", "sigma_m6_hi", "sigma_m12_lo", "sigma_m12_hi", "qual_m", "va_share"]
ENGINE_SHA = "3be34f43289904569c78902e645b30338465c9d169d30de98722c74df9760322"       # ENGINE_ALLCES_D435H.csv (C)
SIGMA_SHAS = {"ff81a70533a3f7f4d915daddc09fbc36c398275187610296116c30c3afe8f5c5",
              "98de272a5a0f5a1e04b393d6166d3a468265f05516f4f5fef32ceb428825c583"}      # D435o-b: output-identical
SMAP_SHA = "4b48fc98ed08157f5e0d256dbb61f52f928103e7db5be54a255dca3158aa37f8"         # D435r
V2_SHA = "27b7fe587ac9248fe19f35c389f2eb9e0d4d7508a13e29fb8523276c477a5af9"   # waterfall_v2.py with D438-v
V2_SHAS = {V2_SHA, "a857ca0e98f17e1e14bbe4fbea676de624ff956ae2f575426d37090709700320", "7959fa5f3d3315667bcb1d44b039dcf863d032ac77bd127db8ecc9b15899e0c0", "7adaaac412b48413a0d1dfa17718e2324e48d13a92c94fbe66096f7ed871771f",
            "891be2bcf4f72cfbb1fa1adacc68cc982aec0d79490e3f8f3fa49862196c740e",
            "38d1447bc7ba208de05a4a0bc1e520df886b4e0c633b96d1219ae3c0befd1213"}  # F1: econ/west_econ/waterfall_v2.py (891be2bc + --alloc-sigma-floor; D-RS-A2-06)
# (the line below is the original comment of the 891be2bc entry)  # D438-z10: the allocator-fixed engine (NOT output-identical: not in ENGINE_EQUIV; m and k pair on plain equality, re-run both)  # D438-z7b: z5 / n189 engines, flag-off byte-identical   # D438-v: runs made on the D435p engine (D438-t and earlier) pool too
RUNS = Path.home() / "match_data/retal_v2_runs/d437"
REF_K_STATES = {"S2_tolerated", "S2_policed", "S4_policed"}                           # D437-K / 7a / 7b corrected states
REL, ABS_USER = 1e-9, 1e-6                                                             # D438-g
# D438-x5: the window-cap engine (flag off = the D438-x1 engine ad0afcd1 byte for byte, validation/d438/X5_OFF_FILES.csv; flag on =
# off per draw on blank fields, X5_TESTS.csv '3 blank'), so a run on it pairs with a D438-k control run on ad0afcd1 (G4 MANIFEST)
# D438-x5: no engine-equivalence map; the pool pairs m and k runs on the engine sha by plain equality (REVIEW_D438X4X5 3a)
DIRECT_FACTOR_GRADE = "D"                                                              # D438-h (1): assumed; D438-i: printed
COUNTRY_ORDER = {"US": 0, "JP": 1, "KR": 2, "NL": 3, "TW": 4}
FIT_ORDER = {"covered": 0, "partly": 1, "poor": 2}
REMAINDER = "other firms"


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def floor_of(m: dict) -> float:
    """F1: the allocator sigma floor of a run from its MANIFEST (no key = the engine default 0.05, as waterfall_v2 writes it)."""
    return float((m.get("alloc_sigma_floor") or {}).get("value", 0.05))


def one(xs):
    xs = sorted(set(xs), key=str)
    return xs[0] if len(xs) == 1 else xs


def ref_root(state, a):
    if getattr(a, "ref_map", None):   # D438-v: per-state reference roots, "state=dir,state=dir"; states not named fall back below
        m = dict(kv.split("=", 1) for kv in a.ref_map.split(","))
        if state in m:
            return Path(m[state]).expanduser()
    return Path(a.ref_k if state in REF_K_STATES else a.ref_c).expanduser()


def qrow(x):
    return {f"q{p:02d}": float(np.percentile(x, p)) for p in PCT} | {"mean": float(np.mean(x))}


# ------------------------------------------------------------------------------------------------------------ (2) the gate
def cmp(a, b, abs_bar=None):
    """Per element (per draw): relative 1e-9 of the headline (exact 0 where the headline is 0); abs_bar: relative OR absolute."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = np.abs(a - b)
    nz = b != 0
    rel = np.where(nz, d / np.where(nz, np.abs(b), 1.0), 0.0)
    if abs_bar is None:
        ok_el = np.where(nz, rel <= REL, a == 0)
    else:
        ok_el = (np.where(nz, rel <= REL, a == 0)) | (d <= abs_bar)
    return dict(max_rel=float(rel.max()) if rel.size else 0.0, max_abs=float(d.max()) if d.size else 0.0,
                failing=int((~ok_el).sum()), n=int(a.size), passed=bool(ok_el.all()))


def headline_gate(new: Path, ref: Path, tag: str):
    rows = []
    jn, jr = (json.loads((d / f"MANIFEST{tag}.json").read_text()) for d in (new, ref))
    diff = [k for k in ("seed", "draws", "dummy", "bound", "sens", "off") if jn.get(k) != jr.get(k)]
    diff += ["alloc_sigma_floor"] if floor_of(jn) != floor_of(jr) else []   # F1
    ln, lr = jn.get("line_sub") or {}, jr.get("line_sub") or {}
    diff += [f"line_sub.{k}" for k in ("sha256", "sigma_sha256", "sigma_map_sha256", "unresolved_as") if ln.get(k) != lr.get(k)]
    if jn.get("state_sha256") != jr.get("state_sha256"):
        diff.append("state_sha256 (the firm run's state file is not the headline's)")
    rows.append(dict(level="run inputs", key="MANIFEST", passed=not diff, note=f"differing: {diff}"))
    with np.load(new / f"V2_SECTORS_DRAWS{tag}.npz") as zn, np.load(ref / f"V2_SECTORS_DRAWS{tag}.npz") as zr:
        for lab in ("block_country", "block_input", "line_user", "line_country", "line_block"):
            if lab not in zr.files or lab not in zn.files or not np.array_equal(zr[lab], zn[lab]):
                rows.append(dict(level="labels", key=lab, passed=False, note="labels differ or are missing"))
                return rows
        bc = zr["block_country"]
        keys = sorted(k for k in zr.files if k.startswith("block/"))
        if not keys:
            rows.append(dict(level="arrays", key="block/*", passed=False, note="no block arrays in the reference"))
        for k in keys:
            if k not in zn.files or zn[k].shape != zr[k].shape:
                rows.append(dict(level="arrays", key=k, passed=False, note="missing or a different shape in the firm run"))
                continue
            B, F = zr[k], zn[k]
            rows.append(dict(level="block", key=k, **cmp(F, B)))
            for c in sorted(set(bc)):
                rows.append(dict(level=f"country {c}", key=k, **cmp(F[:, bc == c].sum(axis=1), B[:, bc == c].sum(axis=1))))
            rows.append(dict(level="all countries", key=k, **cmp(F.sum(axis=1), B.sum(axis=1))))
            u = k[len("block/"):]
            if u in zr.files and u in zn.files and zn[u].shape == zr[u].shape:
                rows.append(dict(level="user line", key=u, **cmp(zn[u], zr[u], abs_bar=ABS_USER)))
            else:
                rows.append(dict(level="user line", key=u, passed=False, note="user-line array missing or a different shape"))
    return rows


# ------------------------------------------------------------------------------------------------------------ D438-n (m_* tables)
SHORT_FIELDS = ("approval", "delay", "cover", "china_share")                          # D438-n (5): change the block shortfall
VA_BAR = 1e-12                                                                         # D438-n (2): sum of line va shares
SUMRULE_BAR = 1e-12                                                                    # the runner's sum-rule bar (V2_FIRMS_FIT)
G3_CLASS, G5_CLASS, OTHER_CLASS = "G3: va_share only", "G5: a shortfall field filled", "filled (sigma / qual_m; no shortfall field)"
NOT_IN_OUTPUTS = ("not gated: the engine does not write the per-draw line use arrays (U_L) to its outputs "
                  "(V2_SECTORS_DRAWS keeps losses only)")


def block_classes(z, fields_of):
    """D438-n: the blocks of a run where a filled field reaches a result (a named firm's line in a kept block whose table row has
    a filled field; a refused block's firms are in the remainder, so nothing filled reaches it) -> {block: {user: fields}}, class."""
    ff, fc, fi, fu, fb = (z[x] for x in ("firmline_firm", "firmline_country", "firmline_input", "firmline_user", "firmline_block"))
    reach = {}
    for j in range(len(ff)):
        fs = fields_of.get((str(ff[j]), str(fc[j]), str(fi[j]), str(fu[j])))
        if fs:
            reach.setdefault(int(fb[j]), {}).setdefault(str(fu[j]), set()).update(fs)
    cls = {}
    for b, us in reach.items():
        allf = set().union(*us.values())
        cls[b] = (G5_CLASS if any(f.startswith(SHORT_FIELDS) for f in allf) else G3_CLASS if allf == {"va_share"} else OTHER_CLASS)
    return reach, cls


def estats(d, kv, mv):
    """D438-n (4): the per-draw filled-minus-blank difference d = D438-m - D438-k (blank-field control kv, filled mv)."""
    nz = kv != 0
    rel = d[nz] / kv[nz]
    km = float(kv.mean())
    return dict(**{f"diff_q{p:02d}": float(np.percentile(d, p)) for p in (5, 50, 95)}, diff_mean=float(d.mean()),
                d438k_mean=km, d438m_mean=float(mv.mean()), rel_diff_of_mean=float(d.mean()) / km if km != 0 else np.nan,
                **{f"rel_diff_q{p:02d}": float(np.percentile(rel, p)) if rel.size else np.nan for p in (5, 50, 95)},
                draws_lower=int((d < -REL * np.abs(kv)).sum()), draws_higher=int((d > REL * np.abs(kv)).sum()), draws=int(d.size))


# D438-z7c: the z7 tables add firm lines the D438-k control cannot have (Toyota's JP.heavy_re_dy_tb rows, D438-z7a). Only those
# lines are left out of the G4 firm-line label comparison, and each run logs it as a row; every other check is unchanged.
Z7_ADDED = {("Toyota", "JP", "heavy_re_dy_tb")}
# D438-z7c: the G4 pairing compares the engine modules of a run and its control. The z7 runs are on the flag engines whose flag-off
# (and, for waterfall_firms, flag-on other-file) outputs are proved identical to the control's engines: waterfall_firms c5245064 ->
# d9f5b70d (validation/d438/Z5_OFF_FILES.csv, check_z5.py), waterfall_v2 27b7fe58 -> 7959fa5f (Z5_OFF_FILES.csv) -> 7adaaac4
# (N189_OFF_FILES.csv, check_n189.py). Used ONLY for the z7_* tables, and the pairing row names the equivalence it used.
ENGINE_EQUIV = {
    "module_sha256": [{"c52450640251a78963a1bdf5491d7a4f7cc4035337c79b4cda73848a0bf07f24",
                       "d9f5b70d909dc155e8602672ad590e47ff748bbcc6e714b2b9bd9a3e867ea90d",
                       "ac809522bad144fd4beae84e7a32311f99e8df199b8384025ea3127c949e7fc0"}],   # F1: econ/west_econ/waterfall_firms.py = d9f5b70d with its two imports
                       # re-pointed; outputs byte-identical on every z7 run (econ/tests/results/F1_REPRO_FILES.csv, D-RS-F1-02)
    "waterfall_v2_sha256": [{"27b7fe587ac9248fe19f35c389f2eb9e0d4d7508a13e29fb8523276c477a5af9",
                             "7959fa5f3d3315667bcb1d44b039dcf863d032ac77bd127db8ecc9b15899e0c0",
                             "7adaaac412b48413a0d1dfa17718e2324e48d13a92c94fbe66096f7ed871771f"}],
}
Z7_MODE = {"on": False}                                    # set in main() for --table z7_*


def d438n_run(new: Path, ref: Path, kdir: Path, tag: str, fields_of, table):
    """D438-n gates for one run (state x seed x case) of an m_* table. Returns (headline rows: G2 / G3 / reported, D438-n rows:
    G1 / identity / G4 / G5, effect rows: G4 filled-minus-blank per block / key / country / all countries, info)."""
    hrows, nrows, erows = [], [], []
    H = lambda gate, gated, **r: hrows.append(dict(gate=gate, gated=gated, **r))       # noqa: E731
    N = lambda gate, gated, **r: nrows.append(dict(gate=gate, gated=gated, **r))       # noqa: E731
    jn, jr, jk = (json.loads((d / f"MANIFEST{tag}.json").read_text()) for d in (new, ref, kdir))
    diff = [k for k in ("seed", "draws", "dummy", "bound", "sens", "off") if jn.get(k) != jr.get(k)]
    diff += ["alloc_sigma_floor"] if floor_of(jn) != floor_of(jr) else []   # F1
    ln, lr = jn.get("line_sub") or {}, jr.get("line_sub") or {}
    diff += [f"line_sub.{k}" for k in ("sha256", "sigma_sha256", "sigma_map_sha256", "unresolved_as") if ln.get(k) != lr.get(k)]
    if jn.get("state_sha256") != jr.get("state_sha256"):
        diff.append("state_sha256 (the firm run's state file is not the headline's)")
    H("G2", True, level="run inputs", key="MANIFEST", block="", user="", passed=not diff, note=f"differing: {diff}")
    lk = jk.get("line_sub") or {}
    kd = [k for k in ("seed", "draws", "dummy", "bound", "sens", "off", "state_sha256", "waterfall_v2_sha256", "module_sha256")
          if jn.get(k) != jk.get(k)]   # D438-x5: plain equality (the equivalence map was reverted after REVIEW_D438X4X5 3a; controls re-run on the new engine)
    kd += ["alloc_sigma_floor"] if floor_of(jn) != floor_of(jk) else []    # F1
    equiv_used = []
    if Z7_MODE["on"]:                                          # D438-z7c: proved-identical engines only, named in the row
        for k in ("waterfall_v2_sha256", "module_sha256"):
            if k in kd and any({jn.get(k), jk.get(k)} <= grp for grp in ENGINE_EQUIV[k]):
                kd.remove(k)
                equiv_used.append(f"{k} {str(jk.get(k))[:8]} (control) = {str(jn.get(k))[:8]} (run) by proof")
    kd += [f"line_sub.{k}" for k in ("sha256", "sigma_sha256", "sigma_map_sha256", "unresolved_as") if ln.get(k) != lk.get(k)]
    fn_, fk_ = jn.get("firms") or {}, jk.get("firms") or {}
    kd += [f"firms.{k}" for k in ("seed_offset", "seed_rule", "block_hash") if fn_.get(k) != fk_.get(k)]
    if Z7_MODE["on"] and "firms.block_hash" in kd:            # D438-z7c: the control's blocks hashed alike; extra = the z7 block only
        hn, hk = fn_.get("block_hash") or {}, fk_.get("block_hash") or {}
        extra = set(hn) - set(hk)
        if not (set(hk) - set(hn)) and all(hn[b] == hk[b] for b in hk) and extra == {f"{c}.{i}" for _, c, i in Z7_ADDED}:
            kd.remove("firms.block_hash")
            equiv_used.append(f"firms.block_hash equal on the control's {len(hk)} blocks; extra z7 block(s) {sorted(extra)}")
    N("G4", True, level="pairing", key="MANIFEST (D438-m run vs its D438-k control)", block="", user="", passed=not kd,
      note=f"same seed, draws, state, frozen inputs, engine module and per-block firm seeding; differing: {kd}"
           + (f"; D438-z7c engine equivalence used: {equiv_used}" if equiv_used else ""))
    info = dict(classes={}, reach={}, sectors=set())
    with np.load(new / f"V2_SECTORS_DRAWS{tag}.npz") as zn, np.load(ref / f"V2_SECTORS_DRAWS{tag}.npz") as zr, \
            np.load(kdir / f"V2_SECTORS_DRAWS{tag}.npz") as zk:
        for lab in ("block_country", "block_input", "line_user", "line_country", "line_block", "line_sector"):
            for nm, zz in (("headline", zr), ("D438-k", zk)):
                if lab not in zz.files or lab not in zn.files or not np.array_equal(zz[lab], zn[lab]):
                    H("G2", True, level="labels", key=f"{lab} ({nm})", block="", user="", passed=False, note="labels differ or are missing")
                    return hrows, nrows, erows, info
        keep = np.ones(len(zn["firmline_firm"]), bool) if "firmline_firm" in zn.files else None
        if Z7_MODE["on"] and keep is not None:                 # D438-z7c: the added z7 lines only, logged
            added = np.array([(str(f_), str(c_), str(i_)) in Z7_ADDED for f_, c_, i_ in
                              zip(zn["firmline_firm"], zn["firmline_country"], zn["firmline_input"])])
            keep = ~added
            N("G4", False, level="labels: z7 lines left out of the comparison (D438-z7c)", key="firmline_*", block="JP.heavy_re_dy_tb",
              user=";".join(sorted({str(u) for u in zn["firmline_user"][added]})), passed=bool(added.any()),
              note=f"{int(added.sum())} firm lines ({sorted(Z7_ADDED)}) have no D438-k counterpart; every other line is compared")
        for lab in ("firmline_firm", "firmline_country", "firmline_input", "firmline_user", "firmline_block"):
            if lab not in zk.files or lab not in zn.files or not np.array_equal(zk[lab], zn[lab][keep] if keep is not None else zn[lab]):
                N("G4", True, level="labels", key=lab, block="", user="", passed=False, note="firm-line labels differ from the D438-k control")
                return hrows, nrows, erows, info
        N("G4", True, level="labels", key="firmline_* (compared lines)", block="", user="", passed=True,
          note="firm-line labels equal to the D438-k control" + (" net of the z7 lines" if Z7_MODE["on"] else ""))
        bc, bi = zr["block_country"], zr["block_input"]
        lb, lu, lsec = zr["line_block"], zr["line_user"], zr["line_sector"]
        fb, fu, ff = zn["firmline_block"], zn["firmline_user"], zn["firmline_firm"]
        nb = len(bc)
        bname = lambda b: f"{bc[b]}.{bi[b]}"                   # noqa: E731
        reach, cls = block_classes(zn, fields_of)
        info["classes"] = {bname(b): c for b, c in cls.items()}
        info["reach"] = {bname(b): {u: sorted(fs) for u, fs in us.items()} for b, us in reach.items()}
        filled = np.zeros(nb, bool)
        filled[list(cls)] = True
        info["sectors"] = {(str(bc[lb[j]]), str(lsec[j])) for j in range(len(lb))   # the sectors of the keys with a filled field
                           if str(lu[j]) in reach.get(int(lb[j]), {})}
        va_keys = {(b, u) for b, us in reach.items() for u, fs in us.items() if "va_share" in fs}
        # line (user key) <-> its firm lines
        col = {(int(lb[j]), str(lu[j])): j for j in range(len(lb))}
        if len(col) != len(lb):
            N("identity", True, level="labels", key="line_block x line_user", block="", user="", passed=False, note="user keys not unique")
            return hrows, nrows, erows, info
        fmem = {}
        for i in range(len(fb)):
            fmem.setdefault((int(fb[i]), str(fu[i])), []).append(i)
        miss = sorted(set(fmem) ^ set(col))
        N("identity", True, level="labels", key="firm lines <-> user keys", block="", user="", passed=not miss,
          note=f"every user key has its firm lines and every firm line its key; unmatched: {miss[:5]}")
        if miss:
            return hrows, nrows, erows, info
        keys = sorted(k for k in zr.files if k.startswith("block/"))
        if not keys:
            H("G2", True, level="arrays", key="block/*", block="", user="", passed=False, note="no block arrays in the reference")
        for k in keys:
            u_ = k[len("block/"):]
            if any(k not in z.files or z[k].shape != zr[k].shape for z in (zn, zk)) or \
                    any(u_ not in z.files or z[u_].shape != zr[u_].shape for z in (zn, zr, zk)) or f"firmline/{u_}" not in zn.files:
                H("G2", True, level="arrays", key=k, block="", user="", passed=False, note="missing or a different shape")
                continue
            F, B, KB = zn[k], zr[k], zk[k]
            Fu, Bu, Ku, X = zn[u_], zr[u_], zk[u_], zn[f"firmline/{u_}"]
            # ---- G2: the D438-run (4) gate on the blocks no filled field reaches, and on totals net of the filled blocks
            H("G2", True, level="block (no filled field)", key=k, block=f"{int((~filled).sum())} blocks", user="",
              **cmp(F[:, ~filled], B[:, ~filled]))
            for b in np.flatnonzero(filled):
                H("G4 (reported, not gated)", False, level="block (filled)", key=k, block=bname(b), user="", **cmp(F[:, b], B[:, b]),
                  note=f"{cls[b]}; the filled-minus-blank effect is in FINAL_FILLED_EFFECT")
            for c in sorted(set(bc)):
                m = bc == c
                if (m & filled).any():
                    H("G4 (reported, not gated)", False, level=f"country {c}", key=k, block="", user="",
                      **cmp(F[:, m].sum(axis=1), B[:, m].sum(axis=1)), note="includes a filled block")
                    H("G2", True, level=f"country {c} net of filled blocks", key=k, block="", user="",
                      **cmp(F[:, m & ~filled].sum(axis=1), B[:, m & ~filled].sum(axis=1)))
                else:
                    H("G2", True, level=f"country {c}", key=k, block="", user="", **cmp(F[:, m].sum(axis=1), B[:, m].sum(axis=1)))
            if filled.any():
                H("G4 (reported, not gated)", False, level="all countries", key=k, block="", user="",
                  **cmp(F.sum(axis=1), B.sum(axis=1)), note="includes the filled blocks")
                H("G2", True, level="all countries net of filled blocks", key=k, block="", user="",
                  **cmp(F[:, ~filled].sum(axis=1), B[:, ~filled].sum(axis=1)))
            else:
                H("G2", True, level="all countries", key=k, block="", user="", **cmp(F.sum(axis=1), B.sum(axis=1)))
            un = ~filled[lb]
            H("G2", True, level="user line (blocks with no filled field)", key=u_, block="", user=f"{int(un.sum())} keys",
              **cmp(Fu[:, un], Bu[:, un], abs_bar=ABS_USER))
            # ---- G3 (va_share-only blocks: keys without a filled va_share = v2 per draw); the other keys of filled blocks reported
            for j in np.flatnonzero(~un):
                b, us = int(lb[j]), str(lu[j])
                if cls[b] == G3_CLASS and (b, us) not in va_keys:
                    H("G3", True, level="user key without a filled va_share", key=u_, block=bname(b), user=us,
                      **cmp(Fu[:, j], Bu[:, j], abs_bar=ABS_USER))
                else:
                    H("G4 (reported, not gated)", False, level="user key (filled)", key=u_, block=bname(b), user=us,
                      **cmp(Fu[:, j], Bu[:, j], abs_bar=ABS_USER),
                      note=f"{cls[b]}; fields here: {sorted(reach[b].get(us, set())) or 'none (a key of a non-va_share-only block)'}")
            # ---- the identity (the run's own arrays): firm lines -> user key -> block, per draw, every block
            S_ = np.stack([X[:, fmem[(int(lb[j]), str(lu[j]))]].sum(axis=1) for j in range(len(lb))], axis=1)
            N("identity", True, level="firm lines = user key (every key, every block)", key=u_, block="all", user=f"{len(lb)} keys",
              **cmp(S_, Fu, abs_bar=ABS_USER))
            SB = np.stack([Fu[:, lb == b].sum(axis=1) for b in range(nb)], axis=1)
            N("identity", True, level="user keys = block (every block)", key=k, block="all", user="", **cmp(SB, F, abs_bar=ABS_USER))
            # ---- G4: the control equals v2 is read from its committed gate; here D438-m = D438-k off the filled blocks, and the effect
            N("G4", True, level="D438-m = D438-k on the blocks with no filled field", key=k, block=f"{int((~filled).sum())} blocks",
              user="", **cmp(F[:, ~filled], KB[:, ~filled]))
            for b in np.flatnonzero(filled):
                erows.append(dict(level="block", country=str(bc[b]), input=str(bi[b]), user="", sector="", block_class=cls[b],
                                  key=k, **estats(F[:, b] - KB[:, b], KB[:, b], F[:, b])))
                for j in np.flatnonzero(lb == b):
                    us = str(lu[j])
                    erows.append(dict(level="user key", country=str(bc[b]), input=str(bi[b]), user=us, sector=str(lsec[j]),
                                      block_class=cls[b], key=u_, filled_here=", ".join(sorted(reach[b].get(us, set()))) or "none",
                                      **estats(Fu[:, j] - Ku[:, j], Ku[:, j], Fu[:, j])))
            for c in sorted({str(bc[b]) for b in np.flatnonzero(filled)}):
                m = bc == c
                erows.append(dict(level="country", country=c, input="ALL", user="", sector="", block_class="", key=k,
                                  **estats(F[:, m].sum(axis=1) - KB[:, m].sum(axis=1), KB[:, m].sum(axis=1), F[:, m].sum(axis=1))))
            if filled.any():
                erows.append(dict(level="all countries", country="ALL", input="ALL", user="", sector="", block_class="", key=k,
                                  **estats(F.sum(axis=1) - KB.sum(axis=1), KB.sum(axis=1), F.sum(axis=1))))
        # ---- G1: conservation per user key (what the outputs carry), the tonne gate; G5 listed
        FR = pd.read_csv(new / f"V2_FIRMS{tag}.csv", low_memory=False)
        ok_ = lambda v: v is True or (isinstance(v, (bool, np.bool_)) and bool(v)) or str(v) == "True"   # noqa: E731
        for r in FR[FR["level"] == "tonne_gate"].to_dict("records"):
            N("G1", True, level="tonne gate (per block x variant, every draw x month)", key=r["variant"],
              block=f"{r['country']}.{r['input']}", user="", passed=ok_(r["pass"]), max_rel=r["max_rel"], max_abs=r["max_abs_diff"],
              note=f"bar {r['bar']}; mixed stage-1 / stage-2 draw-months {r['mixed_draw_months']}")
        tg = jn.get("tonne_gate") or {}
        N("G1", True, level="tonne gate (run, MANIFEST)", key="all variants", block="all", user="", passed=bool(tg.get("passed")),
          max_rel=tg.get("max_rel"), note=f"bar {tg.get('bar')}")
        ph = FR[(FR["level"] == "gate") & (FR["check"] == "block: firm + remainder class shortfall - block shortfall")]
        for r in ph.to_dict("records"):
            N("G1", True, level="block shortfall tonnes: firms + remainder classes = block (engine gate, over the quantiles)",
              key=f"{r['variant']}/{r['line']}/{r['window']}", block=f"{r['country']}.{r['input']}", user="", passed=ok_(r["pass"]),
              max_abs=r["max_abs_diff"], note=f"bar {r['bar']}")
        try:
            FT = pd.read_csv(new / f"V2_FIRMS_FIT{tag}.csv")
        except pd.errors.EmptyDataError:                       # a state with no firm block writes an empty fit file
            FT = pd.DataFrame(columns=["country", "input", "sum_rule_max_dev"])
        for (c_, i_), g in FT.groupby(["country", "input"]):
            dv = float(g["sum_rule_max_dev"].max())
            N("G1", True, level="use: firms + other firms = the sector's drawn use (requirement shares, max over draws)",
              key="sum_rule_max_dev", block=f"{c_}.{i_}", user="", passed=dv <= SUMRULE_BAR, max_abs=dv, note=f"bar {SUMRULE_BAR:g}")
        for b, us in sorted(reach.items()):
            for u, fs in sorted(us.items()):
                if "va_share" not in fs:
                    continue
                fl_ = [str(ff[i]) for i in fmem[(b, u)] if str(ff[i]) != REMAINDER]
                vas = [float(x) for x in table[(table["country"] == str(bc[b])) & (table["input"] == str(bi[b]))
                                               & (table["user_key"] == u) & table["firm"].isin(fl_)]["va_share"] if str(x).strip()]
                vf = np.zeros(1)
                for v in vas:                                  # the engine's order: firms' va summed, the remainder max(1 - sum, 0)
                    vf = vf + np.full(1, v)
                tot = float((vf + np.maximum(1.0 - vf, 0.0))[0])
                N("G1", True, level="sum of line va exposures = 1 (filled va_share as exposure, D438-o (1): a point, the same on every draw)", key=u, block=bname(b),
                  user=u, passed=bool(vf[0] <= 1.0 and abs(tot - 1.0) <= VA_BAR), max_abs=abs(tot - 1.0),
                  note=f"firms' va {vas} (sum {float(vf[0]):.6g}) + other firms {max(1.0 - float(vf[0]), 0.0):.6g}; bar {VA_BAR:g}")
        # D438-o (3): the cost-share clip gate and the line va shares (= use shares) per key, written by the engine since D438-o
        cg = jn.get("cost_clip_gate")
        N("G1", True, level="cost-share clip gate (run, MANIFEST; D438-o (3))", key="all variants", block="all", user="",
          passed=bool((cg or {}).get("passed")), max_rel=(cg or {}).get("max_rel"),
          note=(f"bar {cg.get('bar')}; clip bound on {cg.get('stage2_clipped')} mixed-clock key-draw-months; {cg.get('rule')}" if cg
                else "the run carries no cost_clip_gate (an engine before D438-o): refused"))
        for r in (FR[FR["level"] == "cost_clip_gate"].to_dict("records") if "level" in FR else []):
            N("G1", True, level="sum of cs_L x va_L = key cost share; cs2 x VA2 = cs x U2 / Uk in mixed-clock months (D438-o (3))",
              key="per key x draw (x month x variant)", block=f"{r['country']}.{r['input']}", user="", passed=ok_(r["pass"]),
              max_rel=r["max_rel"], note=f"bar {r['bar']}; mixed-clock key-draw-months {r['stage2_mixed']}; clip bound on "
                                         f"{r['stage2_clipped']}")
            N("G1", True, level="sum of line va shares = 1 (va = use share, D438-o (1); per key, per draw)", key="per key x draw",
              block=f"{r['country']}.{r['input']}", user="", passed=bool(float(r["line_va_sum_max_dev"]) <= VA_BAR),
              max_abs=r["line_va_sum_max_dev"], note=f"bar {VA_BAR:g}")
        N("G1", False, level="sum of line use = v2 line use (per key, per draw, 1e-12 relative)", key="per key x draw x variant",
          block="every block", user="", passed=np.nan, note=NOT_IN_OUTPUTS)
        for b in sorted(cls):
            N("G5" if cls[b] == G5_CLASS else "class", False, level="filled block", key=cls[b], block=bname(b), user="",
              passed=np.nan, note=("G5: only G1, the tonne gate, the identity and G4 apply" if cls[b] == G5_CLASS else
                                   "G1, the tonne gate, the identity, G3 and G4 apply" if cls[b] == G3_CLASS else
                                   "G1, the tonne gate, the identity and G4 apply (G3 is for va_share-only blocks)")
              + "; fields reaching the result: " + "; ".join(f"{u}: {', '.join(sorted(fs))}" for u, fs in sorted(reach[b].items())))
        N("G3", False, level="cut fraction of every line = the blank-field run's", key="per line x draw x month", block=", ".join(
            bname(b) for b in sorted(cls) if cls[b] == G3_CLASS) or "none", user="", passed=np.nan,
          note="not gated: the engine does not write the per-line cut fractions; the diagnosis (DIAG_D438M_GATE.csv ff2a07f, (5)) "
               "found them bit-identical on a 200-draw capture")
    return hrows, nrows, erows, info


def committed(path: Path):
    """The commit that holds `path` unchanged (or None)."""
    import subprocess
    top = subprocess.run(["git", "-C", str(path.parent), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if top.returncode:
        return None
    st = subprocess.run(["git", "-C", top.stdout.strip(), "status", "--porcelain", "--", str(path)], capture_output=True, text=True)
    lg = subprocess.run(["git", "-C", top.stdout.strip(), "log", "-1", "--format=%H", "--", str(path)], capture_output=True, text=True)
    return lg.stdout.strip() if (not st.stdout.strip() and lg.stdout.strip()) else None


def d438n_gates(a, root, out, states, seeds, sfx, fields_of, table, kroot, ksfx, kname, ksha):
    """D438-n: G1-G5 over every run of an m_* table. Writes GATE_HEADLINE_D438<sfx>.csv (G2, G3 and the reported rows) and
    GATE_D438N_D438<sfx>.csv (the G4 control, G1, the identity, G5); on any gated failure returns None (no firm table). On a pass
    writes FINAL_FILLED_EFFECT_D438<sfx>.csv (G4: the filled-minus-blank effect per block / key, pooled over the seeds)."""
    ctrl = []
    C = lambda **r: ctrl.append(dict(state="", seed="", case="", gate="G4", gated=True, **r))     # noqa: E731
    kg, km = kroot / f"GATE_HEADLINE_D438{ksfx}.csv", kroot / f"MANIFEST_FINAL_FIRMS_D438{ksfx}.json"
    if not kg.exists() or not km.exists():
        C(level="control", key=str(kroot), block="", user="", passed=False, note="the D438-k pool's gate / MANIFEST is missing")
        kG, kman = pd.DataFrame(columns=["state", "seed", "case", "passed"]), {}
    else:
        kG, kman = pd.read_csv(kg), json.loads(km.read_text())
    C(level="control: committed", key=kg.name, block="", user="", passed=committed(kg) is not None if kg.exists() else False,
      note=f"commit {committed(kg) if kg.exists() else None}")
    C(level="control: committed", key=km.name, block="", user="", passed=committed(km) is not None if km.exists() else False,
      note=f"commit {committed(km) if km.exists() else None}")
    C(level="control: table", key=kname, block="", user="", passed=kman.get("table_sha256") == ksha, note=f"{kman.get('table_sha256')}")
    C(level="control: D438-run (4) in full", key=kg.name, block="", user="",
      passed=bool(len(kG)) and bool(kG["passed"].astype(str).eq("True").all()) and bool((kman.get("headline_gate") or {}).get("passed"))
      and not kman.get("partial", True), note=f"{len(kG)} rows; failing {int((~kG['passed'].astype(str).eq('True')).sum())}; "
                                             f"MANIFEST headline_gate.passed {(kman.get('headline_gate') or {}).get('passed')}; "
                                             f"partial {kman.get('partial')}")
    have = set(zip(kG["state"].astype(str), kG["seed"].astype(int), kG["case"].astype(str))) if len(kG) else set()
    need = {(st, s, c) for st in states for s in seeds for c in CASES}
    C(level="control: covers every run", key=kg.name, block="", user="", passed=need <= have,
      note=f"missing {sorted(need - have)[:5]}")
    hall, nall, eall, infos = [], [], [], {}
    for st in states:
        for s in seeds:
            for case, tag in CASES.items():
                ref, kdir, new = ref_root(st, a) / f"seed{s}/{st}", kroot / f"seed{s}/{st}", root / f"seed{s}/{st}"
                miss = [str(d) for d in (ref, kdir) for f in (f"V2_SECTORS_DRAWS{tag}.npz", f"MANIFEST{tag}.json") if not (d / f).exists()]
                if miss:
                    hall.append(dict(state=st, seed=s, case=case, reference=str(ref), gate="G2", gated=True, level="reference",
                                     key="", passed=False, note=f"missing arrays / MANIFEST: {miss}"))
                    continue
                h, n, e, info = d438n_run(new, ref, kdir, tag, fields_of, table)
                hall += [dict(state=st, seed=s, case=case, reference=str(ref), **r) for r in h]
                nall += [dict(state=st, seed=s, case=case, **r) for r in n]
                eall += [dict(state=st, seed=s, case=case, **r) for r in e]
                infos[(st, s, case)] = info
        cl = {json.dumps(v["classes"], sort_keys=True) for (st_, _, _), v in infos.items() if st_ == st}
        nall.append(dict(state=st, seed="", case="", gate="class", gated=True, level="filled-block classes identical over seeds / cases",
                         key="", block="", user="", passed=len(cl) == 1, note="; ".join(sorted(cl))))
    HG = pd.DataFrame(hall)
    NG = pd.DataFrame(ctrl + nall)
    go = out / f"GATE_HEADLINE_D438{sfx}.csv"
    no = out / f"GATE_D438N_D438{sfx}.csv"
    HG.to_csv(go, index=False, float_format="%.6g")
    NG.to_csv(no, index=False, float_format="%.6g")
    both = pd.concat([HG, NG], ignore_index=True)
    for c in ("max_rel", "max_abs"):                          # a run whose gates all stop early writes rows without these columns
        if c not in both:
            both[c] = np.nan
    gd = both[both["gated"].astype(bool)]
    okv = gd["passed"].map(lambda v: v is True or (isinstance(v, (bool, np.bool_)) and bool(v)))
    gate_ok = bool(len(gd)) and bool(okv.all())
    summ = (gd.assign(ok=okv).groupby(["gate", "level"], sort=True)
            .agg(rows=("ok", "size"), failing_rows=("ok", lambda x: int((~x).sum())), max_rel=("max_rel", "max"), max_abs=("max_abs", "max")))
    print(f"D438-n gates (G1-G5): {'PASS' if gate_ok else 'FAIL'} ({len(HG)} + {len(NG)} rows; {go}, {no})")
    print(summ.to_string())
    ng = both[~both["gated"].astype(bool)].groupby(["gate", "level"]).size()
    print("not gated (reported):")
    print(ng.to_string())
    if not gate_ok:
        print("pool_firms: a D438-n gate FAILED; no firm table is written", file=sys.stderr)
        return None
    # ---- G4: the filled-minus-blank effect, pooled (mean of the seeds' quantiles; the relative difference of the pooled means)
    E = pd.DataFrame(eall)
    EF = pd.DataFrame()
    if len(E):
        E["filled_here"] = E["filled_here"].fillna("") if "filled_here" in E else ""
        E["key"] = E["key"].str.replace("block/", "", regex=False)
        E[["variant", "line", "window"]] = E["key"].str.split("/", expand=True)
        E["line"] = E["line"] + "_va_musd"
        gk = ["state", "case", "level", "country", "input", "user", "sector", "block_class", "filled_here", "variant", "line", "window"]
        rows = []
        for k, g in E.groupby(gk, sort=False):
            if len(g) != len(seeds):
                sys.exit(f"pool_firms refused: effect {dict(zip(gk, k))} has {len(g)} seeds")
            rel = g["diff_mean"] / g["d438k_mean"].where(g["d438k_mean"] != 0)
            rows.append(dict(zip(gk, k), **{c: g[c].mean() for c in ("diff_q05", "diff_q50", "diff_q95", "diff_mean", "d438k_mean",
                                                                    "d438m_mean")},
                             rel_diff_of_mean=g["diff_mean"].mean() / g["d438k_mean"].mean() if g["d438k_mean"].mean() != 0 else np.nan,
                             rel_diff_of_mean_seed_min=rel.min(), rel_diff_of_mean_seed_max=rel.max(),
                             **{c: g[c].mean() for c in ("rel_diff_q05", "rel_diff_q50", "rel_diff_q95")},
                             draws_lower=int(g["draws_lower"].sum()), draws_higher=int(g["draws_higher"].sum()), draws=int(g["draws"].sum()),
                             seeds=len(g)))
        EF = pd.DataFrame(rows)
        EF = EF.assign(_o=order_key(EF), _c=EF["level"].map({"block": 0, "user key": 0, "country": 1, "all countries": 2}),
                       _l=EF["level"].map({"block": 0, "user key": 1, "country": 0, "all countries": 0}))
        EF = EF.sort_values(["state", "case", "_o", "country", "_c", "input", "_l", "user", "variant", "line", "window"],
                            kind="stable").drop(columns=["_o", "_c", "_l"])   # each block, then its keys; the country; all countries
        EF["note"] = ("D438-n (4): D438-m (filled fields) minus D438-k (the same seeds, the fields blank), per draw; diff_* quantiles of "
                      "the per-draw difference (mean of the seeds' quantiles), rel_diff_of_mean = pooled mean difference / pooled "
                      "D438-k mean, rel_diff_q* quantiles of the per-draw relative difference; the v2 headline is unchanged "
                      "(D438-run (5)), so the D438-m firm rows of these blocks do not sum to it")
    eo = out / f"FINAL_FILLED_EFFECT_D438{sfx}.csv"
    EF.to_csv(eo, index=False, float_format="%.6g")
    classes = {st: next((v["classes"] for (st_, _, _), v in infos.items() if st_ == st), {}) for st in states}
    reach = {st: next((v["reach"] for (st_, _, _), v in infos.items() if st_ == st), {}) for st in states}
    sectors = {(st, c_, sec) for (st, _, _), v in infos.items() for c_, sec in v["sectors"]}
    n_info = dict(gate_files=[go.name, no.name], effect_file=eo.name, classes=classes, reach=reach, sectors=sorted(sectors),
                  control=dict(root=str(kroot), gate=kg.name, gate_commit=committed(kg), manifest_commit=committed(km)),
                  summary=summ.reset_index().to_dict(orient="records"),
                  not_gated=[f"{g_} / {l_}" for g_, l_ in ng.index])
    return go, gate_ok, summ, n_info, EF


# ------------------------------------------------------------------------------------------------------------ annotations
def factor_ranges(text):
    """'traction [0.40, 0.75] on 29.66-73.29 t/mo; ancillary [0.10, 0.50] on ...' -> 'traction [0.40, 0.75]; ancillary [0.10, 0.50]'."""
    return "; ".join(m.group(0) for m in re.finditer(r"[A-Za-z_]+ \[[0-9.]+, [0-9.]+\]", str(text)))


def order_key(df):
    return df["country"].map(lambda c: COUNTRY_ORDER.get(c, 5 if c != "ALL" else 6))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", choices=sorted(TABLES), required=True)
    ap.add_argument("--root", default=None, help="the runs (default: the table's pinned root under d438/)")
    ap.add_argument("--out", default=None, help="the pool's outputs (default: --root)")
    ap.add_argument("--states", default=",".join(STATES))
    ap.add_argument("--seeds", default=",".join(map(str, SEEDS)))
    ap.add_argument("--ref-c", default=str(RUNS / "runs_c"), help="the D437 headline for the unchanged states")
    ap.add_argument("--ref-k", default=str(RUNS / "runs_c_k"), help="the D437 headline for S2_tolerated / S2_policed / S4_policed")
    ap.add_argument("--allow-partial", action="store_true", help="a test: fewer than five seeds (the output says so)")
    ap.add_argument("--ref-map", default=None, help="D438-v: per-state headline roots 'state=dir,...' (overrides --ref-c / --ref-k for the named states)")
    ap.add_argument("--k-root", default=None, help="m_* tables: the pooled D438-k results to compare with (default: its pinned root)")
    a = ap.parse_args()
    tname, tsha, sfx = TABLES[a.table]
    is_m = a.table in M_TABLES
    Z7_MODE["on"] = a.table.startswith("z7_")                 # D438-z7c
    FILLED = FILLED_OF.get(a.table, FILLED_M)                  # D438-x4: the M2 tables' filled-fields file; the m_* tables' as before
    root = Path(a.root or D438 / ROOTS[a.table]).expanduser()
    out = Path(a.out).expanduser() if a.out else root
    out.mkdir(parents=True, exist_ok=True)
    states, seeds = a.states.split(","), [int(s) for s in a.seeds.split(",")]
    if not set(states) <= set(STATES):
        sys.exit(f"unknown state(s): {sorted(set(states) - set(STATES))}")
    if seeds != SEEDS and not a.allow_partial:
        sys.exit(f"seeds {seeds}: the pool needs {SEEDS} (--allow-partial for a test)")
    if sha(INPUTS / tname) != tsha:
        sys.exit(f"refused: {tname} sha256 {sha(INPUTS / tname)} is not the frozen table {tsha}")
    if is_m:                                                   # D438-m: the filled fields, checked against the table cell by cell
        if sha(INPUTS / FILLED[0]) != FILLED[1]:
            sys.exit(f"refused: {FILLED[0]} sha256 {sha(INPUTS / FILLED[0])} is not the frozen file {FILLED[1]}")
        TM = pd.read_csv(INPUTS / tname, dtype=str).fillna("")
        FL = pd.read_csv(INPUTS / FILLED[0], dtype=str).fillna("")
        FL = FL[FL["firm"].isin(set(TM["firm"]))].reset_index(drop=True)
        rk = ["firm", "country", "input", "user_key"]
        tkeys, fkeys = set(map(tuple, TM[rk].to_numpy())), set(map(tuple, FL[rk].to_numpy()))
        if tkeys != fkeys:
            sys.exit(f"refused: {FILLED[0]} rows do not match {tname}: {sorted(tkeys ^ fkeys)}")
        mism = []
        for r in TM.itertuples(index=False):
            k = tuple(getattr(r, c) for c in rk)
            g = FL[(FL[rk] == pd.Series(k, index=rk)).all(axis=1) & (FL["field"] != "none")]
            cols = {c for x in g["columns"] for c in x.split(";") if c}
            filled = {c for c in OPT if getattr(r, c).strip()}
            if cols != filled:
                mism.append(f"{k}: table {sorted(filled)} vs filled file {sorted(cols)}")
            for x in g[g["point_or_range"] == "range"].itertuples():
                lo_c, hi_c = x.columns.split(";")
                if float(getattr(r, lo_c)) != float(x.range_lo) or float(getattr(r, hi_c)) != float(x.range_hi):
                    mism.append(f"{k} {x.field}: table [{getattr(r, lo_c)}, {getattr(r, hi_c)}] vs [{x.range_lo}, {x.range_hi}]")
            if (g["grade"] != "C").any():
                mism.append(f"{k}: a filled field not of grade C: {sorted(set(g['grade']))}")
        if mism:
            sys.exit(f"refused: {FILLED[0]} does not match {tname}: {mism}")
        fdesc = lambda x: f"{x.field} {x.written} (grade {x.grade})"            # noqa: E731
        by_row = {}                                            # (firm, country, input, user) -> ["approval [0.25, 0.75] (grade C)", ...]
        fields_of = {}                                         # D438-n: (firm, country, input, user) -> {field, ...}
        for x in FL[FL["field"] != "none"].itertuples():
            by_row.setdefault((x.firm, x.country, x.input, x.user_key), []).append(fdesc(x))
            fields_of.setdefault((x.firm, x.country, x.input, x.user_key), set()).add(x.field)
        kt = M_TABLES[a.table]                                 # D438-n (4): the paired control (the D438-k runs and their pool)
        kname, ksha, ksfx = TABLES[kt]
        kroot = Path(a.k_root or D438 / ROOTS[kt]).expanduser()

    # ---- (1) run checks
    inputs, mans, bad, dummy_bad = {}, [], [], []
    for st in states:
        for s in seeds:
            for case, tag in list(CASES.items()) + [("dummy", DUMMY)]:
                d = root / f"seed{s}/{st}"
                need = [d / f"{x}{tag}.csv" for x in ("V2_LOSSES", "V2_FIRMS", "V2_CHECKS")] + [d / f"MANIFEST{tag}.json"]
                if case != "dummy":
                    need.append(d / f"V2_SECTORS_DRAWS{tag}.npz")
                for x in need:
                    if not x.exists():
                        sys.exit(f"missing run output: {x} (is the run finished?)")
                    if x.suffix != ".npz":
                        inputs[str(x.relative_to(root))] = sha(x)
                M = json.loads((d / f"MANIFEST{tag}.json").read_text())
                mans.append(M)
                ls, fm = M.get("line_sub") or {}, M.get("firms") or {}
                why = []
                if ls.get("sha256") != ENGINE_SHA or ls.get("sigma_sha256") not in SIGMA_SHAS or ls.get("sigma_map_sha256") != SMAP_SHA:
                    why.append("C's frozen inputs")
                if ls.get("unresolved_as") != ("sub" if case == "lo" else "nosub"):
                    why.append("UNRESOLVED setting")
                if M.get("seed") != s or bool(M.get("dummy")) != (case == "dummy"):
                    why.append("seed / dummy")
                if fm.get("sha256") != tsha:
                    why.append(f"firm table (not {tname})")
                if M.get("waterfall_v2_sha256") not in V2_SHAS:
                    why.append("waterfall_v2 is not the D435p engine")
                if not M.get("additivity_gate_pass") or not (M.get("tonne_gate") or {}).get("passed"):
                    why.append("(A) / tonne gate")
                if "cost_clip_gate" in M and not (M.get("cost_clip_gate") or {}).get("passed"):
                    why.append("D438-o (3) cost-share clip gate")
                if is_m and "cost_clip_gate" not in M:
                    why.append("no D438-o (3) cost-share clip gate (an engine before D438-o)")
                if why:
                    bad.append(f"seed{s}/{st}{tag}: {', '.join(why)}")
                if case == "dummy":
                    L = pd.read_csv(d / f"V2_LOSSES{tag}.csv")
                    F = pd.read_csv(d / f"V2_FIRMS{tag}.csv")
                    body = F[~F["level"].isin(["gate", "fit", "tonne_gate", "refused_block"]) & (F["line"] != "stockout_month")]
                    mx = max(float(L[QS].abs().to_numpy().max()), float(body[QS].abs().to_numpy().max()) if len(body) else 0.0)
                    if mx > 0:
                        dummy_bad.append(f"seed{s}/{st}: max |x| {mx:g}")
    mods = {m.get("module_sha256") for m in mans}
    if len(mods) != 1:
        bad.append(f"more than one waterfall_firms module over the pool: {sorted(mods, key=str)}")
    wcap = {bool((m.get("window_cap") or {}).get("on")) for m in mans}                 # D438-x5: one window-cap setting
    if len(wcap) != 1:
        bad.append("runs with the window cap on and off in one pool (D438-x5)")
    floors = {floor_of(m) for m in mans}                       # F1: one allocator sigma floor over the pool
    if len(floors) != 1:
        bad.append(f"more than one allocator sigma floor over the pool: {sorted(floors)}")
    draws = {m.get("draws") for m in mans if not m.get("dummy")}
    if len(draws) != 1:
        bad.append(f"more than one draw count: {sorted(draws, key=str)}")
    if bad or dummy_bad:
        sys.exit(f"pool_firms refused: run checks failed: {bad}; dummy: {dummy_bad}")

    # ---- (2) the D438-run (4) headline gate (per draw); for the m_* tables the D438-n gates G1-G5
    if is_m:
        nres = d438n_gates(a, root, out, states, seeds, sfx, fields_of, TM, kroot, ksfx, kname, ksha)
        if nres is None:
            return 1
        go, gate_ok, summ, n_info, EF = nres
    else:
        grows = []
        for st in states:
            for s in seeds:
                for case, tag in CASES.items():
                    ref = ref_root(st, a) / f"seed{s}/{st}"
                    if not (ref / f"V2_SECTORS_DRAWS{tag}.npz").exists() or not (ref / f"MANIFEST{tag}.json").exists():
                        grows.append(dict(state=st, seed=s, case=case, reference=str(ref), level="reference", key="", passed=False,
                                          note="the D437 headline's arrays / MANIFEST are missing"))
                        continue
                    grows += [dict(state=st, seed=s, case=case, reference=str(ref), **r)
                              for r in headline_gate(root / f"seed{s}/{st}", ref, tag)]
        G = pd.DataFrame(grows)
        go = out / f"GATE_HEADLINE_D438{sfx}.csv"
        G.to_csv(go, index=False, float_format="%.6g")
        gate_ok = bool(len(G)) and bool(G["passed"].all())
        summ = (G[G["level"].isin(["block", "all countries", "user line"]) | G["level"].str.startswith("country")]
                .assign(lv=lambda x: x["level"].where(~x["level"].str.startswith("country"), "country"))
                .groupby("lv")[["max_rel", "max_abs", "failing"]].max())
        print(f"D438-run (4) headline gate: {'PASS' if gate_ok else 'FAIL'} ({len(G)} rows; {go})")
        print(summ.to_string())
        if not gate_ok:
            print("pool_firms: the D438-run (4) gate FAILED; no firm table is written", file=sys.stderr)
            return 1

    # ---- (3) refusals: identical across seeds and cases within a state
    refused, ref_rows = {}, []
    for st in states:
        seen = {json.dumps(m["firms"].get("refused"), sort_keys=True, default=str) for m in mans
                if m["state"].endswith(f"/{st}.yaml") and not m.get("dummy")}
        if len(seen) != 1:
            sys.exit(f"pool_firms refused: {st}: the refused blocks differ across seeds / cases")
        refused[st] = json.loads(seen.pop())
        for r in refused[st]:
            ref_rows.append(dict(state=st, country=r["country"], input=r["input"], firms="; ".join(r["firms"]),
                                 sector_lines="; ".join(r["sector_lines"]), firm_need_mid_share_u0=r["firm_need_mid"],
                                 sector_use_central_share_u0=r["sector_use_central"],
                                 need_over_sector_use=r["need_over_sector_use"], note=r["note"]))

    # ---- annotations: requirement grade, direct factor, fit flags
    build = pd.read_csv(INPUTS / "FIRMS_D438_BUILD.csv")
    ann = {(r.firm, r.country, r.input): dict(requirement_grade=r.requirement_grade, direct_factor=factor_ranges(r.direct_factor),
                                              direct_factor_grade=DIRECT_FACTOR_GRADE) for r in build.itertuples()}
    fit = {}                                                   # (state, country, input, firm) -> (quality, edge, floor, iq)
    sx = lambda v: v if isinstance(v, str) else ""             # noqa: E731
    for st in states:
        F = pd.read_csv(root / f"seed{seeds[0]}/{st}/V2_FIRMS{CASES['lo']}.csv")
        for r in F[F["level"] == "fit"].itertuples():
            fit[(st, r.country, r.input, r.firm)] = (sx(r.fit_quality), sx(r.grid_edge), sx(r.floor_flag), sx(r.input_question))
    notes_file = f"FIRM_TABLE_NOTES_D438{sfx}.csv"

    def flag_list(ks, i):                                      # D438-k: the blocks a flag comes from
        return "; ".join(f"{k[1]}.{k[2]}: {fit[k][i]}" for k in sorted(ks) if fit[k][i])

    def annotate(df):
        def per(r):
            if r["firm"] == REMAINDER:
                return pd.Series(dict(requirement_grade="", direct_factor="", direct_factor_grade="", fit_quality_flag="", grid_edge="",
                                      floor_flag="", input_question="", table_notes=""))
            if r["country"] == "ALL":                          # a firm total: the worst of its blocks
                ks = [k for k in fit if k[0] == r["state"] and k[3] == r["firm"]]
                qs = [fit[k][0] for k in ks if fit[k][0]]
                bl = [(k[3], k[1], k[2]) for k in ks if (k[3], k[1], k[2]) in ann]   # its named (not refused) blocks here
                return pd.Series(dict(requirement_grade=max((ann[k]["requirement_grade"] for k in bl), default=""),
                                      direct_factor=" | ".join(f"{k[1]}.{k[2]}: {ann[k]['direct_factor']}" for k in bl),
                                      direct_factor_grade=DIRECT_FACTOR_GRADE if bl else "",
                                      fit_quality_flag=max(qs, key=FIT_ORDER.get) if qs else "",
                                      grid_edge="; ".join(sorted({fit[k][1] for k in ks if fit[k][1]})),
                                      floor_flag=flag_list(ks, 2), input_question=flag_list(ks, 3), table_notes=notes_file))
            x = ann.get((r["firm"], r["country"], r["input"]), {})
            fq = fit.get((r["state"], r["country"], r["input"], r["firm"]), ("", "", "", ""))
            return pd.Series(dict(requirement_grade=x.get("requirement_grade", ""), direct_factor=x.get("direct_factor", ""),
                                  direct_factor_grade=x.get("direct_factor_grade", ""), fit_quality_flag=fq[0], grid_edge=fq[1],
                                  floor_flag=fq[2], input_question=fq[3], table_notes=notes_file))
        return pd.concat([df.reset_index(drop=True), df.reset_index(drop=True).apply(per, axis=1)], axis=1) if len(df) else df

    # ---- the firm tables (mean of the seeds' quantiles)
    keys = ["state", "case", "level", "firm", "country", "input", "user", "sector", "licence_class", "variant", "line", "window"]
    per = []
    for st in states:
        for case, tag in CASES.items():
            for s in seeds:
                F = pd.read_csv(root / f"seed{s}/{st}/V2_FIRMS{tag}.csv")
                F = F[F["level"].isin(["firm_line", "firm_block", "firm_total", "remainder_line"])]
                per.append(F.assign(state=st, case=case, seed=s))
    P = pd.concat(per, ignore_index=True)
    P[keys] = P[keys].fillna("")
    rows = []
    for k, g in P.groupby(keys, sort=False):
        if len(g) != len(seeds):
            sys.exit(f"pool_firms refused: {dict(zip(keys, k))} has {len(g)} seeds, not {len(seeds)}")
        vx = ({"va_exposure": (lambda v: v[0] if len(v) == 1 else np.nan if not v else
                               sys.exit(f"pool_firms refused: {dict(zip(keys, k))}: va_exposure differs across seeds {v}"))(
                   sorted(set(g["va_exposure"].dropna().astype(float))))} if "va_exposure" in g else {})
        rows.append(dict(zip(keys, k), grade=one(g["grade"].fillna("")), **vx, **{q: g[q].mean() for q in QS},
                         q50_seed_min=g["q50"].min(), q50_seed_max=g["q50"].max(), q95_seed_min=g["q95"].min(),
                         q95_seed_max=g["q95"].max(), seeds=len(g)))
    R = pd.DataFrame(rows)
    R = annotate(R)
    if is_m and len(R):                                        # D438-m: which fields are filled, on every firm row
        blocks_of = {}                                         # (state, case, firm) -> its firm blocks in this pool
        for r in R[R["level"] == "firm_block"].itertuples():
            blocks_of.setdefault((r.state, r.case, r.firm), set()).add((r.country, r.input))

        def block_fill(firm, c_, i_, with_block):
            us = sorted(k[3] for k in by_row if k[:3] == (firm, c_, i_))
            pre = f"{c_}.{i_}." if with_block else ""
            return [f"{pre}{u}: {', '.join(by_row[(firm, c_, i_, u)])}" for u in us]

        def ffill(r):
            if r["firm"] == REMAINDER:
                return ""
            if r["level"] == "firm_line":
                return "; ".join(by_row.get((r["firm"], r["country"], r["input"], r["user"]), [])) or NO_FILL
            if r["level"] == "firm_block":
                return " | ".join(block_fill(r["firm"], r["country"], r["input"], False)) or NO_FILL
            return " | ".join(x for c_, i_ in sorted(blocks_of.get((r["state"], r["case"], r["firm"]), ()))
                              for x in block_fill(r["firm"], c_, i_, True)) or NO_FILL
        R["filled_fields"] = R.apply(ffill, axis=1)
        eff_txt = lambda st_, blks: "; ".join(                 # noqa: E731  D438-n (4): printed beside every firm row of a filled block
            f"{b_} ({n_info['classes'][st_][b_]}): the block's firm rows do not sum to the v2 block headline; the filled-minus-blank "
            "effect is in "
            f"{n_info['effect_file']}" for b_ in sorted(blks) if b_ in n_info["classes"].get(st_, {}))
        R["filled_effect"] = [eff_txt(r["state"], [f"{c_}.{i_}" for c_, i_ in blocks_of.get((r["state"], r["case"], r["firm"]), ())])
                              if r["country"] == "ALL" else eff_txt(r["state"], [f"{r['country']}.{r['input']}"])
                              for r in R.to_dict("records")]
    R = R.assign(_o=order_key(R)).sort_values(["state", "case", "_o", "country", "input", "level", "firm", "user", "variant",
                                                "line", "window"], kind="stable").drop(columns="_o")
    outs = {}
    fo = out / f"FINAL_FIRMS_D438{sfx}.csv"
    R[R["level"] != "firm_total"].to_csv(fo, index=False, float_format="%.6g")
    to = out / f"FINAL_FIRM_TOTALS_D438{sfx}.csv"
    R[R["level"] == "firm_total"].to_csv(to, index=False, float_format="%.6g")
    outs |= {fo.name: sha(fo), to.name: sha(to)}
    k_info = None
    if is_m:                                                   # D438-m (3): beside the D438-k results
        kt = M_TABLES[a.table]
        kname, ksha, ksfx = TABLES[kt]
        kroot = Path(a.k_root or D438 / ROOTS[kt]).expanduser()
        kman = json.loads((kroot / f"MANIFEST_FINAL_FIRMS_D438{ksfx}.json").read_text())
        if kman.get("table_sha256") != ksha:
            sys.exit(f"refused: {kroot} was not pooled on {kname} ({kman.get('table_sha256')})")
        KT = pd.read_csv(kroot / f"FINAL_FIRM_TOTALS_D438{ksfx}.csv", dtype={"licence_class": str})
        KF = pd.read_csv(kroot / f"FINAL_FIRMS_D438{ksfx}.csv", usecols=["state", "case", "level", "firm", "country", "input"])
        ck = ["state", "case", "firm", "variant", "line", "window"]
        cq = ["q05", "q50", "q95", "mean"]
        MT = R[R["level"] == "firm_total"]
        if len(MT.drop_duplicates(ck)) != len(MT) or len(KT.drop_duplicates(ck)) != len(KT):
            sys.exit("pool_firms refused: firm totals are not unique on (state, case, firm, variant, line, window)")
        Mx = MT[ck + cq + ["filled_fields"]].rename(columns={q: f"{q}_d438m" for q in cq})
        Kx = KT[ck + cq].rename(columns={q: f"{q}_d438k" for q in cq})
        V = Mx.merge(Kx, on=ck, how="outer", indicator=True, sort=False)
        V["present"] = V["_merge"].map({"both": "both", "left_only": "D438-m only", "right_only": "D438-k only"}).astype(str)
        for q in cq:
            kq = V[f"{q}_d438k"]
            V[f"{q}_ratio_m_over_k"] = (V[f"{q}_d438m"] / kq).where(kq != 0)
        def blocks(df):
            b = df[df["level"] == "firm_block"]
            return {k: "; ".join(sorted(f"{c_}.{i_}" for c_, i_ in zip(g["country"], g["input"])))
                    for k, g in b.groupby(["state", "case", "firm"])}
        bm, bk = blocks(R), blocks(KF)
        V["blocks_d438m"] = [bm.get((s_, c_, f_), "") for s_, c_, f_ in zip(V["state"], V["case"], V["firm"])]
        V["blocks_d438k"] = [bk.get((s_, c_, f_), "") for s_, c_, f_ in zip(V["state"], V["case"], V["firm"])]
        V["same_blocks"] = V["blocks_d438m"] == V["blocks_d438k"]
        V["filled_fields"] = V["filled_fields"].fillna("")
        V = V[ck + [f"{q}_{t}" for q in cq for t in ("d438m", "d438k", "ratio_m_over_k")]
              + ["present", "blocks_d438m", "blocks_d438k", "same_blocks", "filled_fields"]]
        V = V.sort_values(["state", "case", "firm", "variant", "line", "window"], kind="stable")
        vo = out / f"FINAL_FIRM_TOTALS_D438{VSK_TAG.get(a.table, 'M')}_VS_K{ksfx}.csv"
        V.to_csv(vo, index=False, float_format="%.6g")
        outs[vo.name] = sha(vo)
        k_info = dict(k_table=kname, k_table_sha256=ksha, k_root=str(kroot),
                      k_firm_totals_sha256=sha(kroot / f"FINAL_FIRM_TOTALS_D438{ksfx}.csv"),
                      k_firms_sha256=sha(kroot / f"FINAL_FIRMS_D438{ksfx}.csv"),
                      rows=len(V), present=V["present"].value_counts().to_dict(),
                      not_same_blocks=int((~V["same_blocks"]).sum()))

    # ---- country x sector: each firm, other firms, the total, and the D437 headline's own total (per draw, then pooled)
    crow = []
    for st in states:
        for case, tag in CASES.items():
            acc = {}
            for s in seeds:
                with np.load(root / f"seed{s}/{st}/V2_SECTORS_DRAWS{tag}.npz") as z, \
                        np.load(ref_root(st, a) / f"seed{s}/{st}/V2_SECTORS_DRAWS{tag}.npz") as zr:
                    fc, fs, ff = z["firmline_country"], z["firmline_sector"], z["firmline_firm"]
                    rc, rs = zr["line_country"], zr["line_sector"]
                    for k in sorted(x for x in z.files if x.startswith("firmline/")):
                        v, ln, w = k.split("/")[1:]
                        X = z[k]
                        Y = zr[f"{v}/{ln}/{w}"]
                        for c, sec in sorted(set(zip(fc, fs))):
                            m = (fc == c) & (fs == sec)
                            parts = {f: X[:, m & (ff == f)].sum(axis=1) for f in sorted(set(ff[m]))}
                            parts["total (firms + other firms)"] = X[:, m].sum(axis=1)
                            parts["D437 headline (v2)"] = Y[:, (rc == c) & (rs == sec)].sum(axis=1)
                            for b, x in parts.items():
                                acc.setdefault((c, sec, b, v, f"{ln}_va_musd", w), []).append(qrow(x))
            for (c, sec, b, v, ln, w), qs in acc.items():
                Q = pd.DataFrame(qs)
                crow.append(dict(state=st, case=case, country=c, sector=sec, buyer=b, variant=v, line=ln, window=w,
                                 **{q: Q[q].mean() for q in QS}, q50_seed_min=Q["q50"].min(), q50_seed_max=Q["q50"].max(),
                                 q95_seed_min=Q["q95"].min(), q95_seed_max=Q["q95"].max(), seeds=len(Q)))
    CS = pd.DataFrame(crow)
    if len(CS):                                                # D438-k: the flags on every named-firm row (blocks of that country)
        def cs_flags(r):
            if r["buyer"] == REMAINDER or r["buyer"].startswith(("total", "D437")):
                return pd.Series(dict(fit_quality_flag="", floor_flag="", input_question="", table_notes=""))
            ks = [k for k in fit if k[0] == r["state"] and k[1] == r["country"] and k[3] == r["buyer"]]
            qs = [fit[k][0] for k in ks if fit[k][0]]
            return pd.Series(dict(fit_quality_flag=max(qs, key=FIT_ORDER.get) if qs else "", floor_flag=flag_list(ks, 2),
                                  input_question=flag_list(ks, 3), table_notes=notes_file))
        CS = pd.concat([CS.reset_index(drop=True), CS.reset_index(drop=True).apply(cs_flags, axis=1)], axis=1)
        CS = CS.assign(_o=order_key(CS), _b=CS["buyer"].map(lambda b: 2 if b.startswith("D437") else 1 if b.startswith("total")
                                                             else 0.5 if b == REMAINDER else 0))
        CS = CS.sort_values(["state", "case", "_o", "country", "sector", "variant", "line", "window", "_b", "buyer"],
                            kind="stable").drop(columns=["_o", "_b"])
    if is_m and len(CS):                                       # D438-n (4): the country x sector rows a filled block reaches
        sec_set = {tuple(x) for x in n_info["sectors"]}
        CS["filled_effect"] = [f"a filled block reaches this sector ({'; '.join(sorted(b_ for b_ in n_info['classes'].get(st_, {}) if b_.startswith(c_ + '.')))}): "
                               f"the firm rows and their total do not sum to the D437 headline row; the effect is in {n_info['effect_file']}"
                               if (st_, c_, sec_) in sec_set else "" for st_, c_, sec_ in zip(CS["state"], CS["country"], CS["sector"])]
    co = out / f"FINAL_COUNTRY_SECTOR_D438{sfx}.csv"
    CS.to_csv(co, index=False, float_format="%.6g")
    outs[co.name] = sha(co)

    # ---- refused blocks; the embodied table beside
    RF = pd.DataFrame(ref_rows, columns=["state", "country", "input", "firms", "sector_lines", "firm_need_mid_share_u0",
                                         "sector_use_central_share_u0", "need_over_sector_use", "note"])
    if len(RF):
        RF = RF.assign(_o=order_key(RF)).sort_values(["state", "_o", "country", "input"]).drop(columns="_o")
    ro = out / f"FINAL_FIRMS_REFUSED_D438{sfx}.csv"
    RF.to_csv(ro, index=False, float_format="%.6g")
    firms_in = set(pd.read_csv(INPUTS / tname)["firm"])
    E = pd.read_csv(INPUTS / "FIRMS_D438_EMBODIED.csv")
    E = E[E["firm"].isin(firms_in)]
    E = E.assign(_o=order_key(E)).sort_values(["_o", "country", "input", "firm"], kind="stable").drop(columns="_o")
    eo = out / f"FINAL_FIRMS_EMBODIED_D438{sfx}.csv"
    E.to_csv(eo, index=False)
    outs |= {ro.name: sha(ro), eo.name: sha(eo), go.name: sha(go)}
    if is_m:                                                   # D438-n: its second gate file and the effect table
        outs |= {x: sha(out / x) for x in n_info["gate_files"][1:] + [n_info["effect_file"]]}

    # ---- D438-k (3): the input questions for Quinn (refused blocks and flagged kept-block firms), identical across runs
    iqs = {}
    for st in states:
        seen = {json.dumps(m["firms"].get("input_questions"), sort_keys=True, default=str) for m in mans
                if m["state"].endswith(f"/{st}.yaml") and not m.get("dummy")}
        if len(seen) != 1:
            sys.exit(f"pool_firms refused: {st}: the input-question flags differ across seeds / cases")
        iqs[st] = json.loads(seen.pop()) or []
    qrows = [dict(state=r["state"], kind="refused block (D438-j)", country=r["country"], input=r["input"], firms=r["firms"],
                  sector_lines=r["sector_lines"], sector_use_central_share_u0=r["sector_use_central_share_u0"],
                  firm_need_mid_share_u0=r["firm_need_mid_share_u0"], firm_need_lo_share_u0=np.nan, firm_need_hi_share_u0=np.nan,
                  sector_relative_lo=np.nan, sector_relative_hi=np.nan, need_over_sector_use=r["need_over_sector_use"],
                  note=r["note"]) for r in ref_rows]
    for st in states:
        for x in iqs[st]:
            c_, i_ = x["block"].split(".", 1)
            lo_, hi_ = x["firm_need_lo_hi_share_u0"]
            qrows.append(dict(state=st, kind="kept block, firm flagged (D438-k (3))", country=c_, input=i_, firms=x["firm"],
                              sector_lines="; ".join(x["sector_lines"]), sector_use_central_share_u0=x["sector_use_central"],
                              firm_need_mid_share_u0=(lo_ + hi_) / 2, firm_need_lo_share_u0=lo_, firm_need_hi_share_u0=hi_,
                              sector_relative_lo=x["sector_relative_lo_hi"][0], sector_relative_hi=x["sector_relative_lo_hi"][1],
                              need_over_sector_use=(lo_ + hi_) / 2 / x["sector_use_central"],
                              note=f"{x['flag']}: the firm's evidence high end is {x['sector_relative_lo_hi'][1]:.4g} of the "
                                   f"sector's central use; kept (midpoints fit), its firm numbers carry the flag"))
    QI = pd.DataFrame(qrows, columns=["state", "kind", "country", "input", "firms", "sector_lines", "sector_use_central_share_u0",
                                      "firm_need_mid_share_u0", "firm_need_lo_share_u0", "firm_need_hi_share_u0",
                                      "sector_relative_lo", "sector_relative_hi", "need_over_sector_use", "note"])
    if len(QI):
        QI = QI.assign(_o=order_key(QI)).sort_values(["state", "_o", "country", "input", "kind"], kind="stable").drop(columns="_o")
    qo = out / f"FINAL_FIRMS_INPUT_QUESTIONS_D438{sfx}.csv"
    QI.to_csv(qo, index=False, float_format="%.6g")

    # ---- D438-k (4): the disclosures, each with the evidence computed here
    T = pd.read_csv(INPUTS / tname, dtype=str).fillna("")
    opt = OPT
    nonblank = int((T[opt].apply(lambda c: c.str.strip()) != "").to_numpy().sum())
    FR = R[R["firm"] != REMAINDER]
    us_rows = int((FR["country"] == "US").sum())
    firm_countries = sorted(set(FR["country"]) - {"ALL"})
    refused_txt = "; ".join(f"{st}: {', '.join(x['block'] for x in (m_ or []))}" for st, m_ in
                            ((st, [dict(block=f"{r['country']}.{r['input']}") for r in refused[st]]) for st in states) if m_) or "none"
    usums = {}                                                 # every block of the table in the pooled states, kept or refused
    tblocks = set(zip(T["country"], T["input"]))
    for st in states:
        sy = yaml.safe_load(open(REPO / f"states_v2/{st}.yaml"))   # F1: the pinned states
        for c_, ins in sy["countries"].items():
            for i_, inp in ins.items():
                if (c_, i_) in tblocks:
                    u_ = sum(float(v["mode"]) if isinstance(v, dict) and v.get("dist") == "pert" else   # D438-v: PERT mode
                             (float(v[0]) + float(v[1])) / 2 if isinstance(v, list) else float(v)
                             for v in (x["use_share"] for x in inp["users"].values()))
                    usums.setdefault(f"{c_}.{i_}", set()).add(round(u_, 12))
    usum_txt = "; ".join(f"{b} {', '.join(f'{u:.6g}' for u in sorted(v))}" for b, v in sorted(usums.items())
                         if any(abs(u - 1) > 1e-12 for u in v)) or "none"
    lohi = FR.pivot_table(index=[k for k in keys if k != "case"], columns="case", values=QS, aggfunc="first")
    dmax = 0.0
    if len(lohi) and all((q, c) in lohi.columns for q in QS for c in ("lo", "hi")):
        dmax = max(float((lohi[(q, "lo")] - lohi[(q, "hi")]).abs().max()) for q in QS)
    n_floor = sorted({f"{k[0]} {k[1]}.{k[2]} {k[3]}" for k, v in fit.items() if v[2] and k[3] != REMAINDER})
    n_iq = sorted({f"{k[0]} {k[1]}.{k[2]} {k[3]}" for k, v in fit.items() if v[3] and k[3] != REMAINDER})
    disc_a = dict(id="(a)", disclosure="No firm-specific attribute (stocks, licence, China share, sigma, VA share) is filled for any "
                  "named firm (no verified firm-level evidence), so each firm's loss is its requirement share of its sector lines' "
                  "loss: a pro-rata allocation by requirement, not yet firm-specific behaviour.",
                  evidence=f"{tname}: {nonblank} non-blank cells in the optional firm fields over {len(T)} rows; licence_class "
                           f"values {sorted(set(T['licence_class']))}")
    if is_m:                                                   # D438-m (1): exactly which fields are filled, for which firms and rows
        fl_txt = []
        for f_ in sorted(set(FL["firm"])):
            g = FL[(FL["firm"] == f_) & (FL["field"] != "none")]
            if len(g):
                fl_txt.append(f"{f_}: " + "; ".join(
                    f"{x.country}.{x.input}.{x.user_key} {x.field} {x.written} (grade {x.grade}; source {x.source}; {x.note})"
                    for x in g.itertuples()))
        none_rows = FL[FL["field"] == "none"]                  # a row with no filled field has one "none" line in the file
        none_firms = sorted(set(FL["firm"]) - set(FL[FL["field"] != "none"]["firm"]))
        disc_a = dict(id="(a)", disclosure="Firm-specific fields are filled only from verified evidence of grade C or better (D438-m (1); "
                      f"{FILLED[0]}); every other field (china_share and sigma for every firm, among others) is blank. Filled, by firm "
                      "and row (country.input.user field value (grade; source; note)): " + " || ".join(fl_txt) + ". A row with no "
                      f"filled field reads '{NO_FILL}': its loss there is the firm's requirement share of its sector lines' loss (a "
                      "pro-rata allocation by requirement). Every firm row's filled_fields column says which fields are filled.",
                      evidence=f"{tname}: {nonblank} non-blank cells in the optional firm fields over {len(T)} rows, each matched "
                               f"cell by cell to {FILLED[0]} (sha256 {FILLED[1][:12]}; {int((FL['field'] != 'none').sum())} filled "
                               f"field rows; every one grade C); rows with no filled field: {len(none_rows)} of {len(T)}; firms "
                               f"with no filled field anywhere: {none_firms or 'none'}; licence_class values "
                               f"{sorted(set(T['licence_class']))}")
    NT = pd.DataFrame([
        disc_a,
        dict(id="(b)", disclosure="Firm totals cover only the firm's non-refused blocks; a firm with every block refused has no row. "
             "A table with no US firm row has no US firm result.",
             evidence=f"refused blocks: {refused_txt}; countries with firm rows: {firm_countries}; US firm rows in this table: "
                      f"{us_rows}"),
        dict(id="(c)", disclosure="The requirement share is taken of U0 x the block's summed use shares (D438-d (3)); where that sum "
             "is below 1 the firm needs read below the conflicts table's (a share of U0) by the same factor.",
             evidence=f"blocks with a summed use share other than 1: {usum_txt}"),
        dict(id="(d)", disclosure="lo and hi are identical on every firm row (as in the D437 reference block arrays).",
             evidence=f"max |lo - hi| over the firm rows' quantiles and means: {dmax:.3g} "
                      f"({'identical' if dmax == 0 else 'NOT identical: the disclosure does not hold as worded'})"),
        dict(id="flag floor_flag", disclosure="'fit at the unimodal floor' (D438-k (2)): the fitted Dirichlet concentration was below "
             "max 1 / min(mean, 1 - mean) over the components; the floor is used, so no Beta marginal is U-shaped. The firm's "
             "range is then wider than the evidence: means usable, tails read with care.",
             evidence="; ".join(n_floor) or "none"),
        dict(id="flag input_question", disclosure="'evidence range exceeds the sector's use' (D438-k (3)): the block is kept (the "
             f"midpoints fit) but a firm's evidence high end exceeds the sector's central use; an input question for Quinn, listed "
             f"in FINAL_FIRMS_INPUT_QUESTIONS_D438{sfx}.csv with the refused blocks.",
             evidence="; ".join(n_iq) or "none"),
        dict(id="draws", disclosure="Firm draws are seeded per block (D438-k (1)): the two firm tables share the firm draws of every "
             "block they both name with the same firms; the v2 draws are common to both.", evidence="run MANIFEST firms.seed_rule"),
    ])
    if is_m:                                                   # D438-n (4), (7): the effect beside the table and the recorded caveats
        aff = "; ".join(f"{st_}: {', '.join(f'{b_} ({c_})' for b_, c_ in sorted(v.items()))}" for st_, v in n_info["classes"].items() if v) \
            or "none"
        if len(EF):
            eb = EF[(EF["level"] == "block") & (EF["line"] == "headline_va_musd")]
            rng = "; ".join(f"{st_} {c_}.{i_}: {g['rel_diff_of_mean'].min():+.3%} to {g['rel_diff_of_mean'].max():+.3%} "
                            f"(per draw q05 {g['rel_diff_q05'].min():+.3%}; draws higher {int(g['draws_higher'].sum())})"
                            for (st_, c_, i_), g in eb.groupby(["state", "country", "input"]))
        else:
            rng = "no filled block reaches a result"
        NT = pd.concat([NT, pd.DataFrame([
            dict(id="(e) D438-n (4)", disclosure="Where a filled field reaches a result, the firm rows of that block (and the country and "
                 "all-countries totals that include it) do not sum to the v2 headline, which stays unchanged (D438-run (5)). The "
                 "filled-minus-blank difference (this table minus the D438-k table on the same seeds, fields blank) is printed beside "
                 f"the table per block and key in {n_info['effect_file']} as the effect of the filled fields; every firm row of such a "
                 "block carries filled_effect.",
                 evidence=f"blocks a filled field reaches: {aff}; relative effect on the block headline (pooled mean, over Tc x "
                          f"window x case): {rng}"),
            dict(id="(f) D438-o (1)", disclosure="va_share is EXPOSURE only: a firm's loss is its own tonnes short times the key's "
                 "value lost per tonne (its line's VA and cost share scale with its own input use, as with a blank va_share); the "
                 "filled va_share (units x average price; for Toyota JP cars and hybrids together) is printed beside the loss as "
                 "va_exposure (the firm's share of the line's value added) and never moves loss between firms. (It replaces the "
                 "D438-d (6) rule, under which a point va_share against a widely drawn use share moved loss onto low-need firms.)",
                 evidence="VERIFY_D438M_EFFECTS.csv (7af1736) L1-L4; D438-o (1); firm_line rows with va_exposure: " +
                          (f"{int(R['va_exposure'].notna().sum())}" if "va_exposure" in R else "none (the runs write none)")),
            dict(id="(g) D438-n (7) caveat", disclosure="Within a user key every line bears the same cut fraction: the stage-2 "
                 "allocator sees only the key (D438-d (1)), so a firm whose marginal value differs is not cut differently; the result "
                 "is not a market allocation within the key.", evidence="DIAG_D438M_GATE.csv (ff2a07f) findings 5 and 10 (ii); D438-n (7)"),
            dict(id="gates D438-n", disclosure="Gated: G1 (the tonne gate per block x variant; firms + other firms = the sector's drawn "
                 "use per block; block shortfall tonnes; the filled va exposures sum to 1 per key; D438-o (3): the cost-share clip "
                 "gate, sum cs_L x va_L = the key's cost share and cs2 x VA2 = cs x U2 / Uk in mixed-clock months, and the line va "
                 "shares (= use shares) summing to 1 per key and draw), the identity (firm lines = user key = block per draw), G2 "
                 "(D438-run (4) on blocks no filled field reaches and on totals net of them), G3 (keys without a filled va_share = v2 "
                 "per draw in va_share-only blocks), G4 (the D438-k control passed D438-run (4) in full; D438-m = D438-k off the "
                 "filled blocks). Not gated (the engine does not write them): line use vs v2 line use, the per-line cut fractions.",
                 evidence=f"{', '.join(n_info['gate_files'])}; not gated: {'; '.join(n_info['not_gated'])}"),
        ])], ignore_index=True)
        def fx(fld):                                           # D438-o (4): the rows each caveat applies to
            return FL[FL["field"] == fld]

        def rows_txt(d_):
            return "; ".join(f"{x.firm} {x.country}.{x.input}.{x.user_key} {x.written}" for x in d_.itertuples()) or "none"
        dial = FL[FL["field"].isin(["approval", "delay"])]
        dial_txt = "; ".join(sorted({f"{x.firm} {x.country}.{x.input}" for x in dial.itertuples()})) or "none"
        NT = pd.concat([NT, pd.DataFrame([
            dict(id="(h) D438-o (4) licences", disclosure="A licence (approval / delay) restores the firm's OWN flow (its gross; "
                 "nothing leaks to other buyers but the v2 rerouting cap), but once the block is in stage 2 the shortfall is pooled "
                 "and re-shared by the key allocator, so the benefit is pooled across the key: at Tc0 the licensed and the unlicensed "
                 "firms of a key fall alike, and a firm's licence is not firm-specific in its stage-2 loss.",
                 evidence="VERIFY_D438M_EFFECTS.csv (7af1736) 4a, 4b; approval filled: " + rows_txt(fx("approval"))),
            dict(id="(i) D438-o (4) firm dial", disclosure="A firm's own dial (approval / delay) REPLACES the class dial on every class "
                 "slice of the firm (licence_class '*'), including classes whose own dial is more generous than the firm's (e.g. a "
                 "class approved from month 0), so in the first months the firm's gross can be higher than with the class dials.",
                 evidence="VERIFY_D438M_EFFECTS.csv (7af1736) 2a; firm dials: " + dial_txt),
            dict(id="(j) D438-o (4) whole months", disclosure="The delay acts in whole months: the approval applies from the first "
                 "month t >= the drawn delay (as for the class dials), so a delay range [0.7, 1.9] gives month 1 on the draws below "
                 "1 and month 2 on the rest.", evidence="VERIFY_D438M_EFFECTS.csv (7af1736) 2a; delay filled: " + rows_txt(fx("delay"))),
            dict(id="(k) D438-o (4) direct rows and qual_m", disclosure="Where a firm's qual_m is filled, its line is Leontief for "
                 "qual_m months after the firm's stock-out (the whole horizon when qual_m exceeds 24), and the 'direct' rows of that "
                 "block carry it; the SPEC 4 cap (min with the line's CES value; these lines are not essential_chain) removes all of "
                 "it from the headline rows. Read the direct rows of these blocks as that one field, or leave them off the page.",
                 evidence="VERIFY_D438M_EFFECTS.csv (7af1736) 2c; qual_m filled: " + rows_txt(fx("qual_m"))),
        ])], ignore_index=True)
    no = out / notes_file
    NT.to_csv(no, index=False)
    outs |= {qo.name: sha(qo), no.name: sha(no)}

    runner = "firms_run.py"                                    # F1: the econ runner (was tools/runs/run_d438[m]_firms.sh)
    man = dict(outputs=outs, script="tools/d438/pool_firms.py", script_sha256=sha(HERE), runner=runner,
               runner_sha256=sha(REPO / runner), registration="D438-run; D438-k; D438-m" if is_m else "D438-run; D438-k",
               table=tname, table_sha256=tsha,
               root=str(root), partial=seeds != SEEDS, seeds=seeds, states=states,
               engine_commit=one(m.get("commit", "") for m in mans), waterfall_firms_sha256=one(mods),
               window_cap=dict(on=one(wcap), mixed_draw_months=sum(int((m.get("window_cap") or {}).get("mixed_draw_months") or 0)
                                                                  for m in mans), gate="D438-x5: mixed months reported, not gated"),
               waterfall_v2_sha256=one(m.get("waterfall_v2_sha256", "") for m in mans), run_diff_sha256=one(m.get("diff_sha256", "") for m in mans),
               draws_per_seed=one(draws), engine_allces_sha256=ENGINE_SHA, sigma_map_sha256=SMAP_SHA,
               embodied_sha256=sha(INPUTS / "FIRMS_D438_EMBODIED.csv"), build_sha256=sha(INPUTS / "FIRMS_D438_BUILD.csv"),
               headline_gate=dict(passed=gate_ok, bar="D438-g: block / country / all countries relative 1e-9 per draw (exact 0 "
                                  "where the headline is 0); user lines relative 1e-9 OR absolute 1e-6 USD m",
                                  reference_c=str(Path(a.ref_c).expanduser()), reference_k=str(Path(a.ref_k).expanduser()), reference_map=a.ref_map,
                                  reference_k_states=sorted(REF_K_STATES),
                                  max=summ.reset_index().to_dict(orient="records")),
               refused={st: [dict(block=f"{r['country']}.{r['input']}", need_over_sector_use=r["need_over_sector_use"])
                             for r in refused[st]] for st in states},
               pooling="mean of the seeds' quantiles (and means); seed min / max of the median and q95",
               grades=dict(share="the table's grade column (D)", requirement="FIRMS_D438_BUILD.csv requirement_grade (C)",
                           direct_factor=f"{DIRECT_FACTOR_GRADE} (D438-h (1) assumed; D438-i printed beside every firm number)"),
               dummy_check="pass", inputs=dict(sorted(inputs.items())))
    if is_m:
        man |= dict(filled=FILLED[0], filled_sha256=FILLED[1], compared_with_d438k=k_info, registration="D438-run; D438-k; D438-m; D438-n",
                    headline_gate=dict(passed=gate_ok, rule="D438-n: G1-G5 (D438-run (4) only where no filled field reaches a result)",
                                       bar="D438-g: relative 1e-9 per draw (exact 0 where the headline is 0); user lines relative 1e-9 OR "
                                           "absolute 1e-6 USD m; va shares 1e-12; sum rule 1e-12; the tonne gate as the run",
                                       reference_c=str(Path(a.ref_c).expanduser()), reference_k=str(Path(a.ref_k).expanduser()), reference_map=a.ref_map,
                                       reference_k_states=sorted(REF_K_STATES)),
                    d438n=n_info)
        if a.table in FILLED_OF:                               # D438-x4
            man["registration"] += "; D438-x4"
    (out / f"MANIFEST_FINAL_FIRMS_D438{sfx}.json").write_text(json.dumps(man, indent=1, default=str))
    print(f"pool_firms ({a.table}): {len(R)} firm rows, {len(CS)} country x sector rows, {len(RF)} refused block rows; "
          f"outputs {sorted(outs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
