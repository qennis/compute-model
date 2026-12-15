"""evkit hill-climb: the range rule (narrow, widen only, or keep) on graded claims, source independence and block yield."""

from pipeline.evkit.hillclimb import BlockYield, GradedClaim, range_rule


def gc(i, g, lo, hi, key, primary=False, **kw):
    return GradedClaim(i, g, lo, hi, key, primary, **kw)


def test_single_A_narrows():
    p = range_rule(0.5, 0.8, 0.98, [gc("a", "A", 0.925, 0.958, "SMIC 20-F")])
    assert p.action == "narrow" and (p.low, p.high) == (0.925, 0.958)


def test_one_B_secondary_widens_only():
    p = range_rule(0.5, 0.8, 0.9, [gc("b", "B", 0.3, 0.6, "Reuters")])
    assert p.action == "widen" and p.low == 0.3 and p.high == 0.9 and p.mode == 0.8


def test_two_B_same_original_do_not_count_twice():
    p = range_rule(0.5, 0.8, 0.9, [gc("b1", "B", 0.6, 0.7, "TrendForce"), gc("b2", "B", 0.6, 0.7, "TrendForce")])
    assert p.action in ("unchanged", "widen")


def test_two_independent_B_narrow():
    p = range_rule(0.1, 0.5, 0.9, [gc("b1", "B", 0.6, 0.7, "TrendForce"), gc("b2", "B", 0.62, 0.75, "Counterpoint")])
    assert p.action == "narrow" and p.low == 0.6 and p.high == 0.75


def test_conflicting_C_is_kept_and_flagged():
    p = range_rule(0.1, 0.5, 0.9, [gc("a", "A", 0.6, 0.7, "filing"), gc("c", "C", 0.2, 0.25, "blog")])
    assert p.conflicts and p.low == 0.2


def test_point_evidence_needs_margin():
    p = range_rule(0.1, 0.5, 0.9, [gc("a", "A", 0.6, 0.6, "filing")])
    assert p.action == "needs margin"


def test_block_yield_ucb():
    y = BlockYield()
    assert y.ucb("West") == 1.0
    y.record("West", 0.02)
    y.record("HBM", 0.001)
    assert y.ucb("West") > y.ucb("HBM")


# --- independence by producer (block RR) ---------------------------------------------------------------------------------
BLOOM_1 = "https://www.bloomenergy.com/news/bloom-energy-and-oracle-expand-strategic-partnership-to-deploy-up-to-2-8-gw/"
BLOOM_2 = "https://investor.bloomenergy.com/press-releases/press-release-details/2025/Oracle-and-Bloom-Energy-Collaborate/"


def _groups(*claims):
    from pipeline.evkit.hillclimb import independence_groups

    return len(set(independence_groups(list(claims)).values()))


def test_same_firm_two_urls_is_one_source():
    from pipeline.evkit.hillclimb import source_key

    a, b = source_key(BLOOM_1, ""), source_key(BLOOM_2, "")
    assert a == b == "dom:bloomenergy.com"
    assert _groups(gc("p04", "B", 0.99, 0.99, a), gc("p08", "B", 0.6, 0.6, b)) == 1
    p = range_rule(0.5, 0.8, 0.98, [gc("b1", "B", 0.6, 0.7, a), gc("b2", "B", 0.62, 0.75, b)])
    assert p.action != "narrow" and "one grade-B secondary source only" in p.note


def test_relay_of_a_firm_and_the_firms_own_page_is_one_source():
    from pipeline.evkit.hillclimb import source_key

    relay = source_key("https://www.fool.com/investing/2026/04/14/bloom-energy-stock/", "Bloom Energy (company statements)")
    assert relay.startswith("relay:")
    assert _groups(gc("p05", "B", 0.6, 0.6, relay), gc("p08", "B", 0.6, 0.6, source_key(BLOOM_1, ""))) == 1
    # the verifier's named original links a page to a relay of it, and a relay named in words to a longer description
    assert _groups(gc("x", "B", 1, 1, "relay:TrendForce"), gc("y", "B", 1, 1, "dom:digitimes.com", aliases=("TrendForce 2026-03",))) == 1


