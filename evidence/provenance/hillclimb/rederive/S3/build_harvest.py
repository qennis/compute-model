"""S3 harvest builder (retaliation build; brief docs/hillclimb/briefs/RETAL_S3.md; DECISIONS D-HC-70).

Builds, from the verified block files only, the harvest of new `rc.*` parameters and its companions. Writes nothing outside
docs/hillclimb/rederive/S3/ (and, with --check, a log in the scratchpad given by --scratch). Registers nothing.

Outputs (docs/hillclimb/rederive/S3/):
- harvest_rc.csv      one row per new rc.* parameter (register_new.py's columns), file params_retal/retal_cost.csv, block retal_cost
- id_map.csv          each harvested id -> its source (block, proposal id, verdict) or the direct derivation it carries
- apply_existing.csv  verified proposals whose ids already exist (west.*, retal.*, mem.*), by block, for apply_rederive (list only)
- not_harvested.csv   every proposal not harvested and why (reject, flag, superseded, factor of a share row, not a method term)
- lead_claims.csv     claims the lead must ingest before registration (S3L-001, ...): VA/GO and gross output per used industry,
                      capital-goods purchase shares, RT6c's three statements
- grade_d_shares.csv  every grade-D end-use (industry) share and its tornado entry
- summary.json        counts for HARVEST.md

Hand-typed values: only the lead's policy rows (POLICY below, each with its reason). Every other value is read from a block file.

Usage (repo root): PYTHONPATH=. .venv-uv/bin/python docs/hillclimb/rederive/S3/build_harvest.py [--check]
--check evaluates every derivation (proposal rows through register_new.source_derivation) with pipeline.derivations.methods.call
against the evidence table plus the not-yet-ingested claim files (RT10b, RT10c, RT11, S3L), and prints failures.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
RD = ROOT / "docs" / "hillclimb" / "rederive"
OUT = RD / "S3"
FILE, BLOCK = "params_retal/retal_cost.csv", "retal_cost"
CTYS = ["US", "JP", "NL", "KR", "TW", "MX"]
M = "pipeline.derivations.methods:"


def rd(p: Path) -> pd.DataFrame:
    return pd.read_csv(p, dtype=str, keep_default_na=False)


def g(x: float) -> str:
    return f"{x:g}"


# ----------------------------------------------------------------------------------------------------------------------------
# canonical input tokens (one token per input across families; the id map keeps each source's own token)
INPUT = {"magnet": "magnet", "ndfeb": "magnet", "magnets": "magnet", "yttria": "yttrium", "yttrium": "yttrium",
         "re_yttrium": "yttrium", "artificial_graphite": "graphite_synthetic", "legacy_power_discretes": "legacy_chips",
         "graphite": "graphite_natural", "yttria_coating": "yttrium"}


def canon(tok: str) -> str:
    return INPUT.get(tok, tok)


# ----------------------------------------------------------------------------------------------------------------------------
# proposals and verdicts

PROPOSAL_BLOCKS = ["RT3", "RT3b", "RT4", "RT5", "RT6", "RT6b", "RT6c", "RT8", "RTL"]


def load_proposals() -> pd.DataFrame:
    out = []
    for t in PROPOSAL_BLOCKS:
        P = rd(RD / t / "proposals.csv")
        V = rd(RD / t / "verdicts.csv")
        V["pid"] = V.param_id.str.strip()
        last = V.groupby("pid").tail(1).set_index("pid")
        for _, p in P.iterrows():
            pid = p.param_id.strip()
            v = last.loc[pid] if pid in last.index else None
            verdict = (v.verdict.strip().lower() if v is not None else "")
            src = v if (verdict == "amend") else p
            args = (src["args"] or "").strip()
            fn = (src["function"] or "").strip()
            vals = None
            try:
                a = json.loads(args) if args else {}
            except json.JSONDecodeError:
                a = {}
            if all(k in a for k in ("value_low", "value_central", "value_high")):
                vals = (a["value_low"], a["value_central"], a["value_high"])
            elif fn and (p.proposed or "").count("|") == 2 and verdict == "accept":
                vals = tuple(p.proposed.split("|"))
            flag = (not fn) or vals is None
            out.append(dict(block=t, pid=pid, verdict=verdict, function=fn, values=vals, flag=flag, action=p.action.strip(),
                            evidence_ids=(src["evidence_ids"] or "").strip(), notes=(v.notes if v is not None else "")))
    return pd.DataFrame(out)


def classify(pid: str):
    """(family, input, country, quantity) for a new-row proposal id, or None when it is not a method term."""
    s = pid.split(".")
    if s[0] != "retal":
        return None
    # retal.<input>.china_share|import_share|imports_supply_share.<CTY>  (RT3, RT3b, RT8 TW)
    if len(s) == 4 and s[2] in ("china_share", "import_share", "imports_supply_share") and s[3] in CTYS:
        return (s[2], canon(s[1]), s[3], None)
    # RT6: retal.china_share.<input>.<CTY>  (import shares of HS lines; RT6's verifier: never a share of supply)
    if len(s) == 4 and s[1] == "china_share" and s[3] in CTYS:
        return ("rt6_import_share", canon(s[2]), s[3], None)
    if s[1] == "china_share" and len(s) >= 4 and s[2] == "memory":
        return ("mem", "memory", None, ".".join(["china_share"] + s[3:] + (["all"] if s[3] == "micron" else [])))
    if pid == "retal.memory.china_made.exported_share":
        return ("mem", "memory", None, "exported_share")
    if s[1] == "backend" and len(s) == 4 and s[3] in ("china_share", "penang_share"):
        return ("backend", None, None, f"{s[2]}_{s[3]}")
    if s[1] in ("stock", "stockpile", "reroute") and len(s) == 4:
        return (s[1], canon(s[2]), s[3], None)
    if s[1] == "stockpile" and len(s) == 3:
        return ("stockpile", "all", s[2], None)
    if pid == "retal.sub.hre_free.lag_q":
        return ("sub", "hre_free", None, "lag_q")
    if pid == "retal.ree.stock_weeks.TW":
        return ("stock", "ree", "TW", None)
    return None


FAMILY_ID = {
    "china_share": lambda i, c, q: f"rc.share.{i}.{c.lower()}",
    "import_share": lambda i, c, q: f"rc.import_share.{i}.{c.lower()}",
    "rt6_import_share": lambda i, c, q: f"rc.import_share.{i}.{c.lower()}",
    "imports_supply_share": lambda i, c, q: f"rc.imports_supply.{i}.{c.lower()}",
    "stock": lambda i, c, q: f"rc.stock.{i}.{c.lower()}",
    "stockpile": lambda i, c, q: f"rc.stockpile.{c.lower()}",       # lead (after to_main 019): rc.stockpile.<cty>
    "reroute": lambda i, c, q: f"rc.reroute.{i}.{c.lower()}",
    "sub": lambda i, c, q: f"rc.sub.{q}.{i}",                        # lead (after to_main 019): rc.sub.lag_q.hre_free
    "mem": lambda i, c, q: f"rc.mem.{q}",
    "backend": lambda i, c, q: f"rc.backend.{q}",
}
UNIT = {"china_share": "share", "import_share": "share", "rt6_import_share": "share", "imports_supply_share": "share",
        "stock": "weeks", "reroute": "share", "sub": "quarters", "mem": "share", "backend": "share"}

# precedence within one harvested id: the later verified block supersedes (brief: RT3b over RT3; RT6b/RT6c over RT6; RT8's Taiwan
# rows widen RT3b's with RT8's own records, RT3b having been written without them; RT3b over RT6 where both measure one HS cell)
PRIORITY = {"RT8": 6, "RT6c": 5, "RT3b": 4, "RT6b": 3, "RT6": 2, "RT4": 2, "RT3": 1}

NOT_TERMS = {
    "retal.pcb.tw_owned_china_share": "RT8's verifier: not a term of the method (Taiwanese-owned plants in China are inside TAI-loc; "
                                       "must not be added to or multiplied into china_share_ic)",
    "retal.tw_owned_china_share.all_goods": "RT8's verifier: an all-goods average that bounds no product; 'the lead should decide "
                                            "whether it is a parameter at all' (not harvested; listed for the lead)",
}


def harvest_proposals(P: pd.DataFrame, existing: set[str]):
    rows, idmap, notdone, apply_ex = [], [], [], []
    cand = defaultdict(list)
    for r in P.itertuples():
        if r.pid in existing:
            if r.verdict not in ("accept", "amend"):
                notdone.append(dict(block=r.block, proposal=r.pid, verdict=r.verdict or "(no verdict)",
                                    why="existing id; rejected by the verifier (not listed for apply_rederive)"))
                continue
            apply_ex.append(dict(block=r.block, param_id=r.pid, verdict=r.verdict, action=r.action,
                                 kind="keep or flag (values unchanged; evidence may be added)" if (r.flag or r.action.startswith(("flag", "keep")))
                                 else "value change", note=r.notes[:300]))
            continue
        if r.verdict not in ("accept", "amend"):
            notdone.append(dict(block=r.block, proposal=r.pid, verdict=r.verdict or "(no verdict)", why="rejected by the verifier"
                                if r.verdict == "reject" else "unverified"))
            continue
        if r.flag:
            notdone.append(dict(block=r.block, proposal=r.pid, verdict=r.verdict, why="flag without values (listed, not registered)"))
            continue
        if r.pid in NOT_TERMS:
            notdone.append(dict(block=r.block, proposal=r.pid, verdict=r.verdict, why=NOT_TERMS[r.pid]))
            continue
        c = classify(r.pid)
        if c is None:
            notdone.append(dict(block=r.block, proposal=r.pid, verdict=r.verdict, why="no rc.* family for this id"))
            continue
        fam, inp, cty, q = c
        if r.block == "RT3" and fam == "china_share":
            fam = "import_share"           # RT3's china_share rows are import shares (RT3b renamed them)
        if r.block == "RT8" and fam == "china_share":
            fam = "import_share"           # RT8's verifier: the values stand as the import-share factor only
        rid = FAMILY_ID[fam](inp, cty, q)
        cand[rid].append((PRIORITY.get(r.block, 0), r, fam, inp, cty, q))
    order = {b: i for i, b in enumerate(PROPOSAL_BLOCKS)}
    by_id = defaultdict(list)
    for x in apply_ex:
        by_id[x["param_id"]].append(x)
    apply_ex = []
    for pid_, xs in by_id.items():
        xs.sort(key=lambda x: -order[x["block"]])
        apply_ex.append(xs[0])
        for o in xs[1:]:
            notdone.append(dict(block=o["block"], proposal=pid_, verdict=o["verdict"],
                                why=f"existing id; superseded by {xs[0]['block']} (the later block) for apply_rederive (the lead)"))
    for rid, lst in cand.items():
        lst.sort(key=lambda x: -x[0])
        _, r, fam, inp, cty, q = lst[0]
        for _, o, *_ in lst[1:]:
            ov = o.values
            note = ""
            if r.values and ov:
                lo, hi = float(r.values[0]), float(r.values[2])
                olo, ohi = float(ov[0]), float(ov[2])
                if olo < lo - 1e-9 or ohi > hi + 1e-9:
                    note = f" NOTE: the superseded range {'|'.join(ov)} reaches outside the kept {'|'.join(r.values)}"
            notdone.append(dict(block=o.block, proposal=o.pid, verdict=o.verdict,
                                why=f"superseded by {r.block}:{r.pid} for {rid}{note}"))
        rows.append(dict(param_id=rid, fam=fam, inp=inp, cty=cty, block=r.block, pid=r.pid, verdict=r.verdict, values=r.values))
    # a china_share (share-of-supply) row is registered, never also its two factor rows (S3 rule from RT3b's verification)
    shares = {(x["inp"], x["cty"]) for x in rows if x["fam"] == "china_share"}
    keep = []
    for x in rows:
        if x["fam"] in ("import_share", "rt6_import_share", "imports_supply_share") and (x["inp"], x["cty"]) in shares:
            notdone.append(dict(block=x["block"], proposal=x["pid"], verdict=x["verdict"],
                                why=f"factor of the share row rc.share.{x['inp']}.{x['cty'].lower()} (S3 rule: register the share row, "
                                    "not its factor rows; the share row computes from the same claims, not from this row)"))
        else:
            keep.append(x)
    return keep, notdone, apply_ex


# ----------------------------------------------------------------------------------------------------------------------------
# claims (for computing direct rows and for --check)

def all_claims() -> dict[str, dict]:
    out = {}
    for d in sorted(RD.iterdir()):
        for f in ("claims_verified.csv",):
            p = d / f
            if d.name.startswith("RT") and p.exists():
                for r in rd(p).to_dict("records"):
                    out[r["claim_id"]] = r
    return out


def num(x: str):
    try:
        return float(str(x).strip())
    except ValueError:
        return None


# ----------------------------------------------------------------------------------------------------------------------------
# end-use rows from RT10c's build (main variant; per-element rare earths and every other input with a split)

ENDUSE_SKIP = {"re_compounds": "all-rare-earth basket, mostly La and Ce: NOT CONTROLLED, kept for reference only (DECISIONS rule A)",
               "re_metals": "all-rare-earth basket, mostly La and Ce: NOT CONTROLLED, kept for reference only (DECISIONS rule A)",
               "re_nd": "Nd is not a controlled element (RT1); kept for reference only; its magnet share enters through the magnet pool",
               "re_pr": "Pr is not a controlled element (RT1); kept for reference only; its magnet share enters through the magnet pool"}


def enduse_rows(claims: dict, ev_ids: set):
    E = rd(RD / "RT10c" / "build" / "out" / "enduse_shares.csv")
    I = rd(RD / "RT10c" / "build" / "out" / "industry_shares.csv")
    rows, notes, gd = [], [], []
    main = E[E.variant == "main"]
    for _, e in E[E.variant != "main"].groupby(["input_id", "variant"]):
        r = e.iloc[0]
        notes.append(dict(block="RT10c", proposal=f"enduse_shares.csv {r.input_id} variant {r.variant} ({len(e)} rows)", verdict="accept",
                          why="sensitivity variant, not the headline split; the dollar model reads it from the build file "
                              "(rule B: DOE and the alternative splits are sensitivities)"))
    for inp, why in ENDUSE_SKIP.items():
        notes.append(dict(block="RT10c", proposal=f"enduse_shares.csv {inp} (main)", verdict="accept", why=why))

    def ind_for(inp, cty, eu):
        x = I[(I.input_id == inp) & (I.country == cty) & (I.variant == "main") & (I.view == "first_user")]
        x = x[x.end_uses.str.split(";").apply(lambda l: eu in l)]
        return ";".join(sorted(set(x.industry)))

    for r in main.itertuples():
        if r.input_id in ENDUSE_SKIP:
            continue
        if r.range_basis.startswith("unallocated"):
            notes.append(dict(block="RT10c", proposal=f"enduse {r.input_id} {r.country} {r.end_use}", verdict="accept",
                              why=f"unallocated remainder {float(r.share):g} of the split (no industry; not a parameter)"
                              + ("; for magnets it is Roskill's 'other NdFeB', priced by the policy row "
                                 "rc.enduse.magnet.all.other_alloc" if r.input_id == "magnets" else "")))
            continue
        inp = canon(r.input_id)
        cat = r.end_use.replace(":", "_")
        rid = f"rc.enduse.{inp}.{r.country.lower()}.{cat}"
        s, lo, hi = float(r.share), float(r.low), float(r.high)
        ids = [i for i in r.evidence_id.split(";") if i]
        basis = r.range_basis
        if not ids and basis.startswith("absent from the borrowed split"):
            rec_split = basis.split("high end from ")[1].split(" ")[0]
            src = E[(E.split_id == rec_split) & (E.input_id == r.input_id) & (E.end_use == r.end_use)]
            ids = sorted(set(i for x in src.evidence_id for i in x.split(";") if i))
        grade = r.range_grade or ""
        gnote = f"range grade {grade} (low {r.low_grade or '-'}, high {r.high_grade or '-'})" if grade else "fixed (the country's own split, not widened)"
        cap = None
        capreason = (f"RT10c's range rule grades this end-use range {grade} ({basis[:120]}); the claim behind the central is "
                     "better graded than the range read from it")
        if r.input_id == "re_gd" and grade in ("A", "B"):
            grade = "C"
            gnote += "; capped at C: both ends rest on grade-C claims (RT10c's verifier, problem 2; the lead's note)"
            capreason = ("RT10c's ranges.csv grades the gadolinium range B, but both ends rest on grade-C claims (RT10b-017, 018, "
                         "030 to 033; the study says neither is a measured breakdown): C at most (RT10c's verifier, problem 2; the "
                         "lead's note)")
        if grade in ("C", "D"):
            cap = {"grade": grade, "reason": capreason}
        base = (f"New row. Share of {r.input_id} use in {r.country} going to end use '{r.end_use}' (split {r.split_id}, basis "
                f"{r.basis_flag}; {r.basis}, {r.year}). From RT10c's build, docs/hillclimb/rederive/RT10c/build/out/enduse_shares.csv "
                f"(SHA-256 8ee829d4...43d2; verified, RT10c VERIFY.md). Range basis: {basis}.")
        if r.central_note:
            base += f" Central note: {r.central_note}."
        d = derive_enduse(r, s, lo, hi, ids, claims, basis)
        d["reason"] = base + " " + d["reason"]
        if cap:
            a = json.loads(d["args"])
            a["grade_cap"] = cap
            d["args"] = json.dumps(a, ensure_ascii=False)
        note = f"end-use share; {gnote}"
        if r.input_id == "re_lu" and r.country == "JP" and r.end_use == "lu:pet_detectors":
            note += "; concordance: JP row should be MIC 333101, not 311401 (RT10c verifier; fixed by the lead in S4)"
        if r.input_id == "magnets" and r.country == "US" and r.end_use in ("mag:wind", "mag:ev"):
            note += "; range rule present in ranges.csv but missing from RT10c READING.md (sound per RT10c's verifier)"
        rows.append(dict(param_id=rid, unit="share", note=note, source="direct", **d,
                         _map=dict(family="enduse", input=inp, country=r.country, source_block="RT10c",
                                   source_ref=f"enduse_shares.csv {r.input_id},{r.country},main,{r.end_use}", verdict="accept (RT10c VERIFY.md)")))
        if grade == "D" or (r.input_id in ("re_tb", "re_sc") and r.end_use in ("re:magnets", "sc:sofc")):
            gd.append(dict(param_id=rid, input=inp, country=r.country, industry=ind_for(r.input_id, r.country, r.end_use),
                           low=g(lo), central=g(s), high=g(hi), reason=basis,
                           tornado_entry=f"own entry: {rid} from {g(lo)} to {g(hi)} (central {g(s)})"))
    return rows, notes, gd


def derive_enduse(r, s, lo, hi, ids, claims, basis):
    """The derivation for one end-use row: `computed` where a mechanical rule turns the claim's central into the range, `range_of_values`
    where both ends are records, `judgement` where an end is a judgement (grade D)."""
    first = claims.get(ids[0]) if ids else None
    sv = num(first["value"]) if first else None
    written = sv is not None and abs(sv - s) < 5e-7
    rule = None
    if basis.startswith("COUNTRY"):
        rule = ("s", "s", "s")
    elif basis.startswith("default rule (RT10c), category of 0.20 or more"):
        rule = ("max(0, s - 0.25)", "s", "min(1, s + 0.25)")
    elif basis.startswith("default rule (RT10c), minor category"):
        rule = ("0", "s", "2 * s")
    elif basis.startswith("+/-0.25"):
        rule = ("max(0, s - 0.25)", "s", "min(1, s + 0.25)")
    elif basis.startswith("+/-0.10") or basis.startswith("verifier's range around EU 67%"):
        rule = ("max(0, s - 0.1)", "s", "min(1, s + 0.1)")
    if rule and written:
        from pipeline.derivations.methods import formula_value
        vals = [formula_value(f, {"s": sv}) for f in rule]
        if all(abs(v - w) < 5e-7 for v, w in zip(vals, (lo, s, hi))):
            return dict(method="transformation", function=M + "computed", evidence_ids=";".join(ids),
                        args=json.dumps({"inputs": {"s": [ids[0], first["value"]]}, "formula": dict(zip(("low", "central", "high"), rule)),
                                         "value_low": g(vals[0]), "value_central": g(vals[1]), "value_high": g(vals[2])}),
                        reason=f"Computed: central s = {first['value']} as {ids[0]} states it; low = {rule[0]}, high = {rule[2]} "
                               "(RT10c's range rule named above).")
    if basis.startswith("judgement") or basis.startswith("one end judgement") or basis.startswith("low end record") \
            or basis.startswith("absent from the borrowed split"):
        return dict(method="judgement", function=M + "judgement", evidence_ids=";".join(ids),
                    args=json.dumps({"value_low": g(lo), "value_central": g(s), "value_high": g(hi)}),
                    reason="Judgement at one end or both (grade D), as RT10c's range rule states it; the cited claims inform it. "
                           "Values as written in the build file.")
    # record at both ends, the verifier's range, or a rule whose central the claim does not write as a number: a covering range,
    # checked against every cited claim whose value, low and high lie in it (the others are cited, not checked)
    meas = []
    for i in ids:
        c = claims.get(i)
        if c is None:
            continue
        xs = [num(c.get(k, "")) for k in ("value", "low", "high")]
        if all(x is None or lo - 1e-12 <= x <= hi + 1e-12 for x in xs):
            meas.append(i)
    return dict(method="bounding", function=M + "range_of_values", evidence_ids=";".join(ids),
                args=json.dumps({"value_low": g(lo), "value_central": g(s), "value_high": g(hi), "measures": meas}),
                reason="Covering range from RT10c's build; checked against " + (", ".join(meas) or "no cited claim (the cited claims "
                       "state the quantities the split is normalised from, or lie outside, not the share itself)") + ".")


# ----------------------------------------------------------------------------------------------------------------------------
# the lead's policy rows (the only hand-set values; each with the lead's reason, docs/hillclimb/briefs/RETAL_S3.md)

def policy_rows(claims: dict, enduse: list[dict], inputs_for_k: list[str]):
    rows = []

    def add(pid, unit, note, method, fn, ids, args, reason, fam, inp=None, cty=None):
        rows.append(dict(param_id=pid, unit=unit, note=note, source="direct", method=method, function=M + fn, evidence_ids=";".join(ids),
                         args=json.dumps(args, ensure_ascii=False), reason=reason,
                         _map=dict(family=fam, input=inp or "", country=cty or "", source_block="lead policy (RETAL_S3.md)",
                                   source_ref="policy", verdict="direct")))

    # (1) Roskill's "other NdFeB" 28%
    add("rc.enduse.magnet.all.other_alloc", "share", "share of Roskill's unallocated 'other NdFeB' (0.28 of the magnet split) "
        "allocated pro rata over the named applications. Grade D. Own tornado entry.", "judgement", "judgement",
        ["RT10b-012"], {"value_low": "0", "value_central": "1", "value_high": "1"},
        "New row; the lead's policy (RETAL_S3.md; DECISIONS S3 policy rows (1)). Roskill's 2019 world split leaves 'other NdFeB' "
        "28% unallocated (RT10b-012; RT10c's chained view carries it as UNALLOCATED: Gd 0.106, Tb 0.089, Dy 0.279, Nd 0.203/0.279 of "
        "the chained input). In the headline it is allocated pro rata over the named applications (central 1 = all of it); the "
        "sensitivity prices none of it (low 0, a lower bound). An assumption, grade D, with its own tornado entry. Applies to the "
        "magnet pool of every country and to the chained Nd/Pr/Dy/Tb magnet shares.", "enduse", "magnet", "ALL")
    # (2) centrals at a range end: Tb magnets and Sc fuel cells take the midpoint of their ranges (Gd magnets keeps 0.38)
    for e in enduse:
        m = e["_map"]
        if (m["input"], e["param_id"].split(".")[-1]) in (("re_tb", "re_magnets"), ("re_sc", "sc_sofc")):
            a = json.loads(e["args"])
            lo, hi = float(a["value_low"]), float(a["value_high"])
            mid = round((lo + hi) / 2, 6)
            old = a["value_central"]
            e.update(method="judgement", function=M + "judgement",
                     args=json.dumps({"value_low": a["value_low"], "value_central": g(mid), "value_high": a["value_high"]}),
                     note=e["note"] + "; lead policy: central moved to the midpoint. Grade D. Own tornado entry.",
                     reason=e["reason"] + f" POLICY (the lead, RETAL_S3.md; DECISIONS S3 policy rows (2)): the build's central {old} "
                            f"sits at a range end and is the older or weaker reading ("
                            + ("EU 2016-18 data from the lamp-phosphor years" if m["input"] == "re_tb" else
                               "2012-16 data its own source calls outdated") +
                            f"), so the central is the midpoint of the range, ({a['value_low']} + {a['value_high']}) / 2 = {g(mid)}; "
                            "grade D, own tornado entry. Gd magnets keeps 0.38 (RT10b's verifier: the better reading). The other "
                            "categories of the split keep their build values, so the centrals no longer sum to 1; the dollar step "
                            "renormalises the drawn shares of each split to 1 (to_main 014), so no complement row is moved here.")
            e["_map"]["source_ref"] += " + lead policy (midpoint central)"
            e["_policy"] = True
    # (3) depth at China's border, from the truce baseline (TCB), and TAI's case definition
    add("rc.depth.tcb.ann18", "share", "TCB: share of the normal flow of Ann. 18 of 2025 items (magnets and Sm, Gd, Tb, Dy, Lu, Sc, Y) "
        "missing at China's border (administrative part: the 2025 general licences withdrawn). Own tornado entry.",
        "transformation", "adopt_claim", ["RT9-004"], {},
        "New row; the lead's policy (RETAL_S3.md; DECISIONS S3 policy rows (3); D289). Ann. 18 of 2025 is not suspended by any truce "
        "text; TCB withdraws the general licences, so it bites at its April-July 2025 depth, measured at China's border (the S3 "
        "rule: one basis for stock, depth and rerouting). RT9-004 (A): GACC 8505.1110 exports to the US, Apr-Jul 2025 against the "
        "2024 monthly mean: 0.495 missing (low 0.35 on the May-Aug window, high 0.925 the May trough). Episode RB1's own depth: "
        "the RB1 replay is not a test of this row.", "depth", "ann18", "")
    add("rc.depth.tcb.ann46.us", "share", "TCB (and TCB-72): depth of the returning Ann. 46 para. 2 ban on Ga, Ge, Sb (and superhard) "
        "exports to the US, applied to the truce-window flow. Judgement. Own tornado entry.", "judgement", "judgement",
        ["RT1-027", "RT1-029", "RT1-030"], {"value_low": "0.8", "value_central": "0.95", "value_high": "1"},
        "New row; the lead's policy (RETAL_S3.md; DECISIONS S3 policy rows (3)). Ann. 46 para. 2 (RT1-027) is a presumption of denial "
        "for Ga, Ge, Sb and superhard dual-use items to the United States; with its transfer clause (RT1-029). Presumed denial is "
        "not a ban (licences may still issue): 0.8 | 0.95 | 1, a judgement. Applied to the truce-window flow (the S3 rule from "
        "RT3b's verification: TCB is measured from today's truce baseline, so for antimony the share is the truce-window share). "
        "This is TCB-72, the component that lapses on 27 Nov 2026 whatever the bill does (D289), together with the graphite review.",
        "depth", "ann46", "US")
    add("rc.depth.tcb.graphite_review", "share", "TCB (and TCB-72): depth of the stricter graphite end-use review, at China's border, "
        "from RB5's border depth to Korea and Japan (2023 review): an analogue, flagged. Own tornado entry.", "transformation", "computed",
        ["RT9-076", "RT9-077"],
        {"inputs": {"kd": ["RT9-076", "0.27"], "kj": ["RT9-076", "0.20"], "kf": ["RT9-076", "0.17"], "jf": ["RT9-077", "0.76"],
                    "jd": ["RT9-077", "0.009"]},
         "formula": {"low": "1 - jf", "central": "round(1 - (kd + kj + kf) / 3, 2)", "high": "round(1 - jd, 2)"},
         "value_low": "0.24", "value_central": "0.79", "value_high": "0.99",
         "grade_cap": {"grade": "C", "reason": "an analogue: RB5 measured the 2023 review to Korea and Japan, and the returning Ann. 46 "
                                               "review names US end users (the lead's call E7 after the S3 audit)"}},
        "New row; the lead's policy (RETAL_S3.md; DECISIONS S3 policy rows (3)): the graphite review at RB5's border depth to Korea "
        "and Japan, 0.24 | 0.79 | 0.99 as the record has it (RT9 episodes_verified row 47). Computed from the monthly ratios of "
        "China's HS 2504.10 exports to the Jun-Oct 2023 mean: central = 1 - mean(Korea Dec 0.27, Jan 0.20, Feb 0.17) (RT9-076); "
        "low = 1 - Japan Feb 0.76; high = 1 - Japan Dec 0.009 (RT9-077). FLAG, an analogue: RB5 measured the 2023 end-use review "
        "(Ann. 39 of 2023) on exports to Korea and Japan; the returning 'stricter graphite review' of Ann. 46 para. 2 (RT1-028) "
        "names US end users. The depth is borrowed from a different instrument and destination; no record measures the "
        "returning review itself.", "depth", "graphite_review", "")
    add("rc.depth.tcb.entity", "share", "TCB: share of an input's flow cut by the returning entity measures (control list, unreliable "
        "entity list): depth on named firms only, none an AI buyer; a stated small reach. Grade D. Own tornado entry.",
        "judgement", "judgement", ["RT1-034", "RT1-035", "RT1-036", "RT1-037", "RT1-039", "RT1-040", "RT1-041"],
        {"value_low": "0", "value_central": "0", "value_high": "0.01"},
        "New row; the lead's policy (RETAL_S3.md; DECISIONS S3 policy rows (3)): the entity measures act on named firms only "
        "(Ann. 13 and 21 of 2025: 15 and 16 US entities; UEL No. 7: 11; 2026 No. 23: 10; UEL No. 10: 14; RT1), and none is an AI "
        "buyer (RT1): the named firms are defence, drone and logistics firms. The reach on the inputs' users is therefore small: "
        "depth 1 on the named firms times their share of each input's flow, 0 | 0 | 0.01. The reach is the lead's judgement (no "
        "record measures the named firms' share of any input). Grade D, with its own tornado entry.", "depth", "entity", "")
    add("rc.depth.tcb.nexperia", "share", "TCB: Nexperia-type plant bans: share of the plant's supply halted (RB3's supply-side "
        "share). Own tornado entry.", "transformation", "adopt_claim", ["RT9-035"], {},
        "New row; the lead's policy (RETAL_S3.md; DECISIONS S3 policy rows (3)): Nexperia-type export bans from plants in China at "
        "RB3's supply-side share halted, 0.5 | 0.7 | 0.8 (RT9-035, B: about 70% of Nexperia's shipments came from the Dongguan "
        "assembly and test plant; the ends from search extracts, as RT9's verifier notes). Episode RB3's own depth.",
        "depth", "nexperia", "")
    for ch, txt in (("loc", "TAI-loc: export bans from plants in China, whatever their owner"),
                    ("own", "TAI-own: orders to Chinese parents covering their plants abroad (Thailand, Vietnam, Malaysia); no "
                            "precedent on the record (RT1), flagged as a case definition")):
        add(f"rc.depth.tai.{ch}", "share", f"TAI: 'China cuts' these inputs: depth 1 at the border, a case definition ({ch}).",
            "scenario definition", "scenario_definition", ["RT1-042", "RT1-043"] if ch == "loc" else [],
            {"value_low": "1", "value_central": "1", "value_high": "1"},
            f"New row; the lead's policy (RETAL_S3.md; DECISIONS S3 policy rows (3); D290). {txt}. TAI is defined as China cutting "
            "the named inputs, so the depth at the border is 1 by definition of the case, per channel; not uncertain within it."
            + (" The Nexperia order (RT1-042, RT1-043) is the precedent for a ban on a plant in China." if ch == "loc" else
               " No precedent exists for such an order (RT1): the case says so."), "depth", f"tai_{ch}", "")
    # (4) k: from the episode records where they test it; leave-one-out twins; untested k a grade-D judgement
    add("rc.k.legacy_chips", "ratio", "essentiality k of legacy chips (discretes): output share lost per supply share missing, "
        "RB3 (Honda US against Nexperia). Own tornado entry.", "transformation", "computed", ["RT9-046", "RT9-035", "RT9-041"],
        {"inputs": {"o_c": ["RT9-046", "0.574"], "o_l": ["RT9-046", "0.47"], "o_h": ["RT9-046", "0.594"],
                    "s_c": ["RT9-035", "0.7"], "s_l": ["RT9-035", "0.5"], "s_h": ["RT9-035", "0.8"]},
         "formula": {"low": "round(o_l / s_h, 2)", "central": "round(o_c / s_c, 2)", "high": "min(1, round(o_h / s_l, 2))"},
         "value_low": "0.59", "value_central": "0.82", "value_high": "1"},
        "New row; the lead's policy (RETAL_S3.md; DECISIONS S3 policy rows (4)). k = output share lost / supply share missing, from "
        "episode RB3: Honda's US output in Nov 2025 was 0.574 below expected (RT9-046, C; 0.47 seasonal floor to 0.594 on the 2024 "
        "base; RT9-041 the 33,186 units) against 0.70 of Nexperia's shipments halted (RT9-035, B; 0.5 to 0.8). Formula: low = "
        "0.47 / 0.8, central = 0.574 / 0.7, high = min(1, 0.594 / 0.5), rounded to 2 decimals. Caveats: Honda's own share of its "
        "chips from Nexperia is not published, so the supply side is Nexperia's, not Honda's; the record is the full one for this "
        "input (RB3 alone), so the leave-one-out twin rc.k.legacy_chips.loo_rb3 falls back to the judgement range.",
        "k", "legacy_chips", "")
    add("rc.k.magnet", "ratio", "essentiality k of magnets (and the magnet pool): RB1 records. Own tornado entry.", "bounding",
        "range_of_values", ["RT9-017", "RT9-005", "RT9-006", "RT9-010", "RT9-019", "RT9-018"],
        {"value_low": "0", "value_central": "0.5", "value_high": "1", "measures": ["RT9-017"],
         "grade_cap": {"grade": "C", "reason": "the aggregate test is joint with stocks and the plant stops are not ratios; no "
                                               "record measures k alone, and the central is the range's midpoint"}},
        "New row; the lead's policy (RETAL_S3.md; DECISIONS S3 policy rows (4)). The full RB1 record: (a) US autos aggregate, 0 "
        "output lost against 0.226 of NdFeB supply missing at arrival (RT9-017: k 0, ceiling 0.14; RT9-005, RT9-006), a record joint "
        "with stocks, so a low end, not k alone; (b) lines that stopped when their magnet supplier ran out (Ford Chicago 6.4-7.3 "
        "weeks in, RT9-010; Suzuki Swift 7.4 weeks, RT9-019; CLEPA's European lines by 8.7 weeks, RT9-018): after stock-out the "
        "line's output fell with its supply, k = 1 at the line, the high end. Formula: low = RT9-017's 0, high = 1 (line stops); "
        "no record fixes the central, so it is the range's midpoint (the uniform reading, as D-HC-45). range_of_values checks "
        "RT9-017's 0, 0 and 0.14 inside. All three records are RB1: the twin rc.k.magnet.loo_rb1 is the judgement range.",
        "k", "magnet", "")
    for inp, ep in (("legacy_chips", "rb3"), ("magnet", "rb1")):
        add(f"rc.k.{inp}.loo_{ep}", "ratio", f"leave-one-out twin of rc.k.{inp} for the {ep.upper()} backtest. Grade D.",
            "judgement", "judgement", [], {"value_low": "0", "value_central": "0.5", "value_high": "1"},
            f"New row; the lead's policy (RETAL_S3.md; plan backtests.out_of_sample). rc.k.{inp} rests on episode {ep.upper()} alone; "
            f"re-derived without it no record tests k for this input, so the row falls back to its judgement range 0 | 0.5 | 1 "
            "(0 = fully substitutable at once, 1 = strict complement). Grade D.", "k", inp, "")
    untested_note = {"graphite_natural": " RB5 records no output loss (0, ceiling 0.171 on Korea's battery export value, mostly price; "
                                         "RT9 rows 54-57): joint with stocks and not a test after stock-out.",
                     "gallium": " RB4 records no quantified output loss (ceiling 0.096 of one year's US gallium use, not an "
                                "output share): not a test of k.",
                     "germanium": " RB4 records no quantified output loss: not a test of k.",
                     "re_dy": " RB2 (Japan) records no stoppage: not a test of k. This k applies to Dy's uses outside the magnet "
                              "pool only (rc.enduse.re_dy.* categories other than re_magnets); Dy that reaches users "
                              "through the magnet pool takes rc.k.magnet, so no magnet is charged two k's (no double count).",
                     "re_gd": " No episode tests k for Gd. This k applies to Gd's uses outside the magnet pool only "
                              "(rc.enduse.re_gd.* categories other than re_magnets; 0.38 of Gd goes to magnets); Gd that reaches users "
                              "through the magnet pool takes rc.k.magnet, so no magnet is charged two k's (no double count; the lead's "
                              "call after the S3 audit).",
                     "re_tb": " RB2 (Japan) records no stoppage: not a test of k. This k applies to Tb's uses outside the magnet "
                              "pool only (rc.enduse.re_tb.* categories other than re_magnets); Tb that reaches users "
                              "through the magnet pool takes rc.k.magnet, so no magnet is charged two k's (no double count).",
                     "yttrium": " RB2 (Japan) records no stoppage with yttrium oxide 0.81 missing at arrival: joint with stocks "
                                "and releases, not a test of k."}
    for inp in inputs_for_k:
        if inp in ("magnet", "legacy_chips"):
            continue
        add(f"rc.k.{inp}", "ratio", "essentiality k: no record tests it. Judgement. Grade D. Own tornado entry.", "judgement",
            "judgement", [], {"value_low": "0", "value_central": "0.5", "value_high": "1"},
            "New row; the lead's policy (RETAL_S3.md; DECISIONS S3 policy rows (4)): no episode record tests k for this input, so "
            "it is a judgement 0 | 0.5 | 1 (0 = fully substitutable at once, 1 = strict complement), grade D, with its own tornado "
            "entry; the plan's decisive_rows says an untested k keeps a judgement range." + untested_note.get(inp, ""), "k", inp, "")
    return rows


# ----------------------------------------------------------------------------------------------------------------------------
# VA/GO, gross output, capital goods, toolmakers: rows on lead claims (S3L) or existing claims

def industries_used():
    I = rd(RD / "RT10c" / "build" / "out" / "industry_shares.csv")
    I = I[~I.input_id.isin(list(ENDUSE_SKIP)) & (I.industry != "UNALLOCATED")]
    used = {(r.country, r.table, r.industry) for r in I.itertuples()}
    N = rd(OUT / "case_named_industries.csv")
    for r in N.itertuples():
        for code in [c for c in r.us_bea_detail.split(";") if c]:
            used.add(("US", "BEA2017_detail", code))
        for code in [c for c in r.icio.split(";") if c]:
            for c in ("NL", "KR", "TW"):
                used.add((c, "ICIO2023", code))
    return sorted(used)


def raw_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


LOCAL_VAGO = "local:docs/hillclimb/rederive/RT2b/build/out/va_go.csv"
LOCAL_CAPG = "local:docs/hillclimb/rederive/RT2b/build/out/capital_goods.csv"
TABLE_TITLE = {"BEA2017_detail": "BEA 2017 detailed input-output tables (use table, after redefinitions), via RT2b",
               "JP2020_basic": "Japan 2020 input-output tables (MIC, basic sector), via RT2b",
               "ICIO2023": "OECD Inter-Country Input-Output tables, 2023 edition, small format, 2016-2020 file"}
YEAR = {"BEA2017_detail": "2017", "JP2020_basic": "2020", "ICIO2023": "2019"}


AUDITED = "eb3b409"        # the commit the S3 auditor audited (docs/hillclimb/rederive/S3/audit/AUDIT.md)


def audited_file(rel: str) -> pd.DataFrame:
    """A file as the auditor audited it (read-only `git show`)."""
    import io
    import subprocess
    txt = subprocess.run(["git", "-C", str(ROOT), "show", f"{AUDITED}:{rel}"], capture_output=True, text=True, check=True).stdout
    return pd.read_csv(io.StringIO(txt), dtype=str, keep_default_na=False)


class Lead:
    """S3L claims. A claim the auditor saw keeps its audited id (matched on quantity, page_or_figure and value); a new claim takes the
    next id after the audited maximum, so the audited numbering is never reused for a different claim."""

    def __init__(self):
        self.rows = []
        try:
            B = audited_file("docs/hillclimb/rederive/S3/lead_claims.csv")
        except Exception:  # noqa: BLE001 - no git: number from 1
            B = pd.DataFrame(columns=["claim_id", "quantity", "page_or_figure", "value"])
        self.known = {(r.quantity, r.page_or_figure, r.value): r.claim_id for r in B.itertuples()}
        self.next = max([int(c.split("-")[1]) for c in B.claim_id] or [0]) + 1
        self.used = set()

    def add(self, **kw):
        key = (kw.get("quantity", ""), kw.get("page_or_figure", ""), kw.get("value", ""))
        cid = self.known.get(key)
        if cid is None or cid in self.used:
            cid = f"S3L-{self.next:03d}"
            self.next += 1
        self.used.add(cid)
        base = {k: "" for k in TEMPLATE}
        base.update(claim_id=cid, verifier_status="", **kw)
        self.rows.append(base)
        return cid


TEMPLATE = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
            "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
            "verifier_notes", "supersedes", "notes", "corpus_sha256", "capture_id"]


def vago_rows(lead: Lead, claims: dict, extra: list | None = None):
    path = RD / "RT2b" / "build" / "out" / "va_go.csv"
    V = rd(path)
    lines = raw_lines(path)
    V["line"] = lines[1:]
    key = {(r.table, r.country, r.industry): r for r in V[V.year.isin(["2017", "2019", "2020"])].itertuples()
           if YEAR[r.table] == r.year}
    # existing verified VA/GO claims (RT2b-008 to 042: ICIO 2019, C20-C29, the five countries)
    have = {}
    for cid, c in claims.items():
        if cid.startswith("RT2b-") and c["page_or_figure"].startswith("va_go.csv:"):
            pf = c["page_or_figure"]
            try:
                t = pf.split("table ")[1].split(",")[0]
                y = pf.split("year ")[1].split(",")[0]
                cty = pf.split("country ")[1].split(",")[0]
                ind = pf.split("industry ")[1].split(";")[0]
            except IndexError:
                continue
            if YEAR.get(t) == y:
                have[(t, cty, ind)] = cid
    rows, missing = [], []
    for cty, table, ind in sorted(set(industries_used()) | set(extra or [])):
        r = key.get((table, cty, ind))
        if r is None:
            missing.append((cty, table, ind))
            continue
        loc = f"va_go.csv: table {table}, year {r.year}, country {cty}, industry {ind}"
        common = dict(item=f"{cty}, industry {ind} ({r.industry_name})", as_of=r.year, source_title=TABLE_TITLE[table],
                      url=LOCAL_VAGO, date="2026-11-16", quote=r.line, source_type="official statistics (computed)",
                      provenance="official", grade="A", uncertainty_type="point",
                      notes="S3 lead claim (harvest builder): read from RT2b's verified build file (RT2b VERIFY.md: 'VA/GO ... can use "
                            "as is'); the RT2b script rt2b_mapping.py computed the row from the named table.")
        vid = have.get((table, cty, ind))
        if vid is None:
            vid = lead.add(quantity=f"Value added to gross output ratio, {table} industry {ind}, {r.year}", value=r.va_go_ratio,
                           unit="share", page_or_figure=loc + "; column va_go_ratio",
                           derivation=f"va_go_ratio = value_added / gross_output of the row ({r.value_added} / {r.gross_output}), "
                                      "as rt2b_mapping.py writes it.", **common)
        gid = lead.add(quantity=f"Gross output, {table} industry {ind}, {r.year}", value=(f"{float(r.gross_output):.0f}" if "e" in r.gross_output else r.gross_output), unit=r.currency,
                       page_or_figure=loc + "; column gross_output", derivation="the row's gross_output column as the file writes it "
                       "(current prices of the table's year; the 6-significant-digit rounding is the file's).", **common)
        GO_CLAIM[(cty, ind)] = gid
        cl = cty.lower()
        rows.append(dict(param_id=f"rc.vago.{cl}.{ind.lower()}", unit="ratio", note=f"VA/GO of {ind} ({r.industry_name}), {table} "
                         f"{r.year}; the value_added step of the dollar model", source="direct", method="transformation",
                         function=M + "adopt_claim", evidence_ids=vid, args="{}",
                         reason=f"New row. The industry's value-added-to-gross-output ratio from {table}, {r.year} (plan method."
                                f"value_added: the same table and year as the industry split; {'2019 reference year' if table == 'ICIO2023' else 'the national table'}"
                                f"{'; BEA detail exists only for 2017' if table == 'BEA2017_detail' else ''}), as {vid} states it "
                                "(RT2b's verified build file va_go.csv).",
                         _map=dict(family="vago", input="", country=cty, source_block="RT2b (va_go.csv)", source_ref=vid,
                                   verdict="claim")))
        rows.append(dict(param_id=f"rc.go.{cl}.{ind.lower()}", unit=f"{r.currency}, {r.year}", note=f"gross output of {ind} "
                         f"({r.industry_name}), {table} {r.year}, current prices", source="direct", method="transformation",
                         function=M + "adopt_claim", evidence_ids=gid, args="{}",
                         reason=f"New row. Gross output of the industry, {table} {r.year}, {r.currency} at current prices, as {gid} "
                                "states it (RT2b's verified build file va_go.csv). Not yet at 2025 prices: the dollar model's deflator "
                                "step converts it.",
                         _map=dict(family="go", input="", country=cty, source_block="RT2b (va_go.csv)", source_ref=gid,
                                   verdict="claim")))
    return rows, missing


CAPG_MAIN = {"US": "US Census ACES 2017 table 7a", "JP": "Japan (MIC) 2020 fixed capital matrix, public + private"}
# token alignment (audit check 8; the lead's call E3): one spelling per good across families
CAPG_TOKEN = {"transformers": "transformer", "gensets": "genset", "cooling": "chiller", "storage_cells": "storage_cell",
              "turbines": "turbine", "tools": "tool", "switchgear": "switchgear", "hv_cable": "hv_cable"}
CAPG_CAP_B = {"grade": "B", "reason": "capital goods (the lead's call after the S3 audit): ACES measures the equipment type, not the "
                                      "good, and Japan's matrix is one year's allocation; B at most"}


def capg_rows(lead: Lead, claims: dict):
    path = RD / "RT2b" / "build" / "out" / "capital_goods.csv"
    K = rd(path)
    lines = raw_lines(path)
    K["line"] = lines[1:]
    rows = []
    existing = {cid: c for cid, c in claims.items() if cid.startswith("RT2b-") and c["unit"] == "share" and
                ("capital expenditure" in c["quantity"] or "fixed capital formation" in c["quantity"])}
    for r in K.itertuples():
        main = CAPG_MAIN.get(r.country) == r.basis
        if not main:
            continue
        tok = CAPG_TOKEN.get(r.cap_id, r.cap_id)
        share = float(r.share)
        cid = None
        for eid, c in existing.items():
            v = num(c["value"])
            if v is not None and math.isclose(v, share, rel_tol=1e-5) and f"({r.purchasing_sector}" in c["quantity"].replace("NAICS ", "") \
                    and (r.country == "US" or c["quantity"].split("capital good ")[-1].split(" ")[0] in r.unit):
                cid = eid
        if cid is None:
            cid = lead.add(quantity=f"Share of {r.country}'s fixed capital formation in {r.name} bought by purchasing sector "
                                    f"{r.purchasing_sector} ({r.purchasing_sector_name}), {r.year}", item=f"{r.country}, {r.cap_id}, "
                           f"sector {r.purchasing_sector}", value=r.share, unit="share", uncertainty_type="point", as_of=r.year,
                           source_title=r.basis, url=LOCAL_CAPG, date="2026-11-16",
                           page_or_figure=f"capital_goods.csv: cap_id {r.cap_id}, country {r.country}, basis '{r.basis}', sector "
                                          f"{r.purchasing_sector}; column share", quote=r.line,
                           source_type="official statistics (computed)", provenance="official", grade="A",
                           derivation=f"share = amount / the good's (or type's) total over sectors, as rt2b_mapping.py writes it; amount "
                                      f"{r.amount} ({r.unit}). {r.measured_or_assumed}.",
                           notes="S3 lead claim (harvest builder): read from RT2b's verified build file (re-run by RT2b's verifier; "
                                 "numbers identical). Basis per D292: ACES for the US, Japan's fixed-capital matrix for Japan.")
        sec = re.sub(r"[,\s-]+", "_", r.purchasing_sector.lower())          # E3: no ', ' in ids
        targets = [r.country]
        if r.country == "US" and r.cap_id in ("hv_cable", "storage_cells"):
            targets.append("JP")       # G3: Japan has no matrix row for these goods; it takes the US ACES pattern, flagged
        for t in targets:
            borrowed = t != r.country
            rows.append(dict(param_id=f"rc.capg.{tok}.{t.lower()}.{sec}", unit="share",
                             note=f"capital goods: share of {t}'s purchases of {r.name} by sector {r.purchasing_sector} "
                                  f"({r.purchasing_sector_name}); {r.measured_or_assumed}"
                             + ("; FLAG US_PATTERN: Japan has no fixed-capital-matrix row for this good, so it takes the US ACES "
                                "pattern (the lead's call G3)" if borrowed else ""),
                             source="direct", method="transformation", function=M + "adopt_claim", evidence_ids=cid,
                             args=json.dumps({"grade_cap": {"grade": "C", "reason": "a borrowed pattern: the US ACES split by "
                                              "purchasing sector stands in for Japan's (G3)"}} if borrowed else {"grade_cap": CAPG_CAP_B}),
                             reason=f"New row. Allocation of the capital good to purchasing sectors (plan method.capital_goods, D292: "
                                    f"{r.basis}). {r.measured_or_assumed}. As {cid} states it (RT2b's build file capital_goods.csv)."
                                    + (" Japan has no row for this good in its 2020 fixed-capital matrix, so Japan takes the US ACES "
                                       "pattern, flagged, grade C (the lead's call G3 after the S3 audit)." if borrowed else
                                       " Grade capped at B: ACES measures the equipment type, not the good (the lead's call)."),
                             _map=dict(family="capg", input=tok, country=t, source_block="RT2b (capital_goods.csv)",
                                       source_ref=cid, verdict="claim")))
    return rows


def tool_rows(claims: dict):
    """Toolmakers (RT7, claims only): revenue as stated, and raw-materials inventory in weeks of cost of sales (RT7's own arithmetic)."""
    rows = []
    rev = {"asml": ("RT7-008", "EUR million, 2025"), "kla": ("RT7-018", "USD million, FY to 30 Jun 2026"),
           "lam": ("RT7-027", "USD million, FY to 28 Jun 2026"), "amat": ("RT7-036", "USD million, FY to 26 Oct 2025"),
           "tel": ("RT7-043", "JPY million, FY to Mar 2026")}
    for firm, (cid, unit) in rev.items():
        rows.append(dict(param_id=f"rc.tool.{firm}.revenue", unit=unit, note=f"{firm}: total revenue (firm line of RC4)", source="direct",
                         method="transformation", function=M + "adopt_claim", evidence_ids=cid, args="{}",
                         reason=f"New row. The firm's total revenue as {cid} states it (RT7, A), for RC4's firm lines (lost output "
                                "at the firm). Native currency and fiscal period as the filing gives them.",
                         _map=dict(family="tool", input="", country="", source_block="RT7", source_ref=cid, verdict="claim (accepted)")))
    stock = {"asml": ("RT7-010", {"inv": ["RT7-010", "5298.5"], "cos": ["RT7-009", "15409.3"], "spend": ["RT7-010", "16200"],
                                  "pr": ["RT7-010", "0.72"]},
                      {"low": "round(inv / cos * 52, 1)", "central": "round(inv / cos * 52, 1)",
                       "high": "round(inv / (spend * pr) * 52, 1)"}, ["RT7-010", "RT7-009"]),
             "kla": ("RT7-019", {"inv": ["RT7-019", "1849.676"], "cos": ["RT7-019", "5255.06"]}, None, ["RT7-019"]),
             "lam": ("RT7-028", {"inv": ["RT7-028", "2551.15"], "cos": ["RT7-028", "11507.382"]}, None, ["RT7-028"]),
             "amat": ("RT7-038", {"inv": ["RT7-038", "2007"], "cos": ["RT7-038", "14560"]}, None, ["RT7-038"]),
             "tel": ("RT7-044", {"inv": ["RT7-044", "216494"], "cos": ["RT7-044", "1335652"]}, None, ["RT7-044"])}
    from pipeline.derivations.methods import formula_value
    for firm, (cid, inputs, formula, ids) in stock.items():
        formula = formula or {"low": "", "central": "round(inv / cos * 52, 1)", "high": ""}
        names = {k: float(v[1].replace(",", "")) for k, v in inputs.items()}
        vals = [formula_value(formula[k], names) if formula[k] else None for k in ("low", "central", "high")]
        rows.append(dict(param_id=f"rc.tool.{firm}.stock_weeks", unit="weeks", note=f"{firm}: raw-materials inventory in weeks of cost "
                         "of sales (all raw materials, not magnet- or rare-earth-specific)", source="direct", method="transformation",
                         function=M + "computed", evidence_ids=";".join(ids),
                         args=json.dumps({"inputs": inputs, "formula": formula, "value_low": "" if vals[0] is None else g(vals[0]),
                                          "value_central": g(vals[1]), "value_high": "" if vals[2] is None else g(vals[2])}),
                         reason=f"New row. Weeks of stock at the toolmaker = raw-materials inventory / cost of sales x 52, the "
                                f"arithmetic RT7's writer and verifier both did ({cid}; RT7 VERIFY.md table). A firm-wide stock of all "
                                "raw materials and supplies, not of the controlled inputs: an upper bound on the toolmaker's stock "
                                "of magnet parts only if those parts are held like the average material."
                                + (" ASML's high end uses product-related spend (EUR 16.2bn x 0.72) in place of cost of sales."
                                   if firm == "asml" else ""),
                         _map=dict(family="tool", input="", country="", source_block="RT7", source_ref=cid, verdict="claim (accepted)")))
    return rows


# ----------------------------------------------------------------------------------------------------------------------------
# to_main/019 policy items 1-7: PREPARED, OFF. They wait for main's answer; the lead turns each on (POLICY_019, or --policy019 for a
# test build written elsewhere with --out). With every item off the harvest is exactly the one built without this block.

POLICY_019 = {1: True, 2: True, 3: True, 4: True, 5: True, 6: True, 7: False}   # main approved 019 as amended by 020 (D294); 7 waits for RT12
CASE_CTYS = ["US", "JP", "NL", "KR", "TW"]
STOP_IDS = ["RT9-010", "RT9-019", "RT9-018", "RT9-039", "RT9-056", "RT9-057"]
REROUTE_IDS = ["RT4-035", "RT4-036", "RT4-028", "RT4-029"]
# item 1: manufactured (intermediate) inputs that the I-O tables name; capital goods stay on the capg rows
IO_INPUTS = {"discretes": "legacy_chips", "chips": "chips", "pcb": "pcb", "ccl": "ccl", "glass_fabric": "glass_fabric",
             "mlcc": "mlcc", "power_supplies": "power_supply", "optical_modules": "optics_module", "compound_wafers": "compound_wafers",
             "turbine_parts": "turbine_parts", "vacuum_pumps": "vacuum_pumps", "lasers": "lasers", "optics": "optics",
             "tool_parts": "tool_parts", "quartzware": "fused_quartz"}
# item 3: goods the country makes in volume (0.3|0.7|1) and materials with no domestic output (0.9|1|1); a cell in neither class
# is left for the lead and listed
MADE_IN_VOLUME = {"KR": {"pcb", "ccl", "mlcc", "power_supply", "storage_cell", "legacy_chips", "si_wafer", "transformer",
                         "switchgear", "hv_cable"},
                  "TW": {"pcb", "ccl", "mlcc", "power_supply", "legacy_chips", "si_wafer"},
                  "NL": {"transformer", "switchgear", "hv_cable"}}
NO_OUTPUT_MATERIALS = {"ree_metal", "ree_compound", "yttrium", "gallium", "germanium", "indium", "antimony", "tungsten",
                       "graphite_natural", "graphite_synthetic", "fluorspar", "tantalum", "ceria"}
ON_PCB_ROWS = {"ccl": "printed circuit boards", "glass_fabric": "copper-clad laminate, whose only use is printed circuit boards"}
# ---- after the S3 audit (docs/hillclimb/rederive/S3/audit/AUDIT.md; DECISIONS "S3 audit fixes") --------------------------------
# E5: rows whose I-O row is not the input's (the auditor's 612): replaced by definitional mappings to the users the case text names
E5_SKIP = {("quartzware", c) for c in ("US", "JP", "NL", "KR", "TW")} | {("compound_wafers", c) for c in ("US", "JP", "NL", "KR", "TW")} \
    | {("optical_modules", "US"), ("lasers", "US"), ("vacuum_pumps", "US")} | {("tool_parts", c) for c in ("US", "NL", "KR", "TW")}
# the user industries: the semiconductor rows and the semiconductor-machinery rows (per table)
SEMI = {"US": ["334413"], "JP": ["321101", "321102"], "ICIO": ["C26"]}
SEMIMACH = {"US": ["333242"], "JP": ["301701"], "ICIO": ["C28"]}
DEF_USERS = {   # input -> (target, cases, evidence ids that inform the mapping, why)
    "compound_wafers": (SEMI, None, ["HW-051", "RT5-015"], "compound-semiconductor substrates (InP, GaAs) are processed by "
                        "chip and laser makers"),
    "fused_quartz": (SEMI, None, [], "fused-quartz ware in the case is the fabs' quartz (TAI fab inputs)"),
    "tool_parts": (SEMIMACH, {"US", "NL", "KR", "TW"}, ["RT7-053", "RT7-054", "RT7-055", "RT7-056"], "TAI (c) names them as the "
                   "toolmakers' inputs"),
    "lasers": (SEMIMACH, {"US"}, ["RT7-053", "RT7-050"], "TAI (c) names lasers among the toolmakers' inputs"),
    "vacuum_pumps": (SEMIMACH, {"US"}, ["RT7-055"], "TAI (c) names vacuum pumps among the toolmakers' inputs"),
    # G2: fab materials without a split go to the semiconductor rows
    "ceria": (SEMI, None, [], "cerium-oxide slurry for chip polishing (TAI fab inputs)"),
    "phosphoric_acid": (SEMI, None, [], "electronic-grade phosphoric acid for etching (TAI fab inputs)"),
    "si_wafer": (SEMI, None, [], "silicon wafers are the fabs' input"),
    "tantalum": (SEMI, None, [], "tantalum sputtering targets for chip interconnects (TAI fab inputs)"),
    "wf6": (SEMI, None, ["RT3-017"], "tungsten hexafluoride for chip deposition (TAI fab inputs)"),
}
# G2: grade-D judgement splits (the harvest builder's values; the lead's call names the inputs, not the values)
JUDGE_SPLITS = {
    "optics_module": {"US": [("518200", "0.4", "0.6", "0.8", "data processing and hosting (data centres)"),
                             ("telecom", "0.2", "0.4", "0.6", "telecommunications (BEA 517110, 517210, 517A00 together)")]},
    "graphite_synthetic": {"US": [("335911", "0.3", "0.5", "0.7", "storage batteries (anodes)"),
                                  ("331110", "0.3", "0.5", "0.7", "iron and steel (electric-arc-furnace electrodes)")],
                           "JP": [("339903", "0.3", "0.5", "0.7", "batteries (anodes)"),
                                  ("261104", "0.3", "0.5", "0.7", "crude steel, electric furnaces (electrodes)")],
                           "ICIO": [("C27", "0.3", "0.5", "0.7", "electrical equipment (batteries)"),
                                    ("C24", "0.3", "0.5", "0.7", "basic metals (electrodes)")]},
    "memory": {"US": [("334111", "0.4", "0.6", "0.8", "electronic computers (servers)"),
                      ("334220", "0.2", "0.4", "0.6", "broadcast and wireless communications equipment (phones)")],
               "JP": [("342102", "0.4", "0.6", "0.8", "electronic computers"),
                      ("341102", "0.2", "0.4", "0.6", "mobile phones")],
               "ICIO": [("C26", "1", "1", "1", "computer, electronic and optical products (servers and phones are both in C26)")]},
}
BACKEND_JUDGE = True      # back-end: the semiconductor rows (chip firms buy assembly and test), a grade-D judgement split
# G5: D293's named industries for Japan (case_named_industries.csv gives the MIC rule in words; these are the MIC 2020 rows)
NAMED_JP = {"593101": "data processing (情報サービス)", "329909": "optical modules, capacitors, power supplies (その他の電子部品, "
            "3299-099 per RT2b's verifier)", "311501": "optical instruments", "329902": "printed circuit boards (電子回路)",
            "251102": "glass fibre fabric", "331102": "transformers", "331103": "switchgear", "272101": "power cable",
            "331101": "generators (回転電気機械)", "291102": "turbines", "291401": "cooling (冷凍機・温湿調整装置)",
            "339903": "storage batteries", "321101": "semiconductor devices", "321102": "integrated circuits",
            "301701": "semiconductor manufacturing equipment"}
DEF_INDUSTRIES = [("US", "BEA2017_detail", x) for x in ("334413", "333242", "518200", "517110", "517210", "517A00", "335911",
                                                       "331110", "334111", "334220")] + \
                 [("JP", "JP2020_basic", x) for x in ("321101", "321102", "301701", "339903", "261104", "342102", "341102")] + \
                 [(c, "ICIO2023", x) for c in ("NL", "KR", "TW") for x in ("C26", "C28", "C27", "C24")] + \
                 [("JP", "JP2020_basic", x) for x in NAMED_JP]
# G1: inputs with a split and nothing else; copy the model's west.* row where it measures the same quantity
G1_INPUTS = ["chips", "compound_wafers", "glass_fabric", "lasers", "optics", "optics_module", "tool_parts", "turbine_parts",
             "vacuum_pumps"]
G1_PAIRS = [   # (rc id pattern, west row, why the quantity is the same)
    ("rc.share.optics_module.{c}", "west.optics_module.china_share", "the share of the West's datacom optical modules made in "
     "Chinese-owned plants: China's share of the module supply the West's users buy"),
    ("rc.reroute.optics_module.{c}", "west.optics_module.reroute", "the share of a cut that still arrives (modules from Chinese-"
     "owned plants in Thailand): the same rerouting quantity"),
    ("rc.share.turbine_parts.{c}", "west.gtpart.china_share", "China's share of gas-turbine hot-section parts: the same input"),
    ("rc.reroute.compound_wafers.{c}", "west.inp.reroute", "the share of a cut of InP substrates that still arrives through third "
     "countries: compound wafers here are InP and GaAs substrates"),
    ("rc.reroute.turbine_parts.{c}", "west.gtpart.reroute", "the share of a cut of gas-turbine hot-section parts that still "
     "arrives through third countries: the same rerouting quantity (the lead's call after the delta audit)"),
]
# G4: China's share of world supply where an evidence row gives it
G4_EVIDENCE = {"gallium": ("HW-038", "adopt_claim", "China's share of world primary low-purity gallium production"),
               "yttrium": ("PW-YTT-006", "adopt_claim", "China's control share of global yttrium output"),
               "indium": ("HW-039", "adopt_claim", "China's share of world refined indium"),
               "antimony": ("B10-102", "adopt_range", "China's share of global antimony supply (sourcing table)"),
               "compound_wafers": ("HW-051", "adopt_claim", "the China-made share of InP substrates reaching the West")}
# delta audit (DECISIONS_pending "S3 delta-audit fixes"): manufactured goods without evidence take 0|0.2|0.6 (D); glass fabric
# 0|0.05|0.3 (Nittobo's T-glass, P2b-B17/B18); chips copy the measured legacy-chip import shares; materials keep 0.3|0.6|0.9
MANUF_DEFAULT = {"glass_fabric": (("0", "0.05", "0.3"), ["P2b-B17", "P2b-B18"], "glass fabric: a Japanese chokepoint (Nittobo's "
                                  "T-glass, P2b-B17, P2b-B18), so China's share of supply is small"),
                 "lasers": None, "optics": None, "tool_parts": None, "vacuum_pumps": None}
ITEM3_EXTRA_VOLUME = {"JP": {"si_wafer", "ccl", "fused_quartz", "genset", "legacy_chips", "magnet"},
                      "US": {"genset", "switchgear", "hv_cable", "legacy_chips"}}
ITEM3_MADE_MATERIALS = {(m, c) for m in ("graphite_synthetic", "indium", "tantalum") for c in ("JP", "US")}
HEAVY = ["re_dy", "re_tb", "re_gd", "re_lu", "re_ho", "re_er", "re_tm", "re_yb"]
LIGHT_MEDIUM = ["re_sm", "re_eu", "re_sc"]


def thailand_claim(lead: "Lead") -> str:
    """S3L claim: Thailand's share of US imports of antimony oxides (HTS 2825.80.0000), truce window Dec 2025-Sep 2026, by weight
    and by value, from RT3b's Census pull (the same files and rows RT3b-092..094 read)."""
    if getattr(lead, "_tha", None):
        return lead._tha
    rows = []
    for y in (2025, 2026):
        d = json.loads((RD / "RT3b" / "data" / "census" / f"imports_hs10_282580_{y}.json").read_text())
        rows += [dict(zip(d[0][:11], x[:11])) for x in d[1:]]
    D = pd.DataFrame(rows)
    D = D[(D.time >= "2025-12") & (D.time <= "2026-09") & (D.UNIT_QY1 == "KG")]
    tot = D[D.CTY_NAME == "TOTAL FOR ALL COUNTRIES"]
    tha = D[D.CTY_NAME == "THAILAND"]
    tw, tv = tot.GEN_QY1_MO.astype(float).sum(), tot.GEN_VAL_MO.astype(float).sum()
    hw, hv = tha.GEN_QY1_MO.astype(float).sum(), tha.GEN_VAL_MO.astype(float).sum()
    sw, sv = round(hw / tw, 3), round(hv / tv, 3)
    lead._tha = lead.add(
        quantity="antimony oxides: Thailand share of US general imports of HTS 2825.80.0000, 2025-12..2026-09 (truce window), by weight",
        item="antimony oxides, US imports, Thailand", value=f"{sw:g}", unit="share", uncertainty_type="point",
        as_of="2025-12..2026-09",
        source_title="US Census Bureau, International Trade API (timeseries/intltrade/imports/hs), general imports by HTS10 and country, "
                     "monthly; pulled 2026-11-16 by RT3b (files in docs/hillclimb/rederive/RT3b/data/census/: "
                     "imports_hs10_282580_2025.json;imports_hs10_282580_2026.json)",
        date="2026-11-16",
        page_or_figure="HTS10 2825800000 ('ANTIMONY OXIDES'); rows CTY_NAME 'TOTAL FOR ALL COUNTRIES' and 'THAILAND'; months 2025-12 "
                       f"to 2026-09 ({tot.time.nunique()} months with a total row) summed; GEN_QY1_MO (UNIT_QY1 KG) and GEN_VAL_MO",
        source_type="official trade statistics (US Census Bureau)", provenance="official", grade="A",
        derivation=f"Thailand {hw:,.0f} kg / all countries {tw:,.0f} kg = {hw / tw:.4f} (by weight); by value USD {hv:,.0f} / "
                   f"{tv:,.0f} = {hv / tv:.4f} ({sv:g}). Computed by the S3 harvest builder (build_harvest.py, thailand_claim) "
                   "from the same Census files RT3b-092..094 read.",
        depends_on="RT3b-094",
        notes="S3 lead claim (main's reply 020: Thailand's share of US antimony oxide becomes a claim before the antimony rerouting row "
              "uses it; RT3b's verifier reported 29% of the weight at 8% of the value). Definition fit: a share of US imports by "
              "country of origin; how much of Thailand's oxide is made from Chinese antimony is not in customs.")
    return lead._tha


def io_keep() -> pd.DataFrame:
    """D294 (main's reply 020): for each manufactured input and country, the industries within the first 95% of the input's own I-O
    row's direct use (RT2b mapping.csv direct_share, all origins, the D290 default table: BEA detail, MIC, or the ICIO row split by
    the US pattern), plus D293's case-named industries."""
    path = RD / "RT2b" / "build" / "out" / "mapping.csv"
    Mp = rd(path)
    Mp["line"] = raw_lines(path)[1:]
    Mp = Mp[Mp.input_id.isin([x for x in IO_INPUTS if x not in ON_PCB_ROWS])]
    # the D290 default table and year per input and country (for NL/KR/TW D290 marked the Chinese-origin rows), read on the
    # all-origin rows (the S3 rule from RT2b's verification: rationing uses all-origin rows)
    dflt = {(r.input_id, r.country): (r.table, r.year) for r in Mp[Mp.d290_default == "1"].itertuples()}
    Mp = Mp[(Mp.origin == "ALL") & [dflt.get((a, b)) == (t, y) for a, b, t, y in zip(Mp.input_id, Mp.country, Mp.table, Mp.year)]].copy()
    Mp["cs"] = Mp.direct_share.astype(float)
    named = rd(OUT / "case_named_industries.csv")
    named_us = {c for x in named.us_bea_detail for c in x.split(";") if c}
    named_icio = {c for x in named.icio for c in x.split(";") if c}
    out = []
    for (i, c), g_ in Mp.groupby(["input_id", "country"]):
        if (i, c) in E5_SKIP or (i, c) == ("optical_modules", "JP"):
            continue           # E5: definitional mappings instead; E1: Japan's optical modules take the MIC 3299-099 (MLCC) split
        codes = named_us if c == "US" else (set(NAMED_JP) if c == "JP" else named_icio)        # G5: Japan's named MIC rows
        g_ = g_.sort_values("cs", ascending=False)
        cum = (g_.cs.cumsum() / g_.cs.sum()).shift(fill_value=0)
        out.append(g_[(cum < 0.95) | g_.industry.isin(codes)])
    return pd.concat(out)


SHARED_CAP = {"grade": "C", "reason": "a shared I-O row (SHARED_ROW): the table's row holds other goods, so its users stand in for "
                                      "the input's (the lead's call E4 after the S3 audit); grade B would describe the table, not the input"}
GO_CLAIM: dict = {}          # (country, industry) -> the S3L or RT2b claim id of the industry's gross output (filled by vago_rows)


def audit_ids(tag: str) -> set:
    R = rd(OUT / "audit" / "row_verdicts.csv")
    return set(R.param_id[R.notes.str.contains(f"error {tag}")])


def audit_rows(tag: str) -> list[dict]:
    R = rd(OUT / "audit" / "row_verdicts.csv")
    return R[R.notes.str.contains(f"error {tag}")].to_dict("records")


def lead_value(lead, cid: str) -> str:
    return next(r["value"] for r in lead.rows if r["claim_id"] == cid)


def _src(source: str) -> dict:
    from pipeline.derivations.register_new import source_derivation
    return source_derivation(source)


def evidence_fields(eid: str) -> dict:
    """An ingested evidence row's fields (legacy_fields), for a claim that is not in a block file."""
    E = rd(ROOT / "evidence" / "tables" / "evidence.csv")
    r = E[E.evidence_id == eid]
    return json.loads(r.legacy_fields.iloc[0]) if len(r) else {}


def policy_019(on: dict, H_rows: list[dict], idmap: list[dict], inputs: list[str], lead: "Lead", claims: dict):
    """The rows of the switched-on items, as (rows, listed) where listed are cells an item could not fill."""
    rows, listed = [], []
    have = {m["param_id"] for m in idmap}

    def add(pid, unit, note, fn, ids, args, reason, fam, inp="", cty="", item=0):
        if pid in have:
            return
        have.add(pid)
        rows.append(dict(param_id=pid, unit=unit, note=note, source="direct", method={"judgement": "judgement",
                         "scenario_definition": "scenario definition", "adopt_claim": "transformation", "computed":
                         "transformation", "covers_evidence": "bounding", "range_of_values": "bounding",
                         "adopt_range": "transformation", "widened_range": "bounding"}[fn], function=M + fn,
                         evidence_ids=";".join(ids), args=json.dumps(args, ensure_ascii=False), reason=reason,
                         _map=dict(family=fam, input=inp, country=cty, source_block=f"lead policy (to_main 019 item {item})",
                                   source_ref="policy", verdict="direct")))

    def j(lo, c, hi):
        return {"value_low": lo, "value_central": c, "value_high": hi}

    if on.get(1):          # D294: manufactured inputs take their own I-O row's direct-use split (RT2b mapping.csv, all origins)
        K = io_keep()
        share_rows = K.groupby(["country", "table", "rows"]).input_id.nunique()
        e4 = audit_ids("E4")
        for (i, c), keep in K.groupby(["input_id", "country"]):
            for r in keep.itertuples():
                shared = share_rows.get((c, r.table, r.rows), 1) > 1 or r.table.endswith("_split_US") or \
                    (r.table == "BEA2017_detail" and i in ("quartzware", "lasers", "turbine_parts", "vacuum_pumps")) or \
                    f"rc.enduse.{IO_INPUTS[i]}.{c.lower()}.io_{r.industry.lower()}" in e4      # E4: the auditor's 152 rows
                cid = lead.add(quantity=f"Share of the direct (intermediate) use of {i}'s I-O row(s) that goes to industry "
                               f"{r.industry}, {r.table} {r.year} (all origins)", item=f"{c}, {i}, industry {r.industry} ({r.industry_name})",
                               value=r.direct_share, unit="share", uncertainty_type="point", as_of=r.year,
                               source_title=TABLE_TITLE.get(r.table.split("_split")[0].replace("_row", ""), r.table),
                               url="local:docs/hillclimb/rederive/RT2b/build/out/mapping.csv", date="2026-11-16",
                               page_or_figure=f"mapping.csv: input {i}, country {c}, table {r.table}, origin ALL, industry "
                                              f"{r.industry}; column direct_share", quote=r.line,
                               source_type="official statistics (computed)", provenance="official", grade="B",
                               derivation="direct_share = the industry's direct (intermediate) use of the input's I-O row(s) / "
                                          "the row's total intermediate use, as rt2b_mapping.py writes it (rows "
                                          f"{r.rows}); BEA detail, MIC, or the ICIO row split by the US detailed pattern (flagged "
                                          "US_PATTERN). RT2b's verifier: usable for the electronics and equipment inputs where the "
                                          "table names the input.",
                               notes="S3 lead claim, to_main 019 item 1 (D294, prepared): the I-O split as the end-use split of a "
                                     "manufactured input. Flags: " + r.flags)
                inp = IO_INPUTS[i]
                add(f"rc.enduse.{inp}.{c.lower()}.io_{r.industry.lower()}", "share",
                    f"end-use share from the I-O row's direct use (D294, flagged 'I-O split'"
                    + ("; ICIO row split by the US pattern" if "US_PATTERN" in r.flags else "")
                    + (f"; SHARED_ROW: I-O row(s) {r.rows} also hold other goods" if shared else "") + f"); {r.flags}",
                    "adopt_claim", [cid], ({"grade_cap": SHARED_CAP} if shared else {}),
                    f"New row; D294 (main's reply 020; to_main 019 item 1 as amended by 020): {i}'s split across using industries "
                    f"is the direct use of its I-O row(s) {r.rows} in {r.table} {r.year} (RT2b mapping.csv, verified): industry "
                    f"{r.industry} ({r.industry_name}) takes {r.direct_share} of the row's intermediate use (all origins), within "
                    "the first 95% of direct use or named by the case text (D293)."
                    + (" FLAG, shared row: the row also holds other goods; per DECISIONS (the lead's call on shared-row inputs) "
                       "its users are taken as the input's users (checked by the S3 auditor), and every SHARED_ROW row is capped at "
                       "grade C (the lead's call E4 after the audit)." if shared else "")
                    + " The downstream spread and the supplier chain are the plan's separate steps. As the cited lead claim "
                    "states it.", "enduse", inp, c, 1)
                if i == "mlcc" and c == "JP":     # E1: Japan's optical modules take MIC row 3299-099's split (as MLCC), flagged
                    add(f"rc.enduse.optics_module.jp.io_{r.industry.lower()}", "share",
                        f"end-use share from MIC row 3299-099's direct use (the MLCC row; SHARED_ROW: I-O row(s) {r.rows} also "
                        "hold other goods); E1", "adopt_claim", [cid], {"grade_cap": SHARED_CAP},
                        "New row; the lead's call E1 after the S3 audit: Japan's optical modules go to MIC row 3299-099 (S3 rule "
                        "from RT2b's verification: MIC's definition sends wired-telecom parts there, not 3411-011), the row MLCC "
                        f"reads, so the split is that row's direct use in {r.table} {r.year}: industry {r.industry} "
                        f"({r.industry_name}) takes {r.direct_share}, as the cited lead claim states it. FLAG, shared row: the row "
                        "also holds other electronic components; grade C.", "enduse", "optics_module", c, 1)
                if i == "pcb":          # CCL and glass fabric: assigned to the PCB rows (definitional mapping; DECISIONS)
                    for oi, use in ON_PCB_ROWS.items():
                        add(f"rc.enduse.{oi}.{c.lower()}.io_{r.industry.lower()}", "share",
                            f"end-use share: DEFINITIONAL MAPPING to the PCB rows ({use}); grade C; flagged", "adopt_claim",
                            [cid], {"grade_cap": {"grade": "C", "reason": f"a definitional mapping: {oi}'s split is taken to be "
                                                  "the printed-circuit-board row's, since its only use is " + use}},
                            f"New row; DECISIONS (the lead's call on shared-row inputs, before registration): {oi}'s own I-O row "
                            "is not its own (CCL sits in BEA 332999, a catch-all; glass fabric in two textile rows), and its only "
                            f"use is {use}, so it is assigned to the PCB rows (BEA 33441A, ICIO C26, the MIC row naming printed "
                            f"circuit boards) as a definitional mapping, grade C, flagged: industry {r.industry} "
                            f"({r.industry_name}) takes {r.direct_share} of the PCB row's direct use in {r.table} {r.year}, as "
                            "the cited lead claim states it.", "enduse", oi, c, 1)
        # E5 and G2: definitional mappings to the users the case text names (grade C), and grade-D judgement splits
        def table_of(c):
            return "US" if c == "US" else ("JP" if c == "JP" else "ICIO")

        def ids_for(inp, extra):
            out = list(extra)
            for h in H_rows:
                if h["param_id"].startswith(f"rc.import_share.{inp}.") and len(out) < 4:
                    d = h if h.get("source") == "direct" else _src(h["source"])
                    out += [x for x in d["evidence_ids"].split(";") if x][:1]
            return list(dict.fromkeys(out))

        def split_rows(inp, c, targets, cap, why, ids, kind, item):
            """One row per target industry: share 1 (one target), or the targets' gross-output shares (several MIC rows)."""
            tb = table_of(c)
            if len(targets) == 1:
                t = targets[0]
                args = {"value_low": "1", "value_central": "1", "value_high": "1"}
                if cap:
                    args["grade_cap"] = cap
                add(f"rc.enduse.{inp}.{c.lower()}.io_{t.lower()}", "share", f"end-use share: {kind} to industry {t}; {why}"
                    + (". Grade D. Own tornado entry." if kind == "JUDGEMENT SPLIT" else ""),
                    "judgement", ids, args, f"New row; {kind_reason[kind]} {inp}'s users are taken to be industry {t} "
                    f"({why}): share 1. " + ("Grade C (definitional mapping), flagged." if kind == "DEFINITIONAL MAPPING" else
                                               "Grade D, own tornado entry."), "enduse", inp, c, item)
                return
            gids = {t: GO_CLAIM.get((c, t)) for t in targets}
            vals = {t: float(lead_value(lead, gids[t])) for t in targets}
            tot = sum(vals.values())
            names = {f"g{k}": [gids[t], lead_value(lead, gids[t])] for k, t in enumerate(targets)}
            for k, t in enumerate(targets):
                v = round(vals[t] / tot, 6)
                args = {"inputs": names, "formula": {"low": "", "central": f"round(g{k} / ({' + '.join(names)}), 6)", "high": ""},
                        "value_low": "", "value_central": f"{v:g}", "value_high": ""}
                if cap:
                    args["grade_cap"] = cap
                add(f"rc.enduse.{inp}.{c.lower()}.io_{t.lower()}", "share", f"end-use share: {kind} to MIC row {t}, weighted "
                    f"by gross output; {why}", "computed", list(gids.values()) + ids, args,
                    f"New row; {kind_reason[kind]} {inp}'s users are taken to be the MIC rows {', '.join(targets)} ({why}), "
                    f"split by their 2020 gross output: row {t} takes {v:g}. "
                    + ("Grade C (definitional mapping), flagged." if kind == "DEFINITIONAL MAPPING" else
                       "Grade D (a judgement), own tornado entry."), "enduse", inp, c, item)

        kind_reason = {"DEFINITIONAL MAPPING": "the lead's call after the S3 audit (E5 / G2; DECISIONS 'S3 audit fixes'): the input's "
                       "own I-O row is not its own, or it has no split, so as for CCL it gets its real users as a definitional "
                       "mapping:",
                       "JUDGEMENT SPLIT": "the lead's call after the S3 audit (G2): no split exists for this input, so it takes a "
                       "grade-D judgement split (the harvest builder's values):"}
        cap_c = {"grade": "C", "reason": "a definitional mapping (the lead's call E5 / G2): the input's users are taken from the case "
                                         "text, not measured"}
        cap_d = {"grade": "D", "reason": "a grade-D judgement split (the lead's call G2): no record splits this input's use"}
        for inp, (target, ctys, extra, why) in DEF_USERS.items():
            for c in CASE_CTYS:
                if ctys is not None and c not in ctys:
                    continue
                split_rows(inp, c, target[table_of(c)], cap_c, why, ids_for(inp, extra), "DEFINITIONAL MAPPING", 1)
        for c in CASE_CTYS:                     # back-end: chip firms buy assembly and test (grade-D judgement)
            split_rows("backend", c, SEMI[table_of(c)], cap_d, "back-end assembly and test is bought by the chip firms", [],
                       "JUDGEMENT SPLIT", 1)
        for inp, spec in JUDGE_SPLITS.items():
            for c in CASE_CTYS:
                parts = spec.get(c) or spec.get(table_of(c))
                if not parts:
                    continue
                for ind, lo, ce, hi, lab in parts:
                    if ind == "telecom":       # D-E1: split over BEA 517110, 517210, 517A00 by their gross output (rc.go rows)
                        tel = ["517110", "517210", "517A00"]
                        gid = {t: GO_CLAIM[(c, t)] for t in tel}
                        names = {f"g{k}": [gid[t], lead_value(lead, gid[t])] for k, t in enumerate(tel)}
                        tot = " + ".join(names)
                        for k, t in enumerate(tel):
                            f = {e: f"round({v} * g{k} / ({tot}), 6)" for e, v in (("low", lo), ("central", ce), ("high", hi))}
                            from pipeline.derivations.methods import formula_value
                            vals = {e: formula_value(f[e], {n: float(x[1]) for n, x in names.items()}) for e in f}
                            add(f"rc.enduse.{inp}.{c.lower()}.io_{t.lower()}", "share", f"end-use share: JUDGEMENT SPLIT, "
                                f"telecommunications {lo} | {ce} | {hi} split over BEA 517110, 517210, 517A00 by 2017 gross output; "
                                f"industry {t}. Grade D. Own tornado entry.", "computed", list(gid.values()),
                                {"inputs": names, "formula": f, "value_low": f"{vals['low']:g}", "value_central":
                                 f"{vals['central']:g}", "value_high": f"{vals['high']:g}",
                                 "grade_cap": {"grade": "D", "reason": "a grade-D judgement split (US optical modules, the "
                                               "lead's call E5), weighted by the three telecom rows' gross output"}},
                                f"New row; {kind_reason['JUDGEMENT SPLIT']} telecommunications take the rest of US optical "
                                f"modules, {lo} | {ce} | {hi} (the lead's call E5), split over BEA 517110, 517210 and 517A00 in "
                                "proportion to their 2017 gross output (the cited rc.go claims; the lead's call after the delta "
                                f"audit, D-E1): industry {t} takes {vals['central']:g}. Grade D, own tornado entry.",
                                "enduse", inp, c, 1)
                        continue
                    add(f"rc.enduse.{inp}.{c.lower()}.io_{ind.lower()}", "share", f"end-use share: JUDGEMENT SPLIT, {lab}. Grade D. "
                        "Own tornado entry.", "judgement", [], {"value_low": lo, "value_central": ce, "value_high": hi},
                        f"New row; {kind_reason['JUDGEMENT SPLIT']} {lab}: {lo} | {ce} | {hi}"
                        + (" (US optical modules: the lead's call E5 sets data centres 0.4 | 0.6 | 0.8 and telecommunications the "
                           "rest)" if inp == "optics_module" else "")
                        + ". The shares of a split are renormalised to 1 by the dollar step (to_main 014). Grade D, own tornado "
                        "entry.", "enduse", inp, c, 1)
    # G1: inputs with a split and nothing else copy the model's west.* row where it measures the same quantity
    if on.get(1):
        D_ = rd(ROOT / "evidence" / "tables" / "derivations.csv").set_index("param_id")
        for pat, west, why in G1_PAIRS:
            w = D_.loc[west]
            for c in ([None] if "{c}" not in pat else CASE_CTYS):
                pid = pat.format(c=(c or "").lower())
                fam = pid.split(".")[1]
                rows_args = json.loads(w.args or "{}")
                add(pid, "ratio" if fam == "k" else "share", f"G1: copies the derivation of {west} (same quantity). Flagged: a West "
                    "row stands in for the country.", w.function.split(":")[1], [x for x in w.evidence_ids.split(";") if x],
                    rows_args, f"New row; the lead's call G1 after the S3 audit: this input has an industry split and no {fam} row, "
                    f"so it takes the model's {west}, which measures the same quantity ({why}). The row carries {west}'s "
                    "derivation verbatim (method, function, evidence ids and args) rather than copy_parameter, because "
                    "register_new evaluates derivations without the derived parameters (copy_parameter would fail there); the "
                    f"values are {west}'s. Flagged: a West-wide row stands in for each country.", fam,
                    pid.split(".")[2], c or "", "G1")
    # G4 (and G1's shares): China's share for case cells with neither a share nor an import share
    if on.get(1):
        have_share = {(m["input"], m["country"]) for m in idmap if m["family"] in ("share", "import_share")} | \
                     {(r["_map"]["input"], r["_map"]["country"]) for r in rows if r["_map"]["family"] == "share"}
        for inp in inputs:
            if inp in ("memory", "backend", "ree_metal", "ree_compound") or inp.startswith("re_"):
                continue
            for c in CASE_CTYS:
                if (inp, c) in have_share:
                    continue
                if inp == "chips":
                    src = next((h for h in H_rows if h["param_id"] == f"rc.import_share.legacy_chips.{c.lower()}"), None)
                    if src is not None:
                        d = src if src.get("source") == "direct" else _src(src["source"])
                        a = json.loads(d["args"] or "{}")
                        a["grade_cap"] = {"grade": "D", "reason": "a proxy: the measured import share of legacy chips "
                                                                  "(discretes) stands in for chips (the lead's call)"}
                        add(f"rc.import_share.chips.{c.lower()}", "share", "China's share of the country's chip imports, from "
                            "the measured legacy-chip import share (rc.import_share.legacy_chips; a proxy). Grade D. Own tornado "
                            "entry.", d["function"].split(":")[1], [x for x in d["evidence_ids"].split(";") if x], a,
                            f"New row; the lead's call after the delta audit (D-D1): chips take the measured legacy-chip import "
                            f"share, rc.import_share.legacy_chips.{c.lower()}, whose verified derivation this row carries verbatim "
                            "(evidence ids and args), capped at grade D as a proxy; own tornado entry. Its supply factor comes "
                            "from item 3's classes.", "import_share", inp, c, "G4")
                        continue
                if inp in MANUF_DEFAULT:
                    v, ids_, lab = MANUF_DEFAULT[inp] or (("0", "0.2", "0.6"), [], "a manufactured good with no evidence row")
                    add(f"rc.share.{inp}.{c.lower()}", "share", f"China's share of supply, grade-D default for manufactured goods "
                        f"({v[0]} | {v[1]} | {v[2]}). Grade D. Own tornado entry.", "judgement", ids_, j(*v),
                        f"New row; the lead's call after the delta audit (D-D1): {lab}; no customs line and no world-share row "
                        f"gives China's share of supply, so it takes {v[0]} | {v[1]} | {v[2]} (the 0.3 floor of the materials "
                        "default had no support for manufactured goods). Grade D, own tornado entry.", "share", inp, c, "G4")
                    continue
                if inp in G4_EVIDENCE:
                    eid, fn, lab = G4_EVIDENCE[inp]
                    ev = claims.get(eid) or evidence_fields(eid)
                    pt = (ev.get("value") or "").strip()
                    if fn == "adopt_claim" and pt and not (ev.get("low") or "").strip() and not (ev.get("high") or "").strip():
                        x = float(pt)          # D-D3: a point value takes value-0.1 .. min(1, value+0.05), capped C
                        f = {"low": "round(v - 0.1, 6)", "central": "v", "high": "min(1, round(v + 0.05, 6))"}
                        from pipeline.derivations.methods import formula_value
                        vals = {e: formula_value(f[e], {"v": x}) for e in f}
                        add(f"rc.share.{inp}.{c.lower()}", "share", f"China's share of supply from China's share of world supply "
                            f"({lab}, {eid}), a judgement range around the point value. FLAG: WORLD_SHARE. Grade C at most. Own "
                            "tornado entry.", "computed", [eid],
                            {"inputs": {"v": [eid, pt]}, "formula": f, "value_low": f"{vals['low']:g}",
                             "value_central": f"{vals['central']:g}", "value_high": f"{vals['high']:g}",
                             "grade_cap": {"grade": "C", "reason": "China's share of world supply stands in for its share of this "
                                                                   "country's supply, with a judgement range (the lead's calls G4 and D-D3)"}},
                            f"New row; the lead's call G4 after the S3 audit, with the delta-audit call D-D3: China's share of world "
                            f"supply, {eid} ({lab}) = {pt}, stands in for China's share of this country's supply, flagged; the "
                            "point value takes the judgement range value - 0.1 to min(1, value + 0.05), capped at grade C, with "
                            "its own tornado entry.", "share", inp, c, "G4")
                        continue
                    add(f"rc.share.{inp}.{c.lower()}", "share", f"China's share of supply from China's share of world supply "
                        f"({lab}, {eid}). FLAG: WORLD_SHARE. Grade C at most.", fn, [eid],
                        {"grade_cap": {"grade": "C", "reason": "China's share of world supply stands in for its share of this "
                                                               "country's supply (the lead's call G4)"}} | ({"format": "g"} if fn == "adopt_range" else {}),
                        f"New row; the lead's call G4 after the S3 audit: no customs line measures China's share of this "
                        f"country's supply of {inp}, so it takes China's share of world supply where an evidence row gives it: "
                        f"{eid} ({lab}), flagged; grade C at most.", "share", inp, c, "G4")
                else:
                    add(f"rc.share.{inp}.{c.lower()}", "share", "China's share of supply, grade-D default (no import share, no "
                        "world-supply row). Grade D. Own tornado entry.", "judgement", [], j("0.3", "0.6", "0.9"),
                        f"New row; the lead's call G4 / G1 after the S3 audit: no customs line and no evidence row gives China's "
                        f"share of world supply of {inp}, so it takes the grade-D default 0.3 | 0.6 | 0.9 (main's reply 020), "
                        "with its own tornado entry.", "share", inp, c, "G4")
    if on.get(2):          # grade-D defaults where the record is silent: stock 3|8|26 weeks, rerouting 0|0.15|0.5
        stock_have = {(m["input"], m["country"]) for m in idmap if m["family"] == "stock"}
        rr_have = {(m["input"], m["country"]) for m in idmap if m["family"] == "reroute"}
        for inp in inputs:
            for c in CASE_CTYS:
                covered = (inp, c) in stock_have or (c == "JP" and inp in ("re_dy", "re_tb")) or \
                          (c == "TW" and (inp.startswith("re_") or inp == "yttrium"))
                if not covered:
                    add(f"rc.stock.{inp}.{c.lower()}", "weeks", "chain stock S_ic, grade-D default (no record). Own tornado "
                        "entry. Grade D.", "judgement", STOP_IDS, j("3", "8", "26"),
                        "New row; to_main 019 item 2 (prepared): no record measures this stock, so it takes the grade-D default "
                        "3 | 8 | 26 weeks of normal use, the range of the episodes: lines stopped 3 to 9 weeks after a cut (Honda "
                        "3.3, RT9-039; Ford 6.4-7.3, RT9-010; Suzuki 7.4, RT9-019; CLEPA 8.7, RT9-018), and firms holding months "
                        "of stock did not stop (Toyota, RT9-056; European tier-1s, RT9-057). Border basis (S3 rule). Grade D, "
                        "own tornado entry.", "stock", inp, c, 2)
                if (inp, c) in rr_have or (c == "JP" and inp in ("re_dy", "re_tb")):
                    continue           # E2: rc.reroute.hre.jp covers the Dy/Tb flow to Japan
                if inp == "antimony" and c == "US":
                    tha = thailand_claim(lead)
                    add("rc.reroute.antimony.us", "share", "rerouting of Chinese antimony to the US through third countries, "
                        "grade-D default. Grade D.", "judgement", ["RT3b-094", "RT3b-092", tha], j("0", "0.2", "0.5"),
                        "New row; to_main 019 item 2 (prepared): under the truce China is about 0.03 of US antimony oxide by "
                        "weight (RT3b-092, RT3b-094); RT3b's verifier found Thailand at 29% of US oxide weight in the truce "
                        "window (at 8% of the value; " + tha + ", computed from RT3b's Census pull), which may be Chinese antimony "
                        "routed through third countries, and Ann. 46's transfer clause makes such routing unlawful. Customs by "
                        "origin cannot say how much of it is Chinese: 0 | 0.2 | 0.5, grade D (D294's default for antimony).",
                        "reroute", inp, c, 2)
                elif inp == "memory":
                    add(f"rc.reroute.memory.{c.lower()}", "share", "the memory 'swap' (Korean firms sell China-made memory "
                        "in China and ship Korea-made memory abroad), in the memory rerouting clock. Grade D.", "judgement",
                        ["RT6c-027"], j("0", "0.3", "0.8"),
                        "New row; to_main 019 item 2 (prepared): China imported USD 56.9bn of Korean-made memory in 2025 "
                        "(RT6c-027), several times the value of the Korean fabs' China output, so after a ban the firms could "
                        "sell China-made output in China and ship Korea-made output abroad (RT6c's verifier: this belongs in "
                        "the rerouting clock, not the exported share). 0 | 0.3 | 0.8, grade D.", "reroute", inp, c, 2)
                else:
                    add(f"rc.reroute.{inp}.{c.lower()}", "share", "rerouting, grade-D default (no record). Own tornado entry. "
                        "Grade D.", "judgement", REROUTE_IDS, j("0", "0.15", "0.5"),
                        "New row; to_main 019 item 2 (prepared): no record measures rerouting for this cell, so it takes the "
                        "grade-D default 0 | 0.15 | 0.5, the range of the measured cases (Japan yttria 0.12, RT4-035/036; "
                        "germanium to the US about 0.13, RT4-029; gallium, RT4-028). Origin-traceable Chinese supply, border "
                        "basis (S3 rule). Grade D, own tornado entry.", "reroute", inp, c, 2)
    if on.get(3):          # imports' share of supply where no production data exist
        imp = {(m["input"], m["country"]) for m in idmap if m["family"] == "import_share"} | \
              {(r["_map"]["input"], r["_map"]["country"]) for r in rows if r["_map"]["family"] == "import_share"}
        sup = {(m["input"], m["country"]) for m in idmap if m["family"] in ("imports_supply", "share")}
        for inp, c in sorted(imp - sup):
            if (inp, c) in ITEM3_MADE_MATERIALS:
                v, why = j("0.5", "0.8", "1"), "a material the country refines or makes (the lead's call after the S3 audit, D1)"
            elif inp in MADE_IN_VOLUME.get(c, set()) or inp in ITEM3_EXTRA_VOLUME.get(c, set()) or \
                    (inp == "chips" and ("legacy_chips" in MADE_IN_VOLUME.get(c, set()) | ITEM3_EXTRA_VOLUME.get(c, set()))):
                v, why = j("0.3", "0.7", "1"), "a good the country makes in volume"
            elif inp in NO_OUTPUT_MATERIALS:
                v, why = j("0.9", "1", "1"), "a material with no domestic output of record"
            else:
                v, why = j("0.5", "0.8", "1"), "a good made at home in part (the third class, main's reply 020)"
            add(f"rc.imports_supply.{inp}.{c.lower()}", "share", ("SENSITIVITY ONLY: the headline reads rc.share.re_<element>.<cty>; "
                "a basket mostly of La and Ce (not controlled), never drawn beside the per-element rows (the lead's call E8). "
                if inp in ("ree_metal", "ree_compound") else "") + f"imports' share of supply, grade-D default ({why}). Grade D.",
                "judgement", [], v, f"New row; to_main 019 item 3 (prepared): no production figure exists for this cell, so "
                f"china_share = import share x imports' share of supply takes the default for {why}: {v['value_low']} | "
                f"{v['value_central']} | {v['value_high']}. Grade D.", "imports_supply", inp, c, 3)
        for inp in ("neon", "wf6"):           # inp dropped (delta audit D-D2): compound wafers carry InP
            for c in CASE_CTYS:
                if inp == "inp":
                    add(f"rc.share.inp.{c.lower()}", "share", "China's share of the country's InP substrate supply, from the "
                        "China-made share of InP substrates reaching the West (HW-051).", "adopt_claim", ["HW-051"], {},
                        "New row; main's reply 020 (to_main 019 item 3): InP has no import share (RT3b flags), so its share "
                        "of supply takes China's share-of-world-supply evidence where a row has it: HW-051 (C), the China-made "
                        "share of InP substrates reaching the West, 0.2 | 0.35 | 0.5, applied to every case country (no "
                        "country split in the record).", "share", inp, c, 3)
                else:
                    add(f"rc.share.{inp}.{c.lower()}", "share", "China's share of the country's supply, grade-D default (no "
                        "import share, no world-supply row). Grade D. Own tornado entry.", "judgement", [],
                        j("0.3", "0.6", "0.9"),
                        f"New row; main's reply 020 (to_main 019 item 3): {inp} has no import share (RT3b flags: the customs "
                        "lines are baskets) and no evidence row gives China's share of world supply, so the share takes the "
                        "grade-D default 0.3 | 0.6 | 0.9, with its own tornado entry.", "share", inp, c, 3)
    if on.get(4):          # per-element rare earths: China's share of world separated output
        for inp in HEAVY + LIGHT_MEDIUM:
            heavy = inp in HEAVY
            v = j("0.91", "0.99", "1") if heavy else j("0.85", "0.91", "0.99")
            for c in CASE_CTYS:
                add(f"rc.share.{inp}.{c.lower()}", "share", "China's share of supply of the element, from China's share of world "
                    "separated output (flagged; the basket import share is a sensitivity). Grade D.", "covers_evidence",
                    ["RWSR-008", "F20"], {**v, "covers": {"RWSR-008": [0.99, 0.91], "F20": [0.91]},
                                          "grade_cap": {"grade": "D", "reason": "a world separation share stands in for the "
                                                        "country's supply share of one element; customs cannot separate the elements"}},
                    f"New row; to_main 019 item 4 (prepared): customs lines cannot separate the controlled elements (RT3), so "
                    f"the element's share of supply is China's share of world separated output: "
                    + ("heavy rare earths: 99% of the West's needs met from China in 2024 (RWSR-008), 91% of all separation and "
                       "refining (F20): 0.91 | 0.99 | 1." if heavy else
                       "light and medium elements: 91% of separation and refining (F20), 99% for the heavy group (RWSR-008): "
                       "0.85 | 0.91 | 0.99.") + " Flagged; the basket import share (rc.import_share.ree_compound/ree_metal) is the "
                    "sensitivity. Grade D.", "share", inp, c, 4)
    if on.get(5):          # depth for the rest of the October 2025 package
        for ann, items in (("ann55", "superhard materials"), ("ann56", "rare-earth equipment and raw materials"),
                           ("ann57", "Ho, Er, Tm, Eu, Yb and their magnets and fibre products"), ("ann58", "graphite anode")):
            add(f"rc.depth.tcb.{ann}", "share", f"TCB: depth of the returning {ann.replace('ann', 'Ann. ')} of 2025 ({items}), "
                "at the Ann. 18 border depth of 2025 as a judgement. Own tornado entry.", "judgement", ["RT9-004", "RT1-021"],
                j("0.35", "0.495", "0.925"),
                f"New row; to_main 019 item 5 (prepared): {ann.replace('ann', 'Ann. ')} is a licensing regime suspended by the "
                "truce; when it returns it is taken to bite like Ann. 18 did in April-July 2025 at China's border (RT9-004: 0.35 | "
                "0.495 | 0.925), a judgement by analogy (no record of the regime itself in force).", "depth", ann, "", 5)
        add("rc.depth.tcb.ann61", "share", "TCB: depth of Ann. 61's 0.1% foreign-direct rule (never in force). Grade D. Own tornado "
            "entry.", "judgement", ["RT1-001", "RT1-008"], j("0", "0.3", "1"),
            "New row; to_main 019 item 5 (prepared): Ann. 61 Art. 1(1)-(2), the 0.1% rule on foreign-made goods (RT1-001), was "
            "to take effect on 1 Dec 2025 and never did (RT1-008; suspended): untested, 0 | 0.3 | 1, grade D.", "depth", "ann61", "", 5)
    if on.get(6):          # leave-one-out twins for every row derived from an episode
        twins = {"rc.stock.magnet.us": ("rb1", "stock"), "rc.stock.magnet.nl": ("rb1", "stock"),
                 "rc.stock.magnet.kr": ("rb1", "stock"), "rc.reroute.magnet.us": ("rb1", "reroute"),
                 "rc.stock.hre.jp": ("rb2", "stock"), "rc.stock.yttrium.jp": ("rb2", "stock"),
                 "rc.reroute.yttrium.jp": ("rb2", "reroute"), "rc.reroute.hre.jp": ("rb2", "reroute"),
                 "rc.reroute.gallium.us": ("rb4", "reroute"), "rc.reroute.germanium.us": ("rb4", "reroute"),
                 "rc.stock.gallium.us": ("rb4", "stock"), "rc.stock.graphite_natural.kr": ("rb5", "stock"),
                 "rc.depth.tcb.ann18": ("rb1", "depth"), "rc.depth.tcb.nexperia": ("rb3", "depth"),
                 "rc.depth.tcb.graphite_review": ("rb5", "depth")}
        fallback = {"stock": j("3", "8", "26"), "reroute": j("0", "0.15", "0.5"), "depth": j("0", "0.5", "1")}
        e6 = {r["param_id"]: r for r in audit_rows("E6")}
        for pid, r in e6.items():       # E6: the auditor's re-derivations, out of sample (the lead adopts them, grade D)
            base = pid.rsplit(".loo_", 1)[0]
            if base not in {m["param_id"] for m in idmap}:
                continue
            add(pid, "weeks" if ".stock." in pid else "share", f"leave-one-out twin of {base} (out of sample; the auditor's "
                "re-derivation, E6). Grade D.", r["function"].split(":")[1], [x for x in r["evidence_ids"].split(";") if x],
                json.loads(r["args"]), r["reason"].replace(" [S3 audit, Fable 5.2]", "") + " (Adopted by the lead after the S3 "
                "audit, E6; the S3 auditor's re-derivation.)", ".stock." in pid and "stock" or "reroute", "", "", 6)
        for c in CASE_CTYS:             # G6 / the lead's call: an RB3 twin for the legacy-chip stock default
            base = f"rc.stock.legacy_chips.{c.lower()}"
            if base in {r["param_id"] for r in rows} | {m["param_id"] for m in idmap}:
                add(f"{base}.loo_rb3", "weeks", f"leave-one-out twin of {base} for the RB3 backtest. Grade D.", "judgement",
                    ["RT9-010", "RT9-019", "RT9-018", "RT9-032"], j("6", "7.4", "26"),
                    f"New row; the lead's call after the S3 audit (G6): {base} is the stock default 3 | 8 | 26, whose low end is "
                    "Honda's RB3 stop, so the RB3 replay needs a twin re-derived without RB3: the RB1 stops (Ford 6.4 weeks, "
                    "RT9-010; Suzuki 7.4, RT9-019; CLEPA 8.7, RT9-018) give the low 6 and the central 7.4 (the middle stop); the "
                    "high 26 rests on RB2's record that Japan's chain had not run out after 7-11 months (RT9-032), not on Toyota "
                    "(RB3). No RB3 record informs it. Grade D.", "stock", "legacy_chips", c, 6)
        for pid, (ep, fam) in twins.items():
            if pid not in {m["param_id"] for m in idmap} or f"{pid}.loo_{ep}" in e6:
                continue
            add(f"{pid}.loo_{ep}", "weeks" if fam == "stock" else "share", f"leave-one-out twin of {pid} for the {ep.upper()} "
                "backtest. Grade D.", "judgement", [], fallback[fam],
                f"New row; to_main 019 item 6 (prepared; plan backtests.out_of_sample): {pid} rests on episode {ep.upper()}'s "
                f"record; re-derived without it no record measures the quantity, so the row falls back to its judgement range "
                f"{fallback[fam]['value_low']} | {fallback[fam]['value_central']} | {fallback[fam]['value_high']}"
                + (" (the grade-D default of item 2)" if fam != "depth" else " (in its own episode's replay the episode's own "
                   "depth is used, so this twin is read only where the row would be used out of its episode)") + ". Grade D.",
                fam, "", "", 6)
    if on.get(7):          # prices: GO and VA restated to 2025 USD
        raise SystemExit("to_main 019 item 7 cannot be built from the record: no GDP deflator or exchange-rate claim exists in "
                         "evidence.csv or the block files; the lead must capture BEA, OECD, BoJ/BoK/CBS/DGBAS series first.")
    return rows, listed


def rt6c_lead_claims(lead: Lead):
    out = {}
    out["skhynix_wafers"] = lead.add(
        quantity="SK hynix Inc. buys semi-finished wafers (Wafer반제품) from its Wuxi subsidiary SK hynix Semiconductor (China) Ltd. "
                 "and processes them further after purchase before sale", item="SK hynix, Wuxi fab output", unit="qualitative",
        uncertainty_type="qualitative", as_of="2025", source_title="SK하이닉스 사업보고서 (2025.12), DART 20260317000635",
        url="https://dart.fss.or.kr/pdf/download/pdf.do?rcp_no=20260317000635&dcm_no=11132576", date="2026-03-17",
        page_or_figure="separate financial statements, provisions note (충당부채), p. 234",
        quote="회사는 회사의 종속 기업인 SK hynix Semiconductor (China) Ltd.로부터 Wafer반제품을 구 매하고 있으며, 당 기말 현재 동 종속 "
              "기업이 생산중인 재 공품에 대해서 구매 후 추가 가공하여 판매할 경우",
        quote_en="The Company purchases semi-finished wafers from its subsidiary SK hynix Semiconductor (China) Ltd., and, for "
                 "work in process the subsidiary is producing at the period end, where it is purchased, processed further and sold",
        source_type="annual report (DART)", provenance="official", grade="A",
        corpus_sha256="f1fb4c65006e3be6a259938c658fda7c4be2ee1ad7eae1d3baa7ab3b6679e043",
        notes="S3 lead claim (RT6c's verifier, serious problem 2; DECISIONS S3 notes from RT6c (3)). Bears on rc.mem.exported_share "
              "(direction only): Wuxi's output passes to SK hynix Inc. as semi-finished wafers. It does not say where the further "
              "processing is done, which decides whether the wafers leave China. The quote is the text layer as stored (the PDF "
              "breaks words across table lines).")
    out["yicai"] = lead.add(
        quantity="Share of Samsung's NAND output made at its Xi'an plant (press: 'over 40%' of Samsung's global NAND output)",
        item="Samsung, Xi'an NAND", value="0.4", low="0.4", high="", unit="share", uncertainty_type="lower bound", as_of="2026",
        source_title="Yicai (第一财经), on Shaanxi's foreign trade", url="https://www.yicai.com/news/103104355.html", date="2026",
        page_or_figure="body text", quote="该工厂的产能占三星全球NAND闪存总产量的40%以上",
        quote_en="the plant's capacity accounts for more than 40% of Samsung's global NAND flash output",
        source_type="press", provenance="independent", grade="C", capture_id="C-4c9aff0e3225de2e",
        notes="S3 lead claim (RT6c's verifier, 'For the lead'; DECISIONS S3 notes from RT6c (3)). Unsourced press sentence; above the "
              "0.40 top of RT6b's Samsung NAND row (rc.mem.china_share.samsung.nand 0.30-0.40), which it would widen if the lead "
              "re-derives that row.")
    out["nbd"] = lead.add(
        quantity="Share of SK hynix's DRAM output made at its Wuxi fab (press, 'media reports': 30% to 40%)",
        item="SK hynix, Wuxi DRAM", value="", low="0.3", high="0.4", unit="share", uncertainty_type="range", as_of="2026",
        source_title="每日经济新闻 (NBD), 2026-07-26", url="https://www.nbd.com.cn/articles/2026-07-26/4512378.html", date="2026-07-26",
        page_or_figure="body text", quote="无锡工厂的产量占SK海力士DRAM总产量的30%至40%",
        quote_en="the Wuxi plant's output accounts for 30% to 40% of SK hynix's total DRAM output",
        source_type="press", provenance="independent", grade="C", capture_id="C-6ebb509870f62d62",
        notes="S3 lead claim (RT6c's verifier, 'For the lead'; DECISIONS S3 notes from RT6c (3)). Relays 'media reports'; the same "
              "paragraph gives 180-190 thousand 12-inch wafers a month, about 90% on 1a. Consistent with RT6b's row "
              "(rc.mem.china_share.skhynix.dram 0.30 | 0.35 | 0.40).")
    return out


# ----------------------------------------------------------------------------------------------------------------------------

HCOLS = ["param_id", "name", "context", "file", "block", "unit", "placeholder", "ledger_id", "note", "source", "method", "function",
         "evidence_ids", "args", "reason"]


# reasons rewritten by the lead's instruction (after to_main 019): RT3b's reasons clean, and the bookkeeping notes appended. Such a row
# carries the verified derivation itself (method, function, evidence ids and args exactly as register_new.source_derivation reads
# them from the block's proposal or the verifier's amendment) with the new reason, so it is written as a direct row.
APPEND = {
    "rc.stockpile.jp": "Not added to rc.stock.hre.jp (the lead, after RT4's verifier): that row's observed 2026 endurance already "
                       "contains government releases, so adding this stockpile to it would count the released stock twice.",
    "rc.stockpile.kr": "Check made (the lead): Korea's chain-stock rows, rc.stock.magnet.kr (Hyundai's inventory statement, RT4-040) "
                       "and rc.stock.graphite_natural.kr (POSCO Future M's own stock, RT4-103), are firm inventories that contain no "
                       "government release, so this row is added to them without a double count. It remains an average over "
                       "minerals, not a per-material holding.",
    "rc.stock.hre.jp": "rc.stockpile.jp is not added to this row: it already contains government releases (the lead, after RT4's "
                       "verifier).",
    "rc.stock.yttrium.jp": "HEADLINE (the lead, after RT6's verifier): Japan's 2026 yttria record cannot separate stock from "
                           "rerouting; this stock row carries the observation in the headline, and rc.reroute.yttrium.jp is a "
                           "sensitivity only, so the same observation is not credited twice.",
    "rc.reroute.yttrium.jp": "SENSITIVITY ONLY (the lead, after RT6's verifier): the same 2026 observation is carried in the headline "
                             "by rc.stock.yttrium.jp; crediting both would count it twice. This row is used only in the sensitivity "
                             "that reads the observation as rerouting instead of stock.",
}
RT3_SUPPLY_PHRASE = re.compile(r",?\s*used as China's share of that country's supply")


def rewritten(x) -> dict:
    from pipeline.derivations.register_new import source_derivation
    d = source_derivation(f"{x['block']}:{x['pid']}")
    V = rd(RD / x["block"] / "verdicts.csv")
    v = V[V.param_id.str.strip() == x["pid"]].iloc[-1]
    reason = d["reason"]
    if x["block"] == "RT3b":
        if "Base reason (RT3 / its verifier):" in reason:
            head, base = reason.split("Base reason (RT3 / its verifier):", 1)
            reason = (head.strip() + " Measurement (RT3's text, as RT3b carries it; RT3's superseded supply-share reading "
                      "dropped): " + base.strip())
        reason = RT3_SUPPLY_PHRASE.sub("", reason)
        reason = (f"New row (RT3b proposal {x['pid']}, verifier: {x['verdict']}). " + reason.strip()
                  + (f" Verifier's note (RT3b, Fable 5.2): {v.notes.strip()}" if v.notes.strip() else "")
                  + f" Claims: {d['evidence_ids'].replace(';', ', ')}.")
    else:
        reason = (f"New row ({x['block']} proposal {x['pid']}, verifier: {x['verdict']}). " + reason.strip())
    if x["param_id"] in APPEND:
        reason += " " + APPEND[x["param_id"]]
    return dict(source="direct", method=d["method"], function=d["function"], evidence_ids=d["evidence_ids"], args=d["args"],
                reason=reason)


def proposal_unit(fam, x):
    if fam == "stockpile":
        return "share of the stockpile releasable to civilians" if x["inp"] == "release" else "weeks"
    if x["param_id"] == "rc.stock.ree.tw" or fam == "stock":
        return "weeks"
    return UNIT.get(fam, "share")


def proposal_note(x):
    fam = x["fam"]
    d = {"china_share": "china_share_ic: China's share of the country's supply of the input (share row; its factor rows are not "
                        "registered)",
         "import_share": "China's share of the country's imports of the input (import factor of china_share_ic; an upper bound on it "
                         "where the country makes the input)",
         "rt6_import_share": "China's share of the country's direct imports of the HS line (RT6; chemical maker's feed at most, not "
                             "the fab's purchases; accepted only as flagged)",
         "imports_supply_share": "imports' share of the country's supply, M / (D + M - X) (supply factor of china_share_ic)",
         "stock": "chain stock S_ic in weeks of normal use, border basis (control-to-stop times read against depth on China's export "
                  "series; no separate in-transit term)",
         "stockpile": "government stockpile releasable to users",
         "reroute": "reroute_ic: origin-traceable Chinese supply that still arrives (border basis)",
         "sub": "substitution clock",
         "mem": "memory made in China (input d)", "backend": "back-end assembly and test in China"}[fam]
    extra = {"rc.reroute.magnet.us": " The central 0.3 is a judgement (RT4's verifier): no record fixes it; graded as a judgement, "
                                     "own tornado entry.",
             "rc.stock.hre.jp": " Contains government releases: rc.stockpile.jp is not added to it (RT4's verifier).",
             "rc.stockpile.jp": " Placeholder (no per-material holding published); not added to rc.stock.hre.jp, which already "
                                "contains releases.",
             "rc.stockpile.kr": " Placeholder (days averaged over minerals); additive to the Korean chain-stock rows, which contain "
                                "no government release.",
             "rc.stockpile.us": " Share of the US stockpile releasable to civilians: 0 in the headline (50 U.S.C. 98f).",
             "rc.stock.yttrium.jp": " HEADLINE row for Japan's yttria (lead): the same observation is not also credited as "
                                    "rerouting (RT6's verifier).",
             "rc.reroute.yttrium.jp": " SENSITIVITY ONLY (lead): not used in the headline, where rc.stock.yttrium.jp carries the "
                                      "same 2026 observation (RT6's verifier: not both).",
             "rc.stock.ree.tw": " TSMC's remark relayed (suppliers' stock), grade C; may be a horizon, not counted stock.",
             "rc.mem.exported_share": " Grade D judgement 0.1 | 0.5 | 1 (lead policy (5); RT6c verified). Own tornado entry. The "
                                      "memory swap goes in the rerouting clock, not here.",
             "rc.share.antimony.us": " TCB from the truce baseline: the range holds the truce-window share (S3 rule).",
             "rc.import_share.antimony.us": " Truce-window share 0.024 central (S3 rule); Thailand's 29% goes to rerouting."}
    out = d + "." + extra.get(x["param_id"], "")
    if x["inp"] in ("ree_metal", "ree_compound"):       # E8: the dollar step reads notes starting "SENSITIVITY ONLY"
        out = ("SENSITIVITY ONLY: the headline reads rc.share.re_<element>.<cty>; a basket mostly of La and Ce (not controlled), "
               "never drawn beside the per-element rows (the lead's call E8 after the S3 audit). " + out)
    if x["param_id"] == "rc.reroute.yttrium.jp":
        out = "SENSITIVITY ONLY: " + out
    return out


def grade_lists(H: pd.DataFrame, IM: pd.DataFrame, lead_rows: list, claims: dict, gd: list):
    """Every grade-D (or ungraded, 'none') row with its tornado entry, by the registry's own grade rule (pipeline.derivations.grades)
    on each row's derivation as register_new will write it: industry (end-use) shares to grade_d_shares.csv, every other row to
    grade_d_rows.csv (main's reply 020: the grade-D share of dollar variance is reported before S8)."""
    from pipeline.derivations.apply_rederive import method_label
    from pipeline.derivations.generate import load
    from pipeline.derivations.grades import grade_of
    from pipeline.derivations.methods import call
    from pipeline.derivations.register_new import source_derivation
    _, _, ctx = load()
    grades = {k: v.get("grade", "") for k, v in ctx.evidence.items()}
    for cid, c in list(claims.items()) + [(r["claim_id"], r) for r in lead_rows]:
        grades.setdefault(cid, c.get("grade", ""))
        ctx.evidence.setdefault(cid, dict(fields=dict(c), grade=c.get("grade", "")))
    fam = IM.set_index("param_id")
    known = {x["param_id"]: x for x in gd}
    shares, rows = [], []
    for h in H.to_dict("records"):
        d = h if h["source"] == "direct" else source_derivation(h["source"])
        fn = d["function"] if ":" in d["function"] else M + d["function"]
        ids = [i for i in d["evidence_ids"].split(";") if i]
        gr = grade_of(method_label(d["method"], fn), ";".join(ids), grades, h["note"], d["args"])
        if gr not in ("D", "none"):
            continue
        lo, c_, hi = call(fn, ctx, ids, d["args"])
        m = fam.loc[h["param_id"]]
        entry = f"own entry: {h['param_id']} from {lo or c_} to {hi or c_} (central {c_})"
        if m.family == "enduse":
            k = known.get(h["param_id"], {})
            shares.append(dict(param_id=h["param_id"], input=m.input, country=m.country,
                               industry=k.get("industry") or (h["param_id"].split(".io_")[-1].upper() if ".io_" in h["param_id"] else ""),
                               low=lo, central=c_, high=hi, grade=gr, reason=k.get("reason") or h["note"], tornado_entry=entry))
        else:
            rows.append(dict(param_id=h["param_id"], family=m.family, input=m.input, country=m.country, low=lo, central=c_, high=hi,
                             grade=gr, source=m.source_block, note=h["note"][:300], tornado_entry=entry))
    return (pd.DataFrame(shares, columns=["param_id", "input", "country", "industry", "low", "central", "high", "grade", "reason",
                                          "tornado_entry"]),
            pd.DataFrame(rows, columns=["param_id", "family", "input", "country", "low", "central", "high", "grade", "source", "note",
                                        "tornado_entry"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--scratch", default="")
    ap.add_argument("--policy019", default="", help="test only: comma list of to_main 019 items to switch on (default: POLICY_019)")
    ap.add_argument("--out", default="", help="write the outputs here instead of docs/hillclimb/rederive/S3 (for a test build)")
    a = ap.parse_args()
    out_dir = Path(a.out) if a.out else OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    on = dict(POLICY_019)
    for i in [x for x in a.policy019.split(",") if x]:
        on[int(i)] = True
    R = rd(ROOT / "evidence" / "tables" / "parameter_rows.csv")
    D = rd(ROOT / "evidence" / "tables" / "derivations.csv")
    existing = set(R.param_id) | set(D.param_id)
    claims = all_claims()
    for f in ("claims.csv",):            # RT10c's claims (verified 40/40; claims_verified.csv when present)
        p = RD / "RT10c" / "claims_verified.csv"
        for r in rd(p if p.exists() else RD / "RT10c" / f).to_dict("records"):
            claims.setdefault(r["claim_id"], r)

    P = load_proposals()
    prop_rows, notdone, apply_ex = harvest_proposals(P, existing)
    harvest, idmap = [], []
    for x in sorted(prop_rows, key=lambda x: x["param_id"]):
        h = dict(param_id=x["param_id"], unit=proposal_unit(x["fam"], x), note=proposal_note(x), source=f"{x['block']}:{x['pid']}")
        if x["block"] == "RT3b" or x["param_id"] in APPEND:
            h.update(rewritten(x))
        harvest.append(h)
        idmap.append(dict(param_id=x["param_id"], family={"rt6_import_share": "import_share", "china_share": "share",
                                                          "imports_supply_share": "imports_supply"}.get(x["fam"], x["fam"]),
                          input=x["inp"] or "", country=x["cty"] or "", source_block=x["block"], source_ref=x["pid"],
                          verdict=x["verdict"]))
    eu, eu_notes, gd = enduse_rows(claims, set())
    notdone += eu_notes
    inputs_for_k = sorted({m["input"] for m in idmap if m["family"] in ("share", "import_share", "imports_supply")
                           and m["input"] not in ("ree_metal", "ree_compound")} |
                          {e["_map"]["input"] for e in eu} | {"memory", "backend", "legacy_chips", "wf6", "neon"} |
                          set(G1_INPUTS))
    pol = policy_rows(claims, eu, inputs_for_k)
    for e in eu:
        if e.get("_policy"):
            a_ = json.loads(e["args"])
            for x in gd:
                if x["param_id"] == e["param_id"]:
                    x.update(central=a_["value_central"], reason="lead policy: central moved to the range's midpoint (the end "
                             "value is the older or weaker reading), grade D; range: " + x["reason"],
                             tornado_entry=f"own entry: {e['param_id']} from {a_['value_low']} to {a_['value_high']} (central "
                                           f"{a_['value_central']})")
    gd.append(dict(param_id="rc.enduse.magnet.all.other_alloc", input="magnet", country="ALL",
                   industry="the named magnet applications' industries (pro rata)", low="0", central="1", high="1",
                   reason="lead policy: Roskill's 'other NdFeB' 28% allocated pro rata (headline) or not at all (sensitivity)",
                   tornado_entry="own entry: rc.enduse.magnet.all.other_alloc from 0 to 1"))
    lead = Lead()
    rt6c = rt6c_lead_claims(lead)
    io_ind = ([(r.country, r.table.replace("_split_US", ""), r.industry) for r in io_keep().itertuples()] + DEF_INDUSTRIES) \
        if on.get(1) else []
    vg, vg_missing = vago_rows(lead, claims, io_ind)
    cg = capg_rows(lead, claims)
    tl = tool_rows(claims)
    direct = eu + pol + vg + cg + tl
    p19, p19_listed = policy_019(on, harvest, idmap + [d["_map"] | {"param_id": d["param_id"]} for d in direct],
                                 inputs_for_k, lead, claims)
    direct += p19
    for d in direct:
        harvest.append({k: d.get(k, "") for k in HCOLS if k in d})
        idmap.append(dict(param_id=d["param_id"], **d["_map"]))
    # fill the fixed columns
    # orphan supply factors (audit G4): an imports' share of supply row with no import share to multiply is not registered
    ids_now = {h["param_id"] for h in harvest}
    orphans = [h["param_id"] for h in harvest if h["param_id"].startswith("rc.imports_supply.")
               and h["param_id"].replace("rc.imports_supply.", "rc.import_share.") not in ids_now]
    for o in orphans:
        m = next(x for x in idmap if x["param_id"] == o)
        notdone.append(dict(block=m["source_block"], proposal=m["source_ref"], verdict=m.get("verdict", ""),
                            why=f"{o}: an imports' share of supply with no import share to multiply (audit G4); the cell's China share "
                                "is " + o.replace("rc.imports_supply.", "rc.share.")))
    harvest = [h for h in harvest if h["param_id"] not in orphans]
    idmap = [m for m in idmap if m["param_id"] not in orphans]
    H = pd.DataFrame(harvest)
    for c in HCOLS:
        if c not in H:
            H[c] = ""
    H = H.fillna("")
    H["name"], H["context"], H["file"], H["block"], H["placeholder"], H["ledger_id"] = "", "main", FILE, BLOCK, "n", ""
    dup = H.param_id[H.param_id.duplicated()].tolist()
    assert not dup, f"duplicate ids: {dup[:10]}"
    H[HCOLS].to_csv(out_dir / "harvest_rc.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    pd.DataFrame(idmap).to_csv(out_dir / "id_map.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    pd.DataFrame(apply_ex).sort_values(["block", "param_id"]).to_csv(out_dir / "apply_existing.csv", index=False, quoting=csv.QUOTE_ALL,
                                                                    lineterminator="\n")
    pd.DataFrame(notdone).to_csv(out_dir / "not_harvested.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    pd.DataFrame(lead.rows)[TEMPLATE].to_csv(out_dir / "lead_claims.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    G, GR = grade_lists(H, pd.DataFrame(idmap), lead.rows, claims, gd)
    G.to_csv(out_dir / "grade_d_shares.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    GR.to_csv(out_dir / "grade_d_rows.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    M_ = pd.DataFrame(idmap)
    summary = dict(grade_d_shares=len(G), grade_d_rows=len(GR), rows=len(H), by_family=Counter(M_.family), by_source=Counter(M_.source_block), lead_claims=len(lead.rows),
                   grade_d=len(G), apply_existing=len(apply_ex), not_harvested=Counter(x["why"].split(" (")[0].split(" for ")[0][:60]
                                                                                       for x in notdone),
                   vago_missing=vg_missing, rt6c_claims=rt6c)
    summary["policy019_on"] = [k for k, v in on.items() if v]
    summary["policy019_listed"] = p19_listed
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps({k: v for k, v in summary.items() if k != "not_harvested"}, default=str, indent=1)[:3000])
    if a.check:
        check(H, lead.rows, claims, a.scratch)


def check(H: pd.DataFrame, lead_rows: list, claims: dict, scratch: str):
    """Evaluate every derivation against the evidence table plus the claims not yet ingested (as ingest would store them)."""
    from pipeline.derivations.generate import load
    from pipeline.derivations.methods import call
    from pipeline.derivations.register_new import source_derivation
    from pipeline.derivations.grades import grade_cap
    _, _, ctx = load()
    pending = set()
    for cid, c in list(claims.items()) + [(r["claim_id"], r) for r in lead_rows]:
        if cid not in ctx.evidence:
            ctx.evidence[cid] = dict(fields=dict(c), grade=c.get("grade", ""))
            pending.add(cid.split("-")[0])
    fails, ok = [], 0
    for h in H.to_dict("records"):
        try:
            if h["source"] == "direct":
                d = dict(function=h["function"], evidence_ids=h["evidence_ids"], args=h["args"] or "{}", reason=h["reason"])
            else:
                d = source_derivation(h["source"])
            ids = [i for i in d["evidence_ids"].split(";") if i]
            miss = [i for i in ids if i not in ctx.evidence]
            if miss:
                raise KeyError(f"unknown evidence ids {miss}")
            grade_cap(d["args"])
            fn = d["function"] if ":" in d["function"] else "pipeline.derivations.methods:" + d["function"]
            call(fn, ctx, ids, d["args"])
            ok += 1
        except Exception as e:  # noqa: BLE001
            fails.append((h["param_id"], str(e)[:300]))
    print(f"check: {ok} rows evaluate, {len(fails)} fail (pending collections loaded: {sorted(pending)})")
    for f in fails[:80]:
        print("  FAIL", *f)
    if scratch:
        Path(scratch).mkdir(parents=True, exist_ok=True)
        Path(scratch, "check.txt").write_text("\n".join(f"{a}\t{b}" for a, b in fails))


if __name__ == "__main__":
    main()
