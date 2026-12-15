"""D-RS-BP-01: the bound-phrase question over the in-force rows of validation/restructure/verres/VR_OPEN_BOUND_PHRASES.csv.

  python -m pipeline.restructure.boundph classes   -> validation/restructure/boundph/BOUND_CLASSES.csv (+ counts on stdout)
  python -m pipeline.restructure.boundph moves     -> validation/restructure/boundph/BOUND_PARAM_MOVES.csv (class iii rows only)

Each row is classed from the tables by code (the row's low / high against its value and the bound's side; the bound declared in
its unit, uncertainty type or notes; 'nearly' / 'almost' flagged as approximate), and by reading where code cannot decide (READ:
legal or specification thresholds, phrases that are not bounds in context, bounds stated in a citing derivation or a dependent
row, debated rows; each with its reason). Classes (D-RS-BP-01 1): i = already a bound; ii = declared reading (the bound used as a
point on purpose); iii = over-read (a strict bound used as a point with no stated reason). Report only: nothing here changes a
value."""

from __future__ import annotations

import argparse
import re
import sys

import pandas as pd

from pipeline.evidence.inforce import resolve, steps
from pipeline.evidence.verify import ROOT

OUT = ROOT / "validation" / "restructure" / "boundph"
OPEN = ROOT / "validation" / "restructure" / "verres" / "VR_OPEN_BOUND_PHRASES.csv"
TABLES = ROOT / "evidence" / "tables"

LOW = r"(?:more\s+than|over|above|at\s+least|not\s+fewer\s+than|no\s+fewer\s+than|well\s+over)"
UP = r"(?:not\s+more\s+than|no\s+more\s+than|(?:less|fewer)\s+than|under|below|at\s+or\s+below|up\s+to|at\s+most|nearly|almost)"
WORDS = dict(zero=0, one=1, two=2, three=3, six=6, nine=9, tenfold=10, third=1 / 3, dozen=36)
DECL = re.compile(
    r"lower[ _]bound|upper[ _]bound|at least|up to|minimum|maximum|\bmax\b|\bmin\b|ceiling|threshold|\(over\)|"
    r"['\"(]more than|['\"(]less than|\(below\)|\bbound\b",
    re.I,
)
APPROX = re.compile(r"approx|['\"(]nearly|['\"(]almost", re.I)

