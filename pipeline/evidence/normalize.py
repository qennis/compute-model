"""Normalisation shared by the migration, the ingest script and the raw layer: URLs, source ids, grades, provenance,
verification status and numeric values. Every function keeps the verbatim input elsewhere; nothing here is lossy on its own."""

from __future__ import annotations

import hashlib
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

URL_RE = re.compile(r"https?://[^\s<>\"'\[\]|`]+")
TRAIL = ".,;:!?*_"


def extract_urls(text: str) -> list[str]:
    """URLs in free text, in order of appearance, with trailing punctuation and unbalanced closing brackets removed."""
    out = []
    for m in URL_RE.finditer(text or ""):
        u = m.group(0)
        while u and (u[-1] in TRAIL or (u[-1] == ")" and u.count("(") < u.count(")"))):
            u = u[:-1]
        if len(u) > len("https://x.y") and u not in out:
            out.append(u)
    return out


def normalize_url(u: str) -> str:
    """Canonical form for de-duplication: lower-case scheme and host, no default port, no fragment, no tracking
    parameters, no trailing slash on an empty path. The cited form is kept beside it."""
    s = urlsplit(u.strip())
    host = (s.hostname or "").lower()
    if s.port and not ((s.scheme == "http" and s.port == 80) or (s.scheme == "https" and s.port == 443)):
        host = f"{host}:{s.port}"
    query = urlencode([(k, v) for k, v in parse_qsl(s.query, keep_blank_values=True) if not k.lower().startswith(("utm_", "fbclid", "gclid"))])
    path = s.path if s.path not in ("", "/") else "/"
    return urlunsplit((s.scheme.lower(), host, path, query, ""))


