"""firm_loss grid rows from the firm runs (D-RS-F1-04, D-RS-F1-05).

  python -m econ.west_econ.firms_grid grid   --root <z7_notesla runs root> --run-id <id> [--out grid/parts/f1_firm_loss.csv]
                                             [--notes grid/notes/f1_firm_loss.csv]
  python -m econ.west_econ.firms_grid change --rebuild <root> --z10fix <root> [--out validation/restructure/f1/FIRM_CHANGE.csv]

grid: for every rv2_* example entry (planned by econ.west_econ.entries.plan: its v2 states and the paired seed shift), the per-draw
firm loss on the 5 x 2,000 seed-major draw index (engine seed s row i = draw (s, i), D-RS-A2-03): the firm draws' headline value added
(V2_FIRM_DRAWS_LINESUB-sub.npz, loss/<Tc>/headline/<window>; case lo), USD million, year_1 -> 2027, year_2 -> 2028. Rows
(D-RS-F1-04 as amended by D-RS-F1-09):
  firm F x country C          F's blocks in C;            firm F, country ''           F's total (lower bound if a table row of F has
                                                                                       no kept block);
  'other firms' x C / total   the blocks' remainder;      'named_firms_total' x C / '' the named firms' sum;
  firm '' x C / ''            the firm blocks' FULL total (named + other firms; grid/README: blank = total); not_built for a
                              country whose block is refused (not split by firm), and the overall total is then a lower bound.
Quantiles are over the 10,000 pooled draws (as the v2 usd cells, D-RS-A2-05), not the firm tables' mean of seed percentiles (D-RS-F1-08). Grade D. Status
per cell and year: provisional where a summed BLOCK carries the pool's input_question flag or fit 'poor' (the remainder inherits it,
D-RS-F1-06), where the firm run's block total departs from the headline output_va basis by more than 0.5% (US.magnets_civil in 2027,
the filled-field effect; FIRM_BASIS_GAP.csv, D-RS-F1-07), where a term has no firm block (neither-renewed), or for a lower bound;
else ok. not_built (explicit rows, every number empty, a note each): Tesla in every entry (the with-Tesla ratio per state); a table
firm x country with no kept block (refused: the ratio; or no block of its inputs); every C0 entry (no firm row). US firm rows also
note that the with-Tesla table refuses their block (D-RS-F1-10).

change: the logged change of D-RS-F1-03 (year-1 headline, case lo, pooled as the release: the mean of the seeds' np.percentile 5 /
50 / 95 and means): release -> z10 fix (38d1447b at 0.05; S0q / S4) -> rebuild (38d1447b at 0.02), per state x Tc x firm x
(block | country | firm total), with the share of draws that fall / stay / rise per step where both sides have firm draws.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from econ.west_econ import TCS
from econ.west_econ.entries import SEEDS, seed_for
from pipeline.paths import data_dir

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
TAG = "_LINESUB-sub"
YEAR = {"year_1": "2027", "year_2": "2028"}
GRADE = "D"
REMAINDER = "other firms"
TESLA = "Tesla"
TABLE = HERE / "states_v2" / "inputs" / "FIRMS_D438M2_Z7_NO_TESLA.csv"
TABLE_MAIN = HERE / "states_v2" / "inputs" / "FIRMS_D438M2_Z7.csv"
POOL_SFX = "M2Z7_NO_TESLA"
D438 = data_dir() / "retal_v2_runs" / "d438"


def firm_draws(run: Path, tag: str = TAG) -> dict:
    """{(firm, country, input): {'<Tc>/<window>': (draws,)}} from one run's V2_FIRM_DRAWS (headline value added; firm and remainder)."""
    p = run / f"V2_FIRM_DRAWS{tag}.npz"
    if not p.exists():
        return {}
    out = {}
    with np.load(p) as z:
        keys = [(str(f), str(c), str(i)) for f, c, i in zip(z["fb_firm"], z["fb_country"], z["fb_input"])]
        for tc in TCS:
            for w in YEAR:
                L = z[f"loss/{tc}/headline/{w}"]
                for j, k in enumerate(keys):
                    out.setdefault(k, {})[f"{tc}/{w}"] = L[:, j].copy()
    return out


