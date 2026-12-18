"""The range rule's replacement branches (CONVENTIONS.md section 2 (b) and (c); note 197; D-RS-RULE-01, D-RS-RULE-03, -03b).

Pure functions on answers and evidence ranges; the derivation methods `elicited_pool`, `elicited_slice` and
`judgement_replacement` (pipeline.derivations.methods) call them, and so do the tests (tests/test_elicitation_rule.py, synthetic
answers only).

(c) Structured elicitation, `pool()`:
- Answers are rows of evidence/tables/elicitations.csv (COLUMNS). Every elicited expert gets equal weight; none is dropped (a
  row with any status other than answered / declined is refused; decliners are logged with status "declined" and carry no
  numbers; every answered row for the parameter and pre-registration must be in the pool; one row per expert).
- Each answer is mapped to the parameter's basis by its registered map (map_fn: REGISTERED_MAPS; an unregistered map is refused).
- Each expert's 5-95 is read as a 10-90 and fitted as a PERT (fit_pert). If the expert's 90% intervals held fewer than half the
  seed answers (seed_hits "k/n", 2k < n), the interval is first stretched a further STRETCH = 1.5x about the mode. Seeds are never
  performance weights.
- Row low/high = the union of the fitted supports (a linear pool); central = the median of the modes. Any other pool, quantile
  averaging included, is refused (POOLS).
- The width floor (width_floor): at least as wide as the grade-C width rule of RANGE_AUDIT (wide_enough, as in
  model.scenarios.range_audit) and as half the incumbent's width, containing every mode. For a row bounded in [0, 1] the floor is
  computed on whichever of p and 1 - p is smaller and mirrored (R2-05, note 202), so mirrored answers give
  mirror-image ranges.
- Grade C, method elicitation; capped at D if any step is missing (steps()), including any two experts sharing an employer or a
  published source ((c) 2). A D result does not qualify: the row only widens.
- Widen-only (grade C kept, but no narrowing or moved central) when an incentive class is missing among the first-hand experts,
  or the row is not eligible at the anchor.
- Second-hand answers only widen: they enter the union of supports after the floor, never the central or the counts.
- Independence: employer and published-source keys, normalised, merge experts through the existing union-find
  (pipeline.evkit.hillclimb.independence_groups) on exact keys; FT (Olcott, 19 Dec 2025) and CTS citations are one key each by
  the canonical registry CANONICAL_SOURCES.

(b) Judgement incumbents, `replace_b()`: grade-C sources (self-authored ids count as D) from two or more independent sources (by
source id; stated keys only add merges), each stating a quantity on the row's basis; testimony of one incentive class is one
source on top of that. A news / trade-press row (NEWS_TYPE) is a document only when its quantity comes from records or
data the article cites, as its row in evidence/tables/quantity_basis.csv records; one resting on what people said is testimony,
and one not classified is testimony with no class, refused (R2-02d; D-RS-R2D-01). low/high = the union of their ranges, floored as in (c); central = the median of their centrals.

Slices (`slice_update`): re-anchor, re-weight, retire or add, on a (c) result only; never draw or average. p_one is never retired.

Both branches apply only to registrations after the adoption commit (grades.ANCHOR_TIME) and only to rows the frozen snapshot
makes eligible (grades.eligible_incumbent); for (c), also to the snapshot's context-only rows that the pinned per-row ruling of
D-RS-CROWS-01 finds eligible.
"""

from __future__ import annotations

import csv
import math
import re
import statistics
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from pipeline.derivations.grades import ANCHOR_TIME

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "evidence" / "tables" / "elicitations.csv"
# note 197's columns, then four the rule needs to check its own steps (D-RS-RULE-03a, -03b): answered_at (registration before the
# first answer), stance (each expert's stance recorded before eliciting), prior_contact (e.g. Lithos), contacted_at (first contact
# after the registration)
COLUMNS = [
    "elicitation_id",
    "param_id",
    "expert_key",
    "class",
    "employer_keys",
    "source_keys",
    "first_hand",
    "prereg_sha",
    "blind",
    "shown_before",
    "q_low",
    "q_mode",
    "q_high",
    "seed_hits",
    "map_fn",
    "status",
    "answered_at",
    "stance",
    "prior_contact",
    "contacted_at",
    "question_id",
]
CLASSES = ("oem", "servicer", "fab")  # OEM-side; non-OEM servicer; fab user with no OEM tie
# R2D-U01 (D-RS-R2D-01c): an analyst firm's forecast, projection, unexplained estimate or bare assertion is testimony
# in its own incentive class, "analyst"; it is a (b) testimony class only. Analyst firms are never (c) experts (steps()).
ANALYST = "analyst"
B_CLASSES = CLASSES + (ANALYST,)
STATUSES = ("answered", "declined")
POOLS = ("linear",)  # the only pool: never quantile averaging
STRETCH = 1.5
MIN_EXPERTS = 3
SEEDS = (3, 5)  # 3-5 seed questions, the same number for every expert
SLICE_OPS = ("re-anchor", "re-weight", "retire", "add")
NEVER_RETIRED = ("p_one",)
ANCHORED = ("p_low", "p_central", "p_high")
SHARE = (0.0, 1.0)

LABEL_B = "allowed (b): judgement incumbent replaced on grade-C evidence from two or more independent sources (CONVENTIONS.md 2 (b))"
LABEL_C = "allowed (c): structured elicitation, pooled under the pre-registered protocol (CONVENTIONS.md 2 (c))"
LABEL_WIDEN = "widen only"


# --- times --------------------------------------------------------------------------------------------------------------------


def utc(s: str) -> datetime:
    """An ISO 8601 time with its zone (Z or an offset), as a UTC datetime; a time without a zone is refused."""
    try:
        t = datetime.fromisoformat(str(s).strip().replace("Z", "+00:00"))
    except ValueError as e:
        raise ValueError(f"not an ISO 8601 time: {s!r}") from e
    if t.tzinfo is None:
        raise ValueError(f"a time needs its zone (Z or an offset): {s!r}")
    return t.astimezone(UTC)


