"""The hill-climb driver: choose what to research next, and turn verified claims into range proposals by the rule.

What is being climbed: the share of the headline's value of information that rests on judgement (the metric
"judgement share weighted by value of information"). A step is one research campaign; it is kept when its packets
pass the gate and the verifier, and the range rule (CONVENTIONS section 2) turns them into a derivation change. The
direction of the change never decides whether it is kept: widening evidence is adopted exactly like narrowing
evidence, and the ledger audit checks that widening finds were filed at the rate they were seen.

1. select_campaigns()  ranks learnable parameters by expected value of information recovered per unit of effort:
                       voi_score x gapness(grade, method) x block yield (learned from past campaigns, see BlockYield),
                       grouped by block, so one campaign covers related parameters (one ASML 20-F informs many).
2. range_rule()        the project's rule, mechanised: narrow or move the central only on one grade-A source or two
                       independent grade-B sources; otherwise widen only. Conflicts are returned, never resolved here.
3. to_claims_rows()    gate-passed, verifier-graded packets -> rows in docs/templates/claims_template.csv, the only way
                       evidence enters the database (python -m pipeline.evidence.ingest).
"""

from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Literal

import pandas as pd
from pydantic import BaseModel, StrictBool

GAPNESS = {"none": 1.0, "": 1.0, "D": 0.9, "C": 0.6, "B": 0.25, "A": 0.05}
NOT_LEARNABLE_METHODS = {"scenario definition", "definitional constant"}


def select_campaigns(
    gap_csv: Path,
    yields: BlockYield | None = None,
    top_params: int = 60,
    max_per_campaign: int = 8,
    exclude_blocks: tuple[str, ...] = (),
    cards_dir: Path | None = None,
) -> pd.DataFrame:
    """A parameter whose definition fails research.definition_check (placeholder, counterfactual, too short) is worth
    0.3 of its score until a definition card exists in cards_dir/<param>.md (in an early trial, 23 of the top 60 learnable
    targets, 34% of their value of information, were not researchable as defined)."""
    from .research import definition_check

    g = pd.read_csv(gap_csv, dtype={"grade": str}, keep_default_na=False)
    g = g[~g.method.isin(NOT_LEARNABLE_METHODS) & ~g.block.isin(exclude_blocks) & ~g.param.str.startswith("scenario.")].copy()
    g["voi"] = pd.to_numeric(g.voi_score, errors="coerce").fillna(0)
    g["gapness"] = g.grade.map(lambda x: GAPNESS.get(x, 1.0))
    g.loc[g.method.eq("judgement"), "gapness"] = g.loc[g.method.eq("judgement"), "gapness"].clip(lower=0.8)
    yields = yields or BlockYield()
    g["block_yield"] = g.block.map(yields.ucb)
    has_card = (lambda p: (Path(cards_dir) / f"{p}.md").exists()) if cards_dir else (lambda p: False)
    g["researchable"] = [1.0 if has_card(p) or not definition_check(p, d) else 0.3 for p, d in zip(g.param, g.description)]
    g["score"] = g.voi * g.gapness * g.block_yield * g.researchable
    g = g.sort_values("score", ascending=False).head(top_params)
    rows = []
    for block, grp in g.groupby("block", sort=False):
        grp = grp.head(max_per_campaign)
        rows.append(
            {
                "block": block,
                "score": grp.score.sum(),
                "voi_at_stake": grp.voi.sum(),
                "needs_cards": [p for p, r in zip(grp.param, grp.researchable) if r < 1],
                "params": list(grp.param),
                "grades": list(grp.grade),
                "why": list(grp.why_gap),
            }
        )
    return pd.DataFrame(rows).sort_values("score", ascending=False).reset_index(drop=True)


@dataclass
class BlockYield:
    """Upper-confidence bound on a block's yield, learned from finished campaigns (`evkit close`).
    The reward is the reduction in the judgement share weighted by value of information that a campaign achieved,
    per campaign-hour: it counts evidence that widens a range exactly like evidence that narrows it, because both move
    a parameter from judgement to evidence ('value of information recovered' would reward narrowing).
    An untried block is tried first (infinite bound)."""

    history: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))
    c: float = 0.5

    def record(self, block: str, judgement_share_reduction_per_hour: float) -> None:
        self.history[block].append(float(judgement_share_reduction_per_hour))

    def ucb(self, block: str) -> float:
        h = self.history.get(block, [])
        if not any(self.history.values()):
            return 1.0  # nothing learned yet: rank by value of information alone
        if not h:
            return math.inf
        n_total = sum(len(v) for v in self.history.values())
        mean_all = sum(sum(v) for v in self.history.values()) / n_total
        rel = (sum(h) / len(h)) / mean_all if mean_all > 0 else 1.0
        return rel + self.c * math.sqrt(math.log(n_total + 1) / len(h))

    def save(self, path: Path) -> None:
        Path(path).write_text(json.dumps(self.history))

    @classmethod
    def load(cls, path: Path) -> BlockYield:
        b = cls()
        if Path(path).exists():
            b.history = defaultdict(list, json.loads(Path(path).read_text()))
        return b


