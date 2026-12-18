"""Internal-use sources (D-HC-E1-04): rows that must never leave internal outputs.

`evidence/tables/internal_sources.csv` lists the sources not cleared for public attribution (at present: T-b6af7911ac, the
4 Dec 2026 expert interview, grade C, internal use only). Their evidence rows stay in the tracked tables and in the local DuckDB, where
the derivations read them, but:
- every Parquet export of build_db (evidence/parquet/, which the data release ships) drops the rows that belong to them: rows whose
  `source_id` is internal, rows whose `evidence_id` is one of their evidence rows, and rows that point into their raw-layer folder;
- `release_paths` drops their raw-layer folders (raw/sources/<id>/: the transcript itself) and the claims files that hold their quotes
  from any list of paths to be packed into a release (`python -m pipeline.evidence.visibility filter <list> [<out>]`);
- `python -m pipeline.evidence.visibility check <list>` fails if a release list or the Parquet exports still hold any of them.
Moving a source out of the register (public attribution cleared) is the owner's call, recorded as a decision.
D-RS-TX-01b: `evidence/tables/internal_content_rows.csv` lists single evidence rows whose own text carries an internal source's
content although their source is public (e.g. superseded rows whose notes quoted the interview); the exports drop them too and
`check` reports any that remain. internal_ids() keeps its contract (the rows citing an internal source).
D-RS-TX-05: the identity guard (a private list read by sha256, matched on normalised text), the quote cap (skip-tolerant chains),
the delimited citation form, an export that refuses before writing anything, and `scan` (every tracked text file; counts only).
"""

from __future__ import annotations

import sys
from collections.abc import Iterable
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
REGISTER = ROOT / "evidence" / "tables" / "internal_sources.csv"
CONTENT_REGISTER = ROOT / "evidence" / "tables" / "internal_content_rows.csv"


def internal_sources(register: Path = REGISTER) -> pd.DataFrame:
    """The register: source_id, evidence_prefix (the claim ids it owns), claims_files (';'-separated paths), reason, decided_by, date."""
    if not register.exists():
        return pd.DataFrame(columns=["source_id", "evidence_prefix", "claims_files", "reason", "decided_by", "date"])
    r = pd.read_csv(register, dtype=str, keep_default_na=False)
    if "visibility" not in r:  # D-RS-TX-04c: missing or empty visibility = internal
        r["visibility"] = ""
    r["visibility"] = r["visibility"].replace("", INTERNAL)
    bad = set(r.visibility) - {INTERNAL, CITABLE}
    if bad:
        raise ValueError(f"internal_sources.csv: visibility must be {INTERNAL} or {CITABLE}, not {sorted(bad)}")
    return r


INTERNAL, CITABLE = "internal", "citable-pseudonymous"


def internal_ids(evidence: pd.DataFrame, register: Path = REGISTER) -> tuple[set[str], set[str]]:
    """(internal source ids, internal evidence ids): every evidence row citing a source registered as internal."""
    reg = internal_sources(register)
    src = set(reg.source_id[reg.visibility == INTERNAL])
    ev = set(evidence.loc[evidence.source_id.isin(src), "evidence_id"]) if "source_id" in evidence else set()
    return src, ev


def history_ids(evidence: pd.DataFrame, register: Path = REGISTER) -> set[str]:
    """D-RS-TX-04c: the superseded evidence rows of every registered source, whatever its visibility. They stay out
    of the public export even when their successor is released."""
    from pipeline.evkit.value_check import superseded_ids

    if "source_id" not in evidence or "evidence_id" not in evidence:
        return set()
    src = set(internal_sources(register).source_id)
    return set(evidence.evidence_id[evidence.source_id.isin(src)]) & superseded_ids(evidence)


def internal_content_ids(register: Path = CONTENT_REGISTER) -> set[str]:
    """Evidence ids listed for internal content (evidence_id, reason, decided_by, date), D-RS-TX-01b."""
    if not register.exists():
        return set()
    return set(pd.read_csv(register, dtype=str, keep_default_na=False).evidence_id)


def _raw_prefixes(src: Iterable[str]) -> tuple[str, ...]:
    return tuple(f"raw/sources/{s}/" for s in src)


def public_rows(df: pd.DataFrame, src: set[str], ev: set[str]) -> pd.DataFrame:
    """The rows of a table that may leave internal outputs."""
    keep = pd.Series(True, index=df.index)
    if "source_id" in df:
        keep &= ~df["source_id"].astype(str).isin(src)
    if "evidence_id" in df:
        keep &= ~df["evidence_id"].astype(str).isin(ev)
    pre = _raw_prefixes(src)
    for col in ("path", "archive_path", "live_payload", "payload", "file"):
        if col in df and pre:
            keep &= ~df[col].astype(str).str.startswith(pre)
    return df[keep]


def release_paths(paths: Iterable[str], register: Path = REGISTER) -> list[str]:
    """A release's path list without the internal sources' raw folders and claims files."""
    reg = internal_sources(register)
    pre = _raw_prefixes(reg.source_id)
    files = {f.strip() for x in reg.claims_files for f in x.split(";") if f.strip()}
    return [p for p in paths if not (p.startswith(pre) or p.rstrip("/") + "/" in pre or p in files)]


def problems(
    paths: Iterable[str] = (),
    parquet: Path | None = None,
    register: Path = REGISTER,
    content_register: Path = CONTENT_REGISTER,
    evidence: pd.DataFrame | None = None,
) -> list[str]:
    """What still leaks: internal paths in a release list, internal rows in the Parquet exports. D-RS-TX-05 C.5 (FB-EV-24): the
    history set comes from the tracked evidence table (or `evidence`), not from the export, so an export that keeps an old row
    without its successor is reported."""
    paths = list(paths)
    if parquet is not None and parquet.exists() and evidence is None:
        evidence = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    out = [f"release list holds internal path {p}" for p in sorted(set(paths) - set(release_paths(paths, register)))]
    reg = internal_sources(register)
    reg = reg[reg.visibility == INTERNAL]  # D-RS-TX-04c: row drops are for internal sources only
    src = set(reg.source_id)
    prefixes = tuple(p for p in reg.evidence_prefix if p)
    if parquet is not None and parquet.exists():
        for f in sorted(parquet.glob("*.parquet")):
            df = pd.read_parquet(f)
            bad = ~df.index.isin(public_rows(df, src, internal_content_ids(content_register)).index)
            if "evidence_id" in df and prefixes:
                bad |= df["evidence_id"].astype(str).str.startswith(prefixes).to_numpy()
            if f.stem == "evidence":  # D-RS-TX-04c: a superseded row of a registered source
                bad |= df["evidence_id"].astype(str).isin(history_ids(evidence, register)).to_numpy()
            n = int(bad.sum())
            if n:
                out.append(f"{f.name}: {n} internal row(s)")
        out += content_problems(parquet, evidence, register)
    return out


