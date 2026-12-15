"""Scoring for a structured expert elicitation under Cooke's classical model (Cooke 1991; Hanea, Nane et al. guidance).

Each expert gives the 5%, 50% and 95% quantiles of every question. Seed (calibration) questions have known answers; target
questions are the parameters to be elicited.
- Calibration: over the N seed questions, the share of realisations in each inter-quantile bin, s, against p = (.05, .45, .45, .05);
  C = 1 - F_chi2(3)(2 N I(s, p)), with I the relative information (Kullback-Leibler) of s with respect to p.
- Information: each expert's piecewise-uniform density (mass .05/.45/.45/.05 between the quantiles and the intrinsic range) against a
  uniform background on the question's intrinsic range (the smallest interval holding every expert's 5-95% quantiles and the
  realisation, widened by 10% each side), averaged over seed questions; log scale for questions marked `log`.
- Weights: w = C x I for experts with C >= alpha, else 0. The decision maker (DM) is the weighted mixture of the experts' CDFs;
  alpha is chosen to maximise the DM's own C x I on the seeds, as a virtual expert. An equal-weight DM is reported beside it.

Usage: python -m pipeline.validation.cooke [--module equipment|west] [--answers FILE] [--selftest]
answers.csv columns: expert, question_id, q05, q50, q95 ; questions from validation/elicitation/questionnaire.yaml. Each module
(D-HC-03) is scored on its own seeds and experts: --module west reads answers_west.csv and writes expert_scores_west.csv and
decision_maker_west.csv; the equipment module keeps the unsuffixed names.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import chi2

ROOT = Path(__file__).resolve().parents[2]
P = np.array([0.05, 0.45, 0.45, 0.05])
OVERSHOOT = 0.10


def _bin(x: float, q: tuple[float, float, float]) -> int:
    return 0 if x < q[0] else 1 if x < q[1] else 2 if x < q[2] else 3


def calibration(bins: list[int]) -> float:
    """Cooke's calibration score: the p-value of an expert's interquantile bin counts against 5/45/45/5."""
    n = len(bins)
    s = np.bincount(bins, minlength=4) / n
    with np.errstate(divide="ignore", invalid="ignore"):
        info = float(np.nansum(np.where(s > 0, s * np.log(s / P), 0.0)))
    return float(1 - chi2.cdf(2 * n * info, df=3))


def intrinsic_range(qs: list[tuple[float, float, float]], realisation: float | None) -> tuple[float, float]:
    """The question's intrinsic range: all experts' quantiles and the realisation, widened by the overshoot."""
    lo = min([q[0] for q in qs] + ([realisation] if realisation is not None else []))
    hi = max([q[2] for q in qs] + ([realisation] if realisation is not None else []))
    w = hi - lo if hi > lo else max(abs(hi), 1.0)
    return lo - OVERSHOOT * w, hi + OVERSHOOT * w


def information(q: tuple[float, float, float], rng: tuple[float, float]) -> float:
    """Cooke's information score of one expert's quantiles relative to the uniform on the range."""
    L, U = rng
    edges = [L, q[0], q[1], q[2], U]
    widths = np.maximum(np.diff(edges), 1e-12)
    return float(math.log(U - L) + np.sum(P * np.log(P / widths)))


def _cdf(q: tuple[float, float, float], rng: tuple[float, float], x: np.ndarray) -> np.ndarray:
    return np.interp(x, [rng[0], q[0], q[1], q[2], rng[1]], [0, 0.05, 0.5, 0.95, 1.0])


def dm_quantiles(qs: list[tuple[float, float, float]], w: np.ndarray, rng: tuple[float, float]) -> tuple[float, float, float]:
    """The 5/50/95% quantiles of the weighted decision maker's mixture."""
    x = np.linspace(rng[0], rng[1], 4001)
    F = sum(wi * _cdf(q, rng, x) for q, wi in zip(qs, w)) / w.sum()
    return tuple(float(np.interp(p, F, x)) for p in (0.05, 0.5, 0.95))  # type: ignore[return-value]