def canonical_key(k: str) -> str:
    """Independence keys compare after case-folding and collapsing punctuation/whitespace."""
    k = re.sub(r"[\W_]+", " ", (k or "").casefold()).strip()
    if not k:
        raise ValueError("empty independence key: the verifier must name the original source")
    return k


@dataclass
class GradedClaim:
    """A verified claim as the range rule reads it: grade, bounds and the independence key of its original source."""

    claim_id: str
    grade: str  # verifier's grade A-D
    low: float
    high: float  # a point claim has low == high
    independence_key: str  # the ORIGINAL source's producer (a relay's key is its original's), e.g. "dom:trendforce.com"
    primary: bool = False  # the source is the primary record of the quantity (filing, statute, official data)
    aliases: tuple[str, ...] = ()  # further keys of the same producer (the verifier's independence_key, the payload hash):
    # two claims are one source when ANY of their keys match (independence_groups)
    kind: str = "point"  # CLAIM_KINDS: what the claim says about the parameter (range_rule); 'point' by default
    # the range rule's (b) branch (CONVENTIONS.md section 2 (b); D-RS-RULE-03, -03f); unused by the (a) rule
    testimony: bool = False  # an interview or statement, not a document: (b) needs testimony from different incentive classes
    incentive_class: str = ""  # oem / servicer / fab (pipeline.derivations.elicitation.CLASSES), for testimony
    mode: float | None = None  # the claim's central, where it states one ((b): the median of the centrals)
    # (b) only (R2-02d; D-RS-R2D-01): a claim the caller does not mark as testimony is a document only if its source_type is a
    # listed document type (elicitation.is_document) or, for a news / trade-press type, its basis is "records"; "said" makes it
    # testimony of incentive_class; an empty or unlisted type, or a news claim with basis "unknown" / "", is refused for (b)
    source_type: str = ""
    basis: str = ""  # records / said / unknown (elicitation.BASES), for a news / trade-press claim


# what a claim says about the parameter (the verifier's or the lead's call, carried from the verdict):
# point / range - an estimate of the parameter (a range when low < high); the two-sided rule
# attainable    - an observed instance ("operational in 55 days"): shows the value can occur; widens only
# lower_bound   - the record shows the quantity is at least the claim's low; upper_bound - at most the claim's high
CLAIM_KINDS = ("point", "range", "attainable", "lower_bound", "upper_bound")


# --- independence by producer ----------------------------------------------------------------------------------------
# A source's key is its producer, not its document: the registrable domain (eTLD+1) of the page, the relayed original when a
# packet relays, and the verifier's named original as an alias. Two claims share a source when any of their keys match, so
# adding a key can only merge sources, never split them (every pair a host-and-path key would merge is still merged).

# second-level labels under a two-letter country code that are public suffixes (co.uk, com.cn, go.jp, ...)
_CC_SLD = {
    "co",
    "com",
    "net",
    "org",
    "gov",
    "edu",
    "ac",
    "or",
    "ne",
    "go",
    "mil",
    "gob",
    "nic",
    "ltd",
    "plc",
    "sch",
    "gen",
    "info",
    "biz",
    "int",
    "res",
    "lg",
    "ed",
    "gr",
    "nhs",
    "police",
}
# private public suffixes (Public Suffix List, private section) a firm's pages are commonly served from
_PRIVATE_SUFFIXES = {
    "github.io",
    "blogspot.com",
    "appspot.com",
    "herokuapp.com",
    "cloudfront.net",
    "azurewebsites.net",
    "pages.dev",
    "netlify.app",
    "vercel.app",
    "wordpress.com",
}
# registrable domains whose documents come from many producers named in the path or the page (filings, archives, wire services,
# user content, publishers' platforms): their key stays the document (host and path). EDGAR filings are
# keyed to the filer's CIK instead.
REPOSITORY_DOMAINS = {
    "sec.gov",
    "archive.org",
    "archive.ph",
    "google.com",
    "scribd.com",
    "dropbox.com",
    "researchgate.net",
    "arxiv.org",
    "ssrn.com",
    "doi.org",
    "govinfo.gov",
    "federalregister.gov",
    "regulations.gov",
    "congress.gov",
    "cninfo.com.cn",
    "sse.com.cn",
    "szse.cn",
    "hkexnews.hk",
    "fss.or.kr",
    "edinet-fsa.go.jp",
    "twse.com.tw",
    "prnewswire.com",
    "businesswire.com",
    "globenewswire.com",
    "accessnewswire.com",
    "einpresswire.com",
    "openpr.com",
    "linkedin.com",
    "twitter.com",
    "x.com",
    "youtube.com",
    "medium.com",
    "substack.com",
    "reddit.com",
    "github.com",
    "slideshare.net",
    "issuu.com",
    "yumpu.com",
    "q4cdn.com",
    "amazonaws.com",
    "windows.net",
    "sciencedirect.com",
    "springer.com",
    "wiley.com",
    "mdpi.com",
    "ieee.org",
}


