"""Monte Carlo error of what the reports state (FIX-054, D233). Reporting only: no model number changes.

A run's numbers are estimates from n draws. Where a report turns one into a categorical statement (a choice, a verdict against a
line) or prints it as a headline, the statement's Monte Carlo error is stated beside it, by the smallest correct method:

- a mean against a decision threshold c: SE = sd / sqrt(n) of the per-draw values (each already a paired difference of China's and
  the West's delay on common random numbers); |mean - c| < K SE (K = 2) is "too close to call" at n draws;
- a share of draws against a line t (robust 0.9, fragile 0.7, robust false 0.1, the 0.5 split): the binomial SE at the line,
  sqrt(t (1 - t) / n) (the error the share would have if it sat on the line, so a share of exactly 1 or 0 still has one); a share
  within K of them is "within Monte Carlo error" of the line;
- a quantile q (median, 5%, 95%): the distribution-free order-statistic interval X_(l) to X_(u), l and u the binomial(n, q)
  (1 - level) / 2 and (1 + level) / 2 points (1-based, u one above the upper point), which covers the true quantile with probability
  at least about `level` whatever the distribution.

FIX-025's tie tolerance (model.ties) is a different matter: it makes a comparison at a threshold platform-independent; this module
says how far an estimate is from its threshold in units of its own sampling error.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.stats import binom

K = 2.0  # the margin, in standard errors, within which an estimate is reported as not distinguishable from its threshold


def mean_se(x) -> tuple[float, float, int]:
    """(mean, Monte Carlo standard error sd / sqrt(n) with sd on n - 1 degrees of freedom, n) of per-draw values (NaN dropped)."""
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    n = len(x)
    if n == 0:
        return float("nan"), float("nan"), 0
    se = float(x.std(ddof=1) / math.sqrt(n)) if n > 1 else float("nan")
    return float(x.mean()), se, n


def close(estimate: float, threshold: float, se: float, k: float = K) -> bool:
    """True where the estimate is within k standard errors of the threshold (a missing standard error is never close)."""
    return bool(se == se and abs(estimate - threshold) < k * se)


def share_se(line: float, n: int) -> float:
    """The binomial standard error of a share of n draws at the line."""
    return math.sqrt(line * (1 - line) / n) if n > 0 else float("nan")


def share_close(p: float, line: float, n: int, k: float = K) -> bool:
    """True where a share of n draws is within k binomial standard errors (at the line) of the line."""
    return close(p, line, share_se(line, n), k)


def call(mean: float, se: float, n: int, threshold: float = 0.0, above: str = "enact", below: str = "no bill", k: float = K) -> str:
    """The choice a mean gives against a threshold (above where mean > threshold, as the plan's rule), or "too close to call" where
    the mean is within k standard errors of it."""
    if close(mean, threshold, se, k):
        return f"too close to call at {n:,} draws"
    return above if mean > threshold else below


def quantile_interval(x, q: float, level: float = 0.95) -> tuple[float, float]:
    """The distribution-free order-statistic interval for the q-quantile of the distribution x was drawn from."""
    x = np.sort(np.asarray(x, dtype=float)[~np.isnan(np.asarray(x, dtype=float))])
    n = len(x)
    if n == 0:
        return float("nan"), float("nan")
    a = (1 - level) / 2
    lo = int(binom.ppf(a, n, q))  # 1-based order statistics X_(lo), X_(hi)
    hi = int(binom.ppf(1 - a, n, q)) + 1
    lo, hi = min(max(lo, 1), n), min(max(hi, 1), n)
    return float(x[lo - 1]), float(x[hi - 1])


def verdict_lines(lo: float, hi: float, n: int, robust_share: float, fragile_share: float, k: float = K) -> list[str]:
    """The lines of the plan's robustness rule (model.verdicts.rule and robust_false) that a claim's smallest share `lo` or largest
    share `hi` over the specifications sits within Monte Carlo error of, as text: 'robust' (lo at robust_share), 'fragile' (lo at
    fragile_share), 'split' (lo at 0.5 while hi is over it, or hi at 0.5 while lo is under it), 'robust false' (hi at
    1 - robust_share). Empty where the verdict does not depend on Monte Carlo error at k standard errors."""
    out = []
    if share_close(lo, robust_share, n, k):
        out.append("robust")
    if share_close(lo, fragile_share, n, k):
        out.append("fragile")
    # the split (a majority under one spec, a minority under another) decides the verdict only where the fragile_share rule does not
    # already: lo >= fragile_share (never, with fragile_share 0.7 above 0.5)
    if lo >= fragile_share and ((share_close(lo, 0.5, n, k) and hi > 0.5) or (share_close(hi, 0.5, n, k) and lo < 0.5)):
        out.append("split")
    if share_close(hi, 1 - robust_share, n, k):
        out.append("robust false")
    return out