def after_anchor(s: str | None) -> bool:
    """True when the time is later than the pre-registration anchor."""
    return s is not None and utc(s) > utc(ANCHOR_TIME)


# --- registered maps --------------------------------------------------------------------------------------------------------------

REGISTERED_MAPS: dict[str, Callable[[float, float, float], tuple[float, float, float]]] = {}


def register_map(fn: Callable[[float, float, float], tuple[float, float, float]]) -> Callable:
    """Register a map from an answer (low, mode, high) on the question's basis to the parameter's basis, under "module:name"."""
    REGISTERED_MAPS[f"{fn.__module__}:{fn.__name__}"] = fn
    return fn


@register_map
def identity(low: float, mode: float, high: float) -> tuple[float, float, float]:
    """A question asked on the parameter's own basis and unit."""
    return low, mode, high


def resolve_map(name: str) -> Callable[[float, float, float], tuple[float, float, float]]:
    """The registered answer-to-parameter map named `name`; an unregistered name is refused."""
    import pipeline.derivations.fade_map  # noqa: F401  (registers the fade protocol's maps)

    if name not in REGISTERED_MAPS:
        raise ValueError(
            f"map_fn {name!r} is not a registered map ({', '.join(sorted(REGISTERED_MAPS))}): the mapping code is written and registered before first contact"
        )
    return REGISTERED_MAPS[name]


# --- the PERT fit and the pool ------------------------------------------------------------------------------------------------


def _pert_cdf(x: float, a: float, m: float, b: float) -> float:
    from scipy.stats import beta

    al, be = 1 + 4 * (m - a) / (b - a), 1 + 4 * (b - m) / (b - a)
    return float(beta.cdf((x - a) / (b - a), al, be))


def fit_pert(q10: float, mode: float, q90: float) -> tuple[float, float, float]:
    """(a, mode, b): the PERT (lambda 4) with this mode whose 10th and 90th percentiles are q10 and q90."""
    if not q10 < q90 or not q10 <= mode <= q90:
        raise ValueError(f"an answer needs low < high and low <= mode <= high: {(q10, mode, q90)}")
    from scipy.optimize import least_squares

    w = q90 - q10

    def res(x):
        a, b = mode - math.exp(x[0]), mode + math.exp(x[1])
        return [_pert_cdf(q10, a, mode, b) - 0.10, _pert_cdf(q90, a, mode, b) - 0.90]

    x0 = [math.log(max(mode - q10, 0.05 * w) * 2), math.log(max(q90 - mode, 0.05 * w) * 2)]
    r = least_squares(res, x0, xtol=1e-14, ftol=1e-14, gtol=1e-14)
    if max(abs(v) for v in r.fun) > 1e-6:
        raise ValueError(f"no PERT with mode {mode:g} has 10-90 {q10:g}-{q90:g} (residual {max(abs(v) for v in r.fun):.2g})")
    return mode - math.exp(r.x[0]), mode, mode + math.exp(r.x[1])


def stretch(low: float, mode: float, high: float, factor: float = STRETCH) -> tuple[float, float, float]:
    """The interval stretched `factor` times about the mode."""
    return mode - factor * (mode - low), mode, mode + factor * (high - mode)


def seed_score(seed_hits: str) -> tuple[int, int] | None:
    """The seed score 'hits / asked' as (hits, asked), or None when malformed."""
    m = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*", seed_hits or "")
    if not m or int(m.group(2)) == 0 or int(m.group(1)) > int(m.group(2)):
        return None
    return int(m.group(1)), int(m.group(2))


def linear_pool(supports: list[tuple[float, float, float]], how: str = "linear") -> tuple[float, float, float]:
    """(low, central, high) of a linear pool: the union of the supports, the median of the modes. Anything else is refused."""
    if how not in POOLS:
        raise ValueError(
            f"pool {how!r} refused: only a linear pool (the union of the fitted supports, the median of the modes); "
            "quantile averaging is never used (CONVENTIONS.md 2 (c) 6)"
        )
    if not supports:
        raise ValueError("no answers to pool")
    return min(s[0] for s in supports), statistics.median(s[1] for s in supports), max(s[2] for s in supports)


# --- the width floor ------------------------------------------------------------------------------------------------------------


def wide_enough(lo: float, c: float, hi: float, unit: str = "") -> bool:
    """The grade-C width rule of RANGE_AUDIT (model.scenarios.range_audit): high/low >= 3, or a width of at least the central,
    or the full 0-1, or a range across 0; for years a span of 4."""
    ratio = hi / lo if lo > 0 else math.inf if hi > lo else 1.0
    return bool(ratio >= 3 or (hi - lo) >= abs(c) > 0 or (lo <= 0 and hi >= 1) or (lo < 0 < hi) or (unit == "year" and hi - lo >= 4))


def _extend(lo: float, hi: float, width: float, bounds: tuple[float | None, float | None]) -> tuple[float, float]:
    """[lo, hi] extended equally at both ends to `width`, an end that meets a bound giving its excess to the other end."""
    e = (width - (hi - lo)) / 2
    if e <= 0:
        return lo, hi
    blo, bhi = bounds
    nlo, nhi = lo - e, hi + e
    if blo is not None and nlo < blo:
        nhi, nlo = nhi + (blo - nlo), blo
    if bhi is not None and nhi > bhi:
        nlo, nhi = nlo - (nhi - bhi), bhi
        if blo is not None:
            nlo = max(nlo, blo)
    return nlo, nhi


def width_floor(
    lo: float, c: float, hi: float, incumbent: tuple[float, float, float], unit: str = "", bounds: tuple[float | None, float | None] = (None, None)
) -> tuple[float, float]:
    """(low, high) at least as wide as (ii) half the incumbent's width and (i) the grade-C width rule; only ever widens. A row
    bounded in [0, 1] takes the floor on whichever of p and 1 - p is smaller, mirrored back (R2-05, note 202); at a
    central of exactly 0.5, the union of the direct and the mirrored floors (D-RS-RULE-03f)."""
    if tuple(bounds) == SHARE and c >= 0.5:
        mlo, mhi = _floor(1 - hi, 1 - c, 1 - lo, (1 - incumbent[2], 1 - incumbent[1], 1 - incumbent[0]), unit, bounds)
        if c > 0.5:
            return 1 - mhi, 1 - mlo
        dlo, dhi = _floor(lo, c, hi, incumbent, unit, bounds)  # at exactly 0.5: the union of the two floors (R2-05b)
        return min(dlo, 1 - mhi), max(dhi, 1 - mlo)
    return _floor(lo, c, hi, incumbent, unit, bounds)