# Rows code cannot decide, read one by one (class, basis). 'threshold': the number is a legal or specification threshold stated
# exactly, not a bound on an estimate. Debated rows carry 'debate' (validation/restructure/boundph/BOUND_DEBATE.csv).
READ: dict[str, tuple[str, str]] = {
    # legal / specification thresholds: the value is the threshold itself, exact
    **{
        k: ("i", "threshold: the quote states a legal limit exactly; the row records that limit, not an estimate")
        for k in [
            "Q7-B-025",
            "Q7-B-060",
            "RNDA-019",
            "RENF-002",
            "RENF-010",
            "RENF-019",
            "RRASA-021",
            "RBILLS-020",
            "RBILLS-022",
            "RBILLS-036",
            "RBILLS-037",
            "IFR-03",
            "RT11-005",
            "RT16-006",
            "Q8-R1-019",
            "Q8-R1-056",
            "Q8-R1-070",
            "Q8-R1-083",
            "Q8-R2-044",
        ]
    },
    "RCC-009": ("i", "'no more than 3 million' is an upper bound and the row records 3M as its high (upper bound)"),
    "QS-CTS-030": ("i", "'no more than 80' is an upper bound and the row's uncertainty type says upper bound"),
    "CONVOUT-KES-001": ("i", "'at or below 200,000': the citing derivation (conv.output_mh100e_q) reads it as 'a 2025 cap'"),
    "RHBM2-023": (
        "i",
        "the dependent row RRTL-013 states 'Both prices are lower bounds' and mem.alt_inference_value reads "
        "'more than 250k'; the point use is RRTL-013's ratio, declared an upper bound there",
    ),
    "RHBM2-025": ("i", "as RHBM2-023: RRTL-013 and mem.alt_inference_value read 'more than 110k' as a lower bound"),
    "RT11-052": (
        "ii",
        "uncertainty type 'approximate (nearly)': 'nearly three million' read as an approximate point (the notes' 'floor' refers to RASC-025, not to this row)",
    ),
    "RT11-051": (
        "ii",
        "uncertainty type 'approximate (nearly)': 'nearly three million' read as an approximate point (the notes' 'more than' quotes RASC-023, not this row)",
    ),
    "RWEBRE-022": ("i", "the citing derivation (realloc.tools.ramp_q) reads it as a bound: 'moved over 300 tools'"),
    "USC1-SUPPLY-015": ("iii", "'over 60%' recorded as 60 with uncertainty 'forecast'; the notes' '>' is about 3nm vs 5/4nm"),
    # debated (BOUND_DEBATE.csv)
    "RPAP-019": ("i", "debate: 'jumps up to 10 nm' means rises to; the notes record the measured series 9.3-10.4 nm Y"),
    "W2-064-c1": ("i", "debate: the quantity is the guarantee's stated term (2035), which the quote gives exactly"),
    "RAIU-G14": (
        "iii",
        "debate (D-RS-BP-01b 3, FB-BP-06): 'more than 30%' held in the HIGH field (low 0.09 is 2026's share); "
        "the notes write '>0.30', but the field error is the one classed iii for PW-GATE-022 / EVK32-Q6-2-037",
    ),
    "USC1-POWER-032": (
        "iii",
        "debate (D-RS-BP-01b 1, FB-BP-01): 'up to 142 kW' read as the rack power at all three ends of "
        "west_core.kw_per_b300e; neither the row ('Max rack IT power') nor the reason states a reading; the "
        "record holds the same rack at 135 kW TDP (USC1-POWER-033 / PX1-P-107)",
    ),
    "PX1-P-106": (
        "ii",
        "debate: 'up to 227 kW at MaxP' is the rated maximum; west_core.n3_eff's reason chooses MaxP on purpose, as the ratio of two ratings (227 / 142)",
    ),
    "W1-029": ("iii", "debate: 'up to 4 billion pulses' (a capability ceiling) recorded as a point, unit 'pulses', no reason"),
    "Q4-4-005": ("iii", "debate: 'up to 300 PFLOPS' recorded as a point with no peak / maximum in the unit"),
    "RWSR-107": ("iii", "debate: 'nearly 2 GW' recorded as a point; the dependent RWSR-108 reads 'about 2 GW'"),
    "FADE-205-01": ("iii", "debate: 'adds up to 13 nm without control' recorded as the loop-off value; fade evidence, read only"),
    "EVK32-Q6-2-037": ("iii", "high 2,000,000 is 'over 2 million' orders, a lower bound used as a range's high"),
    "PW-TRF-035": ("iii", "high 250 is 'more than 250' units (target), a lower bound used as a range's high"),
    "PW-GATE-022": ("iii", "high 50 is 'more than 50 GW by 2030', a lower bound used as a range's high"),
    "EVK32-Q4-4-015": ("iii", "low 50 and value 52 are both 'over' figures; two floors recorded as a stated range"),
}


def _f(x: str) -> float | None:
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def phrases(quote: str, v: float) -> tuple[str, list[str]]:
    """The bound phrases in the quote that govern a number equal to v at a common scale, and their side (low / high)."""
    q = quote.lower()
    sides, found = set(), []
    for m in re.finditer(r"(" + UP + "|" + LOW + r")\s+(?:about\s+|around\s+)?[$€£¥]?(\d[\d,]*(?:\.\d+)?|[a-z]+)", q):
        ph, tok = m.group(1), m.group(2)
        x = _f(tok.replace(",", "")) if tok[0].isdigit() else WORDS.get(tok)
        if x is None:
            continue
        if any(abs(x - t) <= 1e-6 * max(1.0, abs(t)) for t in (v, v * 100, v / 1e3, v / 1e6, v / 1e9, v / 1e12)):
            sides.add("high" if re.fullmatch(UP, ph) else "low")
            found.append(m.group(0))
    return "/".join(sorted(sides)), found


def derivations_of(E: pd.DataFrame, D: pd.DataFrame) -> dict[str, list[str]]:
    """evidence id -> the parameters whose derivation cites it or a row it supersedes (inforce.read_in_force)."""
    st = steps(E)
    anc: dict[str, set[str]] = {}
    for old in st:
        for x in resolve(old, st):
            anc.setdefault(x, set()).add(old)
    cites: dict[str, list[str]] = {}
    for d in D.itertuples():
        for i in d.evidence_ids.split(";"):
            cites.setdefault(i, []).append(d.param_id)
    return {k: sorted({p for i in {k} | anc.get(k, set()) for p in cites.get(i, [])}) for k in E.evidence_id}


