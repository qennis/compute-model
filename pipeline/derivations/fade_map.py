"""The fade elicitation protocol's mapping code (DRAFT, not registered; CONVENTIONS.md section 2 (c) 3; D-RS-RULE-03b).

Everything a derivation needs after the answers are in is fixed here before registration, so no free judgement is left: the
parameter ids, the incumbent slice values the floor reads, the bounds, the maps from each question's basis to the parameter's,
and the seed-scoring rule. Every map is a fixed transformation; an observable with no fixed map is recorded and never mapped
(docs/elicitation/fade/questions.yaml: F2, F3, F4, F6, F7). At registration the sha256 of this file goes into the plan
(docs/elicitation/fade/README.txt).

The p slices: answers to F5 (the share of set-ups restored to spec without the OEM) are mapped to p = 1 - share (ends reversed),
pooled under rule (c) on the p basis with bounds 0-1 (the floor on min(p, 1 - p), note 202), and the slices re-anchored with
elicitation.slice_update (methods.elicited_slice): p_low = the pool's lower support end, p_central = the median mode, p_high = the
upper support end. p_one is never retired.
"""

from __future__ import annotations

from pipeline.derivations.elicitation import register_map

SLICE_SET = "svc.scanner_q1.setup.p"  # the param_id of F5 rows in elicitations.csv (a slice set, not a row)
SLICES = {"low": "svc.scanner_q1.setup.p_low", "central": "svc.scanner_q1.setup.p_central", "high": "svc.scanner_q1.setup.p_high"}
P_ONE = "svc.scanner_q1.setup.p_one"
INCUMBENT = {"low": 0.1, "central": 0.4, "high": 0.7}  # the slices' values when this file is registered (checked at application)
BOUNDS = (0.0, 1.0)
LAMBDA_Q = "svc.scanner_q1.setup.lambda_q"
RECORDED_ONLY = ("F2", "F3", "F4", "F6", "F7")


def incumbent() -> tuple[float, float, float]:
    """The incumbent (low, central, high) the slices are compared with."""
    return INCUMBENT["low"], INCUMBENT["central"], INCUMBENT["high"]


@register_map
def map_f5(low: float, mode: float, high: float) -> tuple[float, float, float]:
    """F5, the share of set-ups restored without the OEM, to p (not restored): 1 - share, ends reversed."""
    if not (0 <= low <= mode <= high <= 1):
        raise ValueError(f"F5: a share needs 0 <= low <= mode <= high <= 1: {(low, mode, high)}")
    return 1 - high, 1 - mode, 1 - low


@register_map
def map_f1(low: float, mode: float, high: float) -> tuple[float, float, float]:
    """F1, events per tool-year, to lambda_q (events per tool-quarter): divide by 4."""
    if not (0 <= low <= mode <= high):
        raise ValueError(f"F1: a rate needs 0 <= low <= mode <= high: {(low, mode, high)}")
    return low / 4, mode / 4, high / 4


QUESTIONS = {"F5": (SLICE_SET, "pipeline.derivations.fade_map:map_f5"), "F1": (LAMBDA_Q, "pipeline.derivations.fade_map:map_f1")}


def seed_hit(low: float, high: float, answer: float | tuple[float, float]) -> bool:
    """Whether an expert's 90% interval [low, high] holds a seed's answer: a point answer lies in it; an answer that is a range
    (e.g. 1-2 a week) counts as its midpoint."""
    x = (answer[0] + answer[1]) / 2 if isinstance(answer, tuple) else answer
    return low <= x <= high


def seed_hits(intervals: list[tuple[float, float]], answers: list[float | tuple[float, float]]) -> str:
    """The seed_hits column ("k/n") for one expert: one interval per seed, 3-5 seeds."""
    if len(intervals) != len(answers) or not 3 <= len(answers) <= 5:
        raise ValueError("3-5 seeds, one interval per seed")
    return f"{sum(seed_hit(lo, hi, a) for (lo, hi), a in zip(intervals, answers))}/{len(answers)}"
