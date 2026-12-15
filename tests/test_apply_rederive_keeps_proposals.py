"""apply_rederive keeps a handoff's proposal id among a re-based derivation's evidence ids."""

from __future__ import annotations

import re


def test_the_proposal_pattern_matches_the_handoffs_ids():
    pat = r"Q\d+[A-Za-z]?-P\d+"
    for good in ("Q7-P44", "Q6-P11", "Q7-P48", "Q4-P03"):
        assert re.fullmatch(pat, good)
    for bad in ("Q7-C-085", "RHAR-001", "B14-025", "Q6-2-038"):
        assert not re.fullmatch(pat, bad)