def _floor(lo: float, c: float, hi: float, incumbent: tuple[float, float, float], unit: str, bounds: tuple[float | None, float | None]) -> tuple[float, float]:
    lo, hi = _extend(lo, hi, (incumbent[2] - incumbent[0]) / 2, bounds)
    if not wide_enough(lo, c, hi, unit):
        if unit == "year":
            lo, hi = _extend(lo, hi, 4.0, bounds)
        elif c != 0:
            lo, hi = _extend(lo, hi, abs(c) * (1 + 1e-12), bounds)  # the slack keeps the float sum >= |c|
        else:
            raise ValueError("the grade-C width rule has no width at a central of 0 unless the range crosses 0: state the range")
    if not wide_enough(lo, c, hi, unit) and not (bounds[0] is not None and bounds[1] is not None and lo <= bounds[0] and hi >= bounds[1]):
        raise ValueError(f"the width floor cannot be met within the bounds {bounds}: {(lo, c, hi)}")
    return lo, hi


# --- answers, keys and the protocol's steps ---------------------------------------------------------------------------------------


def _keys(s: str) -> list[str]:
    return [k.strip() for k in (s or "").split(";") if k.strip()]


def norm_key(k: str) -> str:
    """Lower case, every run of non-alphanumerics a single space."""
    return re.sub(r"[^a-z0-9]+", " ", str(k).lower()).strip()


# the canonical source registry (note 197 (c) 2): every citation of these is one source key, whatever its spelling. A pattern
# with a space is a phrase of the normalised key; one without matches a whole word (letters then optional digits).
CANONICAL_SOURCES: dict[str, tuple[str, ...]] = {
    "ft olcott 2025-12-19": (r"ft\d*", r"olcott\d*", r"financialtimes\d*", r"financial times"),
    "cts": (r"cts\d*",),
}


def source_key(k: str) -> str:
    """A published-source key: its canonical name if it cites a registered source, else its normalised form."""
    n = norm_key(k)
    toks = n.split()
    for canon, pats in CANONICAL_SOURCES.items():
        for p in pats:
            if (" " in p and re.search(rf"\b{p}\b", n)) or any(re.fullmatch(p, t) for t in toks):
                return canon
    return n


@dataclass
class Answer:
    """One expert's answer for one parameter, as read from the elicitations table."""

    elicitation_id: str
    param_id: str
    expert_key: str
    cls: str
    employer_keys: list[str]
    source_keys: list[str]
    first_hand: bool
    prereg_sha: str
    blind: bool
    shown_before: str
    low: float | None
    mode: float | None
    high: float | None
    seed_hits: str
    map_fn: str
    status: str
    answered_at: str
    stance: str
    prior_contact: bool = False
    contacted_at: str = ""
    question_id: str = ""
    fitted: tuple[float, float, float] | None = field(default=None, repr=False)
    interval: tuple[float, float, float] | None = field(default=None, repr=False)  # mapped 90% interval, stretched if it was
    stretched: bool = False

    @classmethod
    def from_row(cls, r: dict) -> Answer:
        missing = [c for c in COLUMNS if c not in r]
        if missing:
            raise ValueError(f"elicitation row {r.get('elicitation_id', '?')} lacks columns {missing}")
        num = lambda x: None if str(x).strip() == "" else float(x)  # noqa: E731
        yes = lambda x: str(x).strip().lower() in ("y", "yes", "true", "1")  # noqa: E731
        return cls(
            r["elicitation_id"],
            r["param_id"],
            r["expert_key"],
            r["class"].strip().lower(),
            _keys(r["employer_keys"]),
            _keys(r["source_keys"]),
            yes(r["first_hand"]),
            r["prereg_sha"].strip(),
            yes(r["blind"]),
            r["shown_before"].strip(),
            num(r["q_low"]),
            num(r["q_mode"]),
            num(r["q_high"]),
            r["seed_hits"],
            r["map_fn"].strip(),
            r["status"].strip(),
            r["answered_at"].strip(),
            r["stance"].strip(),
            yes(r["prior_contact"]),
            r["contacted_at"].strip(),
            r["question_id"].strip(),
        )


def read_table(path: Path | str = TABLE) -> list[dict]:
    """The elicitations table's rows, after checking its columns."""
    import csv

    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
        if (rows and list(rows[0]) != COLUMNS) or (not rows and Path(path).read_text().strip().split(",") != COLUMNS):
            raise ValueError(f"{path}: columns are not {COLUMNS}")
    return rows


def independence(answers: list[Answer]) -> dict[str, int]:
    """expert_key -> group: experts with a common employer key or a common published-source key are one source (the existing
    union-find, on exact normalised keys)."""
    from pipeline.evkit.hillclimb import GradedClaim, independence_groups

    claims = []
    for a in answers:
        keys = [f"src:employer {norm_key(k)}" for k in a.employer_keys] + [f"src:published {source_key(k)}" for k in a.source_keys] or [
            f"src:expert {norm_key(a.expert_key)}"
        ]
        claims.append(GradedClaim(a.expert_key, "C", 0.0, 0.0, keys[0], aliases=tuple(keys[1:])))
    return independence_groups(claims)


def _time_ok(s: str, not_before: datetime) -> bool:
    try:
        return utc(s) >= not_before
    except ValueError:
        return False


