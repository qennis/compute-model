"""The Information key (D-RS-TI-01d 1, TI-R2-01): the HBM in-force report reads the 7M on successors, whether a derivation cites the
original id (read in force) or the successor directly."""

from pipeline.evidence.inforce import resolve, steps_from
from pipeline.restructure.stg_hbm_report import CARRIES_7M, seven_of


def test_seven_is_read_on_successors_cited_directly_or_through_the_original():
    orig = next(iter(CARRIES_7M))
    step = steps_from([(orig + "-l1", {"supersedes": orig}), (orig + "-l2", {"supersedes": orig + "-l1"})])
    succ = resolve(orig, step)
    assert succ == [orig + "-l2"]
    seven_ids = {j for k in CARRIES_7M for j in [k] + resolve(k, step)}
    # cited through the original id (resolved in force)
    assert seven_of(succ, {succ[0]: orig}, seven_ids) == succ
    # cited directly as the successor (no original in orig_of): still the 7M
    assert seven_of(succ, {succ[0]: succ[0]}, seven_ids) == succ
    # a row outside CARRIES_7M and its chains is not
    assert seven_of(["RHBM2-999"], {"RHBM2-999": "RHBM2-999"}, seven_ids) == []
