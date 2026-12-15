"""Thesis databases through a person's own logged-in browser profile: the shared machinery behind `cnki.py` (CNKI 硕博,
CMFD/CDFD) and `wanfang.py` (万方 学位). Tier 'browser' (Playwright), but on a PERSISTENT profile the owner logged into
himself (`evkit theses login <site>`), never headless by default, and at human pace.

What this module guarantees, whatever the site module does:
  - Credentials are never entered. Nothing here types into a field whose type, name, id, placeholder, autocomplete,
    aria-label or class looks like a username, password, phone, e-mail, captcha or verification code, or into any
    field while a password box is visible on the page (`safe_fill`; CredentialFieldRefused). Nothing clicks a control
    whose text or link reads like log in / register / buy / pay (`safe_click`). Login happens only in `login()`,
    which opens a headed browser on the profile, navigates to the home page, and waits for the person to close it.
  - Human pace: one request (navigation, click that loads, download, robots fetch) every 10-20 s, the gap drawn
    uniformly at random (`Pacer`), and a per-run request budget.
  - Stop, don't solve: a CAPTCHA, slider, rate-limit page, login wall, quota or paywall page, an HTTP 401/403/418/429,
    or a results page the parser cannot read halts the WHOLE run (`Halt`), writes `<campaign>/STOPPED.md` with what
    was seen and what to do, logs the halt in `theses_halts.jsonl`, and the next run refuses to start until the halt
    is acknowledged (`--acknowledge-halt`). A page the parser cannot read is never logged as a zero-hit search.
    Before halting, a visible challenge gets one retry after a 15-minute pause, and, when the unblock tier is enabled,
    a still-challenged first results page or a challenged / refused abstract page is fetched through it
    (`UnblockFallback`, with its own campaign budget).
  - Provenance: every abstract page and full text is a content-addressed evkit capture (WARC with the served bytes,
    the rendered DOM, a screenshot and the list of sub-responses; for a download, the file with the response status and
    headers seen for it), optionally also archived at the wire by warcprox. Cookie and Authorization headers are never
    written into evkit's WARCs (warcprox's own crawl WARCs do record them: they stay local, in raw/crawl/).
  - Pre-registration: nothing runs without a registered plan; every query is logged in the ledger (planned or not,
    with its parameters, and its zero-hit result when there are none), every hit is logged (seen / irrelevant by the
    pre-registered title screen / duplicate), every capture is logged as a result of its query, and every search term
    added after registration is first written to `terms_added.jsonl` with its reason and source.

Search-results pages are leads, not evidence: they are kept (gzipped DOM) under the pages directory for audit, never in
the capture store.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.robotparser
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlsplit

from ..capture import Capture, Store, capture_id_for, is_search_page, normalise_url, now, warc_bytes
from ..ledger import Ledger

PROFILE_ROOT = Path(os.environ.get("EVKIT_PROFILE_ROOT", str(Path.home() / ".evkit" / "profiles")))
GAP_LO_S, GAP_HI_S = 10.0, 20.0


# ----------------------------------------------------------------------------------------------------------------- halts
class Halt(Exception):
    """Stops the whole run. kind: captcha | login-wall | rate-limit | quota | blocked | parser-mismatch | robots |
    budget | profile-locked | credential-field."""

    saved_page = ""

    def __init__(self, kind: str, message: str, url: str = "", saved_page: str = ""):
        super().__init__(f"{kind}: {message}")
        self.kind, self.message, self.url, self.saved_page = kind, message, url, saved_page


class CredentialFieldRefused(RuntimeError):
    """Raised instead of filling a login, password or payment field."""

    pass


NEXT_STEP = {
    "captcha": "Open the profile yourself (the login command below), complete the check by hand if you choose to, close "
    "the browser, wait at least an hour, then rerun with --acknowledge-halt. The connector never solves it.",
    "rate-limit": "The site says the access rate is too high. Wait several hours (or until tomorrow), then rerun with "
    "--acknowledge-halt; consider a lower --max-requests.",
    "login-wall": "The session is not logged in (or has expired). Run the login command, log in through your library, "
    "close the browser, then rerun with --acknowledge-halt.",
    "quota": "The account's download quota or a paywall was reached. Nothing was bought. Check the library's terms, then rerun with --acknowledge-halt.",
    "blocked": "The site refused the request (HTTP status above). Wait, check the profile in the login browser, then rerun with --acknowledge-halt.",
    "parser-mismatch": "The page did not look like what the connector expects (site layout changed, or a page the parser "
    "does not know). The page is saved: fix the site module's selectors against it (offline test "
    "first), then rerun with --acknowledge-halt. Nothing was logged as a zero-hit search.",
    "robots": "robots.txt disallows this path for automated clients. Running anyway needs an explicit, logged reason: "
    '--robots-override "<reason>" (Quinn\'s decision).',
    "budget": "The per-run request budget was used. Rerun to continue (no acknowledgement needed).",
    "unblock-budget": "The campaign's unblock budget is used (theses_unblock.jsonl counts the requests). Report to the lead; "
    "a larger budget is Quinn's decision.",
    "profile-locked": "The profile is open in another browser (the login window?). Close it and rerun.",
    "credential-field": "The connector was about to type into a field that looks like a credential field and refused. "
    "Nothing was typed. Check the saved page; the search path needs fixing.",
}


def write_halt(campaign: Path, h: Halt, site: str, saved_page: str = "") -> None:
    """Log a halt; unless it is a budget halt, also write STOPPED.md, which blocks the next run until acknowledged."""
    rec = {"t": now(), "site": site, "kind": h.kind, "message": h.message, "url": h.url, "saved_page": saved_page}
    with open(campaign / "theses_halts.jsonl", "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    if h.kind == "budget":
        return
    (campaign / "STOPPED.md").write_text(
        f"# Thesis run STOPPED ({rec['t']})\n\nSite: {site}\nReason: **{h.kind}**: {h.message}\nURL: {h.url}\n"
        f"Saved page: {saved_page or '(none)'}\n\nWhat to do: {NEXT_STEP.get(h.kind, 'Look at the saved page.')}\n\n"
        "The run will not start again until this halt is acknowledged (`--acknowledge-halt`), which moves this file to "
        "theses_halts/.\n"
    )


def check_not_halted(campaign: Path, acknowledge: bool) -> None:
    """Refuse to run while STOPPED.md exists, unless the halt is acknowledged (then it is moved aside)."""
    stop = campaign / "STOPPED.md"
    if not stop.exists():
        return
    if not acknowledge:
        raise SystemExit(f"{stop} exists: the last run halted. Read it, do what it says, then rerun with --acknowledge-halt.")
    d = campaign / "theses_halts"
    d.mkdir(exist_ok=True)
    stop.rename(d / f"acknowledged-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.md")


# ----------------------------------------------------------------------------------------------------- page detection
CAPTCHA_TEXT = re.compile(
    r"安全验证|滑动验证|拖动.{0,8}(?:滑块|拼图)|向右滑动|请完成.{0,6}验证|请按.{0,6}验证|人机验证|点击.{0,6}验证|"
    r"请输入验证码|验证码错误|captcha|verify you are (?:a )?human|are you a robot|unusual traffic",
    re.I,
)
CAPTCHA_DOM = re.compile(
    r"tcaptcha|geetest|nc_wrapper|nc-container|verify-wrap|verifybox|slide-?verify|yidun|captcha-?(?:box|img|wrap)"
    r"|cf-chl|challenge-platform",
    re.I,
)
CAPTCHA_URL = re.compile(r"captcha|/verify|validate|slider|security-?check|challenge", re.I)
RATE_TEXT = re.compile(r"访问过于频繁|操作过于频繁|请求过于频繁|访问频率|异常访问|访问受限|IP.{0,6}(?:受限|封|异常)|too many requests", re.I)
LOGIN_URL = re.compile(r"login|passport|signin|sign-in|/sso|/idp/|shibboleth|carsi|/auth(?:orize)?\b|wayf|/cas/", re.I)
LOGIN_TEXT = re.compile(
    r"请(?:先)?登录|登录后(?:才能)?(?:下载|查看|阅读|使用)|您(?:还|尚)?未登录|未登录.{0,6}(?:下载|无法)|"
    r"请选择(?:您的)?(?:机构|学校)|机构用户登录|无下载权限|没有(?:下载)?权限|无权(?:限)?下载|not (?:logged|signed) in",
    re.I,
)
QUOTA_TEXT = re.compile(
    r"下载(?:次数|数量|量).{0,10}(?:上限|超出|已满|用完)|超出.{0,8}(?:限制|上限)|余额不足|请(?:先)?充值|"
    r"(?:购买|支付|付费).{0,6}(?:后|下载|全文)|账户余额",
    re.I,
)
BLOCK_STATUS = {401, 403, 418, 429}


CAPTCHA_IFRAME = re.compile(r"captcha|geetest|turing\.captcha|challenges?\.|/challenge|yidun|nc\.alicdn|verify", re.I)
# a results structure on the page (either site): a challenge's TEXT alone does not halt where the results are shown
RESULTS_MARK = re.compile(r"class=[\"'][^\"']*\b(?:result-table-list|normal-list|result-list)\b|id=[\"']gridTable[\"']", re.I)

# The browser's visibility test for a challenge (run in the page by PlaywrightSession._snap). An element counts as shown only if
# no ancestor is display:none / visibility:hidden / opacity under 0.05, it is at least 8x8 px, and it lies inside the document
# (CNKI's overseas pages always embed Tencent's slider-captcha widget, parked at opacity 0 and top -1e6 px; it must not halt).
# Text nodes are tested by their parent element.
CHALLENGE_JS = """([domSrc, txtSrc, ifrSrc]) => {
  const DOM = new RegExp(domSrc, 'i'), TXT = new RegExp(txtSrc, 'i'), IFR = new RegExp(ifrSrc, 'i');
  const W = Math.max(document.documentElement.scrollWidth, innerWidth), H = Math.max(document.documentElement.scrollHeight, innerHeight);
  const shown = el => {
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      const st = getComputedStyle(e);
      if (st.display === 'none' || st.visibility === 'hidden' || st.visibility === 'collapse' || parseFloat(st.opacity) < 0.05) return false;
    }
    const r = el.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) return false;
    const x = r.left + scrollX, y = r.top + scrollY;
    return !(x + r.width <= 0 || y + r.height <= 0 || x >= W || y >= H);
  };
  const widget = [], iframe = [], text = [];
  for (const el of document.querySelectorAll('[id],[class]')) {
    const name = (el.id || '') + ' ' + (typeof el.className === 'string' ? el.className : '');
    if (DOM.test(name) && el.tagName !== 'IFRAME' && shown(el)) { widget.push(name.trim().slice(0, 80)); if (widget.length > 4) break; }
  }
  for (const f of document.querySelectorAll('iframe')) {
    const src = f.src || f.getAttribute('data-src') || '';
    if ((IFR.test(src) || DOM.test((f.id || '') + ' ' + (f.className || ''))) && shown(f)) iframe.push(src.slice(0, 120) || f.id);
  }
  const tw = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT);
  for (let n = tw.nextNode(); n; n = tw.nextNode()) {
    const p = n.parentElement;
    if (!p || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE)$/.test(p.tagName)) continue;
    const m = n.nodeValue.match(TXT);
    if (m && shown(p)) { text.push(m[0]); if (text.length > 4) break; }
  }
  return {widget, iframe, text};
}"""


_HIDDEN_STYLE = re.compile(
    r"display\s*:\s*none|visibility\s*:\s*(?:hidden|collapse)|opacity\s*:\s*0(?:\.0+)?\s*(?:;|$)|"
    r"(?:top|left)\s*:\s*-(?:\d{4,}|\d(?:\.\d+)?e\+?0?[3-9])",
    re.I,
)
_HIDDEN_CLASS = re.compile(r"(?:^|\s)(?:is-hide|hide|hidden|d-none|sr-only)(?:\s|$)", re.I)


def _statically_hidden(el: Any) -> bool:
    for e in [el, *el.parents]:
        if getattr(e, "name", None) in (None, "[document]"):
            continue
        if e.has_attr("hidden") or _HIDDEN_STYLE.search(e.get("style", "") or ""):
            return True
        cls = e.get("class", [])
        if _HIDDEN_CLASS.search(" ".join(cls) if isinstance(cls, list) else str(cls)):
            return True
    return False


def static_challenge(dom: str) -> dict:
    """The same test as CHALLENGE_JS, read from the DOM's inline styles and classes (no layout): for snapshots the browser did not
    measure (the offline tests' fake session, a page fetched through the unblock tier)."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(dom or "", "lxml")
    widget: list[str] = []
    iframe: list[str] = []
    text: list[str] = []
    for el in soup.find_all(True):
        if el.name in ("script", "style", "noscript", "template"):
            continue
        cls: Any = el.get("class") or []
        name = f"{el.get('id') or ''} {' '.join(cls) if isinstance(cls, list) else cls}".strip()
        if el.name == "iframe":
            src = str(el.get("src") or el.get("data-src") or "")
            if (CAPTCHA_IFRAME.search(src) or CAPTCHA_DOM.search(name)) and not _statically_hidden(el):
                iframe.append(src or name)
            continue
        if name and CAPTCHA_DOM.search(name) and not _statically_hidden(el) and len(widget) < 5:
            widget.append(name[:80])
    for t in soup.find_all(string=CAPTCHA_TEXT):
        p = t.parent
        if p is None or p.name in ("script", "style", "noscript", "template") or _statically_hidden(p):
            continue
        m = CAPTCHA_TEXT.search(str(t))
        text.append(m.group(0) if m else str(t)[:20])
        if len(text) > 4:
            break
    return {"widget": widget, "iframe": iframe, "text": text}


def visible_challenge(snap: Snapshot) -> str:
    """'' if no challenge is shown; else what is shown. A challenge is shown when its widget container or a challenge iframe is
    displayed, or when its text is visible and the page has no results structure. Hidden markup never counts."""
    ch = snap.challenge if snap.challenge is not None else static_challenge(snap.dom)
    if ch.get("widget"):
        return f"a CAPTCHA widget is displayed ({ch['widget'][0]})"
    if ch.get("iframe"):
        return f"a challenge iframe is displayed ({ch['iframe'][0]})"
    if ch.get("text") and not RESULTS_MARK.search(snap.dom or ""):
        return f"challenge text is visible and no results are shown ({ch['text'][0]})"
    return ""


def detect_block(snap: Snapshot, context: str) -> Halt | None:
    """context: search | next | abstract | download | robots. Only what is shown is read: a header's hidden login popup is not
    a login wall, and a CAPTCHA widget parked hidden in every page (CNKI overseas) is not a CAPTCHA (visible_challenge);
    login-wall text counts only on a download (an abstract page halts on a login URL or a visible password box)."""
    url = snap.final_url or snap.url_requested
    if snap.status in BLOCK_STATUS:
        return Halt("rate-limit" if snap.status == 429 else "blocked", f"HTTP {snap.status} on {context}", url)
    if CAPTCHA_URL.search(urlsplit(url).path + "?" + urlsplit(url).query):
        return Halt("captcha", f"a CAPTCHA / verification page appeared on {context} (URL)", url)
    shown = visible_challenge(snap)
    if shown:
        return Halt("captcha", f"{shown} on {context}", url)
    if RATE_TEXT.search(snap.text[:20000]):
        return Halt("rate-limit", f"the site reports too-frequent access on {context}", url)
    host_path = urlsplit(url).netloc + urlsplit(url).path
    if LOGIN_URL.search(host_path) and context != "robots":
        return Halt("login-wall", f"redirected to a login page on {context}", url)
    if context == "download" and QUOTA_TEXT.search(snap.text[:20000]):
        return Halt("quota", f"quota or paywall text on {context}", url)
    if context == "download" and LOGIN_TEXT.search(snap.text[:20000]):
        return Halt("login-wall", "the download asked for a login", url)
    if snap.password_visible and context != "robots":
        return Halt("login-wall", f"a login form is open on the page ({context})", url)
    return None


# -------------------------------------------------------------------------------------------------- credential guard
CRED_ATTR = re.compile(
    r"pass|pwd|user|login|logon|account|acct|e-?mail|phone|mobile|tel\b|otp|captcha|verif|vcode|"
    r"checkcode|card|账号|帐号|用户|密码|手机|验证码|邮箱|身份证|学号|工号|姓名",
    re.I,
)
SAFE_INPUT_TYPES = {"", "text", "search"}
CRED_AUTOCOMPLETE = {"username", "current-password", "new-password", "email", "tel", "one-time-code", "cc-number", "name"}

ATTRS_JS = """(el) => ({tag: el.tagName.toLowerCase(), type: (el.getAttribute('type')||'').toLowerCase(),
 name: el.getAttribute('name')||'', id: el.id||'', placeholder: el.getAttribute('placeholder')||'',
 autocomplete: (el.getAttribute('autocomplete')||'').toLowerCase(), aria: el.getAttribute('aria-label')||'',
 cls: (typeof el.className === 'string' ? el.className : ''),
 form_has_password: !!(el.form && el.form.querySelector('input[type=password]')),
 page_has_visible_password: Array.from(document.querySelectorAll('input[type=password]')).some(x => x.offsetParent !== null)})"""


def credential_reason(attrs: dict) -> str:
    """'' if the field may be typed into; else why not. Conservative: a search box named 'user_query' is refused too."""
    if attrs.get("tag") not in ("input", "textarea"):
        return f"not a text input ({attrs.get('tag')})"
    if attrs.get("type", "") not in SAFE_INPUT_TYPES:
        return f"input type {attrs.get('type')!r}"
    if attrs.get("autocomplete", "") in CRED_AUTOCOMPLETE:
        return f"autocomplete={attrs.get('autocomplete')}"
    for k in ("name", "id", "placeholder", "aria", "cls"):
        if CRED_ATTR.search(attrs.get(k, "") or ""):
            return f"{k}={attrs.get(k)!r} looks like a credential field"
    if attrs.get("form_has_password"):
        return "the field's form has a password box"
    if attrs.get("page_has_visible_password"):
        return "a password box is visible on the page (a login form is open)"
    return ""


def safe_fill(locator: Any, text: str) -> None:
    """The only way this package types anything."""
    reason = credential_reason(locator.evaluate(ATTRS_JS))
    if reason:
        raise CredentialFieldRefused(f"refused to type into a field: {reason}")
    locator.fill(text)


FORBIDDEN_CLICK = re.compile(r"登录|登陆|注册|购买|充值|支付|付费|订购|开通|会员|log ?in|sign ?(?:in|up)|register|buy|purchase|pay\b|subscribe", re.I)


def click_reason(text: str, href: str = "") -> str:
    """Why a click is refused (login, register or payment control), or "" when it is allowed."""
    if FORBIDDEN_CLICK.search(text or ""):
        return f"control text {text.strip()[:40]!r} reads like log in / register / pay"
    if LOGIN_URL.search(href or "") or re.search(r"pay|recharge|order|buy", href or "", re.I):
        return f"link {href[:80]!r} leads to login or payment"
    return ""


# --------------------------------------------------------------------------------------------------------------- pacing
class Pacer:
    """One request every lo-hi seconds, the gap uniform at random; a hard per-run budget. Injectable clock for tests."""

    def __init__(
        self,
        lo: float = GAP_LO_S,
        hi: float = GAP_HI_S,
        max_requests: int = 240,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        rng: random.Random | None = None,
    ):
        if lo < 10 or hi < lo:
            raise ValueError("the gap is at least 10 s and hi >= lo (human pace; Quinn's rule)")
        self.lo, self.hi, self.max_requests = lo, hi, max_requests
        self.sleep, self.clock, self.rng = sleep, clock, rng or random.Random()
        self.last: float | None = None
        self.n = 0
        self.gaps: list[float] = []

    def wait(self) -> None:
        if self.n >= self.max_requests:
            raise Halt("budget", f"{self.n} requests made, the run's budget")
        if self.last is not None:
            gap = self.rng.uniform(self.lo, self.hi)
            self.gaps.append(gap)
            remaining = self.last + gap - self.clock()
            if remaining > 0:
                self.sleep(remaining)
        self.last = self.clock()
        self.n += 1


# ------------------------------------------------------------------------------------------------- pages and sessions
@dataclass
class Snapshot:
    """A page as the browser saw it: request, response headers, served bytes and the rendered DOM."""

    url_requested: str
    final_url: str
    status: int | None
    reason: str = ""
    req_headers: dict = field(default_factory=dict)
    resp_headers: list = field(default_factory=list)
    served: bytes = b""
    dom: str = ""
    text: str = ""  # visible text (innerText)
    screenshot: bytes = b""
    subresponses: list = field(default_factory=list)
    tool: str = "playwright chromium (persistent profile)"
    user_agent: str = ""
    password_visible: bool = False
    visible_dom_hint: str = ""  # ids/classes of visible elements, for widget detection
    challenge: dict | None = None  # the browser's own visibility check (CHALLENGE_JS): {'widget', 'iframe', 'text'}; None:
    # not measured (a fake session, the unblock tier), then read from the DOM (static_challenge)
    via: str = "browser"  # browser | unblock (a search page fetched through the unblock tier as a fallback)


@dataclass
class Download:
    """A file downloaded through the browser, with its response headers."""

    url: str
    status: int | None
    resp_headers: list
    body: bytes
    suggested_filename: str
    tool: str = "playwright chromium (persistent profile)"
    user_agent: str = ""


class Session(Protocol):
    """The browser session interface the connector drives (real or fake)."""

    def goto(self, url: str, ready: str = "") -> Snapshot: ...
    def click(self, selectors: list[str], ready: str = "") -> Snapshot | None: ...
    def download(self, selectors: list[str]) -> Download | Snapshot | None: ...
    def get_text(self, url: str) -> tuple[int | None, str]: ...
    def close(self) -> None: ...


SECRET_HEADERS = {"cookie", "authorization", "proxy-authorization", "set-cookie", "x-csrf-token", "x-xsrf-token"}


def redact_headers(h: dict | list) -> Any:
    """The headers with secret ones (cookies, authorisation) replaced by REDACTED."""
    if isinstance(h, dict):
        return {k: ("REDACTED" if k.lower() in SECRET_HEADERS else v) for k, v in h.items()}
    return [(k, "REDACTED" if k.lower() in SECRET_HEADERS else v) for k, v in h]


def store_page(store: Store, snap: Snapshot, robots: str, extra: dict | None = None) -> Capture:
    """An abstract (detail) page as an evkit browser-tier capture: payload = the rendered DOM; WARC = request, response
    (served bytes), rendered DOM, screenshot, sub-responses. Same layout as evkit.browser.browser_capture."""
    if is_search_page(snap.final_url or snap.url_requested):
        raise ValueError(f"refusing to capture a search-results page as evidence: {snap.final_url}")
    dom = snap.dom.encode("utf-8")
    sha = hashlib.sha256(dom).hexdigest()
    nurl = normalise_url(snap.url_requested)
    cap = Capture(
        capture_id=capture_id_for(nurl, sha),
        url=nurl,
        url_as_given=snap.url_requested,
        final_url=snap.final_url,
        tier="browser",
        tool=snap.tool,
        fetched_at=now(),
        http_status=snap.status,
        content_type="text/html; charset=utf-8",
        payload_kind="rendered-dom",
        payload_path="",
        payload_sha256=sha,
        payload_bytes=len(dom),
        warc_path="",
        robots=robots,
        extra={
            "served_sha256": hashlib.sha256(snap.served).hexdigest(),
            "served_bytes": len(snap.served),
            "screenshot_sha256": hashlib.sha256(snap.screenshot).hexdigest(),
            "subresponses": len(snap.subresponses),
            "session": "persistent profile (owner's login)",
            "user_agent": snap.user_agent,
            **(extra or {}),
        },
    )
    warc = warc_bytes(
        snap.final_url,
        redact_headers(dict(snap.req_headers)),
        snap.status or 0,
        snap.reason,
        redact_headers(list(snap.resp_headers)),
        snap.served,
        extra_resources=[
            (f"urn:evkit:rendered-dom:{snap.final_url}", "text/html; charset=utf-8", dom),
            (f"urn:evkit:screenshot:{snap.final_url}", "image/png", snap.screenshot),
            (f"urn:evkit:responses:{snap.final_url}", "application/json", json.dumps(snap.subresponses, ensure_ascii=False).encode()),
        ],
        warcinfo={"software": snap.tool, "tier": "browser", "session": "persistent profile"},
    )
    return store.write(cap, dom, warc)


def sniff_format(body: bytes, chosen: str) -> str:
    """What the file is, from its bytes (a 'PDF' link can deliver CAJ): pdf, caj (the control chosen was CAJ, or the CAJ /
    HN / KDH signatures), or unknown."""
    if body[:5] == b"%PDF-":
        return "pdf"
    if chosen == "caj" or body[:3] == b"CAJ" or body[:2] == b"HN" or body[:3] == b"KDH":
        return "caj"
    return "unknown"


def store_download(store: Store, dl: Download, abstract_url: str, abstract_capture: str, chosen: str, robots: str) -> Capture:
    """A full text downloaded in the session. payload = the file as saved; WARC = a response record for the download URL
    with the status and headers seen for it (body decoded, so Content-Encoding is dropped as for any decoded body)."""
    fmt = sniff_format(dl.body, chosen)
    ct = {"pdf": "application/pdf", "caj": "application/caj"}.get(fmt, "application/octet-stream")
    sha = hashlib.sha256(dl.body).hexdigest()
    nurl = normalise_url(dl.url)
    cap = Capture(
        capture_id=capture_id_for(nurl, sha),
        url=nurl,
        url_as_given=dl.url,
        final_url=dl.url,
        tier="browser",
        tool=dl.tool,
        fetched_at=now(),
        http_status=dl.status,
        content_type=ct,
        payload_kind="download",
        payload_path="",
        payload_sha256=sha,
        payload_bytes=len(dl.body),
        warc_path="",
        robots=robots,
        extra={
            "fulltext_format": fmt,
            "format_chosen": chosen,
            "abstract_url": abstract_url,
            "abstract_capture": abstract_capture,
            "suggested_filename": dl.suggested_filename,
            "session": "persistent profile (owner's login)",
            "user_agent": dl.user_agent,
        },
    )
    hdrs = [(k, v) for k, v in redact_headers(list(dl.resp_headers)) if k.lower() != "content-length"]
    warc = warc_bytes(
        dl.url,
        {},
        dl.status or 200,
        "OK",
        hdrs + [("Content-Length", str(len(dl.body)))],
        dl.body,
        warcinfo={"software": dl.tool, "tier": "browser", "kind": "download", "format": fmt},
    )
    return store.write(cap, dl.body, warc)


# ----------------------------------------------------------------------------------------------------- hits and screen
@dataclass
class ThesisHit:
    """One thesis row from a results page."""

    site: str
    title: str
    url: str  # abstract page
    author: str = ""
    institution: str = ""  # 学位授予单位
    degree: str = ""  # 硕士 | 博士 | '' (not a thesis)
    year: str = ""
    db: str = ""  # the site's database label as shown
    supervisor: str = ""  # from the abstract page

    @property
    def key(self) -> str:
        t = re.sub(r"\W+", "", self.title.lower())
        return hashlib.sha256(f"{t}|{self.author.strip()}|{self.institution.strip()}".encode()).hexdigest()[:16]


@dataclass
class ResultsPage:
    """A parsed results page: total, rows, whether a next page exists and whether the structure was recognised."""

    total: int | None
    zero: bool
    rows: list[ThesisHit]
    non_thesis: int = 0
    has_next: bool = False
    recognised: bool = True  # the parser found the result structure (table / list / explicit no-result marker)


# the title pre-screen on the hit list (pre-registered): a hit whose title, institution and database line name nothing
# semiconductor is logged 'irrelevant' without opening it
SEMI_TERMS = re.compile(
    r"半导体|晶圆|晶片|硅片|芯片|集成电路|光刻|曝光|套刻|对准|刻蚀|蚀刻|等离子|静电(?:卡|吸)盘|准分子|激光器|"
    r"薄膜|沉积|CVD|PVD|ALD|CMP|离子注入|扩散|外延|存储器|DRAM|NAND|闪存|封装|TSV|硅通孔|键合|减薄|"
    r"HBM|晶体管|工艺|良率|洁净室|fab|wafer|lithograph|etch|scanner|12英寸|8英寸|300\s*mm|200\s*mm|"
    r"设备|机台|备件|MTBF|MTTR|OEE",
    re.I,
)


# The same list in English, word for word, for CNKI's overseas portal, which shows English (often machine-translated) titles on its
# hit list: a translation of the pre-registered rule, not a new rule. Generic terms as in Chinese.
SEMI_TERMS_EN = re.compile(
    r"semiconductor|wafer|chip|integrated circuit|lithograph|photolithograph|exposure|overlay|alignment|"
    r"etch|plasma|electrostatic chuck|excimer|laser|thin film|deposition|ion implant|epitax|memory|"
    r"DRAM|NAND|flash|packag|through[- ]silicon|bonding|thinning|HBM|transistor|yield|clean ?room|"
    r"12[- ]inch|8[- ]inch|"
    r"equipment|machine|spare parts?|MTBF|MTTR|OEE|process",
    re.I,
)
GENERIC_EN = re.compile(r"equipment|machine|spare parts?|MTBF|MTTR|OEE|process", re.I)


def prescreen(hit: ThesisHit, query_has_fab: bool) -> tuple[bool, str]:
    """True if the hit's abstract page is to be opened. Generic words (设备, 备件, MTBF...) count only when the query
    named a fab; otherwise a semiconductor word is required in the title or institution."""
    blob = f"{hit.title} {hit.institution}"
    strong = [m.group(0) for m in SEMI_TERMS.finditer(blob) if not re.fullmatch(r"设备|机台|备件|MTBF|MTTR|OEE|工艺", m.group(0), re.I)]
    strong += [m.group(0) for m in SEMI_TERMS_EN.finditer(blob) if not GENERIC_EN.fullmatch(m.group(0))]
    if strong:
        return True, f"title/institution term: {strong[0]}"
    if query_has_fab and (SEMI_TERMS.search(blob) or SEMI_TERMS_EN.search(blob)):
        return True, "generic equipment term, fab-named query"
    return False, "title pre-screen: no semiconductor term in title or institution (pre-registered rule)"


FABS = {
    "smic": r"中芯国际|中芯(?:北方|南方|京城|东方|深圳|天津|上海|北京)|中芯|SMIC",
    "huahong": r"华虹|华力|宏力|Hua\s?Hong|HLMC",
    "ymtc": r"长江存储|长存|YMTC",
    "cxmt": r"长鑫|睿力|CXMT",
    "nexchip": r"晶合|Nexchip",
    "huawei_linked": r"鹏新旭|鹏芯旭|鹏芯微|昇维旭|升维旭|升旭微|芯恩|新凯来|SiEn|SwaySure|Pengxin|Pensun|SiCarrier|华为.{0,8}(?:东莞|晶圆|制造|产线)",
}
OTHER_CN_FAB = r"粤芯|积塔|士兰|华润微|燕东|芯联|中芯集成|芯恩|荣芯|增芯|方正微|上海先进|华天|长电|通富|晶方|盛合晶微|武汉新芯|XMC|福建晋华|晋华"
FOREIGN_IN_CN = r"三星|SK\s?海力士|海力士|台积电|英特尔|联电|和舰|Samsung|Hynix|TSMC|Intel|UMC|德州仪器|TI\b"
ANON_FAB = r"(?:[A-Z]|某)(?:公司|企业|集团|晶圆厂|工厂|半导体|厂)"

FAMILIES: dict[str, tuple[str, list[str]]] = {
    # family: (regex on title + abstract + keywords, parameter patterns it can inform)
    "scanner": (
        r"光刻机|光刻设备|曝光机|扫描(?:式)?曝光|步进|浸没式|浸润式|ASML|尼康|Nikon|佳能|NXT|XT:?\d|套刻|焦面|调焦|聚焦|对准|"
        r"工件台|掩模台|投影物镜|镜头|照明系统|剂量|机台匹配|光刻工艺",
        ["svc.scanner.*.recal", "svc.scanner_q1.*.drift_q"],
    ),
    "light_source": (
        r"准分子|激光器|光源|ArF|KrF|腔体|放电腔|Cymer|Gigaphoton|脉冲|线宽压窄|谱宽",
        [
            "litho.light_src.*",
            "svc.scanner.light_source.recal",
            "svc.scanner.bandwidth.recal",
            "svc.scanner_q1.light_source.drift_q",
            "svc.scanner_q1.bandwidth.drift_q",
            "svc.scanner_q1.dose.drift_q",
        ],
    ),
    "etch_esc": (r"静电(?:卡|吸)盘|\bESC\b|E-?chuck|刻蚀|蚀刻|等离子|腔室|聚焦环|边缘环|射频|陶瓷吸盘", ["etch.esc.*"]),
    "hbm_pkg": (
        r"TSV|硅通孔|减薄|键合|混合键合|临时键合|解键合|堆叠|HBM|高带宽存储|晶圆级封装|先进封装|2\.5D|3D\s?封装|研磨|凸点",
        [
            "hbm_tsv.headroom",
            "hbm_thin.headroom",
            "hbm_bond.headroom",
            "hbm_depo.headroom",
            "hbm_metro.headroom",
            "hbm.backend_headroom",
            "realloc.*.reach.b21.*",
            "realloc.*.reach.hbm",
        ],
    ),
    "spares": (
        r"备件|备品|零部件|安全库存|库存|国产化|国产替代|替代|供应链|断供|采购周期|交期|维修周期|返修|翻新",
        [
            "stock.cover_months",
            "litho.light_src.cover_scale",
            "etch.esc.cover_scale",
            "litho.light_src.dom_share*",
            "etch.esc.dom_share*",
            "litho.light_src.r",
            "etch.esc.r",
            "litho.light_src.omega_q",
            "etch.esc.omega_q",
        ],
    ),
    "realloc": (r"搬迁|机台迁移|设备迁移|调拨|产线转换|转产|改造|二手设备|翻新机|再制造", ["realloc.*.reach"]),
    "kpi": (
        r"MTBF|MTTR|OEE|稼动率|宕机|停机|故障率|可用率|利用率|uptime|预防性维护|预防维护|保养周期|PM周期|维护周期|设备综合效率",
        ["litho.light_src.mean_yr", "litho.light_src.k", "etch.esc.mean_yr", "etch.esc.k", "svc.scanner_q1.*.drift_q"],
    ),
}
NUMBERS = re.compile(r"\d+(?:\.\d+)?\s*(?:%|％|个?小时|h\b|天|周|个月|月|年|次|片|万片|nm|ppm|分钟|min)|(?:提升|提高|降低|缩短|减少|下降|增加)(?:了)?\s*\d")


@dataclass
class Screen:
    """The relevance screen's result for one thesis: score, fab, families, parameters and whether it has numbers."""

    key: str
    score: str  # A | B | C | D
    fab: str  # a FABS key, 'anonymized', 'other_cn', 'foreign_in_cn' or ''
    fab_evidence: str
    families: list[str]
    params: list[str]
    numbers: bool
    reasons: list[str]


def screen(hit: ThesisHit, abstract: str, keywords: list[str]) -> Screen:
    """The pre-registered relevance screen on the abstract page (mechanical; an agent confirms A/B before downloads).
    A: a target fab named + a tool family + numbers in the abstract. B: target fab + family, or an anonymised 12-inch /
    wafer fab + family + numbers. C: a family + numbers, other or no fab. D: otherwise."""
    blob = " ".join([hit.title, hit.institution, abstract, " ".join(keywords)])
    fab, ev = "", ""
    for k, rx in FABS.items():
        m = re.search(rx, blob, re.I)
        if m:
            fab, ev = k, m.group(0)
            break
    if not fab:
        for k, rx in (
            ("anonymized", ANON_FAB + r".{0,40}(?:晶圆|半导体|芯片|集成电路|12英寸|300\s*mm|存储)|(?:晶圆|12英寸|300\s*mm).{0,40}" + ANON_FAB),
            ("other_cn", OTHER_CN_FAB),
            ("foreign_in_cn", FOREIGN_IN_CN),
        ):
            m = re.search(rx, blob, re.I)
            if m:
                fab, ev = k, m.group(0)
                break
    fams, params = [], []
    for name, (rx, ps) in FAMILIES.items():
        if re.search(rx, blob, re.I):
            fams.append(name)
            params += [p for p in ps if p not in params]
    nums = bool(NUMBERS.search(abstract))
    target = fab in FABS
    reasons = [
        f"fab: {fab or 'none'} ({ev})" if fab else "fab: none named",
        f"families: {','.join(fams) or 'none'}",
        f"numbers in abstract: {'yes' if nums else 'no'}",
    ]
    if target and fams and nums:
        score = "A"
    elif (target and fams) or (fab == "anonymized" and fams and nums):
        score = "B"
    elif fams and nums:
        score = "C"
    else:
        score = "D"
    return Screen(hit.key, score, fab, ev, fams, params, nums, reasons)


# --------------------------------------------------------------------------------- a visible challenge: pause, retry, unblock
CAPTCHA_PAUSE_S = 900.0  # a visible CAPTCHA on the browser tier: wait 15 minutes, retry the same page once
UNBLOCK_LOG = "theses_unblock.jsonl"  # one line per unblock request of this campaign (the campaign budget counts these)
UNBLOCK_CAMPAIGN_BUDGET = 600  # the cap for this campaign (the monthly cap in evkit.toml still applies)


def html_text(html: str) -> str:
    """Visible-ish text of an HTML page that no browser rendered (scripts, styles and inline-hidden elements dropped)."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html or "", "lxml")
    for el in soup(["script", "style", "noscript", "template"]):
        el.decompose()
    return soup.get_text("\n", strip=True)


class UnblockFallback:
    """The unblock tier (pipeline/evkit/unblock.py, Bright Data's Web Unlocker, which solves challenges itself) as the fallback
    when the browser tier is challenged (after the pause and one retry) or refused. Never signs in, never types: it fetches a URL.
    Every request is counted against the campaign's budget BEFORE it is sent (theses_unblock.jsonl), and the global monthly cap
    is enforced by unblock.py. lead_fn(url) -> (status, headers, html, final_url): a search page (a lead, not stored as evidence);
    capture_fn(url) -> Capture: an abstract page, stored as an evkit capture of tier 'unblock'."""

    def __init__(
        self,
        campaign: Path,
        lead_fn: Callable[[str], tuple],
        capture_fn: Callable[[str], Capture],
        budget: int = UNBLOCK_CAMPAIGN_BUDGET,
        store: Store | None = None,
    ):
        self.campaign, self.lead_fn, self.capture_fn, self.budget, self.store = campaign, lead_fn, capture_fn, budget, store

    def used(self) -> int:
        return len(jl(self.campaign / UNBLOCK_LOG))

    def _count(self, url: str, purpose: str) -> None:
        if self.used() >= self.budget:
            raise Halt("unblock-budget", f"the campaign's unblock budget ({self.budget} requests) is used", url)
        jl_add(self.campaign / UNBLOCK_LOG, {"t": now(), "url": url, "purpose": purpose})

    def lead(self, url: str, purpose: str) -> Snapshot:
        self._count(url, purpose)
        status, headers, html, final = self.lead_fn(url)
        return Snapshot(
            url,
            final or url,
            status,
            "",
            {},
            list(headers),
            html.encode("utf-8"),
            html,
            html_text(html),
            tool="unblock tier (Bright Data Web Unlocker)",
            via="unblock",
        )

    def capture(self, url: str, purpose: str) -> tuple[Capture, Snapshot]:
        self._count(url, purpose)
        cap = self.capture_fn(url)
        body = b""
        if self.store is not None:
            try:
                body = self.store.payload(cap)
            except Exception:  # noqa: BLE001
                body = b""
        html = body.decode("utf-8", errors="replace")
        snap = Snapshot(url, cap.final_url or url, cap.http_status, "", {}, [], body, html, html_text(html), tool=cap.tool, via="unblock")
        return cap, snap


def _event(campaign: Path, site: str, kind: str, message: str, url: str, saved: str = "") -> None:
    """A challenge event that did not halt the run (a pause, a retry, an unblock fallback): logged with the halts."""
    jl_add(campaign / "theses_halts.jsonl", {"t": now(), "site": site, "kind": kind, "message": message, "url": url, "saved_page": saved, "halted": False})


# ------------------------------------------------------------------------------------------------------- the campaign
QUERIES_FILE = "query_params.json"


def jl(path: Path) -> list[dict]:
    """The records of a JSON-lines file (empty when it does not exist)."""
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


def jl_add(path: Path, rec: dict) -> None:
    """Append one record to a JSON-lines file."""
    with open(path, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def planned_queries(campaign: Path, engine: str) -> list[dict]:
    """The registered plan's queries for this engine, with their parameters and page caps from query_params.json (whose
    sha256 the plan names), then the added terms (terms_added.jsonl), in that order."""
    led = Ledger(campaign / "ledger.jsonl")
    plan = next((r for r in led.records() if r["type"] == "plan"), None)
    if plan is None:
        raise RuntimeError("no plan registered: run `evkit plan` first (pre-registration)")
    qp_path = campaign / QUERIES_FILE
    meta = {}
    if qp_path.exists():
        sha = hashlib.sha256(qp_path.read_bytes()).hexdigest()
        named = json.dumps(plan, ensure_ascii=False)
        if sha not in named:
            raise RuntimeError(
                f"{QUERIES_FILE} has changed since the plan was registered (its sha256 {sha[:16]}... is not "
                "in the plan): the query map is fixed at registration"
            )
        meta = {(q["engine"], q["text"]): q for q in json.loads(qp_path.read_text())["queries"]}
    out = []
    for q in plan["queries"]:
        eng, text = [x.strip() for x in q.split(":", 1)]
        if eng == engine:
            m = meta.get((eng, text), {})
            out.append(
                {
                    "engine": eng,
                    "text": text,
                    "params": m.get("params", []),
                    "max_pages": m.get("max_pages", 2),
                    "fab": m.get("fab", ""),
                    "term_id": m.get("term_id", ""),
                    "added": False,
                }
            )
    for t in jl(campaign / "terms_added.jsonl"):
        if t["engine"] == engine:
            out.append(
                {
                    "engine": engine,
                    "text": t["text"],
                    "params": t.get("params", []),
                    "max_pages": t.get("max_pages", 2),
                    "fab": t.get("fab", ""),
                    "term_id": t.get("term_id", "added"),
                    "added": True,
                }
            )
    return out


def add_term(campaign: Path, engine: str, text: str, reason: str, source: str, params: list[str], fab: str = "", max_pages: int = 2) -> dict:
    """Log a search term learnt during the campaign BEFORE it runs: what, why, from which capture (or 'plan review'),
    for which parameters. The run then executes it; the ledger marks its query planned or unplanned by evkit's rule."""
    led = Ledger(campaign / "ledger.jsonl")
    if not led.plan_hash:
        raise RuntimeError("no plan registered")
    if not reason.strip() or not source.strip():
        raise ValueError("an added term needs its reason and its source (a capture id, or 'plan review')")
    if engine not in ("cnki", "wanfang"):
        raise ValueError("engine is cnki or wanfang")
    done = {(t["engine"], t["text"]) for t in jl(campaign / "terms_added.jsonl")}
    if (engine, text) in done:
        raise ValueError("term already added")
    rec = {
        "t": now(),
        "engine": engine,
        "text": text,
        "reason": reason,
        "source": source,
        "params": params,
        "fab": fab,
        "max_pages": max_pages,
        "plan_hash": led.plan_hash,
    }
    jl_add(campaign / "terms_added.jsonl", rec)
    return rec


def _done_queries(campaign: Path) -> set[tuple[str, str]]:
    return {(r["engine"], r["text"]) for r in Ledger(campaign / "ledger.jsonl").records() if r["type"] == "query"}


def _seen_keys(campaign: Path) -> dict[str, dict]:
    return {h["key"]: h for h in jl(campaign / "theses_hits.jsonl")}


def _next_qid(led: Ledger) -> str:
    return f"q{sum(1 for r in led.records() if r['type'] == 'query') + 1:03d}"


def save_page(pages_dir: Path, name: str, snap: Snapshot) -> str:
    """Save a snapshot's DOM as gzipped HTML; return the path."""
    pages_dir.mkdir(parents=True, exist_ok=True)
    p = pages_dir / f"{name}.html.gz"
    p.write_bytes(gzip.compress(snap.dom.encode("utf-8")))
    return str(p)


class Robots:
    """robots.txt per host, fetched once through the session (counted as a request). Disallowed -> Halt('robots') unless
    an override reason is given, which is then written on every capture (as evkit's http tier does)."""

    def __init__(self, session: Session, pacer: Pacer, override: str = "", plain_get: Callable[[str], tuple[int | None, str]] | None = None):
        self.session, self.pacer, self.override, self.plain_get = session, pacer, override, plain_get
        self.cache: dict[str, urllib.robotparser.RobotFileParser | str] = {}

    def check(self, url: str) -> str:
        p = urlsplit(url)
        base = f"{p.scheme}://{p.netloc}"
        if base not in self.cache:
            self.pacer.wait()
            status, text = self.session.get_text(base + "/robots.txt")
            if status is not None and 400 <= status < 500 and status not in (404, 410) and self.plain_get is not None:
                # the session's request was refused (oversea.cnki.net answers the browser 4xx while its robots.txt, read
                # plainly, is 'Disallow: /' for every agent): a refusal is not an absent file, so read it plainly
                status, text = self.plain_get(base + "/robots.txt")
            if status is None or status >= 500:
                self.cache[base] = "unknown"
            elif status in (404, 410):
                self.cache[base] = "absent"
            elif status >= 400:
                self.cache[base] = "unknown"  # refused or unreadable: treated as disallowed unless overridden
            else:
                parser = urllib.robotparser.RobotFileParser()
                parser.parse(text.splitlines())
                self.cache[base] = parser
        got = self.cache[base]
        if got == "absent":
            return "allowed (no robots.txt)"
        verdict = got.can_fetch("*", url) if isinstance(got, urllib.robotparser.RobotFileParser) else False
        if verdict:
            return "allowed"
        if self.override:
            return f"disallowed (overridden: {self.override})"
        raise Halt("robots", f"robots.txt at {base} disallows {p.path} (or could not be read)", url)


@dataclass
class RunReport:
    """Counts for one thesis run, and the halt reason if it stopped."""

    queries: int = 0
    hits_new: int = 0
    abstracts: int = 0
    fulltexts: int = 0
    halted: str = ""
    requests: int = 0
    screened: dict = field(default_factory=dict)
    max_abstracts: int | None = None  # the probe's cap on abstracts opened


def run(
    campaign: Path,
    site: Any,
    session: Session,
    store: Store,
    pacer: Pacer,
    pages_dir: Path,
    robots_override: str = "",
    only: list[str] | None = None,
    log: Callable[[str], None] = print,
    max_queries: int | None = None,
    max_abstracts: int | None = None,
    robots: Robots | None = None,
    unblock: UnblockFallback | None = None,
) -> RunReport:
    """Run the plan's queries for `site` that the ledger has not logged yet (resumable), each to its page cap; log the
    query and every hit; open (capture) the abstract page of each new hit that passes the title pre-screen; screen it.
    only: run just these query texts (the CLI's `evkit search <campaign> cnki "<text>"`)."""
    led = Ledger(campaign / "ledger.jsonl")
    if not led.plan_hash:
        raise RuntimeError("no plan registered: run `evkit plan` first (pre-registration)")
    from ..research import is_planned

    rep = RunReport()
    rep.max_abstracts = max_abstracts
    robots = robots or Robots(session, pacer, robots_override)
    queries = planned_queries(campaign, site.name)
    if only:
        known = {q["text"]: q for q in queries}
        queries = [known.get(t, {"engine": site.name, "text": t, "params": [], "max_pages": 1, "fab": "", "added": True}) for t in only]
    done = _done_queries(campaign)
    try:
        for q in queries:
            if (site.name, q["text"]) in done:
                continue
            if max_queries is not None and rep.queries >= max_queries:
                break
            _one_query(campaign, site, session, store, pacer, pages_dir, robots, led, q, is_planned(led, q["text"]), rep, log, unblock)
            rep.queries += 1
    except Halt as h:
        rep.halted = h.kind
        write_halt(campaign, h, site.name, h.saved_page)
        log(f"HALT {h.kind}: {h.message} {h.url}")
    rep.requests = pacer.n
    return rep


def _challenged(snap: Snapshot, context: str) -> Halt | None:
    h = detect_block(snap, context)
    return h if h is not None and h.kind == "captcha" else None


def _search_pages(
    site: Any,
    session: Session,
    pacer: Pacer,
    pages_dir: Path,
    qid: str,
    q: dict,
    robots: Robots,
    log: Callable[[str], None],
    campaign: Path | None = None,
    unblock: UnblockFallback | None = None,
) -> tuple[list[ResultsPage], list[str], int | None]:
    url = site.search_url(q["text"])
    robots.check(url)

    def load(pno: int) -> Snapshot | None:
        """Page pno from scratch: the search URL, then Next (pno - 1) times (the retry after a pause)."""
        pacer.wait()
        sn = session.goto(url, site.results_ready)
        for _ in range(pno - 1):
            if detect_block(sn, "search"):
                return sn
            pacer.wait()
            nx = session.click(site.next_selectors, site.results_ready)
            if nx is None:
                return None
            sn = nx
        return sn

    snap = load(1)
    assert snap is not None
    pages, files = [], []
    for pno in range(1, int(q.get("max_pages", 2)) + 1):
        saved = save_page(pages_dir, f"{site.name}_{qid}_p{pno}", snap)
        files.append(saved)
        ctx = "search" if pno == 1 else "next"
        first = _challenged(snap, ctx)
        if first is not None and campaign is not None:
            # never solved in the browser: pause 15 minutes and retry the same page once
            _event(campaign, site.name, "captcha-pause", f"{first.message}; pausing {CAPTCHA_PAUSE_S:.0f} s, then one retry", snap.final_url, saved)
            log(f"  visible challenge on {qid} p{pno}: pausing {CAPTCHA_PAUSE_S / 60:.0f} min, then one retry")
            pacer.sleep(CAPTCHA_PAUSE_S)
            again = load(pno)
            if again is not None:
                snap = again
                saved = save_page(pages_dir, f"{site.name}_{qid}_p{pno}_retry", snap)
                files.append(saved)
            if _challenged(snap, ctx) and unblock is not None and pno == 1:
                _event(campaign, site.name, "unblock-fallback", "challenge still shown after the retry: page fetched through the unblock tier", url, saved)
                log(f"  still challenged: fetching {qid} p1 through the unblock tier")
                snap = unblock.lead(url, f"search {qid} p1 ({q['text']})")
                saved = save_page(pages_dir, f"{site.name}_{qid}_p{pno}_unblock", snap)
                files.append(saved)
                rp_u = site.parse_results(snap.dom, snap.final_url, snap.text)
                if not rp_u.recognised or (rp_u.total and not rp_u.rows):
                    raise Halt(
                        "captcha",
                        f"a challenge persisted after the pause and retry, and the unblock tier did not return the result data for {q['text']!r}",
                        url,
                        saved,
                    )
        h = detect_block(snap, ctx)
        if h:
            h.saved_page = saved
            raise h
        rp = site.parse_results(snap.dom, snap.final_url, snap.text)
        if pno == 1 and rp.rows and not any(r.degree for r in rp.rows) and getattr(site, "thesis_tab_selectors", None) and snap.via == "browser":
            pacer.wait()  # not on the thesis database: click its tab once
            snap2 = session.click(site.thesis_tab_selectors, site.results_ready)
            if snap2 is not None:
                snap = snap2
                saved = save_page(pages_dir, f"{site.name}_{qid}_p{pno}_tab", snap)
                files.append(saved)
                h = detect_block(snap, "search")
                if h:
                    h.saved_page = saved
                    raise h
                rp = site.parse_results(snap.dom, snap.final_url, snap.text)
        if not rp.recognised or (rp.total and not rp.rows) or (rp.rows and not any(r.degree for r in rp.rows) and pno == 1):
            raise Halt(
                "parser-mismatch",
                f"results page for {q['text']!r} not understood (total={rp.total}, rows={len(rp.rows)}, thesis rows={sum(bool(r.degree) for r in rp.rows)})",
                snap.final_url,
                saved,
            )
        pages.append(rp)
        if not rp.has_next or rp.zero or not rp.rows or snap.via != "browser":
            break
        if pno == int(q.get("max_pages", 2)):
            break
        pacer.wait()
        nxt = session.click(site.next_selectors, site.results_ready)
        if nxt is None:
            break
        snap = nxt
    total = pages[0].total if pages else None
    return pages, files, total


def _one_query(
    campaign: Path,
    site: Any,
    session: Session,
    store: Store,
    pacer: Pacer,
    pages_dir: Path,
    robots: Robots,
    led: Ledger,
    q: dict,
    planned: bool,
    rep: RunReport,
    log: Callable[[str], None],
    unblock: UnblockFallback | None = None,
) -> None:
    qid = _next_qid(led)
    pages, files, total = _search_pages(site, session, pacer, pages_dir, qid, q, robots, log, campaign, unblock)
    seen = _seen_keys(campaign)
    rows: list[ThesisHit] = []
    non_thesis = 0
    for rp in pages:
        non_thesis += sum(1 for r in rp.rows if not r.degree)
        rows += [r for r in rp.rows if r.degree]  # thesis databases only: 硕士 / 博士
    # the query first, then its hits (a zero-hit query is a recorded negative result for its parameters)
    led.query(qid, site.name, q["text"], len(rows), planned, q.get("params", []))
    jl_add(
        campaign / "theses_queries.jsonl",
        {
            "t": now(),
            "query_id": qid,
            "engine": site.name,
            "text": q["text"],
            "site_total": total,
            "pages": len(pages),
            "thesis_rows": len(rows),
            "non_thesis_rows_dropped": non_thesis,
            "page_files": files,
            "added_term": q.get("added", False),
        },
    )
    log(f"{qid} {site.name} {q['text']!r}: site total {total}, {len(rows)} thesis rows over {len(pages)} page(s)")
    to_open: list[ThesisHit] = []
    for hit in rows:
        if hit.key in seen:
            led.result(qid, hit.url, hit.title, "duplicate", note=f"first seen in {seen[hit.key]['query_id']}")
            continue
        ok, why = prescreen(hit, bool(q.get("fab")))
        rec = {"t": now(), "key": hit.key, "query_id": qid, "prescreen": "pass" if ok else "fail", "prescreen_reason": why, **asdict(hit)}
        jl_add(campaign / "theses_hits.jsonl", rec)
        seen[hit.key] = rec
        rep.hits_new += 1
        meta = f"{hit.degree} {hit.institution} {hit.year} ({hit.author})"
        if ok:
            led.result(qid, hit.url, hit.title, "seen", note=f"{site.name} {meta}; {why}")
            to_open.append(hit)
        else:
            led.result(qid, hit.url, hit.title, "irrelevant", note=f"{site.name} {meta}; {why}")
    for hit in to_open:
        if rep.max_abstracts is not None and rep.abstracts >= rep.max_abstracts:
            break  # left pending: the next run opens it first
        open_abstract(campaign, site, session, store, pacer, robots, led, qid, hit, rep, pages_dir, log, unblock)


def open_abstract(
    campaign: Path,
    site: Any,
    session: Session,
    store: Store,
    pacer: Pacer,
    robots: Robots,
    led: Ledger,
    qid: str,
    hit: ThesisHit,
    rep: RunReport,
    pages_dir: Path,
    log: Callable[[str], None],
    unblock: UnblockFallback | None = None,
) -> Capture:
    """Open one hit's abstract page, capture it and screen it."""
    rb = robots.check(hit.url)
    pacer.wait()
    snap = session.goto(hit.url, site.detail_ready)
    h = detect_block(snap, "abstract")
    ucap: Capture | None = None
    if h is not None and h.kind == "captcha":
        saved = save_page(pages_dir, f"{site.name}_captcha_{hit.key}", snap)
        _event(campaign, site.name, "captcha-pause", f"{h.message}; pausing {CAPTCHA_PAUSE_S:.0f} s, then one retry", hit.url, saved)
        log(f"  visible challenge on an abstract: pausing {CAPTCHA_PAUSE_S / 60:.0f} min, then one retry")
        pacer.sleep(CAPTCHA_PAUSE_S)
        pacer.wait()
        snap = session.goto(hit.url, site.detail_ready)
        h = detect_block(snap, "abstract")
    if h is not None and unblock is not None and h.kind in ("captcha", "blocked", "login-wall"):
        # an abstract page refused or challenged on the browser tier goes through the unblock tier
        saved = save_page(pages_dir, f"{site.name}_refused_{hit.key}", snap)
        _event(
            campaign, site.name, "unblock-fallback", f"{h.kind} on the browser tier ({h.message}): abstract fetched through the unblock tier", hit.url, saved
        )
        log(f"  {h.kind} on the browser tier: abstract through the unblock tier")
        ucap, snap = unblock.capture(hit.url, f"abstract {hit.key} ({qid})")
        h = detect_block(snap, "abstract")
        if h is None and (ucap.http_status is None or ucap.http_status >= 400):
            h = Halt("blocked", f"the unblock tier returned HTTP {ucap.http_status} for an abstract", hit.url)
    if h:
        h.saved_page = save_page(pages_dir, f"{site.name}_halt_{hit.key}", snap)
        raise h
    d = site.parse_detail(snap.dom, snap.final_url, snap.text)
    if not d.get("title"):
        raise Halt(
            "parser-mismatch",
            f"abstract page for {hit.title!r} not understood (no title found)",
            snap.final_url,
            save_page(pages_dir, f"{site.name}_halt_{hit.key}", snap),
        )
    if ucap is not None:
        cap = ucap
    else:
        cap = store_page(store, snap, rb, {"site": site.name, "thesis_key": hit.key, "degree": d.get("degree") or hit.degree})
    led.result(qid, hit.url, hit.title, "captured", cap.capture_id, note=f"abstract page ({site.name}{', unblock tier' if ucap is not None else ''})")
    full = ThesisHit(
        **{
            **asdict(hit),
            "supervisor": d.get("supervisor", ""),
            "institution": hit.institution or d.get("institution", ""),
            "year": hit.year or d.get("year", ""),
        }
    )
    sc = screen(full, d.get("abstract", ""), d.get("keywords", []))
    rec = {
        "t": now(),
        "key": hit.key,
        "query_id": qid,
        "capture_id": cap.capture_id,
        "site": site.name,
        "url": hit.url,
        "final_url": snap.final_url,
        "title": d.get("title") or hit.title,
        "author": d.get("author") or hit.author,
        "institution": full.institution,
        "degree": d.get("degree") or hit.degree,
        "year": full.year,
        "supervisor": full.supervisor,
        "major": d.get("major", ""),
        "keywords": d.get("keywords", []),
        "abstract": d.get("abstract", ""),
        "pdf_available": d.get("pdf", False),
        "caj_available": d.get("caj", False),
        "screen": asdict(sc),
    }
    jl_add(campaign / "theses_screen.jsonl", rec)
    rep.abstracts += 1
    rep.screened[sc.score] = rep.screened.get(sc.score, 0) + 1
    log(f"  abstract {cap.capture_id} [{sc.score}] {rec['title'][:50]} | {rec['institution']} {rec['year']} | {'; '.join(sc.reasons)}")
    return cap


def fulltext(
    campaign: Path,
    site: Any,
    session: Session,
    store: Store,
    pacer: Pacer,
    pages_dir: Path,
    keys: list[str],
    max_downloads: int = 10,
    robots_override: str = "",
    log: Callable[[str], None] = print,
) -> RunReport:
    """Download the full text of screened theses (keys from theses_screen.jsonl), PDF over CAJ, one at a time at human
    pace. Each download is captured and logged as a 'captured' result of the query that found the thesis."""
    led = Ledger(campaign / "ledger.jsonl")
    if not led.plan_hash:
        raise RuntimeError("no plan registered")
    rep = RunReport()
    robots = Robots(session, pacer, robots_override)
    screened = {r["key"]: r for r in jl(campaign / "theses_screen.jsonl") if r["site"] == site.name}
    have = {r["key"] for r in jl(campaign / "theses_fulltext.jsonl")}
    try:
        for k in keys:
            if rep.fulltexts >= max_downloads:
                break
            if k in have:
                continue
            r = screened.get(k)
            if r is None:
                log(f"skip {k}: not a screened {site.name} thesis in this campaign")
                continue
            rb = robots.check(r["url"])
            pacer.wait()
            snap = session.goto(r["url"], site.detail_ready)
            h = detect_block(snap, "abstract")
            if h:
                h.saved_page = save_page(pages_dir, f"{site.name}_halt_{k}", snap)
                raise h
            got, chosen = None, ""
            for fmt, sels in (("pdf", site.pdf_selectors), ("caj", site.caj_selectors)):
                if not sels:
                    continue
                pacer.wait()
                got = session.download(sels)
                if got is not None:
                    chosen = fmt
                    break
            if got is None:
                log(f"no download control found for {k} ({r['title'][:40]})")
                jl_add(campaign / "theses_fulltext.jsonl", {"t": now(), "key": k, "status": "no-download-control"})
                continue
            if isinstance(got, Snapshot):
                h = detect_block(got, "download") or Halt("login-wall", "the download opened a page instead of a file", got.final_url)
                h.saved_page = save_page(pages_dir, f"{site.name}_dlhalt_{k}", got)
                raise h
            cap = store_download(
                store, got, r["url"], r["capture_id"], chosen, f"{rb} (the abstract page's verdict; the file came from the site's own download control)"
            )
            fmt = cap.extra["fulltext_format"]
            led.result(r["query_id"], got.url, r["title"], "captured", cap.capture_id, note=f"full text ({fmt}; chose {chosen}) of abstract {r['capture_id']}")
            jl_add(
                campaign / "theses_fulltext.jsonl",
                {"t": now(), "key": k, "status": "captured", "capture_id": cap.capture_id, "format": fmt, "chosen": chosen, "bytes": cap.payload_bytes},
            )
            rep.fulltexts += 1
            log(f"full text {cap.capture_id} {fmt} {cap.payload_bytes:,} B  {r['title'][:50]}")
    except Halt as h:
        rep.halted = h.kind
        write_halt(campaign, h, site.name, h.saved_page)
        log(f"HALT {h.kind}: {h.message} {h.url}")
    rep.requests = pacer.n
    return rep


def selected_keys(campaign: Path, site: str, grades: str = "AB") -> list[str]:
    """Theses to download: screened at the given grades, best first (A before B), then by year (newest first)."""
    rows = [r for r in jl(campaign / "theses_screen.jsonl") if r["site"] == site and r["screen"]["score"] in grades]
    rows.sort(key=lambda r: (r["screen"]["score"], -int(r["year"][:4]) if (r.get("year") or "")[:4].isdigit() else 0))
    return [r["key"] for r in rows]


# --------------------------------------------------------------------------------------------------- real browser
def profile_dir(site: str, root: Path | None = None) -> Path:
    """The browser profile directory for a site; refused if it lies inside a repository."""
    d = (root or PROFILE_ROOT) / site
    d = d.expanduser().resolve()
    for parent in [d, *d.parents]:
        if (parent / ".git").exists() or (parent / "evkit.toml").exists() or (parent / "pyproject.toml").exists():
            raise SystemExit(
                f"refusing a browser profile inside a repository ({parent}): profiles hold session cookies and must never be committed; use ~/.evkit/profiles"
            )
    d.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    return d


class PlaywrightSession:
    """A persistent-profile Chromium (Playwright). headless=False by default: the person can watch, and a CAPTCHA
    stays on screen for them. proxy: warcprox for wire-level capture (then TLS errors from its CA are ignored)."""

    def __init__(
        self,
        profile: Path,
        headless: bool = False,
        proxy: str | None = None,
        channel: str | None = None,
        timeout_ms: int = 45000,
        downloads_dir: Path | None = None,
    ):
        from playwright.sync_api import sync_playwright

        self.timeout = timeout_ms
        self._pw = sync_playwright().start()
        kw: dict[str, Any] = {
            "user_data_dir": str(profile),
            "headless": headless,
            "accept_downloads": True,
            "locale": "zh-CN",
            "viewport": {"width": 1366, "height": 900},
        }
        if downloads_dir:
            kw["downloads_path"] = str(downloads_dir)
        if proxy:
            kw["proxy"] = {"server": proxy}
            kw["ignore_https_errors"] = True
        if channel:
            kw["channel"] = channel
        try:
            self.ctx = self._pw.chromium.launch_persistent_context(**kw)
        except Exception as exc:  # noqa: BLE001
            self._pw.stop()
            if "SingletonLock" in str(exc) or "already in use" in str(exc) or "ProcessSingleton" in str(exc):
                raise Halt("profile-locked", f"the profile {profile} is in use by another browser") from exc
            raise
        self.version = self.ctx.browser.version if self.ctx.browser else "?"
        self.tool = f"playwright chromium {self.version} (persistent profile{', via warcprox' if proxy else ''})"
        self.page = self.ctx.pages[0] if self.ctx.pages else self.ctx.new_page()
        self.page.set_default_timeout(timeout_ms)
        self.subs: list[dict] = []
        self.docs: list[tuple[Any, bytes]] = []
        self.resp_meta: dict[str, tuple[int, list]] = {}
        self.ctx.on("response", self._on_response)

    def _on_response(self, resp: Any) -> None:
        try:
            rt = resp.request.resource_type
        except Exception:  # noqa: BLE001
            rt = "?"
        rec = {"url": resp.url, "status": resp.status, "content_type": resp.headers.get("content-type", ""), "resource_type": rt}
        self.resp_meta[resp.url] = (resp.status, list(resp.headers.items()))
        if rt in ("xhr", "fetch", "document"):
            try:
                body = resp.body()
                rec["sha256"] = hashlib.sha256(body).hexdigest()
                if rt == "document" and resp.frame == self.page.main_frame:
                    self.docs.append((resp, body))
            except Exception:  # noqa: BLE001
                rec["sha256"] = ""
        self.subs.append(rec)

    def _settle(self, ready: str) -> None:
        try:
            self.page.wait_for_load_state("domcontentloaded", timeout=self.timeout)
        except Exception:  # noqa: BLE001
            pass
        if ready:
            try:
                self.page.wait_for_selector(ready, timeout=20000, state="attached")
            except Exception:  # noqa: BLE001
                pass
        try:
            self.page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:  # noqa: BLE001
            pass

    def _snap(self, requested: str, main: Any = None) -> Snapshot:
        page = self.page
        final = page.url
        last = next((d for d in reversed(self.docs) if d[0].url == final), self.docs[-1] if self.docs else None)
        served, status, reason, rh, qh = b"", None, "", [], {}
        if last is not None:
            r, served = last
            status, reason, rh, qh = r.status, r.status_text, list(r.headers.items()), dict(r.request.headers)
        elif main is not None:
            status, reason, rh = main.status, main.status_text, list(main.headers.items())
        try:
            text = page.inner_text("body", timeout=5000)
        except Exception:  # noqa: BLE001
            text = ""
        try:
            hint, pw = page.evaluate("""() => {
              const vis = el => !!(el.offsetParent || el.getClientRects().length);
              const ids = Array.from(document.querySelectorAll('[id],[class],iframe')).filter(vis).slice(0, 4000)
                .map(e => (e.id||'') + ' ' + (typeof e.className === 'string' ? e.className : '') + ' ' + (e.src||'')).join(' ');
              const pw = Array.from(document.querySelectorAll('input[type=password]')).some(vis);
              return [ids, pw]; }""")
        except Exception:  # noqa: BLE001
            hint, pw = "", False
        try:
            challenge = page.evaluate(CHALLENGE_JS, [CAPTCHA_DOM.pattern, CAPTCHA_TEXT.pattern, CAPTCHA_IFRAME.pattern])
        except Exception:  # noqa: BLE001 - not measured: detect_block reads the DOM instead
            challenge = None
        try:
            shot = page.screenshot(full_page=True, timeout=15000)
        except Exception:  # noqa: BLE001
            shot = b""
        try:
            ua = page.evaluate("() => navigator.userAgent")
        except Exception:  # noqa: BLE001
            ua = ""
        return Snapshot(requested, final, status, reason, qh, rh, served, page.content(), text, shot, list(self.subs), self.tool, ua, bool(pw), hint, challenge)

    def goto(self, url: str, ready: str = "") -> Snapshot:
        self.subs, self.docs = [], []
        main = self.page.goto(url, wait_until="domcontentloaded", timeout=self.timeout)
        self._settle(ready)
        return self._snap(url, main)

    def _first_visible(self, selectors: list[str]) -> Any:
        for sel in selectors:
            loc = self.page.locator(sel)
            try:
                n = loc.count()
            except Exception:  # noqa: BLE001
                continue
            for i in range(min(n, 5)):
                el = loc.nth(i)
                try:
                    if el.is_visible():
                        return el
                except Exception:  # noqa: BLE001
                    continue
        return None

    def safe_click(self, el: Any) -> None:
        text = (el.inner_text(timeout=3000) or "") if el else ""
        href = el.get_attribute("href") or ""
        why = click_reason(text, href)
        if why:
            raise CredentialFieldRefused(f"refused to click: {why}")
        el.click()

    def click(self, selectors: list[str], ready: str = "") -> Snapshot | None:
        el = self._first_visible(selectors)
        if el is None:
            return None
        self.subs, self.docs = [], []
        url_before = self.page.url
        self.safe_click(el)
        self._settle(ready)
        return self._snap(url_before)

    def download(self, selectors: list[str]) -> Download | Snapshot | None:
        """Click the first visible download control; return the file, or the page that opened instead (a login wall,
        a quota notice), or None if there is no such control. Downloads may start in a new tab: both are watched."""
        el = self._first_visible(selectors)
        if el is None:
            return None
        got: list[Any] = []
        popups: list[Any] = []
        on_dl = got.append

        def on_page(pg: Any) -> None:
            popups.append(pg)
            pg.on("download", on_dl)

        self.page.on("download", on_dl)
        self.ctx.on("page", on_page)
        try:
            self.safe_click(el)
            deadline = time.monotonic() + 90
            while time.monotonic() < deadline and not got:
                self.page.wait_for_timeout(500)
                if popups and not got and time.monotonic() > deadline - 75:
                    break  # a tab opened and 15 s passed without a file: read the tab
        finally:
            self.page.remove_listener("download", on_dl)
            self.ctx.remove_listener("page", on_page)
        if got:
            d = got[0]
            path = d.path()
            body = Path(path).read_bytes() if path else b""
            status, hdrs = self.resp_meta.get(d.url, (200, []))
            for pg in popups:
                try:
                    pg.close()
                except Exception:  # noqa: BLE001
                    pass
            ua = self.page.evaluate("() => navigator.userAgent")
            return Download(d.url, status, hdrs, body, d.suggested_filename, self.tool, ua)
        target = popups[-1] if popups else self.page
        keep = self.page
        self.page = target
        try:
            self._settle("")
            snap = self._snap(target.url)
        finally:
            self.page = keep
            for pg in popups:
                try:
                    pg.close()
                except Exception:  # noqa: BLE001
                    pass
        return snap

    def get_text(self, url: str) -> tuple[int | None, str]:
        try:
            r = self.ctx.request.get(url, timeout=self.timeout)
            return r.status, r.text()
        except Exception:  # noqa: BLE001
            return None, ""

    def close(self) -> None:
        try:
            self.ctx.close()
        finally:
            self._pw.stop()


def login(site: Any, profile: Path, start_url: str = "", channel: str | None = None) -> None:
    """Open a HEADED browser on the persistent profile at the site's home page (or the library's start page) and wait
    until the person closes it. Nothing is typed or clicked here; not proxied (a login must never reach a recording)."""
    from playwright.sync_api import sync_playwright

    url = start_url or getattr(site, "login_home", "") or site.home
    print(
        f"Opening {url} in a browser on the profile {profile}.\nLog in through your library yourself, check that a search "
        "works, then CLOSE THE BROWSER WINDOW to finish. Nothing is typed or recorded by evkit.",
        file=sys.stderr,
    )
    with sync_playwright() as p:
        kw: dict[str, Any] = {"user_data_dir": str(profile), "headless": False, "locale": "zh-CN", "viewport": {"width": 1366, "height": 900}}
        if channel:
            kw["channel"] = channel
        ctx = p.chromium.launch_persistent_context(**kw)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
        except Exception as e:  # noqa: BLE001 - the window stays open: the person navigates to the library's link themselves
            print(
                f"Could not open {url} ({str(e).splitlines()[0]}). The window stays open: go to your library's CNKI/Wanfang link "
                "in it yourself, log in, then close it.",
                file=sys.stderr,
            )
        ctx.wait_for_event("close", timeout=0)
    print("Browser closed; the profile keeps the session.", file=sys.stderr)


def site_for(name: str, **kw: Any) -> Any:
    """The site adapter (CNKI or Wanfang) for a name."""
    if name == "cnki":
        from .cnki import CnkiSite

        return CnkiSite(**kw)
    if name == "wanfang":
        from .wanfang import WanfangSite

        return WanfangSite(**kw)
    raise ValueError("site is cnki or wanfang")


def pending_abstracts(campaign: Path, site: str) -> list[tuple[str, ThesisHit]]:
    """Hits that passed the title pre-screen but whose abstract page has not been captured (a probe, a halt, a budget
    stop): opened first on the next run, under the query that found them."""
    done = {r["key"] for r in jl(campaign / "theses_screen.jsonl")}
    out = []
    for h in jl(campaign / "theses_hits.jsonl"):
        if h["site"] == site and h["prescreen"] == "pass" and h["key"] not in done:
            out.append(
                (h["query_id"], ThesisHit(**{k: h.get(k, "") for k in ("site", "title", "url", "author", "institution", "degree", "year", "db", "supervisor")}))
            )
    return out


# ------------------------------------------------------------------------------------------------------------------ CLI
def add_cli(sub: Any) -> None:
    """Register the `evkit theses ...` subcommands (called from cli.py)."""
    s = sub.add_parser("theses", help="CNKI / Wanfang thesis campaigns through the owner's logged-in browser profile")
    ts = s.add_subparsers(dest="theses_cmd", required=True)
    x = ts.add_parser("login", help="open a HEADED browser on the persistent profile; log in yourself; close it to finish")
    x.add_argument("site", choices=["cnki", "wanfang"])
    x.add_argument("--url", default="", help="start page (e.g. the library's link to the database); default the site's home")
    x.add_argument("--channel", default=None, help="'chrome' to use installed Google Chrome instead of Playwright's Chromium")

    def common(y: Any) -> None:
        y.add_argument("campaign")
        y.add_argument("--site", required=True, choices=["cnki", "wanfang"])
        y.add_argument("--max-requests", type=int, default=240, help="requests this run (default 240: about an hour at 10-20 s)")
        y.add_argument("--gap-lo", type=float, default=GAP_LO_S)
        y.add_argument("--gap-hi", type=float, default=GAP_HI_S)
        y.add_argument("--headless", action="store_true", help="no window (default: a visible window you can watch)")
        y.add_argument("--no-warcprox", action="store_true", help="do not route through warcprox even if configured")
        y.add_argument("--channel", default=None)
        y.add_argument("--base", default="", help="site base URL (a library proxy's host, e.g. https://kns-cnki-net.ezproxy.x.edu)")
        y.add_argument("--search-url-template", default="", help="full search URL with {kw}")
        y.add_argument("--robots-override", default="", help="a logged reason to proceed where robots.txt disallows")
        y.add_argument("--acknowledge-halt", action="store_true", help="the last halt (STOPPED.md) was read and dealt with")
        y.add_argument("--pages-dir", default="", help="where search-results pages are kept (gzipped; not evidence)")

    x = ts.add_parser("run", help="run the plan's queries not yet run (resumable); capture and screen abstracts")
    common(x)
    x.add_argument("--probe", action="store_true", help="one query and one abstract, then stop: checks the parsers live")
    x.add_argument("--only", action="append", default=[], help="run just this query text (repeatable)")
    x.add_argument("--no-unblock", action="store_true", help="no unblock-tier fallback (a challenge that persists halts)")
    x.add_argument(
        "--unblock-budget",
        type=int,
        default=UNBLOCK_CAMPAIGN_BUDGET,
        help=f"unblock requests allowed for this campaign in all (default {UNBLOCK_CAMPAIGN_BUDGET})",
    )
    x = ts.add_parser("fulltext", help="download full texts (PDF over CAJ) of screened theses")
    common(x)
    x.add_argument("--grades", default="AB", help="screen grades to download (default AB)")
    x.add_argument("--keys", default="", help="comma-separated thesis keys instead of grades")
    x.add_argument("--max-downloads", type=int, default=10)
    x = ts.add_parser("add-term", help="log a search term learnt during the campaign, before it runs")
    x.add_argument("campaign")
    x.add_argument("engine", choices=["cnki", "wanfang"])
    x.add_argument("text")
    x.add_argument("--reason", required=True)
    x.add_argument("--source", required=True, help="capture id, or 'plan review'")
    x.add_argument("--params", default="")
    x.add_argument("--fab", default="")
    x.add_argument("--max-pages", type=int, default=2)
    x = ts.add_parser("status", help="queries run / planned, hits, screen grades, full texts, halts")
    x.add_argument("campaign")


def _proxy(cfg: dict, no_warcprox: bool) -> str | None:
    if no_warcprox or not cfg.get("warcprox"):
        return None
    import socket

    p = urlsplit(cfg["warcprox"])
    try:
        socket.create_connection((p.hostname, p.port or 80), timeout=2).close()
    except OSError:
        raise SystemExit(
            f"warcprox is configured ({cfg['warcprox']}) but not running: start it (`make warcprox` in another "
            "terminal) or pass --no-warcprox (evkit's own WARC per capture still records each page and file)"
        ) from None
    return cfg["warcprox"]


def _pages_dir(cfg: dict, campaign: Path, given: str) -> Path:
    if given:
        return Path(given)
    base = Path(cfg.get("base") or os.getcwd())
    if (base / "raw").is_dir():
        return base / "raw" / "crawl" / "theses" / campaign.resolve().name
    return campaign / "theses_pages"


def _site(a: Any) -> Any:
    kw = {}
    if getattr(a, "base", ""):
        kw["base"] = a.base
    if getattr(a, "search_url_template", ""):
        kw["search_url_template"] = a.search_url_template
    return site_for(a.site, **kw)


def status(campaign: Path) -> dict:
    """A campaign's thesis-run status per engine: planned and run queries, hits, captures, halts."""
    led = Ledger(campaign / "ledger.jsonl")
    plan = next((r for r in led.records() if r["type"] == "plan"), {})
    out: dict[str, Any] = {"preregistered": led.preregistered() or "yes", "stopped": (campaign / "STOPPED.md").exists()}
    for eng in ("cnki", "wanfang"):
        planned = [q for q in plan.get("queries", []) if q.split(":", 1)[0].strip() == eng]
        ran = [r for r in led.records() if r["type"] == "query" and r["engine"] == eng]
        out[eng] = {
            "planned": len(planned),
            "added": sum(t["engine"] == eng for t in jl(campaign / "terms_added.jsonl")),
            "run": len(ran),
            "zero_hit": sum(r["n_results"] == 0 for r in ran),
        }
    sc = jl(campaign / "theses_screen.jsonl")
    out["hits"] = len(jl(campaign / "theses_hits.jsonl"))
    out["abstracts"] = len(sc)
    out["screen"] = {g: sum(r["screen"]["score"] == g for r in sc) for g in "ABCD"}
    out["fulltexts"] = sum(r.get("status") == "captured" for r in jl(campaign / "theses_fulltext.jsonl"))
    out["halts"] = [f"{h['t']} {h['kind']}" for h in jl(campaign / "theses_halts.jsonl")][-5:]
    # the stop rule's counter: consecutive queries (latest first) that brought no new thesis screened A or B
    ab = {r["query_id"] for r in sc if r["screen"]["score"] in "AB"}
    ran = [r["query_id"] for r in led.records() if r["type"] == "query"]
    n = 0
    for qid in reversed(ran):
        if qid in ab:
            break
        n += 1
    out["queries_total"] = len(ran)
    out["consecutive_queries_without_new_AB"] = n
    return out


def dispatch(a: Any, cfg: dict, store: Store) -> int:
    """Run one `evkit theses` subcommand."""
    if a.theses_cmd == "login":
        login(site_for(a.site), profile_dir(a.site), a.url, a.channel)
        return 0
    camp = Path(a.campaign)
    if a.theses_cmd == "status":
        print(json.dumps(status(camp), ensure_ascii=False, indent=1))
        return 0
    if a.theses_cmd == "add-term":
        rec = add_term(camp, a.engine, a.text, a.reason, a.source, [x.strip() for x in a.params.split(",") if x.strip()], a.fab, a.max_pages)
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    check_not_halted(camp, a.acknowledge_halt)
    led = Ledger(camp / "ledger.jsonl")
    if led.preregistered():
        raise SystemExit(f"pre-registration check failed: {led.preregistered()}")
    site = _site(a)
    pacer = Pacer(a.gap_lo, a.gap_hi, a.max_requests)
    pages = _pages_dir(cfg, camp, a.pages_dir)
    session = PlaywrightSession(profile_dir(a.site), headless=a.headless, proxy=_proxy(cfg, a.no_warcprox), channel=a.channel)
    try:
        if a.theses_cmd == "run":
            ub = None if a.no_unblock else make_unblock(camp, cfg, store, a.unblock_budget, a.robots_override)
            rep = run_with_pending(
                camp,
                site,
                session,
                store,
                pacer,
                pages,
                a.robots_override,
                a.only or None,
                max_queries=1 if a.probe else None,
                max_abstracts=1 if a.probe else None,
                unblock=ub,
                robots_get=plain_robots_get(cfg),
            )
        else:
            keys = [k.strip() for k in a.keys.split(",") if k.strip()] or selected_keys(camp, a.site, a.grades)
            rep = fulltext(camp, site, session, store, pacer, pages, keys, a.max_downloads, a.robots_override)
    finally:
        session.close()
    print(json.dumps(asdict(rep), ensure_ascii=False))
    return 3 if rep.halted and rep.halted != "budget" else 0


def plain_robots_get(cfg: dict) -> Callable[[str], tuple[int | None, str]]:
    """robots.txt read with a plain HTTP GET and evkit's contact User-Agent (when the browser session's request is refused)."""
    import requests

    def get(url: str) -> tuple[int | None, str]:
        try:
            r = requests.get(url, headers={"User-Agent": cfg.get("user_agent", "")}, timeout=30)
            return r.status_code, r.text
        except requests.RequestException:
            return None, ""

    return get


def make_unblock(campaign: Path, cfg: dict, store: Store, budget: int = UNBLOCK_CAMPAIGN_BUDGET, robots_override: str = "") -> UnblockFallback | None:
    """The production fallback: unblock.py's lead fetch and capture, with evkit's http-tier fetcher (robots, spacing, UA)."""
    if not cfg.get("unblock", {}).get("enabled"):
        return None
    from ..capture import HttpFetcher, Politeness
    from ..unblock import unblock_capture, unblock_fetch_lead

    ua = cfg.get("user_agent", "")
    f = HttpFetcher(store, ua, Politeness(ua, cfg.get("default_gap_s", 3.0), cfg.get("host_gaps", {})), accept_encoding=cfg.get("accept_encoding"))
    return UnblockFallback(
        campaign, lambda url: unblock_fetch_lead(cfg, store.root, url), lambda url: unblock_capture(f, cfg, url, robots_override), budget, store
    )


def run_with_pending(
    campaign: Path,
    site: Any,
    session: Session,
    store: Store,
    pacer: Pacer,
    pages_dir: Path,
    robots_override: str = "",
    only: list[str] | None = None,
    max_queries: int | None = None,
    max_abstracts: int | None = None,
    log: Callable[[str], None] = print,
    unblock: UnblockFallback | None = None,
    robots_get: Callable[[str], tuple[int | None, str]] | None = None,
) -> RunReport:
    """Abstracts left pending by an earlier run first, then the queries (run()). max_queries / max_abstracts: the probe."""
    led = Ledger(campaign / "ledger.jsonl")
    rep = RunReport()
    robots = Robots(session, pacer, robots_override, robots_get)
    try:
        for qid, hit in pending_abstracts(campaign, site.name):
            if max_abstracts is not None and rep.abstracts >= max_abstracts:
                break
            open_abstract(campaign, site, session, store, pacer, robots, led, qid, hit, rep, pages_dir, log, unblock)
    except Halt as h:
        rep.halted = h.kind
        write_halt(campaign, h, site.name, h.saved_page)
        log(f"HALT {h.kind}: {h.message} {h.url}")
        rep.requests = pacer.n
        return rep
    if max_queries == 0:
        return rep
    sub = run(
        campaign,
        site,
        session,
        store,
        pacer,
        pages_dir,
        robots_override,
        only,
        log,
        max_queries=max_queries,
        max_abstracts=None if max_abstracts is None else max(0, max_abstracts - rep.abstracts),
        robots=robots,
        unblock=unblock,
    )
    sub.abstracts += rep.abstracts
    for g, n in rep.screened.items():
        sub.screened[g] = sub.screened.get(g, 0) + n
    return sub


def cli_search(campaign: Path, engine: str, text: str, params: list[str], cfg: dict, store: Store, max_pages: int = 2, headless: bool = False) -> int:
    """`evkit search <campaign> cnki|wanfang "<text>" --params ...`: one query through the profile, logged like any evkit
    search (planned or not by evkit's rule), its hits logged, the abstracts of pre-screened hits captured and screened.
    A query not in the plan is first logged in terms_added.jsonl (reason: run by hand)."""
    if (engine, text) not in {(q["engine"], q["text"]) for q in planned_queries(campaign, engine)}:
        add_term(campaign, engine, text, "run by hand with `evkit search`", "cli", params, max_pages=max_pages)
    check_not_halted(campaign, False)
    site = site_for(engine)
    pacer = Pacer()
    session = PlaywrightSession(profile_dir(engine), headless=headless, proxy=_proxy(cfg, False))
    try:
        rep = run(campaign, site, session, store, pacer, _pages_dir(cfg, campaign, ""), only=[text])
    finally:
        session.close()
    print(json.dumps(asdict(rep), ensure_ascii=False))
    return 3 if rep.halted and rep.halted != "budget" else 0