def registrable_domain(host: str) -> str:
    """eTLD+1 of a host, by a compact rule (a two-letter country code under a generic second level, and a few private
    suffixes) rather than the full Public Suffix List; a suffix the rule misses errs toward merging (conservative)."""
    labels = [x for x in (host or "").lower().strip(".").removeprefix("www.").split(".") if x]
    if len(labels) <= 2:
        return ".".join(labels)
    if ".".join(labels[-2:]) in _PRIVATE_SUFFIXES:
        return ".".join(labels[-3:])
    if len(labels[-1]) == 2 and labels[-2] in _CC_SLD:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def producer_key(url: str) -> str:
    """The producer of a document, from its URL: 'dom:<eTLD+1>'; 'edgar:<CIK>' for an EDGAR filing; the original URL's key for
    a Wayback copy; 'doc:<host><path>' (the document) on a repository domain, whose documents come from many producers."""
    from urllib.parse import urlsplit

    u = urlsplit(url or "")
    host = (u.hostname or "").lower()
    if host in ("web.archive.org", "wayback.archive.org"):
        m = re.match(r"/web/[0-9a-z_*]+/(.+)", u.path + (f"?{u.query}" if u.query else ""))
        if m:
            orig = m.group(1)
            return producer_key(orig if "://" in orig else "http://" + orig)
    dom = registrable_domain(host)
    if dom == "sec.gov":
        m = re.search(r"/edgar/data/0*(\d+)", u.path)
        if m:
            return f"edgar:{m.group(1)}"
    if dom in REPOSITORY_DOMAINS:
        return "doc:" + (host.removeprefix("www.") + u.path.rstrip("/")).lower()
    return "dom:" + dom


_KEY_TYPES = ("dom", "doc", "edgar", "relay", "name", "sha", "src")


def _parse_key(k: str) -> tuple[str, str]:
    """A key as (type, value); free text (a verifier's independence_key, a test's key) is a name."""
    t, sep, v = (k or "").partition(":")
    if sep and t in _KEY_TYPES and v.strip():
        return t, (canonical_key(v) if t in ("relay", "name") else v.strip().lower())
    return "name", canonical_key(k)


def _name_words(v: str) -> list[str]:
    w = v.split()
    return w[1:] if w[:1] == ["the"] else w


def _keys_match(a: tuple[str, str], b: tuple[str, str]) -> bool:
    """Equal keys match; a name matches a longer description that starts with it ('Bloom Energy' and 'Bloom Energy press
    release 13 Apr 2026'); a name matches a domain whose first label it spells from its first words ('Bloom Energy ...' and
    bloomenergy.com) or which it names ('... on bloomenergy.com')."""
    if a == b:
        return True
    names = ("name", "relay")
    if a[0] in names and b[0] in names:
        wa, wb = _name_words(a[1]), _name_words(b[1])
        n = min(len(wa), len(wb))
        return n > 0 and wa[:n] == wb[:n]
    if "dom" in (a[0], b[0]) and (a[0] in names or b[0] in names):
        dom, name = (a[1], b[1]) if a[0] == "dom" else (b[1], a[1])
        label = dom.split(".")[0].replace("-", "")
        w = _name_words(name)
        if len(label) >= 2 and any("".join(w[:k]) == label for k in range(1, len(w) + 1)):
            return True
        return f" {canonical_key(dom)} " in f" {name} "
    return False


