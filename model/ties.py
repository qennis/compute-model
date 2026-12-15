"""Comparisons at a threshold that decide a share of draws (FIX-025).

A delay in months, or a difference of two delays, is compared with a threshold or with another delay through these functions, so a
difference within `model.share_tie_tol` months counts as a tie and falls on the same side on every platform. A tolerance of 0 (variant
share_tie_exact) is the exact comparison."""


def tol(cfg) -> float:
    """The tolerance in months the config sets (model.share_tie_tol); a config without it compares exactly."""
    return float((cfg or {}).get("model", {}).get("share_tie_tol", 0.0))


def gt(a, b, t: float = 0.0):
    """a > b, a tie within t not counting."""
    return a > b + t


def ge(a, b, t: float = 0.0):
    """a >= b, a tie within t counting."""
    return a >= b - t


def lt(a, b, t: float = 0.0):
    """a < b, a tie within t not counting."""
    return a < b - t


def le(a, b, t: float = 0.0):
    """a <= b, a tie within t counting."""
    return a <= b + t