def steps(answers: list[Answer], registered_at: str | None, map_free_judgement: bool) -> list[str]:
    """The steps of section 2 (c) that are missing (any one caps the result at D). `answers`: the answered rows."""
    miss = []
    fh = [a for a in answers if a.first_hand]
    if len(fh) < MIN_EXPERTS:
        miss.append(f"1: fewer than {MIN_EXPERTS} first-hand experts ({len(fh)})")
    groups = independence(answers)
    if len(set(groups.values())) < len(answers):
        vals = list(groups.values())
        shared = sorted(a.expert_key for a in answers if vals.count(groups[a.expert_key]) > 1)
        miss.append(f"2: experts share an employer or a published source ({', '.join(shared)})")
    if any(a.cls not in CLASSES for a in answers):
        miss.append(
            "1: an expert's class is not a practitioner class (oem / servicer / fab; analysts and analyst firms never "
            "qualify): " + ", ".join(a.expert_key for a in answers if a.cls not in CLASSES)
        )
    if any(not a.stance for a in answers):
        miss.append("1: an expert's stance on the policy was not recorded before eliciting")
    if any(not a.employer_keys for a in answers):
        miss.append("2: an expert's employer keys are not recorded")
    if len({a.map_fn for a in answers}) > 1:
        miss.append("3: more than one mapping code for the parameter")
    if map_free_judgement:
        miss.append("3: the map holds a free judgement")
    if any(not a.blind or a.shown_before for a in answers):
        miss.append("4: an answer was not blind (something shown before it)")
    if len({a.prereg_sha for a in answers}) != 1 or not answers[0].prereg_sha:
        miss.append("5: the answers do not share one pre-registration")
    elif registered_at is None:
        miss.append("5: the pre-registration is not in the plan registry")
    else:
        reg = utc(registered_at)
        if any(not _time_ok(a.contacted_at, reg) for a in answers):
            miss.append("5: an expert was contacted before the pre-registration, or the contact time is not recorded")
        if any(not _time_ok(a.answered_at, reg) for a in answers):
            miss.append("5: the pre-registration was registered after the first answer, or an answer time is not recorded")
        elif any(_time_ok(a.contacted_at, reg) and utc(a.answered_at) < utc(a.contacted_at) for a in answers):
            miss.append("5: an answer is dated before its expert's first contact")
    scores = [seed_score(a.seed_hits) for a in answers]
    if any(s is None for s in scores):
        miss.append("6: an expert has no seed record (seed_hits k/n)")
    else:
        ns = {s[1] for s in scores if s}
        if len(ns) != 1 or not SEEDS[0] <= next(iter(ns)) <= SEEDS[1]:
            miss.append(f"6: the seed count is not one number in {SEEDS[0]}-{SEEDS[1]} for every expert")
    return miss


@dataclass
class Result:
    """The pooled range for one parameter, its grade and label, and what is missing or forces a widening."""

    low: float
    central: float
    high: float
    grade: str  # C or D
    label: str  # LABEL_C / LABEL_B, or LABEL_WIDEN with its reasons
    missing: list[str]
    widen_reasons: list[str]
    answers: list[Answer] = field(default_factory=list, repr=False)

    @property
    def qualifies(self) -> bool:
        return self.label in (LABEL_B, LABEL_C)


def check_questions(answers: list[Answer], param_id: str, questions: dict[str, tuple[str, str]], recorded_only: tuple[str, ...] = ()) -> None:
    """Each row answers a registered question (question id -> (target parameter id, registered map)): refused (ValueError) if its
    question is recorded only, not registered, targets another parameter, or its map_fn is not the question's map
    (D-RS-RULE-03h, R3-01)."""
    for a in answers:
        q = a.question_id
        if q in recorded_only:
            raise ValueError(f"{a.elicitation_id}: question {q} is recorded only, never pooled")
        if q not in questions:
            raise ValueError(f"{a.elicitation_id}: question {q!r} is not a registered question ({sorted(questions)})")
        target, fn = questions[q]
        if a.param_id != target or param_id != target:
            raise ValueError(f"{a.elicitation_id}: question {q} targets {target}, not {a.param_id}")
        if a.map_fn != fn:
            raise ValueError(f"{a.elicitation_id}: question {q} is mapped by {fn}, not {a.map_fn}")