def table_firm_countries() -> set[tuple[str, str]]:
    """The (firm, country) pairs of the main (with-Tesla) Z7 table."""
    with open(TABLE_MAIN, newline="") as f:
        return {(r["firm"], r["country"]) for r in csv.DictReader(f)}


def pool_flags(root: Path) -> dict:
    """{(state, country, input): reason} for BLOCKS a firm row of the pool flags (input_question, or fit quality 'poor'; case lo). The
    flag is block-level (D-RS-F1-04 as written; D-RS-F1-06): every row that sums the block, the remainder included, inherits it."""
    out: dict = {}
    with open(root / f"FINAL_FIRMS_D438{POOL_SFX}.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["level"] != "firm_block" or r["case"] != "lo":
                continue
            why = []
            if r["input_question"]:
                why.append(f"{r['country']}.{r['input']}: {r['input_question']} ({r['firm']}'s evidence range; the block's remainder inherits it)")
            if r["fit_quality_flag"] == "poor":
                why.append(f"{r['country']}.{r['input']}: fit quality poor ({r['firm']})")
            for x in why:
                out.setdefault((r["state"], r["country"], r["input"]), set()).add(x)
    return {k: "; ".join(sorted(v)) for k, v in out.items()}


def refused_blocks(root: Path, sfx: str) -> dict:
    """{state: [(country, input, need_over_sector_use, {firms})]} from a pool's FINAL_FIRMS_REFUSED."""
    out: dict = defaultdict(list)
    with open(root / f"FINAL_FIRMS_REFUSED_D438{sfx}.csv", newline="") as f:
        for r in csv.DictReader(f):
            out[r["state"]].append((r["country"], r["input"], float(r["need_over_sector_use"]), set(r["firms"].split("; "))))
    return out


def table_rows() -> dict:
    """{(firm, country): {inputs}} of the no-Tesla Z7 table (plus Tesla's rows from the main table)."""
    out: dict = defaultdict(set)
    for t in (TABLE, TABLE_MAIN):
        with open(t, newline="") as f:
            for r in csv.DictReader(f):
                out[(r["firm"], r["country"])].add(r["input"])
    return out


def basis_gaps(path: Path, bar: float = 0.5) -> dict:
    """{(state, Tc, year, block): gap %} where the firm run's block total departs from the headline (the grid's output_va basis) by
    more than bar % of the mean (FIRM_BASIS_GAP.csv; D-RS-F1-07)."""
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if abs(float(r["gap_pct"])) > bar:
                out[(r["state"], r["Tc"], r["year"], r["block"])] = (float(r["gap_pct"]), int(r["draws_below"]), int(r["draws"]))
    return out


def v2_entries():
    """(library with this module's rows, the ids of its rv2_* retaliation examples)."""
    from library import load_library
    from econ.west_econ import entries as E

    lib = load_library(ctx=E.context())
    return lib, [i for i in lib.ids(kind="retaliation", status="example") if i.startswith("rv2_")]


NAMED_TOTAL = "named_firms_total"
QUANT_NOTE = (
    "quantiles: p05 / p50 / p95 / mean over the 10,000 pooled draws of the shared index (as A2's v2 cells); the firm tables "
    "(FINAL_FIRMS / FINAL_FIRM_TOTALS) pool as the mean of the 5 seeds' percentiles, so their quantiles differ slightly "
    "(D-RS-F1-08)"
)


def grid(a) -> int:
    """Subcommand grid: the firm_loss rows and their notes for every rv2_* entry, from a pool that passed its gates."""
    from econ.west_econ import ENGINE_SHA256, sha256
    from econ.west_econ.entries import plan
    from grid import GridWriter
    import draws as D

    root = Path(a.root).expanduser()
    main_root = Path(a.main_root).expanduser()
    man = json.loads((root / f"MANIFEST_FINAL_FIRMS_D438{POOL_SFX}.json").read_text())
    if not (man.get("headline_gate") or {}).get("passed") or man.get("partial"):
        raise SystemExit(f"{root}: the pool did not pass its gates (D438-n G1-G5) or is partial: no grid rows")
    fw = sha256(HERE / "waterfall_firms.py")
    if man.get("waterfall_firms_sha256") != fw or man.get("waterfall_v2_sha256") != ENGINE_SHA256:
        raise SystemExit("the pooled runs are not on the pinned firm module / engine")
    n = len(D.draw_ids())
    assert n == len(SEEDS) * 2000
    lib, ids = v2_entries()
    flags = pool_flags(root)
    refd, refd_main = refused_blocks(root, POOL_SFX), refused_blocks(main_root, "M2Z7")
    gaps = basis_gaps(Path(a.basis))
    states_with_runs = set(man["states"])
    trows = table_rows()
    cache: dict = {}

    def run(st, s):
        if (st, s) not in cache:
            cache[(st, s)] = firm_draws(root / f"seed{s}" / st)
        return cache[(st, s)]

    w = GridWriter(a.run_id, fw, n_draws=n)
    notes = []
    note = lambda e, c, f, t: notes.append(dict(entry=e, line="firm_loss", country=c, firm=f, note=t))  # noqa: E731

    def tesla_note(sts):
        rs = [f"{st}: {c}.{i} {x:.2f}x" for st in sts for (c, i, x, fs) in refd_main.get(st, []) if "Tesla" in fs]
        return (
            "not_built: with Tesla the firms' need exceeds the US sector's use (" + "; ".join(rs) + "), so the main table refuses the "
            "US block, and the no-Tesla table (the main reading, D438-z7c) drops Tesla (D438-k; D-RS-F1-04, D-RS-F1-10)"
        )

    for e in ids:
        p = plan(lib, e)
        tc, terms = p["tc"], p["terms"]
        fstates = [(st, sh) for st, sh in terms if st in states_with_runs]
        sts = [st for st, _ in fstates]
        nofirm = sorted({st for st, _ in terms if st not in states_with_runs})
        if not fstates:
            why = (
                "not_built: the firm tables (FIRMS_D438M2_Z7*) have no row on an input of "
                + ", ".join(nofirm)
                + " (the firm engine hands these states to waterfall_v2 unchanged; D-RS-F1-04)"
            )
            for y in YEAR.values():
                w.not_built(e, e, "west", "usd", "firm_loss", y)
                w.not_built(e, e, "west", "usd", "firm_loss", y, firm=TESLA, country="US")
            note(e, "", "", why)
            note(e, "US", TESLA, why)
            continue
        acc: dict = defaultdict(lambda: {wd: [] for wd in YEAR})  # (firm, country) -> window -> per-seed arrays
        blocks_of: dict = defaultdict(set)  # (firm, country) -> {(state, input)}
        for s in SEEDS:
            per = defaultdict(lambda: {wd: 0.0 for wd in YEAR})
            for st, sh in fstates:
                fd = run(st, seed_for(s, sh))
                if not fd:
                    raise SystemExit(f"{root}/seed{seed_for(s, sh)}/{st}: no V2_FIRM_DRAWS{TAG}.npz")
                for (f, c, i), arr in fd.items():
                    blocks_of[(f, c)].add((st, i))
                    for wd in YEAR:
                        per[(f, c)][wd] = per[(f, c)][wd] + arr[f"{tc}/{wd}"]
            for k, v in per.items():
                for wd in YEAR:
                    acc[k][wd].append(np.broadcast_to(np.asarray(v[wd], float), (2000,)))
        built = set(acc)
        refused_here = [(st, c, i, x, fs) for st in sts for (c, i, x, fs) in refd.get(st, [])]
        low_nofirm = ("lower bound: the " + ", ".join(nofirm) + " term has no firm row (D-RS-F1-04)") if nofirm else ""

        def reasons(keys, y):
            """(provisional reasons, info) of the cells summing the blocks of keys, for year y."""
            why, info = set(), set()
            for k in keys:
                for st, i in blocks_of[k]:
                    c = k[1]
                    if (st, c, i) in flags:
                        why.add("pool flag on " + flags[(st, c, i)])
                    g = gaps.get((st, tc, y, f"{c}.{i}"))
                    if g:
                        why.add(
                            f"firm-run basis below headline output_va (filled-field effect, FINAL_FILLED_EFFECT): {st} {c}.{i} {tc} "
                            f"{y} {g[0]:+.1f}% of the mean, {g[1]:,} of {g[2]:,} draws below (FIRM_BASIS_GAP.csv; D-RS-F1-07)"
                        )
            if low_nofirm:
                why.add(low_nofirm)
            return why, info

        def put(firm, country, keys, extra_why="", info=""):
            for wd, y in YEAR.items():
                why, _ = reasons(keys, y)
                if extra_why:
                    why.add(extra_why)
                arr = np.concatenate([sum(acc[k][wd][j] for k in keys) for j in range(len(SEEDS))])
                w.add(e, e, "west", "usd", "firm_loss", y, arr, grade=GRADE, status="provisional" if why else "ok", country=country, firm=firm)
                txt = " | ".join(filter(None, [("provisional (" + y + "): " + "; ".join(sorted(why))) if why else "", ("note: " + info) if info else ""]))
                if txt:
                    note(e, country, firm, txt)

        def with_tesla_info(f, c):
            if f in (REMAINDER, NAMED_TOTAL, "") or c != "US":
                return ""
            rs = [f"{st}: {rc}.{ri} {x:.2f}x" for st in sts for (rc, ri, x, fs) in refd_main.get(st, []) if rc == "US" and f in fs]
            return ("kept on the no-Tesla reading; under the with-Tesla table this block is refused (" + "; ".join(rs) + ")") if rs else ""

        def missing_note(f):
            miss = sorted(c for ff, c in trows if ff == f and (f, c) not in built) if f != REMAINDER else sorted({c for _, c, _, _, _ in refused_here})
            if not miss:
                return ""
            return (
                "lower bound: no kept block in "
                + ", ".join(miss)
                + (" (refused blocks are not split by firm)" if f == REMAINDER else " (refused, or no block of the firm's inputs)")
            )

        firms = sorted({f for f, _ in built if f != REMAINDER})
        for f, c in sorted(built):
            put(f, c, [(f, c)], info=with_tesla_info(f, c))
        for f in firms + [REMAINDER]:
            ks = [k for k in built if k[0] == f]
            put(f, "", ks, missing_note(f), info="; ".join(filter(None, {with_tesla_info(f, c) for _, c in ks})))
        named = [k for k in built if k[0] != REMAINDER]
        countries = sorted({c for _, c in built})
        ref_c = sorted({c for _, c, _, _, _ in refused_here})
        for c in countries:
            put(NAMED_TOTAL, c, [k for k in named if k[1] == c], info="the named firms' sum (not 'other firms'; Tesla's share is in other firms)")
            put("", c, [k for k in built if k[1] == c], info="the firm blocks' total in this country: named firms + other firms (grid/README: blank = total)")
        nlow = (
            ("lower bound: no kept block for " + ", ".join(f"{f} {c}" for f, c in sorted(k for k in trows if k not in built and k[0] != TESLA)))
            if any(k not in built and k[0] != TESLA for k in trows)
            else ""
        )
        put(NAMED_TOTAL, "", named, nlow, info="the named firms' sum (not 'other firms'; Tesla's share is in other firms)")
        tlow = (
            (
                "lower bound: the "
                + ", ".join(f"{st} {c}.{i} ({x:.2f}x)" for st, c, i, x, _ in refused_here)
                + " block(s) are refused and not split by firm, so they are not in firm_loss"
            )
            if refused_here
            else ""
        )
        put("", "", list(built), tlow, info="the firm blocks' total: named firms + other firms (grid/README: blank = total); " + QUANT_NOTE)
        for c in ref_c:
            if c in countries:
                continue
            rs = "; ".join(f"{st} {rc}.{i} refused ({x:.2f}x need / sector use)" for st, rc, i, x, _ in refused_here if rc == c)
            for y in YEAR.values():
                w.not_built(e, e, "west", "usd", "firm_loss", y, country=c)
                w.not_built(e, e, "west", "usd", "firm_loss", y, firm=REMAINDER, country=c)
                w.not_built(e, e, "west", "usd", "firm_loss", y, firm=NAMED_TOTAL, country=c)
            for f_ in ("", REMAINDER, NAMED_TOTAL):
                note(e, c, f_, f"not_built: {rs}: the block is not split by firm (D438-k; D-RS-F1-09)")
        miss_fc = sorted(k for k in trows if k not in built and k[0] != TESLA)
        for f in sorted({f for f, _ in miss_fc} - set(firms)):
            for y in YEAR.values():
                w.not_built(e, e, "west", "usd", "firm_loss", y, firm=f)
            note(e, "", f, "not_built: no kept block of this firm in " + ", ".join(sts) + " (see its country rows)")
        for f, c in miss_fc:
            for y in YEAR.values():
                w.not_built(e, e, "west", "usd", "firm_loss", y, firm=f, country=c)
            rs = [f"{st}: {rc}.{i} refused (need / sector use {x:.2f})" for st, rc, i, x, fs in refused_here if rc == c and f in fs]
            if rs:
                why = "; ".join(sorted(set(rs))) + " (D438-k / D438-j)"
            else:
                why = (
                    f"no block of this firm's inputs in {', '.join(sts)} (its {c} rows are on "
                    + ", ".join(sorted(trows[(f, c)]))
                    + "; the state has no such block)"
                )
            note(e, c, f, "not_built: " + why + " (D-RS-F1-04, D-RS-F1-10)")
        for y in YEAR.values():
            w.not_built(e, e, "west", "usd", "firm_loss", y, firm=TESLA, country="US")
        note(e, "US", TESLA, tesla_note(sts))
    out = Path(a.out)
    pth = w.write(out)
    nf = Path(a.notes)
    nf.parent.mkdir(parents=True, exist_ok=True)
    with open(nf, "w", newline="") as f:
        cw = csv.DictWriter(f, fieldnames=["entry", "line", "country", "firm", "note"])
        cw.writeheader()
        cw.writerows(sorted({tuple(r.items()): r for r in notes}.values(), key=lambda r: (r["entry"], r["firm"], r["country"], r["note"])))
    print(f"{len(w.rows)} rows -> {pth}; {len(notes)} notes -> {nf}")
    return 0


# --- the logged change (D-RS-F1-03) ---------------------------------------------------------------------------------------------


def pooled(xs: list[np.ndarray]) -> dict:
    """The release pooling: per-seed q05 / q50 / q95 / mean, then the mean over the seeds."""
    per = [dict(q05=np.percentile(v, 5), q50=np.percentile(v, 50), q95=np.percentile(v, 95), mean=np.mean(v)) for v in xs]
    return {k: float(np.mean([d[k] for d in per])) for k in ("q05", "q50", "q95", "mean")}


def levels(root: Path, st: str, tc: str, seeds=SEEDS) -> dict | None:
    """{(level, firm, country, input): [per-seed arrays]} for year_1 at Tc (block, country and firm total; named firms and other firms)."""
    out: dict = defaultdict(list)
    for s in seeds:
        fd = firm_draws(root / f"seed{s}" / st)
        if not fd:
            return None
        per: dict = defaultdict(float)
        for (f, c, i), arr in fd.items():
            x = arr[f"{tc}/year_1"]
            per[("block", f, c, i)] = per[("block", f, c, i)] + x
            per[("country", f, c, "")] = per[("country", f, c, "")] + x
            per[("firm_total", f, "", "")] = per[("firm_total", f, "", "")] + x
        for k, v in per.items():
            out[k].append(np.asarray(v, float))
    return out


def release_pooled_s2(st: str, tc: str) -> dict:
    """S2 release (runs_firms_y_m2_notesla, pooled; no firm draws): firm_block and firm_total rows, year 1, lo, headline."""
    out = {}
    for fn, lvl in (("FINAL_FIRMS_D438M2_NO_TESLA.csv", "firm_block"), ("FINAL_FIRM_TOTALS_D438M2_NO_TESLA.csv", "firm_total")):
        with open(D438 / "runs_firms_y_m2_notesla" / fn, newline="") as f:
            for r in csv.DictReader(f):
                if (r["state"], r["case"], r["level"], r["variant"], r["window"], r["line"]) == (st, "lo", lvl, tc, "year_1", "headline_va_musd"):
                    key = ("block", r["firm"], r["country"], r["input"]) if lvl == "firm_block" else ("firm_total", r["firm"], "", "")
                    out[key] = {k: float(r[k if k != "q50" else "q50"]) for k in ("q05", "q50", "q95", "mean")}
    return out


def change(a) -> int:
    """Subcommand change: the logged change release -> z10 fix -> rebuild per state x Tc x level (D-RS-F1-03)."""
    reb, z10 = Path(a.rebuild).expanduser(), Path(a.z10fix).expanduser()
    rel = {"S0q_squeezed": D438 / "runs_firms_z7_m2_notesla", "S4_policed": D438 / "runs_firms_z7_m2_notesla"}
    rows = []
    for st in ("S0q_squeezed", "S4_policed", "S2_policed", "S2_tolerated"):
        for tc in TCS:
            new = levels(reb, st, tc)
            if new is None:
                continue
            old = levels(rel[st], st, tc) if st in rel else None
            mid = levels(z10, st, tc) if (z10 / "seed1" / st).exists() else None
            s2 = release_pooled_s2(st, tc) if old is None else {}
            for k in sorted(new):
                r = dict(state=st, Tc=tc, level=k[0], firm=k[1], country=k[2], input=k[3], case="lo", window="year_1", line="headline_va_musd")
                po = pooled(old[k]) if old is not None and k in old else s2.get(k)
                pm = pooled(mid[k]) if mid is not None and k in mid else None
                pn = pooled(new[k])
                for tag, pdict in (("release", po), ("z10fix", pm), ("rebuild", pn)):
                    for q in ("q05", "q50", "q95", "mean"):
                        r[f"{tag}_{q}"] = "" if pdict is None else repr(pdict[q])
                r["release_source"] = (str(rel[st].name) + " (per draw)") if old is not None else ("runs_firms_y_m2_notesla (pooled)" if po else "")
                r["rebuild_vs_release_mean_pct"] = repr(100 * (pn["mean"] / po["mean"] - 1)) if po and po["mean"] else ""
                r["floor_step_mean_pct"] = repr(100 * (pn["mean"] / pm["mean"] - 1)) if pm and pm["mean"] else ""
                r["z10fix_step_mean_pct"] = repr(100 * (pm["mean"] / po["mean"] - 1)) if pm and po and po["mean"] else ""
                for tag, A, B in (("floor", mid, new), ("total", old, new)):
                    if A is not None and k in A:
                        d = np.concatenate(B[k]) - np.concatenate(A[k])
                        tol = 1e-9 * np.maximum(np.abs(np.concatenate(A[k])), 1e-12)
                        r[f"{tag}_draws_fall"], r[f"{tag}_draws_same"], r[f"{tag}_draws_rise"] = (
                            int((d < -tol).sum()),
                            int((np.abs(d) <= tol).sum()),
                            int((d > tol).sum()),
                        )
                    else:
                        r[f"{tag}_draws_fall"] = r[f"{tag}_draws_same"] = r[f"{tag}_draws_rise"] = ""
                rows.append(r)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        cw = csv.DictWriter(f, fieldnames=list(rows[0]))
        cw.writeheader()
        cw.writerows(rows)
    print(f"{len(rows)} rows -> {out}")
    return 0


def main(argv=None) -> int:
    """Command line: subcommands grid and change."""
    ap = argparse.ArgumentParser(prog="python -m econ.west_econ.firms_grid", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("grid")
    g.add_argument("--root", required=True)
    g.add_argument("--run-id", required=True)
    g.add_argument(
        "--main-root",
        default=str(data_dir() / "restructure_f1" / "rebuild" / "runs_z7_main"),
        help="the with-Tesla Z7 pool (its refusals: the Tesla ratios and the with-Tesla note on US rows)",
    )
    g.add_argument("--basis", default=str(REPO / "validation" / "restructure" / "f1" / "FIRM_BASIS_GAP.csv"))
    g.add_argument("--out", default=str(REPO / "grid" / "parts" / "f1_firm_loss.csv"))
    g.add_argument("--notes", default=str(REPO / "grid" / "notes" / "f1_firm_loss.csv"))
    c = sub.add_parser("change")
    c.add_argument("--rebuild", required=True)
    c.add_argument("--z10fix", required=True)
    c.add_argument("--out", default=str(REPO / "validation" / "restructure" / "f1" / "FIRM_CHANGE.csv"))
    a = ap.parse_args(argv)
    return grid(a) if a.cmd == "grid" else change(a)


if __name__ == "__main__":
    raise SystemExit(main())