def content_problems(parquet: Path, evidence: pd.DataFrame | None = None, register: Path = REGISTER) -> list[str]:
    """D-RS-TX-01d/g: interview content or naming left in an export, per table (evidence rows by field; other tables by cell, the
    reviewed allowlist and the withheld marker aside), registered cells not withheld, and an export stamped non-release."""
    out = []
    if (parquet / NON_RELEASE).exists():
        out.append(f"{NON_RELEASE}: the export was built without the internal transcript (MATCH_ALLOW_NO_TRANSCRIPT); not for release")
    E = evidence if evidence is not None else pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    det, cells = Detector(E, register), internal_cells()
    covered: set[int] = set()  # D-RS-TX-04a (b): transcript tokens quoted anywhere in the export
    for f in sorted(parquet.glob("*.parquet")):
        df = pd.read_parquet(f)
        cols = [c for c in df.columns if df[c].dtype == object]
        if not cols:
            continue
        key = df.columns[0]
        n = 0
        for r in df.to_dict("records"):
            covered.update(det.covered(r[c] for c in cols if isinstance(r[c], str) and r[c] != REDACTED))  # allowlisted cells too
            if f.stem == "evidence":
                h = det.row_hits(r, cols)
            else:
                k = str(r[key])
                a = det.row_anchored(r, cols)
                h = [
                    x
                    for c in cols
                    if isinstance(r[c], str) and r[c] != REDACTED
                    for x in (det.identity_hits(r[c], a) if allowed(f.stem, k, c) else det.hits(r[c], a))
                ]
                h += [("register", c) for c in cols if (f.stem, k, c) in cells and r[c] != REDACTED]
            n += bool(h)
        if n:
            out.append(f"{f.name}: {n} row(s) with interview content or naming")
    if len(covered) > QUOTE_CAP:
        out.append(f"quote cap: the export quotes {len(covered)} transcript tokens, over the cap of {QUOTE_CAP} (D-RS-TX-04a)")
    return out


# ---- D-RS-TX-01d/g: the interview-content detector (one implementation for the export, `check` and the tests) --------------------
import hashlib
import html
import os
import re
import subprocess
import unicodedata
import warnings

from pipeline.paths import private_dir

TRANSCRIPTS_ENV = "MATCH_INTERNAL_TRANSCRIPTS"  # ';'-separated paths of internal transcripts; never copied into the repo
OPT_OUT_ENV = "MATCH_ALLOW_NO_TRANSCRIPT"  # =1: run without the transcript, warn, stamp the export non-release
NON_RELEASE = "NOT_FOR_RELEASE.txt"
# D-RS-RELCLEAN-02a: no private path in the code. The transcript, the identity list and the baseline come from their environment
# variables or from KEY=VALUE lines in a local config (gitignored .match-local.cfg at the repo root, or match_local.cfg in the private
# root). Nothing configured: the check skips with a notice and an export is stamped NOT_FOR_RELEASE, unless MATCH_RELEASE=1
# (make release-check), which fails. Configured: fail-closed as before (D-RS-TX-01g).
DEFAULT_TRANSCRIPTS: tuple[Path, ...] = ()
RELEASE_ENV = "MATCH_RELEASE"
LOCAL_CONFIG = ".match-local.cfg"
CELLS = ROOT / "evidence" / "tables" / "internal_content_cells.csv"
REDACTED = "[withheld from the public export: internal source (D-RS-TX-01d)]"
CORPUS_FIELDS = ("quote", "item", "quantity", "value_text", "notes")
COMMON_PHRASES = {("version", "of", "the", "match", "act")}  # explicit: public stock phrases the transcript happens to contain
# D-RS-TX-04a (d), note 229: the approved public citation forms. D-RS-TX-05 C.4 (FB-EV-05): accepted only while a registered
# source is citable-pseudonymous, and only as a whole cell or a delimited clause; masked with CITED, which the naming patterns see.
CITATIONS = ("Lithos (pseudonym), interview, 4 Dec 2026", "Lithos (pseudonym), Semi Doped podcast, 4 Dec 2026")
CITED = " citedsource "
# D-RS-TX-04a (a): the private identity list (kind<TAB>term per line; literal | near), kept outside every worktree, never in git;
# read by sha256 (internal_sources.csv identity_sha256). Fails closed like the transcript.
IDENTITY_ENV = "MATCH_IDENTITY_LIST"
DEFAULT_IDENTITY: tuple[Path, ...] = ()  # D-RS-RELCLEAN-02a: configured only (the file: dir 700, file 600; outside every worktree)
# D-RS-TX-05 C.2 (FB-EV-02): identity terms are matched on normalised text (_words). A near term fails anywhere in a cell that
# refers to the interviewee (_REF, on the normalised text), and anywhere in a row of a registered source or one that cites an XLG
# id or an interview source id; in a tracked file, within FILE_NEAR_WORDS words of a reference. A component of a multi-word
# literal (RARE_MIN letters or more) counts as a near term when the public evidence text holds it at most RARE_MAX times.
FILE_NEAR_WORDS, RARE_MIN, RARE_MAX = 40, 4, 5
_REF_WORDS = (
    r"lithos\w*|graphein|graphene|litas|lithowar|interviewee|pseudonymous|pseudonym|xlg \d{3}"
    r"|the expert|the engineer|an engineer|the practitioner"
)
_PSEUDONYM = re.compile(r"\b(?:lithos|graphein|graphene|litas|lithosgraphein\w*|lithowar|the interviewee|pseudonymous|pseudonym)\b", re.I)
# D-RS-TX-04a (b), D-RS-TX-05 C.3 (FB-EV-04): quote cap on normalised tokens (_ctoks). Matches are chains of SEED-token runs on one
# alignment, with at most GAP changed, dropped or inserted tokens between runs. One text: a chain spanning LONG_RUN transcript tokens
# (about 300 characters at the transcript's 5.4 characters per token) fails. The whole export: the transcript tokens spanned by
# chains of COVER_RUN or more matched tokens, union over every exported text cell (allowlisted cells included), must stay at or
# under QUOTE_CAP (15% of the transcript's 8,472 tokens).
LONG_RUN, COVER_RUN, QUOTE_CAP, SEED, GAP = 56, 8, 1270, 4, 3
# Reviewed allowlist (D-RS-TX-01e/g): (table, key pattern, columns) whose text shares wording or a phrase with the interview by
# design or by coincidence. legacy_fields of an allowed evidence row is scanned with the allowed fields' text taken out.
ALLOW = (
    ("evidence", re.compile(r"^TX-LP-0\d-p\d$"), {"quote", "quantity"}),  # the same speaker's public podcast; shared question
    ("evidence", re.compile(r"^RNDM-008$"), {"quote_en", "verifier_notes", "notes", "legacy_fields"}),  # an Asian Metal interviewee
    ("evidence", re.compile(r"^TX-SCA-04$"), {"notes", "legacy_fields"}),  # 'the practitioner evidence' = the public podcast rows
    ("evidence", re.compile(r"^CONVOUT-BRK-002$"), {"quantity", "legacy_fields"}),  # a public earnings-call summary dated 4 Dec
    # D-PILZ-MERGE-NAMING-01: the 17 Dec 2026 call with Konstantin Pilz (T-882b5fab56), cleared for public attribution by Quinn;
    # its source type "expert interview (one person, relayed)" names the kind of source, not the 4 Dec interview
    ("evidence", re.compile(r"^PILZSMUG-01[0-3]$"), {"source_type", "legacy_fields"}),
    ("sources", re.compile(r"^T-882b5fab56$"), {"source_type"}),
    ("open_questions", re.compile(r"^OQ-153$"), {"question"}),  # project question wording shared with an XLG quantity
    ("open_questions_by_voi", re.compile(r"^OQ-153$"), {"question"}),
)
_STOP = set(
    """a an the and or but if then so of to in on at by for with from as is are was were be been being it its this that these
those there here i you he she we they me him her us them my your his our their not no do does did done have has had will would can could
should may might must just very really like know think mean yeah yes okay ok um uh right well also about into out up down over than too
what which who whom when where why how all any some more most other such only own same one two get got go going say said""".split()
)
_TOK = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
_NUMW = r"(?:\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|dozen|half|a couple|a few)\b)"
_XLG_REF = re.compile(r"\bXLG-\d{3}(?:-[a-z]\d+)?\b")
_XLG_NUM = re.compile(
    r"XLGREF\W+(?:(?!XLGREF)[\w'%~]+\W+){0,5}?(?:" + _NUMW + r"|gives?\b|puts?\b|a figure)"
    r"|(?<![\w-])\d[\d.,]*\s*\w{0,12}[ :=,(')]{1,4}XLGREF",
    re.I,
)  # on the text with ids stripped, XLG ids as XLGREF
_EXCEPT = re.compile(r"\s+(?:targets?|list|questions?|package|came 8 days,? not two weeks|fallback)\b", re.I)
_DIGIT_SOON = re.compile(r"^\W*(?:[\w'%~]+\W+){0,6}?(?:[^\s\d]*" + _NUMW + ")", re.I)