def pool(
    rows: list[dict],
    param_id: str,
    prereg_sha: str,
    incumbent: tuple[float, float, float],
    *,
    eligible: bool,
    registered_at: str | None,
    unit: str = "",
    bounds: tuple[float | None, float | None] = (None, None),
    how: str = "linear",
    map_free_judgement: bool = False,
    include: list[str] | None = None,
    questions: dict[str, tuple[str, str]] | None = None,
    recorded_only: tuple[str, ...] = (),
) -> Result:
    """Section 2 (c) for one parameter (or slice set): the rows of elicitations.csv for it under one pre-registration (`include`:
    the elicitation ids the derivation names; every answered row must be among them)."""
    if how not in POOLS:
        linear_pool([(0, 0, 0)], how)  # raises
    if registered_at is not None and not after_anchor(registered_at):
        raise ValueError(
            f"pre-registration {prereg_sha} was registered at {registered_at}, not after the adoption commit "
            f"({ANCHOR_TIME}): (b) and (c) apply only to registrations after it"
        )
    mine = [Answer.from_row(r) for r in rows if r["param_id"] == param_id and r["prereg_sha"] == prereg_sha]
    if questions is not None:
        check_questions(mine, param_id, questions, recorded_only)
    bad = [a.elicitation_id for a in mine if a.status not in STATUSES]
    if bad:
        raise ValueError(f"rows {bad}: status not answered or declined; no expert is dropped (decliners are logged as declined)")
    answered = [a for a in mine if a.status == "answered"]
    keys = [a.expert_key for a in answered]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    if dup:
        raise ValueError(f"experts {dup} answered more than once: one answer per expert (equal weight)")
    if include is not None:
        left = sorted({a.elicitation_id for a in answered} - set(include))
        if left:
            raise ValueError(f"answered rows {left} are left out of the pool: every elicited expert gets equal weight, none is dropped")
    if any(a.low is not None or a.mode is not None for a in mine if a.status == "declined"):
        raise ValueError("a declined row carries numbers")
    if not answered:
        raise ValueError(f"no answered rows for {param_id} under {prereg_sha}")
    for a in answered:
        if a.low is None or a.mode is None or a.high is None:
            raise ValueError(f"{a.elicitation_id}: an answered row needs q_low, q_mode and q_high")
        lo, m, hi = resolve_map(a.map_fn)(a.low, a.mode, a.high)
        if not lo <= m <= hi or (bounds[0] is not None and lo < bounds[0]) or (bounds[1] is not None and hi > bounds[1]):
            raise ValueError(
                f"{a.elicitation_id}: the mapped answer {(lo, m, hi)} is not low <= mode <= high within the bounds {bounds}: refused before the fit"
            )
        a.mode = m
        s = seed_score(a.seed_hits)
        if s is not None and 2 * s[0] < s[1]:
            lo, m, hi = stretch(lo, m, hi)
            a.stretched = True
        a.interval = (lo, m, hi)
        a0, _, a2 = fit_pert(lo, m, hi)  # the 5-95 read as a 10-90
        a.fitted = (a0 if bounds[0] is None else max(a0, bounds[0]), m, a2 if bounds[1] is None else min(a2, bounds[1]))
    missing = steps(answered, registered_at, map_free_judgement)
    grade = "D" if missing else "C"
    fh = [a for a in answered if a.first_hand]
    sh = [a for a in answered if not a.first_hand]
    present = {a.cls for a in fh}
    widen = []
    if not eligible:
        widen.append("the row is not eligible at the anchor (frozen snapshot)")
    if not set(CLASSES) <= present:
        widen.append(f"incentive class(es) missing: {', '.join(c for c in CLASSES if c not in present)}")
    if grade == "D":
        widen.append("grade D (a step is missing): a D result does not qualify")
    every = [a.fitted for a in answered if a.fitted]
    if widen or not fh:
        lo, hi = min([incumbent[0]] + [f[0] for f in every]), max([incumbent[2]] + [f[2] for f in every])
        return Result(lo, incumbent[1], hi, grade, f"{LABEL_WIDEN}: " + "; ".join(widen or ["no first-hand answer"]), missing, widen, answered)
    lo, c, hi = linear_pool([a.fitted for a in fh if a.fitted], how)
    lo, hi = width_floor(lo, c, hi, incumbent, unit, bounds)
    if sh:  # second-hand answers only widen
        lo, hi = min([lo] + [a.fitted[0] for a in sh if a.fitted]), max([hi] + [a.fitted[2] for a in sh if a.fitted])
    if not all(lo <= a.mode <= hi for a in answered if a.mode is not None):
        raise ValueError("the result must contain every expert's mode")
    return Result(lo, c, hi, grade, LABEL_C, missing, widen, answered)


# --- (b): judgement incumbents ----------------------------------------------------------------------------------------------------

# Testimony is read from a register by source id (D-RS-RULE-03f, R2-02b): evidence/tables/testimony_sources.csv. A source not in it
# whose evidence row looks like testimony is refused for (b): its source_type is empty, is 'other', or matches TESTIMONY_TYPE, or its
# source_title matches TESTIMONY_TITLE. Every other source_type is a document, except a news / trade-press row (NEWS_TYPE below),
# which is a document only on its recorded quantity basis (R2-02d).
TESTIMONY_TABLE = ROOT / "evidence" / "tables" / "testimony_sources.csv"
TESTIMONY_COLUMNS = ["source_id", "source_key", "testimony", "incentive_class", "interested_party", "basis"]
TESTIMONY_TYPE = re.compile(
    r"interview|statement|testimony|conversation|\bcall\b|podcast|transcript|q&a|remarks|briefing|"
    r"activity record|forum|speech|hearing",
    re.I,
)
TESTIMONY_TITLE = re.compile(
    r"interview|transcript|earnings call|remarks|\btells\b|\bsays\b|\bsaid\b|q&a|conversation|podcast|"
    r"testimony|statement|briefing|speech",
    re.I,
)
# D-RS-RULE-03h (R2-02c): the explicit list of source_type terms that make a source not in the register a document; a type
# matches when one of these occurs in it as a whole word or phrase (after lower-casing), e.g. 'annual report/10-k', 'news
# (wire)', 'peer-reviewed conference paper (spie)'. Not on it, so refused for (b) unless registered: primary, secondary,
# secondhand, other, derivation / derived / computed, local file, forum, an empty type, and anything not listed.
DOCUMENT_TYPES = (
    "news",
    "press",
    "trade press",
    "press release",
    "company release",
    "state media",
    "news relay",
    "patent",
    "annual report",
    "half-year report",
    "quarterly report",
    "securities report",
    "filing",
    "company filing",
    "regulatory filing",
    "10-k",
    "10-q",
    "20-f",
    "8-k",
    "6-k",
    "prospectus",
    "earnings slides",
    "oem presentation",
    "official statistics",
    "official trade statistics",
    "government statistics",
    "customs statistics",
    "dataset",
    "data download",
    "regulation",
    "us regulation",
    "statute",
    "bill text",
    "legislative record",
    "federal register",
    "legal text",
    "proclamation",
    "government document",
    "government press release",
    "government approval",
    "announcement",
    "journal paper",
    "journal article",
    "paper",
    "conference paper",
    "spie paper",
    "thesis",
    "book",
    "standard",
    "regulator/iso",
    "report",
    "analyst report",
    "broker report",
    "think-tank report",
    "think tank report",
    "think tank",
    "industry research",
    "eia report",
    "law-firm note",
    "company research note",
    "market research",
    "oem web page",
    "web page",
    "market page",
    "vendor spec",
    "manufacturer document",
    "datasheet",
    "manual",
    "job posting",
)
_DOCUMENT = re.compile(r"(?<![\w-])(" + "|".join(re.escape(t) for t in sorted(DOCUMENT_TYPES, key=len, reverse=True)) + r")(?![\w-])", re.I)
LABEL_UNLISTED = "source not in testimony_sources.csv and not a listed document type (or titled as testimony)"