def classes() -> pd.DataFrame:
    """Classify each open bound row (BOUND_CLASSES.csv)."""
    B = pd.read_csv(OPEN, dtype=str, keep_default_na=False)
    B = B[B.evidence_id != "SUMMARY"]
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    D = pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False)
    feeds = derivations_of(E, D)
    E = E.set_index("evidence_id", drop=False)
    dep: dict[str, set[str]] = {}
    for r in E.itertuples():
        for k in re.split(r"[;,\s]+", r.depends_on):
            if k in E.index:
                dep.setdefault(k, set()).add(r.evidence_id)
    rows = []
    for b in B.itertuples():
        r = E.loc[b.evidence_id]
        v, lo, hi = _f(r.value), _f(r.low), _f(r.high)
        side, found = phrases(r.quote, v)
        meta = " ".join([r.unit_text, r.uncertainty_type, r.notes])
        if b.evidence_id in READ:
            cls, basis = READ[b.evidence_id]
            how = "reading"
        elif side == "low" and lo is not None and lo == v and hi != v:
            cls, basis, how = "i", "the row records the bound as its low", "code"
        elif side == "high" and hi is not None and hi == v and lo != v:
            cls, basis, how = "i", "the row records the bound as its high", "code"
        elif DECL.search(meta):
            cls, basis, how = "i", f"the row declares the bound ({DECL.search(meta).group(0)!r} in unit / uncertainty / notes)", "code"
        elif side == "high" and APPROX.search(meta) and re.search(r"nearly|almost", " ".join(found)):
            cls, basis, how = "ii", f"'nearly' / 'almost' flagged as approximate ({APPROX.search(meta).group(0)!r}): read as a point", "code"
        elif re.search(r"nearly|almost", " ".join(found)) or side:
            cls, basis, how = "iii", "a strict bound recorded as a point; no reason stated in the row or a citing derivation", "code"
        else:
            raise ValueError(f"{b.evidence_id}: no rule decides; add it to READ")
        rows.append(
            dict(
                evidence_id=b.evidence_id,
                kind=b.kind,
                status_in_force=b.status_in_force,
                phrase="; ".join(found),
                side=side,
                value=r.value,
                low=r.low,
                high=r.high,
                unit_text=r.unit_text[:90],
                uncertainty_type=r.uncertainty_type,
                cls=cls,
                how=how,
                basis=basis,
                n_params=len(feeds[b.evidence_id]),
                params=";".join(feeds[b.evidence_id]),
                dependents=";".join(sorted(dep.get(b.evidence_id, []))),
            )
        )
    return pd.DataFrame(rows)


DECLARED_CTX = "no move (declared reading, class ii): context in a judgement, no end rests on the number"