_FORMAT = re.compile(
    "[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufe00-\ufe0f\ufeff\ufff9-\ufffb\U000e0000-\U000e007f]"
)
# characters that can change under _clean (entities, NFKC compatibility forms, format characters): a text without any of them is
# normalised by lower-casing and splitting alone (the tracked-file scan's fast path)
_NEEDS_CLEAN = re.compile(
    "&(?:#\\d+|#x[0-9a-f]+|[a-z][a-z0-9]*);|[\u00a0-\u00bf\u02b0-\u036f\u0600-\u0605\u061c\u06dd\u070f\u115f"
    "\u1160\u17b4\u17b5\u180b-\u180f\u1d00-\u1dbf\u2000-\u24ff\u2c7c\u2c7d\u3000-\u303f\u3200-\u33ff"
    "\ua69c\ua69d\ua770\ua7f8-\ua7f9\uab5c-\uab5f\ufb00-\ufb4f\ufe00-\ufe6f\ufeff-\uffef"
    "\U0001d400-\U0001d7ff\U0001f100-\U0001f1ff\U000e0000-\U000e007f]",
    re.I,
)


def _clean(s: str) -> str:
    """D-RS-TX-05 C.2: HTML entities unescaped, NFKC, zero-width and other format characters removed."""
    if s.isascii() and "&" not in s:
        return s
    s = _FORMAT.sub("", unicodedata.normalize("NFKC", html.unescape(s)))
    return "".join(ch for ch in s if unicodedata.category(ch) != "Cf") if not s.isascii() else s


def _words(s: str) -> list[str]:
    """Identity tokens: cleaned, case-folded, every run of non-alphanumerics (hyphen, underscore, markdown, apostrophe) a break."""
    return re.findall(r"[a-z0-9]+", _clean(s).lower())


def _ctoks(s: str) -> list[str]:
    """Quote-cap tokens: cleaned, case-folded, apostrophes dropped (don't = dont), other non-alphanumerics a break."""
    return re.findall(r"[a-z0-9]+", re.sub(r"['\u2018\u2019\u02bc`\u00b4]", "", _clean(s).lower()))


def _joined(w: list[str]) -> str:
    return " " + " ".join(w) + " "


def _toks(s: str) -> list[str]:
    return _TOK.findall(_clean(s).lower().replace("’", "'"))


_IDS = re.compile(r"\b(?!XLG-)[A-Za-z_]\w*(?:\.\w+)+\b|\b(?!XLG-)[A-Z][A-Z0-9]*(?:-[A-Za-z0-9.]+)+\b")  # parameter and row ids


def _strip_ids(s: str) -> str:
    return _IDS.sub(" ", s)


def internal_cells(path: Path = CELLS) -> set[tuple[str, str, str]]:
    """The curated register of exported cells to withhold (table, key = the table's first column, column), D-RS-TX-01g."""
    if not path.exists():
        return set()
    r = pd.read_csv(path, dtype=str, keep_default_na=False)
    return set(zip(r.table, r.key, r.column))


def allowed(table: str, key: str, column: str) -> bool:
    """True when the cell is on the reviewed allowlist."""
    return any(t == table and k.match(key) and column in cols for t, k, cols in ALLOW)


def _names(src_ids: set[str]) -> re.Pattern:
    ids = "|".join(re.escape(x.lower()) for x in sorted(src_ids)) or "t-b6af7911ac"
    date = r"(?:4(?:th)? dec(?:ember)?\.?(?: 2026)?|dec(?:ember)?\.? 4(?:th)?(?:,? 2026)?|2026-12-04)"
    talk = r"(?:call|conversation|interview(?:ee|er)?|chat|discussion|session|meeting|talk|expert|practitioner)"
    return re.compile(
        r"\b(?:private|internal|lithos|expert|practitioner)[ -]interview\b"
        r"|\binterview,? which is internal|\binterview \(internal\)|\binternal use only\b|\bgranola\b"
        rf"|\b{date}\W+(?:\w+\W+){{0,3}}?{talk}\b|\b{talk}\W+(?:\w+\W+){{0,3}}?{date}"
        r"|\bthe interviewee\b|\bthe practitioner\b"
        r"|\b(?:\w+'s|our|my)\s+interviewee\b"  # D-RS-STG-02f: "the team's interviewee", "our interviewee"
        r"|\btold (?:\w+\W+){0,1}?(?:quinn|ennis)\b|\b(?:quinn|ennis)\b\W+(?:\w+\W+){0,1}?privately\b"
        r"|\b(?:quinn|ennis)\b(?!'s call)\W+(?:\w+\W+){0,4}?(?:conversation|interview|chat|spoke)\b"
        r"|\bquinn's call\b\W+(?:[\w'%~.-]+\W+){0,7}?(?:"
        + date
        + r"|\d+(?:\.\d+)?\s*(?:a|per|/)\s*(?:year|yr|quarter|month)s?|at \d|puts?\b|gives?\b|said|told|says)"
        r"|\bnote 192\W+(?:\w+\W+){0,2}?(?:claims?\W*)?#?\d|\b192 expert|\bclaims? #?\d+ of note 192"
        r"|\bthe expert'?s (?:view|statement|outcome|claim|figure)\b|\bexpert \([^)]*\binternal\)|\btranscript (?:is )?held\b"
        r"|\bturns? \d{1,3}\b(?:\s*(?:,|and)\s*\d{1,3})*\)|\bthe expert (?:says|said|puts|gives)\b"
        rf"|\b(?:{ids})\b"
        # D-RS-TX-05 C.4: wording glued to an accepted citation (masked as CITED) still trips
        r"|\bcitedsource\b\W+(?:[\w'%~.-]+\W+){0,3}?(?:quinn|ennis|private|privately|internal|call|conversation|chat|session|"
        r"meeting|granola|transcript|recording|conducted|unpublished)\b"
        r"|\b(?:quinn|ennis|private|internal|call|conversation|chat|session|meeting|granola|transcript)\b\W+(?:[\w'%~.-]+\W+){0,3}?"
        r"citedsource\b",
        re.I,
    )


class TranscriptMissing(RuntimeError):
    """The internal transcript the interview-content check needs is not available."""

    pass


class IdentityListMissing(TranscriptMissing):
    """D-RS-TX-04a (a): the private identity list with the registered sha256 was not read (or the register names none)."""


class IdentityLeak(RuntimeError):
    """D-RS-TX-05 C.5: an export would write an evidence row with an identity hit or a long transcript span, or quote more of the
    transcript than the cap; nothing is written."""


def _identity_candidates() -> list[Path]:
    return [Path(p) for p in setting(IDENTITY_ENV).split(";") if p] or list(DEFAULT_IDENTITY)