def read_testimony(path: Path | str | None = None) -> dict[str, dict]:
    """source id -> its register row (testimony as bool). Checked: the columns, one row per source id, testimony true/false, a
    testimony row's incentive class in B_CLASSES, interested_party y/n."""
    with open(path or TESTIMONY_TABLE, newline="") as fh:
        rd = csv.DictReader(fh)
        if rd.fieldnames != TESTIMONY_COLUMNS:
            raise ValueError(f"testimony_sources.csv columns {rd.fieldnames}, expected {TESTIMONY_COLUMNS}")
        rows = list(rd)
    out: dict[str, dict] = {}
    for r in rows:
        sid = r["source_id"].strip()
        if not sid or sid in out:
            raise ValueError(f"testimony_sources.csv: source id {sid!r} empty or listed twice")
        if r["testimony"] not in ("true", "false") or r["interested_party"] not in ("y", "n") or not r["source_key"].strip():
            raise ValueError(f"testimony_sources.csv: {sid}: testimony true/false, interested_party y/n and a source_key are required")
        t = r["testimony"] == "true"
        # B_CLASSES, the classes the (b) rule pools (b_problems): an analyst's or researcher's statement is testimony of class
        # "analyst" here as on a news row's quantity basis (D-PILZ-MERGE-NAMING-02); never a (c) expert class
        if t and r["incentive_class"] not in B_CLASSES:
            raise ValueError(f"testimony_sources.csv: {sid}: a testimony source needs an incentive class in {B_CLASSES}")
        out[sid] = {**r, "testimony": t}
    return out


# R2-02d (D-RS-RULE-03k; D-RS-R2D-01): a news article whose quantity rests on what people said (named or anonymous,
# quoted or relayed) is testimony, whatever the outlet or title; it is a document only when the quantity comes from records or data
# the article cites. A row is news-scoped when its source_type names news, trade press, press (not a press / news release, the
# issuer's own document), state media, media, a newspaper or a magazine as a whole word or phrase. Its treatment is read per row
# from evidence/tables/quantity_basis.csv (append-only; a correction supersedes one basis_id): records -> a document; said ->
# testimony, with the row's incentive class, interested flag and speaker key; unknown, or no row -> testimony with no class
# (refused for (b): the conservative default).
# D-RS-R2D-01b (R2D-F01): the type is read with hyphens and underscores as spaces ("trade-press", "trade_press"), and wire, newswire,
# journalism, broadcast and outlet-named types ("Reuters report", "TV report") are news too. A news-scoped type is never a document
# by its type (is_document excludes it), whatever DOCUMENT_TYPES word ("report", ...) it also holds.
NEWS_TYPE = re.compile(
    r"(?<![\w-])(trade press|state media|newspaper|magazine|media|news(?!\s*release)|press(?!\s*release)|"
    r"newswire|wire|journalism|journalists?|tv|television|broadcast(?:er|ing)?|radio|reuters|"
    r"bloomberg(?!\s*nef)|nikkei|financial times|wsj|wall street journal|caixin|scmp|xinhua|yonhap|ap|associated press|afp|"
    r"cnbc)"
    r"(?![\w-])",
    re.I,
)
QUANTITY_BASIS_TABLE = ROOT / "evidence" / "tables" / "quantity_basis.csv"
QUANTITY_BASIS_COLUMNS = [
    "basis_id",
    "evidence_id",
    "basis",
    "incentive_class",
    "interested_party",
    "speaker_key",
    "reason",
    "quote_basis",
    "decision",
    "supersedes",
]
BASES = ("said", "records", "unknown")
LABEL_NEWS = (
    "news / trade-press row whose quantity rests on what people said, or whose basis is not classified from its quote "
    "(R2-02d): testimony with no recorded incentive class"
)


def is_news(source_type: str) -> bool:
    """A news / trade-press row (NEWS_TYPE): document or testimony is decided by its quantity basis, not by its type or title."""
    return bool(NEWS_TYPE.search(re.sub(r"[-_]", " ", (source_type or "").strip())))


_REAL_QUANTITY_BASIS = QUANTITY_BASIS_TABLE
EVIDENCE_TABLE = ROOT / "evidence" / "tables" / "evidence.csv"


_TYPES_CACHE: dict[tuple, dict[str, str]] = {}


def evidence_types(path: Path | str | None = None) -> dict[str, str]:
    """evidence id -> source_type, from evidence.csv; cached per process by the file's path, size and mtime (D-RS-R2D-01e)."""
    p = Path(path or EVIDENCE_TABLE)
    st = p.stat()
    key = (str(p.resolve()), st.st_size, st.st_mtime_ns)
    if key not in _TYPES_CACHE:
        with open(p, newline="") as fh:
            _TYPES_CACHE.clear()
            _TYPES_CACHE[key] = {r["evidence_id"]: r["source_type"] for r in csv.DictReader(fh)}
    return _TYPES_CACHE[key]