def independence_groups(claims: list[GradedClaim]) -> dict[str, int]:
    """claim_id -> source group: claims whose keys (independence_key and aliases) match, directly or through another claim,
    are one source (union-find). Adding keys only merges groups."""
    keys = [[_parse_key(k) for k in (c.independence_key, *c.aliases) if (k or "").strip()] for c in claims]
    parent = list(range(len(claims)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(claims)):
        for j in range(i + 1, len(claims)):
            if find(i) != find(j) and any(_keys_match(a, b) for a in keys[i] for b in keys[j]):
                parent[find(j)] = find(i)
    roots: dict[int, int] = {}
    return {c.claim_id: roots.setdefault(find(i), len(roots)) for i, c in enumerate(claims)}


@dataclass
class RangeProposal:
    """The range rule's proposal for one parameter: the new range, the action, its basis and any conflicts."""

    low: float
    mode: float
    high: float
    action: str  # "narrow" | "widen" | "unchanged" | "move central"
    basis: list[str]
    conflicts: list[str]
    note: str


def _action(cur_low: float, cur_mode: float, cur_high: float, lo: float, hi: float, mode: float) -> str:
    if lo >= cur_low and hi <= cur_high and (lo > cur_low or hi < cur_high):
        return "narrow"
    if lo <= cur_low and hi >= cur_high and (lo < cur_low or hi > cur_high):
        return "widen"
    if (lo, hi) == (cur_low, cur_high):
        return "move central" if mode != cur_mode else "unchanged"
    return "shift"


def _qualifies(claims: list[GradedClaim], groups: dict[str, int], branch: str = "") -> bool:
    """The rule's threshold: one grade-A source, or grade-B claims from two independent sources ((a)). With `branch` (for a row
    eligible at the anchor, checked by range_rule): "b" also admits grade-C claims (self-authored ids as D, a stated central)
    from two or more independent sources, testimony of one incentive class counting once. (c) is never granted here."""
    if any(c.grade == "A" for c in claims) or len({groups[c.claim_id] for c in claims if c.grade == "B"}) >= 2:
        return True
    if branch == "b":
        from pipeline.derivations.elicitation import b_problems

        return not b_problems(_as_sources(claims))
    if branch:
        raise ValueError(
            f"range-rule branch {branch!r} refused here: only (b); (c) is granted only through an elicited_pool / "
            "elicited_slice derivation, which recomputes the pool (D-RS-RULE-03f)"
        )
    return False


def _self_authored() -> set[str]:
    import csv

    with open(Path(__file__).resolve().parents[2] / "evidence" / "tables" / "self_authored.csv", newline="") as fh:
        return {r["evidence_id"] for r in csv.DictReader(fh)}


def _as_sources(claims: list[GradedClaim]) -> list:
    """(b) sources from point and range claims: a claim's id in evidence/tables/self_authored.csv counts as D, and a claim with no
    stated central (mode) counts as D (its central would be our choice); its producer key is its source. A claim marked as
    testimony keeps its class; any other is a document only as the evidence-row path would read it (R2-02d; D-RS-R2D-01): a
    news / trade-press type by its basis (records -> a document; said -> testimony of its class; unknown or none -> testimony
    with no class, refused), another type by elicitation.is_document (an empty or unlisted type is refused)."""
    from pipeline.derivations.elicitation import Source, is_document, is_news

    own = _self_authored()
    out = []
    for c in claims:
        if c.kind not in ("point", "range"):
            continue
        base = (
            c.claim_id,
            "D" if c.claim_id in own or c.mode is None else c.grade,
            c.low,
            c.mode if c.mode is not None else c.low,
            c.high,
            (c.independence_key or c.claim_id).strip(),
            [k for k in c.aliases if (k or "").strip()],
        )
        if c.testimony:
            out.append(Source(*base, True, c.incentive_class))
        elif is_news(c.source_type):
            b = c.basis if c.basis in ("records", "said") else "unknown"
            out.append(Source(*base, b != "records", c.incentive_class if b == "said" else "", news=b))
        else:
            out.append(Source(*base, unlisted=not is_document(c.source_type)))
    return out


def _replacement(
    cur_low: float,
    cur_mode: float,
    cur_high: float,
    claims: list[GradedClaim],
    param_id: str,
    registered_at: str | None,
    unit: str,
    existing: list[GradedClaim] | None,
    bounds: tuple[float | None, float | None],
) -> RangeProposal | None:
    """(b) for a row eligible (b) at the anchor, when the (a) threshold is not met; None when the branch does not apply
    (then (a) applies). Sided claims (attainable, bounds) are not folded into a replacement: with any, (a) applies. A grade-A/B
    claim, new or existing, outside the replacement's range is a conflict: (a) applies."""
    from pipeline.derivations import elicitation as E
    from pipeline.derivations.grades import ANCHOR_TIME, eligible_incumbent

    e = eligible_incumbent(param_id)
    before = f"before: {cur_low:g} | {cur_mode:g} | {cur_high:g}"
    if not e.eligible_b:
        return None
    if any(c.kind not in ("point", "range") for c in claims):
        return None
    inc = (cur_low, cur_mode, cur_high)
    if not E.after_anchor(registered_at):
        raise ValueError(f"(b) applies only to registrations after the adoption commit ({ANCHOR_TIME}): {registered_at}")
    r = E.replace_b(_as_sources(claims), inc, eligible=True, registered_at=registered_at, unit=unit, bounds=bounds)
    if not r.qualifies:
        return None
    lo, mode, hi, label, basis = r.low, r.central, r.high, E.LABEL_B, [c.claim_id for c in claims if c.grade in ("A", "B", "C")]
    ab = [x for x in [*claims, *(existing or [])] if x.grade in ("A", "B")]
    if any(x.high < lo or x.low > hi for x in ab):
        return None
    return RangeProposal(lo, mode, hi, _action(cur_low, cur_mode, cur_high, lo, hi, mode), basis, [], f"{before}; {label}")


def range_rule(
    cur_low: float,
    cur_mode: float,
    cur_high: float,
    claims: list[GradedClaim],
    existing: list[GradedClaim] | None = None,
    point_margin: float | None = None,
    *,
    branch: str = "",
    param_id: str = "",
    registered_at: str | None = None,
    unit: str = "",
    bounds: tuple[float | None, float | None] = (None, None),
) -> RangeProposal:
    """CONVENTIONS 2: 'a range may be narrowed or its central moved only on a primary source or two independent
    secondary sources (grade A/B); otherwise widen only.'

    Point and range claims (kind 'point' / 'range', the default) go through _two_sided_rule. One-sided
    claims then apply to its result, in the rule's own terms:
    - 'attainable' (an observed instance, "operational in 55 days"): not an estimate of the parameter and not a bound on it.
      Outside the range it widens the range to include it, whatever its grade (widening needs no qualifying evidence); it never
      narrows and never moves the central.
    - 'lower_bound' L (the record shows the quantity is at least L, read from the claim's low): may raise the low end up to L,
      only when the bound claims at or above L meet the threshold (one grade A, or two independent grade-B sources). It
      widens nothing. A bound above the central, at or above the high end, or above an A/B point or range claim's high or an
      attainable instance, is a conflict: nothing narrows until someone rules. 'upper_bound' U (read from the claim's high)
      is symmetric.

    `branch` "b" (CONVENTIONS.md section 2 (b); D-RS-RULE-03, -03b, -03f), with `param_id`: when the new point and range claims
    do not meet the (a) threshold and the row is eligible (b) in the snapshot frozen at the anchor (grades.eligible_incumbent),
    (b) replaces the row on grade-C claims from two or more independent sources (the union of their ranges floored as in (c),
    the median of their stated centrals; `registered_at`, the campaign plan's registration, after the anchor; `bounds`). (c) is
    refused here (ValueError): it is granted only through an elicited_pool / elicited_slice derivation, which recomputes the
    pool. The proposal's note carries the branch's label. An ineligible row, sided claims, a conflicting A/B claim, or claims
    that do not meet the branch fall back to (a).
    """
    for c in [*claims, *(existing or [])]:
        if c.kind not in CLAIM_KINDS:
            raise ValueError(f"{c.claim_id}: unknown claim kind {c.kind!r} (one of {', '.join(CLAIM_KINDS)})")
    if branch:
        if branch != "b":
            raise ValueError(
                f"range-rule branch {branch!r} refused here: only (b); (c) is granted only through an elicited_pool / "
                "elicited_slice derivation, which recomputes the pool (D-RS-RULE-03f)"
            )
        pl = [c for c in claims if c.kind in ("point", "range")]
        if not _qualifies(pl, independence_groups(pl)):
            rep = _replacement(cur_low, cur_mode, cur_high, claims, param_id, registered_at, unit, existing, bounds)
            if rep is not None:
                return rep
    plain = [c for c in claims if c.kind in ("point", "range")]
    sided = [c for c in claims if c.kind not in ("point", "range")]
    if not sided:
        return _two_sided_rule(cur_low, cur_mode, cur_high, plain, existing, point_margin)
    p = (
        _two_sided_rule(cur_low, cur_mode, cur_high, plain, existing, point_margin)
        if plain
        else RangeProposal(cur_low, cur_mode, cur_high, "unchanged", [], [], f"before: {cur_low:g} | {cur_mode:g} | {cur_high:g}; no point or range claim")
    )
    groups = independence_groups([*claims, *(existing or [])])
    lo, mode, hi = p.low, p.mode, p.high
    basis, conflicts, notes = list(p.basis), list(p.conflicts), [p.note]
    ab_plain = [c for c in [*plain, *(existing or [])] if c.grade in ("A", "B")]

    att = [c for c in sided if c.kind == "attainable"]
    if att:
        basis += [c.claim_id for c in att]
        a_lo, a_hi = min(c.low for c in att), max(c.high for c in att)
        out = [c.claim_id for c in att if c.low < lo or c.high > hi]
        lo, hi = min(lo, a_lo), max(hi, a_hi)
        notes.append(
            f"attainable values {', '.join(f'{c.claim_id} {c.low:g}' + (f'-{c.high:g}' if c.high != c.low else '') for c in att)}: "
            + (f"the range widened to include {', '.join(out)}" if out else "inside the range, nothing to change")
            + "; an observed instance never narrows and never moves the central"
        )

    def bound(kind: str):
        nonlocal lo, hi
        bs = [c for c in sided if c.kind == kind]
        if not bs:
            return
        basis.extend(c.claim_id for c in bs)
        lower = kind == "lower_bound"
        val = (lambda c: c.low) if lower else (lambda c: c.high)
        word = "lower" if lower else "upper"
        # the strongest bound the threshold supports: the bound claims at or beyond it must qualify by themselves
        best = None
        for b in sorted({val(c) for c in bs}, reverse=lower):
            supp = [c for c in bs if c.grade in ("A", "B") and (val(c) >= b if lower else val(c) <= b)]
            if _qualifies(supp, groups):
                best = b
                break
        listed = ", ".join(f"{c.claim_id} {'>=' if lower else '<='} {val(c):g} ({c.grade})" for c in bs)
        if best is None:
            notes.append(f"{word} bounds {listed}: not enough to narrow (one grade-A or two independent grade-B sources); a bound widens nothing")
            return
        clash = []
        if lower:
            clash += [f"{c.claim_id} ({c.low:g}-{c.high:g}) lies below the lower bound {best:g}" for c in ab_plain if c.high < best]
            clash += [f"attainable {c.claim_id} ({c.low:g}) lies below the lower bound {best:g}" for c in att if c.low < best]
            if best > mode:
                clash.append(f"the lower bound {best:g} lies above the central {mode:g}")
            if best >= hi:
                clash.append(f"the lower bound {best:g} is at or above the high end {hi:g}")
        else:
            clash += [f"{c.claim_id} ({c.low:g}-{c.high:g}) lies above the upper bound {best:g}" for c in ab_plain if c.low > best]
            clash += [f"attainable {c.claim_id} ({c.high:g}) lies above the upper bound {best:g}" for c in att if c.high > best]
            if best < mode:
                clash.append(f"the upper bound {best:g} lies below the central {mode:g}")
            if best <= lo:
                clash.append(f"the upper bound {best:g} is at or below the low end {lo:g}")
        if clash:
            conflicts.extend(clash)
            notes.append(f"{word} bounds {listed}: conflict, nothing narrowed pending a ruling")
        elif (lower and best > lo) or (not lower and best < hi):
            notes.append(
                f"{word} bounds {listed}: the {'low' if lower else 'high'} end "
                f"{'raised' if lower else 'lowered'} to {best:g} ({'lo' if lower else 'hi'} was {lo if lower else hi:g})"
            )
            lo, hi = (best, hi) if lower else (lo, best)
        else:
            notes.append(f"{word} bounds {listed}: already within the range, nothing to narrow")

    bound("lower_bound")
    bound("upper_bound")
    action = _action(cur_low, cur_mode, cur_high, lo, hi, mode)
    if action == "unchanged" and p.action == "needs margin":
        action = p.action
    return RangeProposal(lo, mode, hi, action, basis, conflicts, "; ".join(notes))


def _two_sided_rule(
    cur_low: float, cur_mode: float, cur_high: float, claims: list[GradedClaim], existing: list[GradedClaim] | None = None, point_margin: float | None = None
) -> RangeProposal:
    """The rule for point and range claims.

    - `existing`: the graded evidence already behind the current derivation; it stays in play, so one new claim cannot
      silently overrule rows that justified the current range.
    - Point evidence never collapses a range: narrowing on points needs `point_margin` (a relative half-width the
      derivation states and justifies); without it the action is 'needs margin' and the range only widens.
    - A/B claims that do not overlap each other are a conflict: no narrowing until someone rules.
    - The action is computed from the new bounds against the old ones: narrow / widen / shift / unchanged.
    """
    if point_margin is not None and not 0 < point_margin < 1:
        raise ValueError("point_margin must be a relative half-width between 0 and 1")
    new = list(claims)
    new_ab = [c for c in new if c.grade in ("A", "B")]
    # existing evidence only constrains a change the NEW evidence qualifies for; it never re-narrows on its own
    # (else a new grade-D claim could re-narrow to the old A bounds)
    claims = new + (list(existing or []) if new_ab else [])
    if point_margin is not None:

        def widen_pt(c):
            if c.low != c.high:
                return c
            if c.low == 0:
                raise ValueError(f"{c.claim_id}: a point at 0 needs an absolute margin, not a relative one")
            m = abs(c.low) * point_margin
            return replace(c, low=c.low - m, high=c.high + m)

        claims = [widen_pt(c) for c in claims]
    keys = independence_groups(claims)  # one producer is one source
    # one grade-A source, or two independent grade-B sources ('B + primary' alone does not qualify)
    b_keys = {keys[c.claim_id] for c in claims if c.grade == "B"}
    qualifies = _qualifies(claims, keys)
    before = f"before: {cur_low:g} | {cur_mode:g} | {cur_high:g}"
    ab = [c for c in claims if c.grade in ("A", "B")]
    weak = [c for c in claims if c.grade not in ("A", "B")]
    conflicts = []
    for i, a in enumerate(ab):
        for b in ab[i + 1 :]:
            if a.high < b.low or b.high < a.low:
                conflicts.append(f"{a.claim_id} ({a.low:g}-{a.high:g}) and {b.claim_id} ({b.low:g}-{b.high:g}) do not overlap")

    def action_for(lo, hi, mode):
        return _action(cur_low, cur_mode, cur_high, lo, hi, mode)

    def widen_only(why):
        lo = min([cur_low] + [c.low for c in claims])
        hi = max([cur_high] + [c.high for c in claims])
        return RangeProposal(
            lo, cur_mode, hi, action_for(lo, hi, cur_mode), [c.claim_id for c in claims], conflicts, f"{before}; widen only ({why}); central kept"
        )

    if not qualifies:
        return widen_only("one grade-B secondary source only" if len(b_keys) == 1 else "no grade-A/B evidence")
    if conflicts:
        return widen_only("grade-A/B evidence conflicts; a person or the verifier must rule")
    lo, hi = min(c.low for c in ab), max(c.high for c in ab)
    point = all(c.low == c.high for c in ab)
    if point:
        p = widen_only("point evidence: state a margin before narrowing")
        p.action = "needs margin" if p.action == "unchanged" else p.action
        return p
    mids = sorted((c.low + c.high) / 2 for c in ab)
    mode = min(max(mids[len(mids) // 2], lo), hi)
    note = f"{before}; set by the grade-A/B evidence" + (
        f"; point evidence widened by the pre-registered margin {point_margin:g}" if point_margin is not None else ""
    )
    for c in weak:
        if c.high < lo or c.low > hi:
            conflicts.append(f"{c.claim_id} (grade {c.grade}) lies outside the A/B range {lo:g}-{hi:g}")
    if conflicts:
        lo, hi = min(lo, *(c.low for c in weak)), max(hi, *(c.high for c in weak))
        note += "; conflicting weaker evidence kept in the range pending a ruling"
    return RangeProposal(lo, mode, hi, action_for(lo, hi, mode), [c.claim_id for c in ab], conflicts, note)


class Verdict(BaseModel):
    """A verifier's verdict, validated strictly (StrictBool: the string 'false' is refused, not read as True)."""

    packet_id: str
    packet_sha: str
    status: Literal["accepted", "rejected", "needs-human"]
    grade: Literal["A", "B", "C", "D"]
    primary: StrictBool
    independence_key: str
    mapping_expr: str = ""  # how the gated number x maps onto the parameter, e.g. "x / 100"; "" = identity
    mapped_low: float | None = None
    mapped_high: float | None = None
    matched_independent_copy: StrictBool = False  # required for grade A on a manual capture
    source_title: str = ""
    source_date: str = ""
    better_original: str = ""
    notes: str
    kind: Literal["point", "range", "attainable", "lower_bound", "upper_bound"] = "point"  # CLAIM_KINDS


def source_key(final_url: str, relays: str) -> str:
    """Independence from the record, not from the verifier's free text: a relayed number is keyed to its
    original; otherwise to the document's producer (producer_key: its registrable domain), so two packets from one
    capture, one URL or one firm's site are one source."""
    if relays and relays.strip():
        return "relay:" + canonical_key(relays.split(" via ")[0].split(" citing ")[-1])
    return producer_key(final_url)


def mapped_bounds(packet: dict, v: Verdict) -> tuple[float, float]:
    """Apply the verifier's mapping to the GATED numbers; a free-number mapping is not accepted."""
    from .claims import safe_eval

    lo = packet.get("low") if packet.get("low") is not None else packet.get("value")
    hi = packet.get("high") if packet.get("high") is not None else packet.get("value")
    kind = getattr(v, "kind", "point")
    # a one-sided packet ("at least", "up to") is a bound: it is carried only when the verdict says which
    if kind == "lower_bound" and lo is not None and hi is None:
        hi = lo
    if kind == "upper_bound" and hi is not None and lo is None:
        lo = hi
    if lo is None or hi is None:
        raise ValueError(
            f"verdict {v.packet_id}: one-sided claim (only low or only high) needs kind lower_bound (low) or upper_bound (high), or file it as needs-human"
        )
    if v.mapping_expr:
        m_lo, m_hi = safe_eval(v.mapping_expr, {"x": float(lo)}), safe_eval(v.mapping_expr, {"x": float(hi)})
        if kind in ("lower_bound", "upper_bound"):
            x = float(lo if kind == "lower_bound" else hi)
            step = abs(x) * 1e-6 + 1e-9
            if safe_eval(v.mapping_expr, {"x": x + step}) < safe_eval(v.mapping_expr, {"x": x}):
                raise ValueError(f"verdict {v.packet_id}: a decreasing mapping turns a {kind} into the other bound; give the bound on the parameter's side")
        lo, hi = min(m_lo, m_hi), max(m_lo, m_hi)
    for given, got in ((v.mapped_low, lo), (v.mapped_high, hi)):
        if given is not None and abs(given - got) > 1e-9 * max(1, abs(got)):
            raise ValueError(f"verdict {v.packet_id}: mapped bound {given} is not mapping_expr applied to the packet ({got})")
    return float(lo), float(hi)


CLAIM_COLUMNS = [
    "claim_id",
    "quantity",
    "item",
    "value",
    "low",
    "high",
    "unit",
    "uncertainty_type",
    "as_of",
    "source_title",
    "url",
    "date",
    "page_or_figure",
    "quote",
    "quote_en",
    "source_type",
    "provenance",
    "grade",
    "derivation",
    "depends_on",
    "verifier_status",
    "verifier_notes",
    "supersedes",
    "notes",
]


def to_claims_rows(packets: list[dict], gates: dict[str, dict], verdicts: dict[str, dict], captures: dict[str, dict]) -> pd.DataFrame:
    """Gate-passed packets with an 'accepted' verdict -> claims_template rows (the ingest script's input). Gates and
    verdicts are looked up by packet hash, so a packet edited after gating or verification is not carried.
    `notes` carries the capture id and payload hash so ingest can import the capture instead of re-fetching."""
    from .claims import packet_sha

    rows = []
    for p in packets:
        h = packet_sha(p)
        g, v = gates.get(h, {}), verdicts.get(h, {})
        if not g.get("passed") or v.get("status") != "accepted":
            continue
        cap = captures[g.get("capture_id") or p["capture_id"]]
        f = p.get("formula")
        rows.append(
            {
                "claim_id": p["packet_id"],
                "quantity": p["quantity"],
                "item": p["target_parameter"],
                "value": p.get("value"),
                "low": p.get("low"),
                "high": p.get("high"),
                "unit": p["unit"],
                "uncertainty_type": (
                    v["kind"]
                    if v.get("kind", "point") not in ("point", "range")
                    else "point"
                    if p.get("value") is not None and p.get("low") is None
                    else "range"
                ),
                "as_of": p["as_of"],
                "source_title": v.get("source_title", ""),
                "url": cap["final_url"] or cap["url_as_given"],
                "date": v.get("source_date", ""),
                "page_or_figure": g.get("quote_locator", ""),
                "quote": p["quote"],
                "quote_en": p.get("quote_en", ""),
                "source_type": p["source_type"],
                "provenance": p["provenance"],
                "grade": v["grade"],
                "derivation": (f"{f['expr']} with {f['inputs']}: {f['rationale']}" if f else ""),
                "depends_on": "",
                "verifier_status": "accepted",
                "verifier_notes": v.get("notes", ""),
                "supersedes": "",
                "notes": f"evkit capture {cap['capture_id']} sha256 {cap['payload_sha256']} tier {cap['tier']}; packet {h}; "
                f"mapping {v.get('mapping_expr') or 'identity'}; gate {json.dumps(g.get('checks', {}), ensure_ascii=False)}; "
                f"flags {g.get('flags', [])}",
            }
        )
    return pd.DataFrame(rows, columns=CLAIM_COLUMNS)