def read_identity(path: Path) -> tuple[list[str], list[str]]:
    """(literal terms, near terms) of a private identity list. D-RS-TI-03b item 3: a line of another kind, a line without a term,
    or a list with no term raises (line numbers only in the message)."""
    lit, near = [], []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        kind, _, term = line.partition("\t")
        if kind.strip() not in ("literal", "near") or not _words(term):
            raise IdentityListMissing(f"identity list line {n}: not 'literal<TAB>term' or 'near<TAB>term' (D-RS-TI-03b)")
        (lit if kind.strip() == "literal" else near).append(term.strip())
    if not lit and not near:
        raise IdentityListMissing("identity list holds no term (D-RS-TI-03b)")
    return lit, near


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def identity_need(register: Path = REGISTER) -> set[str]:
    """The identity-list sha256s the register names. D-RS-TX-05 C.1 (FB-EV-14): a row with a transcript_sha256 and no
    identity_sha256 raises, so a register cannot switch the identity check off by leaving the column out."""
    reg = internal_sources(register)
    blank = pd.Series("", index=reg.index, dtype=str)
    t, i = reg.get("transcript_sha256", blank), reg.get("identity_sha256", blank)
    bad = sorted(reg.source_id[(t != "") & (i == "")])
    if bad:
        raise IdentityListMissing(f"internal_sources.csv: {', '.join(bad)} name(s) a transcript_sha256 but no identity_sha256 (D-RS-TX-05 C.1)")
    return {x for x in i if x}


def _read_identity_lists(need: set[str], identity: Iterable[Path] | None) -> tuple[list[str], list[str], set[str]]:
    """(literal, near, missing sha256s) for the lists with a registered sha256 among the candidates."""
    paths = [p for p in (_identity_candidates() if identity is None else [Path(p) for p in identity]) if p.is_file()]
    found = [(p, s) for p in paths for s in [_sha(p)] if s in need]
    lit: list[str] = []
    near: list[str] = []
    for p, _ in found:
        a, b = read_identity(p)
        lit, near = lit + a, near + b
    return lit, near, need - {s for _, s in found}


def _ref_pattern(src_ids: Iterable[str], words: bool = True) -> re.Pattern:
    """A reference to the interviewee on normalised text (_joined(_words(...))): the pseudonym's spellings and handle forms, an XLG
    id, an interview source id, and (words=True) the role phrases."""
    ids = [" ".join(_words(x)) for x in sorted(src_ids)]
    alt = (_REF_WORDS if words else r"xlg \d{3}") + "".join("|" + re.escape(x) for x in ids if x)
    return re.compile(r" (?:" + alt + r")(?= )")


class IdentityTerms:
    """The identity list compiled for normalised text (D-RS-TX-05 C.2); shared by the Detector and the tracked-file scan. Holds
    no term in any message it produces. D-RS-TI-03b item 1: a term also matches with s, es or a possessive 's on its last token."""

    def __init__(self, literal: Iterable[str], near: Iterable[str], public_text: str = ""):
        lit = [x for x in (" ".join(_words(t)) for t in literal) if x]
        self.literal = sorted({v for x in lit for v in (x, " ".join(reversed(x.split())))})
        comps = {c for x in lit if len(x.split()) > 1 for c in x.split() if len(c) >= RARE_MIN and c not in _STOP and not re.fullmatch(_REF_WORDS, c)}
        rare = {c for c in comps if public_text.count(f" {c} ") <= RARE_MAX}
        self.near = sorted(({x for x in (" ".join(_words(t)) for t in near) if x} | rare) - set(self.literal))
        self.all = self.literal + self.near  # a hit's term index is its position here (never the term)
        self._re = [re.compile(" " + re.escape(x) + r"(?:s|es)?(?: s)?(?= )") for x in self.all]
        toks = sorted({max(x.split(), key=len) for x in self.all}, key=len, reverse=True)
        self.prefilter = re.compile("|".join(re.escape(x) for x in toks)) if toks else None

    def __bool__(self) -> bool:
        return bool(self.all)

    def _find(self, s: str, i: int) -> list[int]:
        """Character offsets of term i (with its plural / possessive endings) in a normalised text."""
        if " " + self.all[i] not in s:
            return []
        return [m.start() for m in self._re[i].finditer(s)]

    def hits(self, s: str, anchored: bool, ref: re.Pattern) -> list[tuple[str, str]]:
        """On one normalised text cell: literal terms anywhere; near terms anywhere if the cell or its row refers to the interviewee."""
        nl = len(self.literal)
        out = [("identity", "literal term") for i in range(nl) if self._find(s, i)]
        near = [i for i in range(nl, len(self.all)) if self._find(s, i)]
        if near and (anchored or ref.search(s)):
            out += [("identity", "near term with a reference to the interviewee") for _ in near]
        return out

    def file_hits(self, s: str, ref: re.Pattern, window: int = FILE_NEAR_WORDS) -> list[tuple[int, int]]:
        """On a whole normalised text: (term index, word position) of every literal occurrence and of every near-term occurrence
        within `window` words of a reference."""
        import bisect

        out: list[tuple[int, int]] = []
        found = [(i, k) for i in range(len(self.all)) for k in self._find(s, i)]
        if not found:
            return out
        sp = [m.start() for m in re.finditer(" ", s)]
        refs = None
        for i, k in found:
            w = bisect.bisect_right(sp, k)
            if i < len(self.literal):
                out.append((i, w))
                continue
            if refs is None:
                refs = [bisect.bisect_right(sp, m.start()) for m in ref.finditer(s)]
            a = bisect.bisect_left(refs, w - window)
            if a < len(refs) and refs[a] <= w + window:
                out.append((i, w))
        return out


def _local_configs() -> list[Path]:
    return [ROOT / LOCAL_CONFIG, private_dir() / "match_local.cfg"]


def setting(key: str) -> str:
    """A private path setting: the environment variable, else the first local config file that sets it (KEY=VALUE lines), else ''."""
    if os.environ.get(key):
        return os.environ[key]
    for f in _local_configs():
        if f.is_file():
            for line in f.read_text().splitlines():
                k, eq, v = line.partition("=")
                if eq and k.strip() == key and v.strip():
                    return v.strip()
    return ""


def configured() -> bool:
    """True when the transcript or the identity list is configured on this machine (D-RS-RELCLEAN-02a)."""
    return bool(setting(TRANSCRIPTS_ENV) or setting(IDENTITY_ENV))


def unconfigured_skip() -> bool:
    """Nothing configured and not a release check: the internal check skips, an export is stamped non-release."""
    return not configured() and os.environ.get(RELEASE_ENV) != "1"


def transcript_status(register: Path = REGISTER) -> tuple[bool, str]:
    """(every registered transcript sha256 is found on this machine, a reason)."""
    need = {x for x in internal_sources(register).get("transcript_sha256", pd.Series(dtype=str)) if x}
    have = {_sha(p) for p in _candidates() if p.exists()}
    miss = need - have
    return (
        not miss,
        "transcript(s) found"
        if not miss
        else f"internal transcript with sha256 {', '.join(sorted(x[:16] for x in miss))}... not found ({TRANSCRIPTS_ENV} or {LOCAL_CONFIG})",
    )


def _candidates() -> list[Path]:
    return [Path(p) for p in setting(TRANSCRIPTS_ENV).split(";") if p] or list(DEFAULT_TRANSCRIPTS)


def _public_text(evidence: pd.DataFrame, registered: set[str]) -> str:
    pub = evidence.loc[~evidence.source_id.isin(registered)] if "source_id" in evidence else evidence
    return _joined(_words(" ".join(str(v) for f in ("quote", "item", "quantity", "notes") if f in pub for v in pub[f])))