def read_quantity_basis(path: Path | str | None = None, types: dict[str, str] | None = None) -> dict[str, dict]:
    """evidence id -> its in-force quantity_basis.csv row. Checked: the columns, a unique basis_id, basis in BASES, a class only
    on a 'said' row and in B_CLASSES, interested_party y / n / empty, a reason, the quote's words for said / records, a decision,
    supersedes naming one earlier basis_id, and one in-force row per evidence id (rows not superseded). With `types` (evidence id
    -> source_type; read from evidence.csv when the project's own table is read), every evidence id must exist and be
    news-scoped (D-RS-R2D-01b)."""
    p = Path(path or QUANTITY_BASIS_TABLE)
    if types is None and p.resolve() == Path(_REAL_QUANTITY_BASIS).resolve():
        types = evidence_types()
    with open(p, newline="") as fh:
        rd = csv.DictReader(fh)
        if rd.fieldnames != QUANTITY_BASIS_COLUMNS:
            raise ValueError(f"quantity_basis.csv columns {rd.fieldnames}, expected {QUANTITY_BASIS_COLUMNS}")
        rows = list(rd)
    seen: dict[str, dict] = {}
    for r in rows:
        bid, eid = r["basis_id"].strip(), r["evidence_id"].strip()
        if not bid or bid in seen or not eid:
            raise ValueError(f"quantity_basis.csv: basis id {bid!r} empty or listed twice, or no evidence id")
        if r["basis"] not in BASES:
            raise ValueError(f"quantity_basis.csv: {bid}: basis {r['basis']!r} not in {BASES}")
        if r["incentive_class"] and (r["basis"] != "said" or r["incentive_class"] not in B_CLASSES):
            raise ValueError(f"quantity_basis.csv: {bid}: an incentive class only on a 'said' row, one of {B_CLASSES}")
        if not r["decision"].strip():
            raise ValueError(f"quantity_basis.csv: {bid}: the decision (D-number) is required")
        if types is not None and (eid not in types or not is_news(types[eid])):
            raise ValueError(f"quantity_basis.csv: {bid}: {eid} is not an evidence row, or not news-scoped")
        if r["interested_party"] not in ("y", "n", ""):
            raise ValueError(f"quantity_basis.csv: {bid}: interested_party y / n / empty")
        if not r["reason"].strip() or (r["basis"] != "unknown" and not r["quote_basis"].strip()):
            raise ValueError(f"quantity_basis.csv: {bid}: a reason, and the quote's words for a said / records row, are required")
        sup = r["supersedes"].strip()
        if sup and (sup not in seen or seen[sup]["evidence_id"].strip() != eid):
            raise ValueError(f"quantity_basis.csv: {bid}: supersedes {sup!r}, not an earlier row of the same evidence id")
        seen[bid] = r
    gone = {r["supersedes"].strip() for r in rows if r["supersedes"].strip()}
    out: dict[str, dict] = {}
    for bid, r in seen.items():
        if bid in gone:
            continue
        eid = r["evidence_id"].strip()
        if eid in out:
            raise ValueError(f"quantity_basis.csv: two in-force rows for {eid} ({out[eid]['basis_id']}, {bid}): supersede one")
        out[eid] = r
    return out


def is_document(source_type: str, source_title: str = "") -> bool:
    """For a source not in the register: a document only if its type is on DOCUMENT_TYPES, it is not news-scoped (a news row is a
    document only on its quantity basis, R2-02d) and neither its type nor its title reads as testimony (D-RS-RULE-03h)."""
    t = (source_type or "").strip()
    return bool(_DOCUMENT.search(t)) and not is_news(t) and not TESTIMONY_TYPE.search(t) and not TESTIMONY_TITLE.search(source_title or "")


def looks_like_testimony(source_type: str, source_title: str = "") -> bool:
    """Not a document by is_document: refused for (b) unless the register lists it."""
    return not is_document(source_type, source_title)


def b_source(
    evidence_id: str,
    grade: str,
    low: float,
    central: float,
    high: float,
    source_id: str,
    source_type: str,
    source_title: str = "",
    keys: list[str] | None = None,
    register: dict[str, dict] | None = None,
    basis: dict[str, dict] | None = None,
) -> Source:
    """A (b) source from an evidence row: testimony, incentive class and source key from the register by source id; then a news /
    trade-press row by its quantity basis (R2-02d: records -> a document; said -> testimony of the row's class; unknown or no
    row -> testimony with no class, refused); a source not in the register that looks like testimony is marked unlisted
    (refused by b_problems)."""
    reg = read_testimony() if register is None else register
    keys = list(keys or [])
    r = reg.get(source_id)
    if is_news(source_type) and not (r is not None and r["testimony"]):
        qb = read_quantity_basis() if basis is None else basis
        q = qb.get(evidence_id)
        b = q["basis"] if q is not None else "unknown"
        if r is not None:
            keys.append(f"src:key {r['source_key'].strip().lower()}")
        if b in ("records", "said") and q["speaker_key"].strip():  # a firm is one source on records rows too (D-RS-R2D-01f)
            keys.append(f"src:key {q['speaker_key'].strip().lower()}")
        if b == "records":
            return Source(evidence_id, grade, low, central, high, source_id, keys, news=b)
        said = b == "said"
        return Source(
            evidence_id,
            grade,
            low,
            central,
            high,
            source_id,
            keys,
            True,
            q["incentive_class"] if said else "",
            interested=said and q["interested_party"] == "y",
            news=b,
        )
    if r is not None:
        return Source(
            evidence_id,
            grade,
            low,
            central,
            high,
            source_id,
            keys + [f"src:key {r['source_key'].strip().lower()}"],
            r["testimony"],
            r["incentive_class"] if r["testimony"] else "",
            interested=r["testimony"] and r["interested_party"] == "y",
        )
    return Source(evidence_id, grade, low, central, high, source_id, keys, unlisted=looks_like_testimony(source_type, source_title))


@dataclass
class Source:
    """A source stating a quantity on the row's basis: its range and central, its source id (sources.csv), any further
    independence keys (which only add merges), and for testimony (interviews, statements) its incentive class, both read from
    the evidence record."""

    evidence_id: str
    grade: str
    low: float
    central: float
    high: float
    source_id: str
    keys: list[str] = field(default_factory=list)
    testimony: bool = False
    cls: str = ""
    unlisted: bool = False  # looks like testimony but is not in testimony_sources.csv: refused for (b)
    interested: bool = False  # interested-party testimony (the register): only widens, never counts toward (b)
    news: str = ""  # a news / trade-press row's quantity basis (records / said / unknown, R2-02d); "" if not news


def _counts(s: Source) -> bool:
    return s.grade in ("A", "B", "C") and not s.interested


def b_units(sources: list[Source]) -> dict[str, int]:
    """evidence id -> independent unit, for the grade-C-or-better sources: one source id (or a matching stated key) is one unit
    (the existing union-find); on top of that, testimony of one incentive class is one unit (class adds to independence)."""
    from pipeline.evkit.hillclimb import GradedClaim, independence_groups

    good = [s for s in sources if _counts(s)]
    if any(not s.source_id for s in good):
        raise ValueError("a (b) source needs its source id (sources.csv)")
    g = independence_groups([GradedClaim(s.evidence_id, s.grade, s.low, s.high, f"src:id {s.source_id}", aliases=tuple(s.keys)) for s in good])
    parent = {s.evidence_id: s.evidence_id for s in good}

    def find(x: str) -> str:
        while parent[x] != x:
            x = parent[x]
        return x

    for i, s in enumerate(good):
        for t in good[i + 1 :]:
            if g[s.evidence_id] == g[t.evidence_id] or (s.testimony and t.testimony and s.cls and s.cls == t.cls):
                parent[find(t.evidence_id)] = find(s.evidence_id)
    roots: dict[str, int] = {}
    return {s.evidence_id: roots.setdefault(find(s.evidence_id), len(roots)) for s in good}