def score(answers: pd.DataFrame, questions: dict) -> dict:
    """Cooke's classical model: each expert's calibration, information and weight, and the decision maker."""
    tr = lambda qid, v: np.log(v) if questions[qid].get("scale") == "log" else v
    seeds = [qid for qid, q in questions.items() if q["kind"] == "seed"]
    experts = sorted(answers.expert.unique())
    A = {(r.expert, r.question_id): (tr(r.question_id, r.q05), tr(r.question_id, r.q50), tr(r.question_id, r.q95)) for r in answers.itertuples()}
    real = {qid: tr(qid, questions[qid]["answer"]) for qid in seeds}
    rngs = {qid: intrinsic_range([A[e, qid] for e in experts if (e, qid) in A], real.get(qid)) for qid in questions}
    rows = []
    for e in experts:
        bins = [_bin(real[qid], A[e, qid]) for qid in seeds if (e, qid) in A]
        info = np.mean([information(A[e, qid], rngs[qid]) for qid in seeds if (e, qid) in A])
        rows.append(dict(expert=e, n_seeds=len(bins), calibration=calibration(bins), information=float(info)))
    E = pd.DataFrame(rows)

    def dm_score(alpha: float) -> tuple[float, np.ndarray]:
        w = np.where(E.calibration >= alpha, E.calibration * E.information, 0.0)
        if w.sum() == 0:
            return -1.0, w
        bins, infos = [], []
        for qid in seeds:
            qs = [A[e, qid] for e in experts]
            d = dm_quantiles(qs, w, rngs[qid])
            bins.append(_bin(real[qid], d))
            infos.append(information(d, rngs[qid]))
        return calibration(bins) * float(np.mean(infos)), w

    best = max(([0.0] + sorted(E.calibration.unique())), key=lambda a: dm_score(a)[0])
    _, w = dm_score(best)
    E["weight"] = w / w.sum() if w.sum() else w
    targets = [qid for qid, q in questions.items() if q["kind"] == "target"]
    out = []
    for qid in targets:
        qs = [A[e, qid] for e in experts if (e, qid) in A]
        ws = np.array([E.set_index("expert").weight[e] for e in experts if (e, qid) in A])
        for label, wts in (("performance-weighted DM", ws), ("equal-weight DM", np.ones(len(qs)))):
            if wts.sum() == 0:
                continue
            d = dm_quantiles(qs, wts, rngs[qid])
            back = (lambda v: float(np.exp(v))) if questions[qid].get("scale") == "log" else float
            out.append(
                dict(question_id=qid, parameter=questions[qid].get("parameter", ""), decision_maker=label, q05=back(d[0]), q50=back(d[1]), q95=back(d[2]))
            )
    return dict(experts=E, alpha=best, dm=pd.DataFrame(out))


def selftest() -> None:
    """Three synthetic experts on 10 seeds: calibrated, overconfident, biased. The calibrated one must get the largest weight."""
    rng = np.random.default_rng(0)
    qs = {f"S{i}": dict(kind="seed", answer=float(rng.normal(10, 3))) for i in range(10)}
    qs["T1"] = dict(kind="target", parameter="demo")
    rows = []
    for qid, q in qs.items():
        truth = float(q.get("answer", 10.0))  # type: ignore[arg-type]
        m = truth + rng.normal(0, 2)
        rows += [
            dict(expert="calibrated", question_id=qid, q05=m - 3.3, q50=m, q95=m + 3.3),
            dict(expert="overconfident", question_id=qid, q05=m - 0.3, q50=m, q95=m + 0.3),
            dict(expert="biased", question_id=qid, q05=m + 4, q50=m + 6, q95=m + 8),
        ]
    res = score(pd.DataFrame(rows), qs)
    E = res["experts"].set_index("expert")
    print(E.round(3).to_string())
    assert E.weight.idxmax() == "calibrated", "the calibrated expert should carry the most weight"
    assert E.calibration["calibrated"] > E.calibration["overconfident"] and E.calibration["calibrated"] > E.calibration["biased"]
    print("self-test passed: alpha =", res["alpha"])


def main() -> None:
    """Command line: score one elicitation module's experts."""
    from pipeline.validation.elicitation_package import MODULES, module_questions, paths

    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--module",
        choices=MODULES,
        default="equipment",
        help="score one module's experts on that module's seeds only (D-HC-03); default answers file per module",
    )
    ap.add_argument("--answers", default=None)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    qdoc = yaml.safe_load(open(ROOT / "validation" / "elicitation" / "questionnaire.yaml"))
    questions = {q["id"]: q for q in module_questions(qdoc, a.module)}
    answers = pd.read_csv(a.answers or paths(a.module)["answers"])
    res = score(answers[answers.question_id.isin(questions)], questions)
    out, s = ROOT / "validation" / "elicitation", "" if a.module == "equipment" else f"_{a.module}"
    res["experts"].to_csv(out / f"expert_scores{s}.csv", index=False)
    res["dm"].to_csv(out / f"decision_maker{s}.csv", index=False)
    print(res["experts"].to_string(), "\nalpha:", res["alpha"])
    print(res["dm"].to_string())


if __name__ == "__main__":
    main()