class Detector:
    """Interview content and naming in a text. Corpus: the internal rows' quote / item / quantity / value_text / notes and the
    registered internal transcripts (by sha256). Fails closed (D-RS-TX-01g): raises TranscriptMissing unless every transcript the
    register names is read, and IdentityListMissing unless the registered identity list is read, or MATCH_ALLOW_NO_TRANSCRIPT=1
    (a warning; release_ok False)."""

    def __init__(self, evidence: pd.DataFrame, register: Path = REGISTER, transcripts: Iterable[Path] | None = None, identity: Iterable[Path] | None = None):
        src, ev = internal_ids(evidence, register)
        reg = internal_sources(register)
        self.registered = set(reg.source_id)
        self.citable = bool((reg.visibility == CITABLE).any())  # D-RS-TX-05 C.4: the citation form is accepted only then
        need = {x for x in reg.get("transcript_sha256", pd.Series(dtype=str)) if x}
        need_id = identity_need(register)  # raises on a transcript without an identity list
        cands = [Path(p) for p in transcripts] if transcripts is not None else _candidates()
        self.transcripts = [p for p in cands if p.exists() and _sha(p) in need]
        miss = need - {_sha(p) for p in self.transcripts}
        self.release_ok = not miss
        if miss:
            msg = (
                f"internal transcript(s) not read (sha256 {', '.join(sorted(m[:16] for m in miss))}...): the interview detector would run on the XLG rows only"
            )
            skip = transcripts is None and unconfigured_skip()  # D-RS-RELCLEAN-02a: not configured here: non-release, not an error
            if os.environ.get(OPT_OUT_ENV) != "1" and not skip:
                raise TranscriptMissing(msg + f"; set {TRANSCRIPTS_ENV}, or {OPT_OUT_ENV}=1 for a non-release run")
            warnings.warn(msg + (" (not configured on this machine: not for release)" if skip else f" ({OPT_OUT_ENV}=1: not for release)"), stacklevel=2)
        x = evidence.loc[evidence.evidence_id.isin(ev)]
        verbatim = [str(v) for v in x["quote"]] if "quote" in x else []
        derived = [str(v) for f in CORPUS_FIELDS[1:] if f in x for v in x[f]]
        # project wording an internal row copied from a public row written before any internal row (the tables are append-only)
        first = int(evidence.index[evidence.evidence_id.isin(ev)].min()) if len(x) else len(evidence)
        older = evidence.loc[(evidence.index < first)]
        older7 = {
            tuple(w[i : i + 7])
            for f in ("quote", "item", "quantity", "notes")
            if f in older
            for v in older[f]
            for w in [_toks(_strip_ids(str(v)))]
            for i in range(len(w) - 6)
        }
        verbatim += [p.read_text(errors="replace") for p in self.transcripts]
        # phrases public sources also use are not interview content: 5-word runs found in the quotes of public rows (other than the
        # same speaker's podcast rows, TX-LP-*) are left out of the verbatim set
        pub = evidence.loc[~evidence.evidence_id.isin(ev) & ~evidence.evidence_id.str.startswith("TX-LP-")] if "quote" in evidence else evidence[:0]
        public5 = {tuple(w[i : i + 5]) for q in pub.get("quote", []) for w in [_toks(_strip_ids(str(q)))] for i in range(len(w) - 4)}
        self.five: set[tuple] = set()  # verbatim words (quotes, transcripts): 5-word runs
        self.seven: set[tuple] = set()  # the internal rows' own item / quantity / value_text / notes (project wording): 7-word runs
        self.four: dict[tuple, set] = {}
        for d, t in enumerate(verbatim + derived):
            w = _toks(_strip_ids(t))
            for i in range(len(w) - 3):
                self.four.setdefault(tuple(w[i : i + 4]), set()).add((d, i))
            if d < len(verbatim):
                self.five.update(
                    g
                    for i in range(len(w) - 4)
                    for g in [tuple(w[i : i + 5])]
                    if sum(t_ not in _STOP for t_ in g) >= 3 and g not in public5 and g not in COMMON_PHRASES
                )
            else:
                self.seven.update(g for i in range(len(w) - 6) for g in [tuple(w[i : i + 7])] if sum(t_ not in _STOP for t_ in g) >= 4 and g not in older7)
        self.names = _names(src)
        # D-RS-TX-04a (a), D-RS-TX-05 C.1-2: the identity list, fail-closed by its registered sha256, matched on normalised text
        lit, near, miss_id = _read_identity_lists(need_id, identity)
        if miss_id:
            self.release_ok = False
            msg = f"identity list(s) not read (sha256 {', '.join(sorted(m[:16] for m in miss_id))}...): the identity check would not run"
            skip = identity is None and unconfigured_skip()  # D-RS-RELCLEAN-02a
            if os.environ.get(OPT_OUT_ENV) != "1" and not skip:
                raise IdentityListMissing(msg + f"; set {IDENTITY_ENV}, or {OPT_OUT_ENV}=1 for a non-release run")
            warnings.warn(msg + (" (not configured on this machine: not for release)" if skip else f" ({OPT_OUT_ENV}=1: not for release)"), stacklevel=2)
        needs_pub = any(len(_words(t)) > 1 for t in lit)
        self.terms = IdentityTerms(lit, near, _public_text(evidence, self.registered) if needs_pub else "")
        self.ref = _ref_pattern(self.registered)
        self.row_ref = _ref_pattern(self.registered, words=False)
        # D-RS-TX-05 C.3: the transcript's normalised tokens and an index of their SEED-grams, for the long span and the cap
        self.t_toks: list[str] = []
        for p in self.transcripts:
            self.t_toks += _ctoks(p.read_text(errors="replace")) + ["\x00"]
        self.t_index: dict[tuple, list[int]] = {}
        for i in range(len(self.t_toks) - SEED + 1):
            self.t_index.setdefault(tuple(self.t_toks[i : i + SEED]), []).append(i)
        self._runs: dict[str, list] = {}

    def transcript_runs(self, text: str) -> list[tuple[int, int, int]]:
        """(transcript start, transcript span, matched tokens) of each chain of COVER_RUN or more matched transcript tokens in the
        text. A chain links SEED-token runs on one alignment, allowing up to GAP changed, dropped or inserted tokens between them;
        where chains overlap in the text, the one with more matched tokens is kept."""
        if not text or not self.t_index:
            return []
        if text in self._runs:
            return self._runs[text]
        w = _ctoks(text)
        chains: list[list[int]] = []  # [text start, transcript start, last seed's text pos, its transcript pos, matched]
        active: list[list[int]] = []
        for i in range(len(w) - SEED + 1):
            js = self.t_index.get(tuple(w[i : i + SEED]))
            active = [c for c in active if i - c[2] <= SEED + GAP]
            if not js:
                continue
            used = set()
            for c in active:
                di = i - c[2]
                best = min(((abs((j - c[3]) - di), j) for j in js if 0 < j - c[3] <= SEED + GAP and abs((j - c[3]) - di) <= GAP), default=None)
                if best is not None:
                    c[2], c[3], c[4] = i, best[1], c[4] + min(di, SEED)
                    used.add(best[1])
            for j in js:
                if j not in used:
                    c = [i, j, i, j, SEED]
                    chains.append(c)
                    active.append(c)
        keep: list[list[int]] = []
        for c in sorted((c for c in chains if c[4] >= COVER_RUN), key=lambda c: -c[4]):
            a, b = c[0], c[2] + SEED
            if all(min(b, k[2] + SEED) - max(a, k[0]) <= (b - a) // 2 for k in keep):
                keep.append(c)
        out = [(c[1], c[3] + SEED - c[1], c[4]) for c in keep]
        if len(self._runs) > 200_000:
            self._runs.clear()
        self._runs[text] = out
        return out

    def covered(self, texts: Iterable[str]) -> set[int]:
        """The transcript token positions the texts quote (chains of COVER_RUN or more matched tokens)."""
        return {p for t in texts for j, n, _ in self.transcript_runs(t) for p in range(j, j + n)}

    def row_anchored(self, row: dict, fields: Iterable[str]) -> bool:
        """D-RS-TX-05 C.2: a row of a registered source, or one that cites an XLG id or an interview source id in any field."""
        if str(row.get("source_id", "")) in self.registered:
            return True
        return any(isinstance(v, str) and self.row_ref.search(_joined(_words(v))) for f in fields for v in [row.get(f)])

    def identity_hits(self, text: str, anchored: bool = False) -> list[tuple[str, str]]:
        """D-RS-TX-04a (a, b), D-RS-TX-05 C.2-3: identity (literal terms anywhere; near terms in a text or row that refers to the
        interviewee) and a long transcript span. No allowlist applies."""
        if not text:
            return []
        out = self.terms.hits(_joined(_words(text)), anchored, self.ref)
        out += [("transcript span", f"{n} tokens") for _, n, _ in self.transcript_runs(text) if n >= LONG_RUN]
        return out

    def _mask_citations(self, text: str) -> tuple[str, int]:
        """D-RS-TX-05 C.4: an approved citation form, as a whole cell or a delimited clause, becomes CITED; only while a registered
        source is citable-pseudonymous. Returns (the text, the number of citation forms glued to other wording, each a hit)."""
        if not self.citable:
            return text, 0
        glued = 0
        for c in CITATIONS:
            k = text.find(c)
            while k >= 0:
                before, after = text[:k].rstrip(), text[k + len(c) :]
                glued += not ((not before or before[-1] in ":;(.!?") and re.match(r"\s*$|[.;)][\s.;)]*(?:\s|$)", after))
                text = text[:k] + CITED + after
                k = text.find(c, k + len(CITED))
        return text, glued

    def hits(self, text: str, anchored: bool = False) -> list[tuple[str, str]]:
        if not text:
            return []
        out = self.identity_hits(text, anchored)
        text, glued = self._mask_citations(text)
        out += [("names", "a citation form glued to other wording")] * glued
        out += [("names", m.group(0)) for m in self.names.finditer(text)]
        for m in re.finditer(r"\bthe interview\b", text, re.I):  # exceptions hold only with no figure soon after
            rest = text[m.end() :]
            e = _EXCEPT.match(rest)
            if not e or _DIGIT_SOON.match(rest[e.end() :]):
                out.append(("names", m.group(0) + (e.group(0) if e else "")))
        out += [("xlg+number", m.group(0)) for m in _XLG_NUM.finditer(_strip_ids(_XLG_REF.sub("XLGREF", text)))]
        w = _toks(_strip_ids(text))
        for i in range(len(w) - 4):
            g = tuple(w[i : i + 5])
            if g in self.five:
                out.append(("5-word run", " ".join(g)))
                break
        for i in range(len(w) - 6):
            g = tuple(w[i : i + 7])
            if g in self.seven:
                out.append(("7-word run of an internal row's own text", " ".join(g)))
                break
        for i in range(len(w) - 8):  # 9 words, one changed: both 4-word ends at one corpus position
            a = self.four.get(tuple(w[i : i + 4]))
            if a:
                b = self.four.get(tuple(w[i + 5 : i + 9]), ())
                if any((d, j + 5) in b for d, j in a) and sum(x not in _STOP for x in w[i : i + 9]) >= 3:
                    out.append(("9-word run, one word changed", " ".join(w[i : i + 9])))
                    break
        return out

    def row_hits(self, row: dict, fields: Iterable[str], table: str = "evidence") -> list[tuple[str, str, str]]:
        fields = list(fields)
        key = str(row.get("evidence_id", ""))
        anchored = self.row_anchored(row, fields)
        out = []
        for f in fields:
            v = str(row.get(f, "") or "")
            if allowed(table, key, f):
                out += [(f, k, m) for k, m in self.identity_hits(v, anchored)]  # D-RS-TX-04a: no allowlist for identity / span
                continue
            if f == "legacy_fields":
                for g in ("quote", "quantity", "quote_en", "notes", "verifier_notes"):
                    if allowed(table, key, g) and row.get(g):
                        v = v.replace(str(row[g]), "")
            out += [(f, k, m) for k, m in self.hits(v, anchored)]
        return out

    def identity_row_hits(self, row: dict, fields: Iterable[str]) -> list[tuple[str, str, str]]:
        """Identity and long-span hits only, over every field of a row (D-RS-TX-05 C.5: what stops an export)."""
        fields = list(fields)
        anchored = self.row_anchored(row, fields)
        return [(f, k, m) for f in fields for v in [row.get(f)] if isinstance(v, str) for k, m in self.identity_hits(v, anchored)]


def redact(df: pd.DataFrame, det: Detector, table: str = "", cells: set | None = None) -> tuple[pd.DataFrame, list[tuple[str, str, str]]]:
    """Export-only cell redaction for tables other than evidence / sources (D-RS-TX-01d item 3, 01g item 1): the cells the detector
    flags (the reviewed allowlist aside; identity and long spans always) and the registered cells. Returns (the table, the withheld
    cells as (table, key, column))."""
    cols = [c for c in df.columns if df[c].dtype == object]
    if not cols or not len(df):
        return df, []
    cells = internal_cells() if cells is None else cells
    keys = df[df.columns[0]].astype(str)
    anchored = [det.row_anchored(r, cols) for r in df[cols].to_dict("records")]
    out, withheld = None, []
    for c in cols:
        mask = pd.Series(
            [
                isinstance(v, str)
                and len(v) > 3
                and v != REDACTED
                and bool(det.identity_hits(v, a) if allowed(table, k, c) else det.hits(v, a))
                or (table, k, c) in cells
                for k, v, a in zip(keys, df[c], anchored)
            ],
            index=df.index,
        )
        if mask.any():
            out = df.copy() if out is None else out
            out.loc[mask, c] = REDACTED
            withheld += [(table, k, c) for k in keys[mask]]
    return (df if out is None else out), withheld


def export_guard(tables: dict[str, pd.DataFrame], det: Detector) -> list[str]:
    """D-RS-TX-05 C.5 (FB-EV-19): what stops an export before any file is written: an evidence row it would export with an identity
    hit or a long transcript span, and a quote cover over QUOTE_CAP across every exported text cell (allowlisted cells included).
    Messages carry ids and counts only."""
    out = []
    ev = tables.get("evidence")
    if ev is not None and len(ev):
        cols = [c for c in ev.columns if ev[c].dtype == object]
        bad = sorted(str(r.get("evidence_id")) for r in ev[cols].to_dict("records") if det.identity_row_hits(r, cols))
        if bad:
            out.append(f"evidence: {len(bad)} row(s) with an identity hit or a long transcript span ({', '.join(bad[:20])})")
    covered: set[int] = set()
    for df in tables.values():
        for c in (c for c in df.columns if df[c].dtype == object):
            covered |= det.covered(v for v in df[c].unique() if isinstance(v, str) and v != REDACTED)
    if len(covered) > QUOTE_CAP:
        out.append(f"quote cap: the export would quote {len(covered)} transcript tokens, over the cap of {QUOTE_CAP}")
    return out


_TAGGED = {"html", "htm", "xhtml", "xml", "svg"}
_TAG = re.compile(r"<([^<>]{0,2000})>")
_INLINE = re.compile(r"/?(?:a|abbr|b|big|code|em|font|i|mark|s|small|span|strike|strong|sub|sup|tt|u)\b", re.I)


def _tag_join(m: re.Match) -> str:
    """An inline tag joins (Zor<b>bulax</b>); any other tag (<br/>, </p>, <td>) separates words."""
    return "" if _INLINE.match(m.group(1).strip()) else " "


_ESC = re.compile(r"\\[ntr\"'/]|\\u([0-9a-fA-F]{4})")


def _decode(data: bytes) -> str | None:
    """D-RS-TI-03b item 3: a blob's text, or None for binary (NUL bytes, not UTF-16, and not valid UTF-8 / UTF-16 once the NULs
    are removed: D-RS-TI-03c item 2)."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace")
    if b"\0" in data:
        s = data[:8192]
        half = len(s) // 2
        ev, od = s[0::2].count(0), s[1::2].count(0)
        if half and od > 0.3 * half and ev < 0.05 * half:
            return data.decode("utf-16-le", "replace")
        if half and ev > 0.3 * half and od < 0.05 * half:
            return data.decode("utf-16-be", "replace")
        for enc in ("utf-8", "utf-16"):  # D-RS-TI-03c: a text with stray NULs is still text
            try:
                return data.replace(b"\0", b"").decode(enc)
            except UnicodeDecodeError:
                pass
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def _blob_texts(path: str, data: bytes) -> list[list[str]]:
    """The texts of a tracked blob to scan, as groups of variants of one text: decompressed (.gz), decoded (UTF-8, Latin-1 or
    UTF-16; binary gives none). D-RS-TI-03c item 2: each group lists the text with JSON-style escapes resolved and as it is, and,
    where it holds tags, with tags removed, tags as spaces and tags kept (attribute text included); a term counts the most hits
    any variant of its group gives."""
    import gzip

    if path.lower().endswith(".gz"):
        try:
            data, path = gzip.decompress(data), path[:-3]
        except (OSError, EOFError):
            pass
    text = _decode(data)
    if text is None:
        return []
    esc = [_ESC.sub(lambda m: chr(int(m.group(1), 16)) if m.group(1) else " ", text), text] if "\\" in text else [text]
    tagged = "<" in text and _TAG.search(text) is not None
    group = [v for x in esc for v in ([_TAG.sub(_tag_join, x), _TAG.sub("", x), _TAG.sub(" ", x), x] if tagged else [x])]
    return [group]


def _rev_text(root: Path, rev: str, rel: str) -> str | None:
    r = subprocess.run(["git", "-C", str(root), "show", f"{rev}:{rel}"], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def identity_scan_hits(
    root: Path = ROOT, identity: Iterable[Path] | None = None, register: Path | None = None, window: int = FILE_NEAR_WORDS, rev: str | None = None
) -> list[tuple[str, str]]:
    """D-RS-TX-05 C.6, D-RS-TI-03b items 2-3: every identity hit in the tracked blobs of the git tree at `root` and in their path
    names (a path's own hits are keyed '<path>::name'). rev (e.g. HEAD): the commit's tree, blobs and register from git objects;
    otherwise the index's paths, read from the worktree where present. Every blob is scanned whatever its extension unless it is
    binary by content. Literal terms anywhere; near terms within `window` words of a reference to the interviewee. Fails closed
    (IdentityListMissing, no opt-out). Returns (path, key) per hit: the key is an HMAC keyed with the private list's bytes over the
    path, the term index and the normalised words around the hit, so it shows no text; the term index is not returned (D-RS-TI-03c:
    it would group hits of one entry across paths)."""
    import hmac
    import io
    import tempfile

    rel_reg = "evidence/tables/internal_sources.csv"
    if register is None and rev:
        txt = _rev_text(root, rev, rel_reg)
        if txt is None:
            raise IdentityListMissing(f"{rev}:{rel_reg} not found: the tracked-file identity scan cannot run")
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            f.write(txt)
        register = Path(f.name)
    register = register or root / rel_reg
    need = identity_need(register)
    if not need:
        raise IdentityListMissing(f"{register} names no identity_sha256: the tracked-file identity scan cannot run")
    paths = [p for p in (_identity_candidates() if identity is None else [Path(p) for p in identity]) if p.is_file()]
    found = sorted((s, p) for p in paths for s in [_sha(p)] if s in need)
    if need - {s for s, _ in found}:
        raise IdentityListMissing(
            f"identity list with sha256 {', '.join(sorted(m[:16] for m in need - {s for s, _ in found}))}... "
            f"not found ({IDENTITY_ENV} or {LOCAL_CONFIG}): the tracked-file identity scan cannot run"
        )
    lit, near, _ = _read_identity_lists(need, [p for _, p in found])
    key = b"".join(p.read_bytes() for _, p in found)
    registered = set(internal_sources(register).source_id)
    needs_pub = any(len(_words(t)) > 1 for t in lit)
    pub = ""
    if needs_pub:
        ev = _rev_text(root, rev, "evidence/tables/evidence.csv") if rev else None
        ev_path = root / "evidence" / "tables" / "evidence.csv"
        if ev is not None or ev_path.exists():
            E = pd.read_csv(io.StringIO(ev) if ev is not None else ev_path, dtype=str, keep_default_na=False)
            pub = _public_text(E, registered)
    terms = IdentityTerms(lit, near, pub)
    ref = _ref_pattern(registered)
    cmd = ["ls-tree", "-r", "-z", rev] if rev else ["ls-files", "-s", "-z"]
    ls = subprocess.run(["git", "-C", str(root), *cmd], capture_output=True, check=True).stdout
    files = []
    for e in ls.split(b"\0"):
        if not e:
            continue
        meta, path = e.split(b"\t", 1)
        mode, sha = (meta.split()[0], meta.split()[2]) if rev else meta.split()[:2]
        files.append((mode, sha, path.decode("utf-8", "surrogateescape")))
    out: list[tuple[str, str]] = []

    def scan(label: str, variants: list[str]) -> None:
        best: dict[int, list[str]] = {}  # term index -> the keys of its hits in its best variant
        for text in variants:
            if terms.prefilter is not None and not terms.prefilter.search(text.lower()) and not _NEEDS_CLEAN.search(text):
                continue
            s = _joined(_words(text))
            hs = terms.file_hits(s, ref, window)
            if not hs:
                continue
            w = s.split()
            keys: dict[int, list[str]] = {}
            seen: dict[tuple[int, str], int] = {}
            for i, k in hs:
                ctx = " ".join(w[max(0, k - 7) : k + 8])
                n = seen[(i, ctx)] = seen.get((i, ctx), 0) + 1  # D-RS-TX-07 item 1: the occurrence ordinal makes every key unique
                msg = f"{label}\0{i}\0{ctx}\0{n}".encode("utf-8", "surrogateescape")
                keys.setdefault(i, []).append(hmac.new(key, msg, hashlib.sha256).hexdigest()[:24])
            for i, ks in keys.items():
                if len(ks) > len(best.get(i, [])):
                    best[i] = ks
        out.extend((label, k) for ks in best.values() for k in ks)

    cat = subprocess.Popen(["git", "-C", str(root), "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for mode, sha, p in files:
            scan(f"{p}::name", [p.replace("/", " / ")])
            if mode not in (b"100644", b"100755"):  # symlinks, submodules: the path name only
                continue
            fp = root / p
            if not rev and fp.is_file() and not fp.is_symlink():
                data = fp.read_bytes()
            else:
                cat.stdin.write(sha + b"\n")
                cat.stdin.flush()
                size = int(cat.stdout.readline().split()[2])
                data = cat.stdout.read(size)
                cat.stdout.read(1)
            for group in _blob_texts(p, data):
                scan(p, group)
    finally:
        cat.stdin.close()
        cat.wait()
    return out


def identity_scan(
    root: Path = ROOT, identity: Iterable[Path] | None = None, register: Path | None = None, window: int = FILE_NEAR_WORDS, rev: str | None = None
) -> dict[str, int]:
    """{path: hits} of identity_scan_hits (a path name's own hits under '<path>::name'): counts only, never the terms."""
    from collections import Counter

    return dict(Counter(p for p, _ in identity_scan_hits(root, identity, register, window, rev)))


# D-RS-TX-07 (FB-EV3C-01): the baseline of identity hits the tracked tree already holds (path and key per
# hit, sorted by key) lives only in $MATCH_PRIVATE_DIR (dir 700, file 600), never in git. The repo pins its sha256 and total only.
BASELINE_ENV = "MATCH_IDENTITY_BASELINE"
DEFAULT_BASELINE = private_dir() / "identity_baseline.csv"  # when neither the variable nor a local config sets it (pipeline.paths)
IDENTITY_BASELINE_SHA256 = "5f9165723ce661c3a73bbd06c5a3cfd516a5b76e3fac54faa71d062e4183d50c"  # integration 8904cb49
IDENTITY_BASELINE_TOTAL = 172


def baseline_path() -> Path:
    """The private baseline file of identity hits (environment override, else the default path)."""
    return Path(setting(BASELINE_ENV) or DEFAULT_BASELINE)


def write_baseline(hits: list[tuple[str, str]], path: Path | None = None) -> tuple[str, int]:
    """Write the private baseline (path,key sorted by key; file 600 in a 700 directory). Returns (sha256, rows), nothing else."""
    path = path or baseline_path()
    keys = [k for _, k in hits]
    if len(set(keys)) != len(keys):
        raise ValueError("repeated identity keys: the baseline must hold unique keys (D-RS-TX-07 item 1)")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    data = "path,key\n" + "".join(f"{p},{k}\n" for p, k in sorted(hits, key=lambda h: h[1]))
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(data)
    os.chmod(path, 0o600)
    return hashlib.sha256(data.encode()).hexdigest(), len(hits)


def read_baseline(path: Path | None = None) -> tuple[str, list[tuple[str, str]]]:
    """(sha256 of the file, [(path, key)]) of the private baseline; FileNotFoundError when it is absent."""
    import csv
    import io

    data = (path or baseline_path()).read_bytes()
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    return hashlib.sha256(data).hexdigest(), [(r["path"], r["key"]) for r in rows]


def identity_guard(
    root: Path = ROOT,
    rev: str | None = "HEAD",
    baseline: Path | None = None,
    pinned_sha: str | None = None,
    pinned_total: int | None = None,
    identity: Iterable[Path] | None = None,
    hits: list[tuple[str, str]] | None = None,
) -> list[str]:
    """D-RS-TX-07 item 3: problems (totals only, never paths, keys or text) between a scan of `rev` and the private baseline. Fails
    when the baseline's sha256 is not the pin, its row count is not the pinned total, a key repeats, or the scan differs from it as
    a multiset (a hit added, removed or moved). FileNotFoundError when the baseline is absent; IdentityListMissing when the list is."""
    from collections import Counter

    pinned_sha = IDENTITY_BASELINE_SHA256 if pinned_sha is None else pinned_sha
    pinned_total = IDENTITY_BASELINE_TOTAL if pinned_total is None else pinned_total
    sha, base = read_baseline(baseline)
    out = []
    if sha != pinned_sha:
        out.append("private baseline sha256 differs from the pinned sha256")
    if len(base) != pinned_total:
        out.append(f"private baseline holds {len(base)} hit(s), the pin says {pinned_total}")
    if len({k for _, k in base}) != len(base):
        out.append(f"private baseline repeats {len(base) - len({k for _, k in base})} key(s)")
    have = Counter(identity_scan_hits(root, identity, rev=rev) if hits is None else hits)
    if any(n > 1 for n in Counter(k for _, k in have.elements()).values()):
        out.append("the scan gives a repeated key")
    want = Counter(base)
    added, gone = sum((have - want).values()), sum((want - have).values())
    if added or gone:
        out.append(f"identity hits differ from the private baseline: {added} added, {gone} gone (scan {sum(have.values())}, baseline {len(base)})")
    return out


def main() -> None:
    """Commands: filter release paths, check the export, scan the tracked tree, or write the private identity-hit baseline."""
    cmd, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("check", [])
    if cmd == "filter":
        paths = Path(args[0]).read_text().splitlines()
        kept = release_paths(paths)
        (Path(args[1]) if len(args) > 1 else Path(args[0])).write_text("\n".join(kept) + "\n")
        print(f"{len(paths) - len(kept)} internal path(s) dropped, {len(kept)} kept")
    elif cmd == "check":
        if unconfigured_skip():  # D-RS-RELCLEAN-02a: one line, exit 0; make release-check (MATCH_RELEASE=1) fails instead
            print(
                "SKIPPED internal-content check: the private transcript and identity list are not configured on this machine "
                f"(maintainers only; {TRANSCRIPTS_ENV} / {IDENTITY_ENV} or {LOCAL_CONFIG}); a database built here is stamped {NON_RELEASE}"
            )
            sys.exit(0)
        if not configured():
            print(f"internal-content check: FAILED: release check ({RELEASE_ENV}=1) and the private transcript and identity list are not configured")
            sys.exit(1)
        paths = Path(args[0]).read_text().splitlines() if args else []
        bad = problems(paths, ROOT / "evidence" / "parquet")
        for b in bad:
            print(b)
        print(f"internal-use check: {len(bad)} problem(s)")
        sys.exit(1 if bad else 0)
    elif cmd == "scan":  # D-RS-TX-05 C.6: every tracked text file; counts only
        rev = args[args.index("--rev") + 1] if "--rev" in args else None
        rest = [a for a in args if a != "--rev" and a != rev]
        hits = identity_scan(Path(rest[0]) if rest else ROOT, rev=rev)
        for path, n in sorted(hits.items()):
            print(f"{path}\t{n}")
        print(f"identity scan: {sum(hits.values())} hit(s) in {len(hits)} tracked file(s)")
        sys.exit(1 if hits else 0)
    elif cmd in ("guard", "baseline"):  # D-RS-TX-07: totals only
        rev = args[args.index("--rev") + 1] if "--rev" in args else "HEAD"
        rest = [a for a in args if a != "--rev" and a != rev]
        root = Path(rest[0]) if rest else ROOT
        if cmd == "baseline":  # writes the private file only; prints its sha256 and row count
            sha, n = write_baseline(identity_scan_hits(root, rev=rev))
            print(f"private baseline written ({baseline_path()}): sha256 {sha}, {n} hit(s)")
            return
        bad = identity_guard(root, rev=rev)
        for b in bad:
            print(b)
        print(f"identity guard at {rev}: {len(bad)} problem(s)")
        sys.exit(1 if bad else 0)
    else:
        sys.exit(
            "usage: python -m pipeline.evidence.visibility filter <list> [<out>] | check [<list>] | scan [<worktree>] [--rev REV]"
            " | guard [<worktree>] [--rev REV] | baseline [<worktree>] [--rev REV]"
        )


if __name__ == "__main__":
    main()