def b_problems(sources: list[Source]) -> list[str]:
    """Why sources do not replace an eligible row under (b) ([] if they do): fewer than two independent grade-C sources, or
    testimony without a recorded incentive class or all of one class."""
    good = [s for s in sources if _counts(s)]
    unit = b_units(sources)
    out = []
    if any(s.unlisted for s in good):
        out.append(LABEL_UNLISTED + ": " + ", ".join(s.evidence_id for s in good if s.unlisted))
    if any(s.news in ("said", "unknown") and s.cls not in B_CLASSES for s in good):
        out.append(LABEL_NEWS + ": " + ", ".join(s.evidence_id for s in good if s.news in ("said", "unknown") and s.cls not in B_CLASSES))
    if any(s.testimony and s.cls not in B_CLASSES and s.news not in ("said", "unknown") for s in good):
        out.append("testimony without a recorded incentive class")
    if len(set(unit.values())) < 2:
        tm = [s for s in good if s.testimony]
        if len(tm) >= 2 and len({s.cls for s in tm}) < 2 and len({s.source_id for s in tm}) >= 2:
            out.append("testimony from one incentive class only")
        else:
            out.append("one independent grade-C source only" if good else "no grade-C source")
    return out


def replace_b(
    sources: list[Source],
    incumbent: tuple[float, float, float],
    *,
    eligible: bool,
    registered_at: str | None,
    unit: str = "",
    bounds: tuple[float | None, float | None] = (None, None),
) -> Result:
    """Section 2 (b): two or more independent grade-C (or better) sources replace an eligible row; else widen only."""
    if not after_anchor(registered_at):
        raise ValueError("(b) applies only to registrations after the adoption commit: give the registration time")
    for s in sources:
        if not s.low <= s.central <= s.high:
            raise ValueError(f"{s.evidence_id}: not low <= central <= high")
    good = [s for s in sources if _counts(s)]
    widen = ([] if eligible else ["the row is not eligible at the anchor (frozen snapshot)"]) + b_problems(sources)
    if widen:
        lo = min([incumbent[0]] + [s.low for s in sources])
        hi = max([incumbent[2]] + [s.high for s in sources])
        return Result(lo, incumbent[1], hi, "D", f"{LABEL_WIDEN}: " + "; ".join(widen), [], widen)
    lo, hi = min(s.low for s in good), max(s.high for s in good)
    lo, hi = min([lo] + [s.low for s in sources if s.interested]), max([hi] + [s.high for s in sources if s.interested])  # widen only
    c = statistics.median(s.central for s in good)
    lo, hi = width_floor(lo, c, hi, incumbent, unit, bounds)
    return Result(lo, c, hi, "C", LABEL_B, [], [])


# --- slices -------------------------------------------------------------------------------------------------------------------------


def _short(name: str) -> str:
    return name.rsplit(".", 1)[-1]


def slice_update(
    op: str, slices: dict[str, float], result: Result, *, name: str = "", value: float | None = None, weights: dict[str, float] | None = None
) -> tuple[dict[str, float], dict[str, float] | None]:
    """A slice row set (e.g. svc.scanner_q1.setup.p_low/central/high/one, full ids or short names) under (c): re-anchor (low/high
    = the pool's support ends, central = the median mode), re-weight (scenario weights, kept as weights: no slice is drawn or
    averaged), retire (only a slice no expert's 90% interval contains; p_one never), or add (a slice inside the pool's support).
    Only on a qualifying (c) result. Returns (slices, weights)."""
    if op not in SLICE_OPS:
        raise ValueError(
            f"slice operation {op!r} refused: slices are re-anchored, re-weighted, retired or added, never drawn or "
            "averaged (drawing p is a section 4 structural deviation, outside the range rule)"
        )
    if result.label != LABEL_C:
        raise ValueError(f"the result is not a qualifying elicitation ({result.label}): slices change only under (c)")
    out = dict(slices)
    if op == "re-anchor":
        by = {"p_low": result.low, "p_central": result.central, "p_high": result.high}
        hit = [k for k in out if _short(k) in ANCHORED]
        if not hit:
            raise ValueError(f"no slice named {ANCHORED} among {sorted(out)}")
        for k in hit:
            out[k] = by[_short(k)]
        return out, weights
    if op == "re-weight":
        if not weights or set(weights) - set(out) or any(w < 0 for w in weights.values()) or not math.isclose(sum(weights.values()), 1):
            raise ValueError("re-weighting needs non-negative weights on existing slices that sum to 1")
        if any(_short(k) in NEVER_RETIRED and w == 0 for k, w in weights.items()):
            raise ValueError("a zero weight on p_one retires it: p_one is never retired")
        return out, dict(weights)
    if op == "retire":
        if _short(name) in NEVER_RETIRED:
            raise ValueError(f"{name} is never retired: it stays as the bound check (gate_fails)")
        if name not in out:
            raise ValueError(f"no slice {name!r} among {sorted(out)}")
        x = out[name]
        inside = [a.expert_key for a in result.answers if a.interval and a.interval[0] <= x <= a.interval[2]]
        if inside:
            raise ValueError(f"slice {name} = {x:g} is inside the 90% interval of {inside}: it is not retired")
        if not result.answers:
            raise ValueError("no expert answers to check the slice against")
        out.pop(name)
        return out, weights
    if value is None or not name or name in out or not result.low <= value <= result.high:
        raise ValueError("an added slice needs a new name and a value inside the pool's support")
    out[name] = value
    return out, weights