def domain(u: str) -> str:
    """The URL's host name without a leading 'www.'."""
    h = (urlsplit(u).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def source_id_for_url(u: str) -> str:
    """The source id of a URL: 'S-' and the first 10 hex digits of the SHA-1 of its normalised form."""
    return "S-" + hashlib.sha1(normalize_url(u).encode()).hexdigest()[:10]


def source_id_for_title(title: str) -> str:
    """A source cited by title only (no URL anywhere in the row)."""
    t = re.sub(r"\s+", " ", (title or "").strip().lower())
    return "T-" + hashlib.sha1(t.encode()).hexdigest()[:10]


GRADE_RE = re.compile(r"\b([A-D])\b")


def normalize_grade(text: str) -> str:
    """The most conservative (lowest) A-D grade written in a cell: 'A dates; B depth; C share' -> 'C'. '' if none.
    The verbatim cell is kept as grade_text."""
    found = GRADE_RE.findall((text or "").upper())
    return max(found) if found else ""


def normalize_status(text: str) -> str:
    """A legacy verification status mapped onto the schema's statuses."""
    t = (text or "").strip().lower()
    table = {
        "accepted": "verified",
        "verified": "verified",
        "upheld": "upheld",
        "corrected": "corrected",
        "rejected": "rejected",
        "downgraded": "downgraded",
        "contested": "contested",
        "retracted": "retracted",
        "open": "unverified",
        "added": "added by verifier",
        "": "unverified",
    }
    return table.get(t, t)


OFFICIAL_DOMAINS = re.compile(
    r"(\.gov(\.\w\w)?$|\.gov\.cn$|govinfo|congress\.gov|federalregister|ecfr|europa\.eu|officielebekendmakingen|government\.nl|"
    r"rijksoverheid|meti\.go\.jp|mofcom|customs\.gov\.cn|sec\.gov|cninfo|sse\.com\.cn|szse|hkexnews|asml\.com|investor\.|"
    r"smics\.com|smic\.|tel\.com|lamresearch|appliedmaterials|kla\.com|cymer|gigaphoton|disco\.co\.jp|"
    r"patents\.google|uspto|epo\.org|cnipa|usgs|census\.gov|comtrade|e-stat|stats\.)",
    re.I,
)
COMMERCIAL_DOMAINS = re.compile(
    r"(trendforce|semianalysis|counterpoint|techinsights|yole|gartner|idc\.com|omdia|digitimes|"
    r"lithosgraphein|semiengineering|roic\.ai|trendeconomy|news\.metal\.com|smm|jtcopper|dfcfw|10jqka|"
    r"seekingalpha|morningstar|fool\.com|finance\.yahoo)",
    re.I,
)
UNCLEAR_DOMAINS = re.compile(r"(reddit|zhihu|weibo|forum|bbs\.|tieba|substack|medium\.com|linked[i]n|liepin|51job|zhipin|x\.com|twitter)", re.I)


def classify_provenance(given: str, source_type: str, url: str) -> str:
    """official / independent / third-party commercial / unclear or leaked / vendor (D-RS-STG-01: only when given).
    A provenance written by the research verifiers wins; otherwise the source type and the domain decide."""
    g = (given or "").strip().lower()
    if g in ("official", "independent", "third-party commercial", "unclear or leaked", "vendor"):
        return g
    if g in ("dependent", "interested party"):
        return "unclear or leaked"
    d = domain(url) if url else ""
    st = (source_type or "").lower()
    if d and OFFICIAL_DOMAINS.search(d):
        return "official"
    if d and COMMERCIAL_DOMAINS.search(d):
        return "third-party commercial"
    if d and UNCLEAR_DOMAINS.search(d):
        return "unclear or leaked"
    if any(k in st for k in ("filing", "annual report", "regulation", "statute", "bill", "patent", "official", "government", "customs", "20-f", "10-k")):
        return "official"
    if any(k in st for k in ("analyst", "market", "commercial")):
        return "third-party commercial"
    if d or st:
        return "independent"
    return "unclear or leaked"


NUM = r"[-+]?\d+(?:[.,]\d+)*(?:\.\d+)?"
RANGE_RE = re.compile(rf"^\s*(?:~|about|approx\.?|c\.)?\s*({NUM})\s*(%?)\s*(?:-|–|—|to)\s*({NUM})\s*(%?)\s*$", re.I)
POINT_RE = re.compile(rf"^\s*(?:~|about|approx\.?|c\.|≈)?\s*({NUM})\s*(%?)\s*$", re.I)


def _num(s: str) -> float:
    s = s.replace(",", "") if re.match(r"^\d{1,3}(,\d{3})+(\.\d+)?$", s) else s.replace(",", ".")
    return float(s)


def parse_value(text: str) -> tuple[float | None, float | None, float | None]:
    """(value, low, high) from a value cell when it is a plain number or a plain range; otherwise (None, None, None).
    'about 0.45' -> (0.45, None, None); '0.2-0.8' -> (None, 0.2, 0.8). The cell is always kept verbatim as value_text."""
    t = (text or "").strip()
    m = POINT_RE.match(t)
    if m:
        try:
            return _num(m.group(1)), None, None
        except ValueError:
            return None, None, None
    m = RANGE_RE.match(t)
    if m:
        try:
            lo, hi = _num(m.group(1)), _num(m.group(3))
            return None, min(lo, hi), max(lo, hi)
        except ValueError:
            return None, None, None
    return None, None, None


def to_float(text: str) -> float | None:
    """The text as a float, or None when it is not a number."""
    try:
        return float(str(text).strip())
    except (TypeError, ValueError):
        return None


CSL_TYPES = [
    ("patent", "patent"),
    ("thesis", "thesis"),
    ("spie", "paper-conference"),
    ("conference", "paper-conference"),
    ("journal", "article-journal"),
    ("paper", "article-journal"),
    ("news", "article-newspaper"),
    ("bill", "bill"),
    ("statute", "legislation"),
    ("regulation", "regulation"),
    ("federal register", "regulation"),
    ("dataset", "dataset"),
    ("customs", "dataset"),
    ("annual report", "report"),
    ("filing", "report"),
    ("prospectus", "report"),
    ("20-f", "report"),
    ("report", "report"),
    ("analyst", "report"),
    ("job posting", "webpage"),
    ("web", "webpage"),
    ("page", "webpage"),
]


def csl_type(source_type: str) -> str:
    """The CSL item type for a source type ('webpage' when unmatched, 'document' when empty)."""
    st = (source_type or "").lower()
    return next((t for k, t in CSL_TYPES if k in st), "webpage" if st else "document")