# Class (iii) rows that reach a parameter (a derivation cites the row, a row it supersedes, or a row that depends on it), read one
# by one: how the row enters, and what the parameter becomes with the bound as a range end (widen only; the central unchanged
# unless the derivation makes it the bound).
PATHS: dict[str, tuple[str, str]] = {
    "Q6-1-038-c1": ("named in nonfab.rented.termination_yr's reason ('about 75% of Nscale's 2025 sales'; census-rule line)", DECLARED_CTX),
    "USC1-POWER-032": (
        "transformation west_core.kw_per_b300e reads rack = 142 at all three ends (rack / 72 x PUE); "
        "west_core.n3_eff reads it as the GB300 base of a ratio of ratings (227 / 142), and PX1-P-242 likewise",
        "kw_per_b300e: low widens (see new); n3_eff: no move (ratio of two ratings; with 135 the central would be "
        "2.08, inside 1.5 | 2.2 | 3.5; widen-only keeps the central)",
    ),
    "RAIU-G14": (
        "judgement fleet.logic.ai_use_growth_q (reads 'about 32% by 2030') and hbm.growth_q (reads the notes' 'tenfold', 10^(1/16) - 1)",
        "no move: no arithmetic reads the 0.30; both centrals already sit above the floor",
    ),
    "EVK32-Q6-2-037": (
        "named in nonfab.licensed.share_fill's reason only as a census-rule history line ('reads EVK32-Q6-2-037, "
        "which supersedes Q6-2-037'), and in the other nonfab.* reasons that name it",
        "no move: no end of these judgements rests on the 2M orders (share_fill's ends rest on the cap / fill quarters)",
    ),
    "EVK32-Q6-1-013": (
        "named in nonfab.* reasons (census-rule history lines)",
        "no move: judgements whose ends do not read the 60 percent (rule_prob 1|1|1, rule_enact_q 0|0|0)",
    ),
    "EVK32-Q6-2-024": (
        "named in nonfab.* reasons (census-rule lines; growth_q_ration also by shorthand 'Q6-2-033, -024')",
        "no move: the growth rows rest on their own reasoning, not on the $100bn",
    ),
    "RDR-033": (
        "judgement context (nonfab.licensed.kappa, nonfab.response.lag_q: '2M H200 ordered' as a shortage signal); "
        "transformations repl.buy.china.2026 / .2027 and S0-D-004 (-> levels.stock0_share.*) read the row's price "
        "'around $27,000' (inputs h200 = 27000), not the 'more than two million' count",
        "no move: no end rests on the 2M; a count above 2M only strengthens the same signal; the price the arithmetic "
        "reads is an 'around' figure, outside the bound question",
    ),
    "W2R10-009": (
        "judgement context (reroute rows: 'a Chinese-owned Thai subsidiary at 27x its year-earlier volume'); the 3,366 t is not used",
        "no move: 'at least' only strengthens 'large volume within five months'; no end rests on the tonnage",
    ),
    "USC1-SUPPLY-015": (
        "judgement context: cited for '3nm capacity passes 5/4nm by end-2026' and AI chips moving to 3nm; the 'over 60%' CoWoS expansion is not read",
        "no move: the bound figure does not enter the reasoning",
    ),
    "RWSR-107": (
        "judgement context and through RWSR-108 (numerator 'about 2 GW' of 5.2-5.9 GW; share 0.05-0.10)",
        "no move: with 2 GW as the high, RWSR-108's numerator falls by a few hundredths of a GW at most and its high "
        "is unchanged; the parameter's low 0.02 already lies below RWSR-108's 0.05",
    ),
    "Q6-1-036": (
        "through Q6-P04 (-> RRENTF-101, RRENTF-105): Alibaba's 'more than 20 GW by 2032' target cited as context for "
        "leased growth; no number from it enters Q6-P04 (-0.1 | 0 | 0.08) or RRENTF-105's product",
        "no move: the bound figure does not enter any arithmetic; a larger target only supports the existing highs",
    ),
}


def _mentions(text: str, key: str) -> bool:
    """key named in free text: the full id, or the '-NNN' shorthand after a same-prefix id ('Q6-2-033, -024')."""
    if re.search(r"(?<![\w-])" + re.escape(key) + r"(?![\w-])", text):
        return True
    m = re.fullmatch(r"(.+)-(\d+)", key)
    if not m:
        return False
    pre, num = re.escape(m.group(1)), m.group(2)
    return bool(re.search(r"(?<![\w-])" + pre + r"-\d+[a-z0-9-]*(?:\s*(?:,|/|and|or|to|\.\.)\s*-\d+)*\s*(?:,|/|and|or)\s*-" + num + r"(?![\w-])", text))


def reach_params(E: pd.DataFrame, D: pd.DataFrame, ids: list[str]) -> dict[str, list[tuple[str, str]]]:
    """row -> [(param, via)]: derivations citing the row or a row it supersedes in evidence_ids ('direct'), or naming it in
    their reason / args (context_ids included) ('named in reason/args', D-RS-BP-01b 2), and the same through every row that
    depends on it, recursively."""
    feeds = derivations_of(E, D)
    st = steps(E)
    anc: dict[str, set[str]] = {}
    for old in st:
        for x in resolve(old, st):
            anc.setdefault(x, set()).add(old)
    Ei = E.set_index("evidence_id")
    dep: dict[str, set[str]] = {}
    for r in E.itertuples():
        for k in re.split(r"[;,\s]+", r.depends_on):
            if k in Ei.index:
                dep.setdefault(k, set()).add(r.evidence_id)
    text = list(zip(D.param_id, D.reason + " " + D.args))
    out = {}
    for k in ids:
        seen, todo, got = {k}, [k], []
        while todo:
            x = todo.pop()
            via = "" if x == k else f" via {x}"
            got += [(p, "direct" + via) for p in feeds[x]]
            keys = {x} | anc.get(x, set())
            got += [(p, "named in reason/args" + via) for p, t in text if p not in feeds[x] and any(_mentions(t, key) for key in keys)]
            for d in sorted(dep.get(x, ())):
                if d not in seen:
                    seen.add(d)
                    todo.append(d)
        out[k] = got
    return out