def test_two_unrelated_domains_are_two_sources():
    from pipeline.evkit.hillclimb import source_key

    a = source_key("https://www.trendforce.com/presscenter/news/20260301-1.html", "")
    b = source_key("https://www.counterpointresearch.com/insight/post-insight-x", "")
    assert _groups(gc("a", "B", 1, 1, a), gc("b", "B", 1, 1, b)) == 2
    p = range_rule(0.1, 0.5, 0.9, [gc("b1", "B", 0.6, 0.7, a), gc("b2", "B", 0.62, 0.75, b)])
    assert p.action == "narrow"


def test_producer_key_rules():
    from pipeline.evkit.hillclimb import producer_key, registrable_domain

    assert registrable_domain("news.bbc.co.uk") == "bbc.co.uk" and registrable_domain("www.mofcom.gov.cn") == "mofcom.gov.cn"
    assert registrable_domain("ir.example.com") == "example.com" and registrable_domain("x.github.io") == "x.github.io"
    # EDGAR: the filer, not the SEC; two Fluence filings are one source, another filer is another
    f1 = producer_key("https://www.sec.gov/Archives/edgar/data/1868941/000186894125000081/flnc-20250930.htm")
    f2 = producer_key("https://www.sec.gov/Archives/edgar/data/0001868941/000186894126000029/flnc-20260630.htm")
    assert f1 == f2 == "edgar:1868941"
    assert producer_key("https://www.sec.gov/Archives/edgar/data/1664703/x.htm") != f1
    # a repository host keeps the document key (no merging of unrelated producers)
    assert producer_key("https://www.prnewswire.com/news-releases/a-1.html") != producer_key("https://www.prnewswire.com/news-releases/b-2.html")
    # a Wayback copy is keyed to its original
    assert producer_key("https://web.archive.org/web/20250101000000id_/https://www.bloomenergy.com/news/x/") == "dom:bloomenergy.com"


def test_merging_never_splits():
    """Every pair the pre-RR document key (host and path) merged is still one source."""
    from pipeline.evkit.hillclimb import producer_key

    for u in (
        BLOOM_1,
        "https://www.sec.gov/Archives/edgar/data/1868941/a.htm",
        "https://www.prnewswire.com/n/a.html",
        "https://web.archive.org/web/2025/https://example.org/a",
    ):
        assert producer_key(u) == producer_key(u.replace("https://www.", "https://") + "/")
    assert _groups(gc("a", "B", 1, 1, "dom:a.com", aliases=("sha:1",)), gc("b", "B", 1, 1, "dom:b.com", aliases=("sha:1",))) == 1


# --- claim kinds (block RR) ---------------------------------------------------------------------------------------------
def test_attainable_widens_only_and_keeps_the_central():
    p = range_rule(2, 6, 16, [gc("att", "C", 0.6, 0.6, "dom:bloomenergy.com", kind="attainable")])
    assert (p.low, p.mode, p.high, p.action) == (0.6, 6, 16, "widen") and not p.conflicts
    # inside the range: nothing changes, even on grade A from two producers
    p = range_rule(2, 6, 16, [gc("a", "A", 3, 3, "dom:a.com", True, kind="attainable"), gc("b", "B", 4, 4, "dom:b.com", kind="attainable")])
    assert (p.low, p.mode, p.high, p.action) == (2, 6, 16, "unchanged")


def test_lower_bound_narrows_only_on_the_threshold_and_widens_nothing():
    lb = dict(kind="lower_bound")
    p = range_rule(1, 6, 16, [gc("a", "A", 3, 3, "dom:sec.gov", True, **lb)])
    assert (p.low, p.mode, p.high, p.action) == (3, 6, 16, "narrow")
    p = range_rule(1, 6, 16, [gc("b", "B", 3, 3, "dom:a.com", **lb)])  # one B: no
    assert (p.low, p.high, p.action) == (1, 16, "unchanged")
    p = range_rule(1, 6, 16, [gc("b1", "B", 3, 3, "dom:bloomenergy.com", **lb), gc("b2", "B", 4, 4, "dom:bloomenergy.com", **lb)])  # one producer twice: no
    assert p.low == 1
    p = range_rule(1, 6, 16, [gc("b1", "B", 3, 3, "dom:a.com", **lb), gc("b2", "B", 4, 4, "dom:b.com", **lb)])
    assert (p.low, p.action) == (3, "narrow")  # the strongest bound two independent sources both support
    p = range_rule(1, 6, 16, [gc("c1", "C", 3, 3, "dom:a.com", **lb), gc("c2", "C", 4, 4, "dom:b.com", **lb)])
    assert p.low == 1  # grade C never narrows
    p = range_rule(2, 6, 16, [gc("a", "A", 0.5, 0.5, "dom:a.com", True, **lb)])
    assert (p.low, p.high, p.action) == (2, 16, "unchanged")  # a bound below the range widens nothing