# Moves (D-RS-BP-01b 1): param -> (old low|central|high is read from the table; the new value, why)
MOVE = {
    ("USC1-POWER-032", "west_core.kw_per_b300e"): (
        "low",
        "2.14688",
        "the bound 142 kW becomes rack power's high; the record's lower rack power is GB300 NVL72's 135 kW "
        "TDP (USC1-POWER-033 / PX1-P-107, A): low = 135 / 72 x 1.145 = 2.14688; central and high (142-based) unchanged",
    )
}
DECLARED = "no move (declared reading, class ii)"


def moves() -> pd.DataFrame:
    """The value each classified row would move, from the evaluated derivations."""
    C = pd.read_csv(OUT / "BOUND_CLASSES.csv", dtype=str, keep_default_na=False)
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    D = pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False)
    V = pd.read_csv(ROOT / "build" / "derivations_evaluated.csv", dtype=str, keep_default_na=False).set_index("param_id")
    G = pd.read_csv(TABLES / "parameter_grades.csv", dtype=str, keep_default_na=False).set_index("param_id")
    T = C[C.cls.isin(["iii", "ii"])]
    reach = reach_params(E, D, list(T.evidence_id))
    rows = []
    for r in T.itertuples():
        got = reach[r.evidence_id]
        if not got:
            if r.cls == "iii":
                rows.append(
                    dict(
                        evidence_id=r.evidence_id,
                        cls=r.cls,
                        phrase=r.phrase,
                        param="",
                        via="",
                        method="",
                        old="",
                        new="",
                        moves=False,
                        grade_old="",
                        grade_new="",
                        path="feeds no parameter (not cited or named by any derivation, nor through a row depending on it)",
                        verdict="no move",
                    )
                )
            continue
        if r.cls == "iii" and r.evidence_id not in PATHS:
            raise ValueError(f"{r.evidence_id} reaches {got}: read it into PATHS")
        path, verdict = PATHS.get(r.evidence_id, ("see BOUND_DEBATE.csv", DECLARED))
        by: dict[str, list[str]] = {}
        for p, via in got:
            by.setdefault(p, []).append(via)
        for p, vias in sorted(by.items()):
            v = V.loc[p]
            old = [v.value_low, v.value_central, v.value_high]
            new, why = list(old), verdict
            if (r.evidence_id, p) in MOVE:
                end, val, why = MOVE[(r.evidence_id, p)]
                new[["low", "central", "high"].index(end)] = val
            g = G.loc[p, "grade"] if p in G.index else ""
            rows.append(
                dict(
                    evidence_id=r.evidence_id,
                    cls=r.cls,
                    phrase=r.phrase,
                    param=p,
                    via=";".join(sorted(set(vias))),
                    method=v.method,
                    old="|".join(old),
                    new="|".join(new),
                    moves=new != old,
                    grade_old=g,
                    grade_new=g,
                    path=path,
                    verdict=why,
                )
            )
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> int:
    """Dispatch the subcommand."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["classes", "moves"])
    a = ap.parse_args(argv)
    if a.cmd == "classes":
        C = classes()
        OUT.mkdir(parents=True, exist_ok=True)
        C.to_csv(OUT / "BOUND_CLASSES.csv", index=False)
        print(C.groupby(["cls", "how"]).size().to_string())
        print(
            C.groupby("cls")
            .agg(
                rows=("evidence_id", "size"),
                feeding_params=("n_params", lambda s: int((s > 0).sum())),
                verified_or_corrected=("status_in_force", lambda s: int(s.isin(["verified", "corrected"]).sum())),
            )
            .to_string()
        )
    if a.cmd == "moves":
        M = moves()
        M.to_csv(OUT / "BOUND_PARAM_MOVES.csv", index=False)
        for c in ("iii", "ii"):
            m = M[M.cls == c]
            P = m[m.param != ""]
            print(
                f"class {c}: rows reaching a parameter {P.evidence_id.nunique()}; parameters reached {P.param.nunique()}; "
                f"parameters that move {P[P.moves].param.nunique()}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