def test_bounds_in_conflict_do_not_narrow():
    lb = dict(kind="lower_bound")
    p = range_rule(1, 6, 16, [gc("a", "A", 8, 8, "dom:a.com", True, **lb)])
    assert p.low == 1 and p.conflicts and "above the central" in p.conflicts[0]
    p = range_rule(1, 6, 16, [gc("a", "A", 3, 3, "dom:a.com", True, **lb), gc("x", "D", 2, 2, "dom:x.com", kind="attainable")])
    assert p.low == 1 and any("attainable x" in c for c in p.conflicts)


def test_upper_bound_is_symmetric():
    ub = dict(kind="upper_bound")
    p = range_rule(1, 6, 16, [gc("a", "A", 12, 12, "dom:a.com", True, **ub)])
    assert (p.low, p.mode, p.high, p.action) == (1, 6, 12, "narrow")
    p = range_rule(1, 6, 16, [gc("b1", "B", 12, 12, "dom:a.com", **ub), gc("b2", "B", 10, 10, "dom:b.com", **ub)])
    assert p.high == 12
    p = range_rule(1, 6, 16, [gc("b", "B", 12, 12, "dom:a.com", **ub)])
    assert p.high == 16
    p = range_rule(1, 6, 16, [gc("a", "A", 20, 20, "dom:a.com", True, **ub)])
    assert (p.high, p.action) == (16, "unchanged")
    p = range_rule(1, 6, 16, [gc("a", "A", 5, 5, "dom:a.com", True, **ub)])
    assert p.high == 16 and p.conflicts


def test_default_kind_is_todays_rule():
    """With no kind given every claim is a point or range claim and the rule is the pre-RR one, draw for draw."""
    import random

    from pipeline.evkit.hillclimb import _two_sided_rule

    rnd = random.Random(7)
    for _ in range(400):
        claims = []
        for i in range(rnd.randint(1, 4)):
            lo = round(rnd.uniform(0.05, 1.5), 2)
            hi = lo if rnd.random() < 0.5 else round(lo + rnd.uniform(0, 0.5), 2)
            claims.append(gc(f"c{i}", rnd.choice("ABCD"), lo, hi, rnd.choice(["dom:a.com", "dom:b.com", "TrendForce", "Gartner"])))
        m = rnd.choice([None, 0.1, 0.3])
        assert range_rule(0.2, 0.5, 1.0, claims, point_margin=m) == _two_sided_rule(0.2, 0.5, 1.0, claims, point_margin=m)
        assert all(c.kind == "point" for c in claims)


def test_c5_src_flex_lag_q_under_each_reading():
    """Campaign 5's Bloom evidence (C5-P04 0.99 q, C5-P05 relay 0.6 q, C5-P08 0.6 q; margin 0.3) on the range 2|6|16 it had."""
    relay = "relay:Bloom Energy (company statements)"

    def claims(kind):
        return [
            gc("C5-P04", "B", 0.99, 0.99, "dom:bloomenergy.com", kind=kind),
            gc("C5-P05", "C", 0.6, 0.6, relay, kind=kind),
            gc("C5-P08", "B", 0.6, 0.6, "dom:bloomenergy.com", kind=kind),
        ]

    p = range_rule(2, 6, 16, claims("point"), point_margin=0.3)  # points, one producer: widen only, with the margin
    assert (round(p.low, 6), p.mode, p.high) == (0.42, 6, 16)
    p = range_rule(2, 6, 16, claims("attainable"), point_margin=0.3)  # observed instances: widen to include them, no margin
    assert (p.low, p.mode, p.high, p.action) == (0.6, 6, 16, "widen")
