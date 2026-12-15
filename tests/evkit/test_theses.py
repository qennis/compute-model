"""CNKI / Wanfang thesis connector, offline: hand-written fixtures (tests/fixtures/theses, never fetched), a fake browser
session. No Playwright, no network. The same file runs in MATCH (pipeline.evkit) and MATCH_ingest (evkit)."""

from __future__ import annotations

import hashlib
import json
import random
import re
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

try:  # MATCH_ingest
    from evkit.capture import Store
    from evkit.claims import ClaimPacket, ledger_checks, verify_packet
    from evkit.connectors import cnki, theses, wanfang
    from evkit.ledger import Ledger
except ImportError:  # MATCH
    from pipeline.evkit.capture import Store
    from pipeline.evkit.claims import ClaimPacket, ledger_checks, verify_packet
    from pipeline.evkit.connectors import cnki, theses, wanfang
    from pipeline.evkit.ledger import Ledger

FIX = Path(__file__).parent / "fixtures" / "theses"


def page(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


def visible_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for el in soup.find_all(["script", "style"]):
        el.decompose()
    for el in soup.select('[style*="display:none"], [style*="display: none"], [hidden]'):
        el.decompose()
    return soup.get_text("\n", strip=True)


def snap(html: str, url: str, status: int = 200) -> theses.Snapshot:
    soup = BeautifulSoup(html, "lxml")
    for el in soup.select('[style*="display:none"], [style*="display: none"]'):
        el.decompose()
    hint = " ".join(f"{e.get('id', '')} {' '.join(e.get('class', []))}" for e in soup.find_all(True))
    pw = soup.select_one("input[type=password]") is not None
    return theses.Snapshot(
        url,
        url,
        status,
        "OK",
        {"User-Agent": "test", "Cookie": "SID=secret"},
        [("Content-Type", "text/html; charset=utf-8"), ("Set-Cookie", "SID=secret")],
        html.encode(),
        html,
        visible_text(html),
        b"\x89PNG fake",
        [{"url": url, "status": status}],
        "fake session",
        "test-ua",
        pw,
        hint,
    )


class FakeSession:
    """Serves fixtures by URL. Search URLs go through `routes` (query text -> fixture list, one per page)."""

    def __init__(
        self,
        routes: dict[str, list[str]],
        details: dict[str, str],
        downloads: dict[str, bytes] | None = None,
        robots: tuple[int | None, str] = (404, ""),
        status: dict[str, int] | None = None,
    ):
        self.routes, self.details, self.downloads = routes, details, downloads or {}
        self.robots, self.status = robots, status or {}
        self.calls: list[tuple[str, str]] = []
        self.pages: list[str] = []
        self.current = ""

    def goto(self, url: str, ready: str = "") -> theses.Snapshot:
        self.calls.append(("goto", url))
        m = re.search(r"(?:kw|q)=([^&]+)", url)
        if m and ("defaultresult" in url or "/thesis?" in url):
            from urllib.parse import unquote

            self.pages = list(self.routes[unquote(m.group(1))])
            name = self.pages.pop(0)
        else:
            name = next(v for k, v in self.details.items() if k in url)
        self.current = url
        return snap(page(name), url, self.status.get(name, 200))

    def click(self, selectors: list[str], ready: str = "") -> theses.Snapshot | None:
        self.calls.append(("click", selectors[0]))
        if not self.pages:
            return None
        return snap(page(self.pages.pop(0)), self.current + "&page=next")

    def download(self, selectors: list[str]):
        self.calls.append(("download", selectors[0]))
        html = page(next(v for k, v in self.details.items() if k in self.current))
        if "pdf" in selectors[0].lower() and "pdfDown" not in html:
            return None
        key = "pdf" if "pdf" in selectors[0].lower() else "caj"
        body = self.downloads.get(key)
        if body is None:
            return None
        if body == b"LOGIN":
            return snap(page("login_page.html"), "https://login.cnki.net/login?ReturnUrl=x")
        return theses.Download(
            f"https://kns.cnki.net/dl/{key}/{len(self.calls)}",
            200,
            [("Content-Type", "application/octet-stream"), ("Set-Cookie", "x=y")],
            body,
            f"t.{key}",
            "fake",
        )

    def get_text(self, url: str):
        self.calls.append(("robots", url))
        return self.robots

    def close(self) -> None:
        pass


def no_sleep_pacer(n: int = 500) -> theses.Pacer:
    t = [0.0]
    return theses.Pacer(10, 20, n, sleep=lambda s: t.__setitem__(0, t[0] + s), clock=lambda: t[0], rng=random.Random(1))


# --------------------------------------------------------------------------------------------------------- parsers
def test_cnki_results_parse_by_headers():
    rp = cnki.CnkiSite().parse_results(page("cnki_results.html"), "https://kns.cnki.net/kns8s/defaultresult/index?kw=x")
    assert rp.total == 37 and rp.recognised and rp.has_next and not rp.zero
    assert [r.degree for r in rp.rows] == ["硕士", "硕士", "硕士", "博士"]
    r = rp.rows[0]
    assert r.title.startswith("12英寸晶圆厂浸没式光刻机") and r.author == "张伟" and r.institution == "上海交通大学"
    assert r.year == "2021" and r.url.startswith("https://kns.cnki.net/kcms2/article/abstract?v=AAA111")


def test_cnki_zero_and_unrecognised_and_non_thesis():
    s = cnki.CnkiSite()
    z = s.parse_results(page("cnki_results_zero.html"), "u")
    assert z.zero and z.recognised and z.total == 0 and not z.rows
    ch = s.parse_results(page("cnki_results_changed.html"), "u")
    assert not ch.recognised and ch.total == 12  # a layout change must not read as zero hits
    j = s.parse_results(page("cnki_results_journals.html"), "u")
    assert j.rows and not any(r.degree for r in j.rows) and j.total == 1204


def test_cnki_detail():
    d = cnki.CnkiSite().parse_detail(page("cnki_detail.html"), "u", visible_text(page("cnki_detail.html")))
    assert d["title"] == "12英寸晶圆厂浸没式光刻机预防性维护体系优化研究"
    assert d["supervisor"] == "刘建国" and d["major"] == "集成电路工程" and d["degree"] == "硕士" and d["year"] == "2021"
    assert "MTBF" in d["abstract"] and "312小时" in d["abstract"] and d["pdf"] and d["caj"]
    assert "光刻机" in d["keywords"] and "套刻精度" in d["keywords"]
    e = cnki.CnkiSite().parse_detail(page("cnki_detail_esc.html"), "u")
    assert not e["pdf"] and e["caj"]


def test_wanfang_parse():
    w = wanfang.WanfangSite()
    rp = w.parse_results(page("wanfang_results.html"), "https://s.wanfangdata.com.cn/thesis?q=x")
    assert rp.total == 2 and len(rp.rows) == 2 and rp.has_next
    r = rp.rows[0]
    assert r.title == "TSV减薄与临时键合工艺产能提升研究" and r.degree == "硕士" and r.year == "2022"
    assert r.institution == "合肥工业大学" and r.author == "孙磊" and "/thesis/D02345678" in r.url
    d = w.parse_detail(page("wanfang_detail.html"), "u", visible_text(page("wanfang_detail.html")))
    assert d["supervisor"] == "吴刚" and d["institution"] == "合肥工业大学" and d["degree"] == "硕士" and d["year"] == "2022"
    assert "OEE" in d["abstract"] and d["pdf"]


# ------------------------------------------------------------------------------------------------------- detection
def test_detect_block():
    s = lambda name, url="https://kns.cnki.net/x", st=200: snap(page(name), url, st)  # noqa: E731
    assert theses.detect_block(s("cnki_captcha.html"), "search").kind == "captcha"
    assert theses.detect_block(s("rate_limited.html"), "search").kind == "rate-limit"
    assert theses.detect_block(s("cnki_results.html", st=429), "search").kind == "rate-limit"
    assert theses.detect_block(s("cnki_results.html", st=403), "search").kind == "blocked"
    assert theses.detect_block(s("login_page.html", "https://login.cnki.net/login"), "abstract").kind == "login-wall"
    assert theses.detect_block(s("login_page.html", "https://kns.cnki.net/dl"), "download").kind == "login-wall"
    assert theses.detect_block(s("quota.html"), "download").kind == "quota"
    # the header's hidden login popup (password box, '请输入验证码') is not a wall or a captcha
    assert theses.detect_block(s("cnki_results.html"), "search") is None
    assert theses.detect_block(s("cnki_detail.html"), "abstract") is None
    assert theses.detect_block(s("cnki_results_zero.html"), "search") is None


# ------------------------------------------------------------------------------------------------------ credentials
def test_credential_guard():
    ok = {"tag": "input", "type": "text", "id": "txt_search", "name": "", "placeholder": "中文文献、外文文献"}
    assert theses.credential_reason(ok) == ""
    bad = [
        dict(ok, type="password"),
        dict(ok, name="username"),
        dict(ok, placeholder="请输入手机号"),
        dict(ok, id="loginName"),
        dict(ok, autocomplete="current-password"),
        dict(ok, form_has_password=True),
        dict(ok, page_has_visible_password=True),
        dict(ok, placeholder="验证码"),
        dict(ok, type="email"),
        dict(ok, tag="select"),
        dict(ok, cls="input-account"),
    ]
    assert all(theses.credential_reason(b) for b in bad)

    class Loc:
        def __init__(self, attrs):
            self.attrs, self.filled = attrs, None

        def evaluate(self, js):
            return self.attrs

        def fill(self, text):
            self.filled = text

    loc = Loc(dict(ok, name="password"))
    with pytest.raises(theses.CredentialFieldRefused):
        theses.safe_fill(loc, "x")
    assert loc.filled is None
    loc = Loc(ok)
    theses.safe_fill(loc, "光刻机 维护")
    assert loc.filled == "光刻机 维护"
    assert theses.click_reason("登录") and theses.click_reason("机构登录") and theses.click_reason("充值")
    assert theses.click_reason("x", "https://login.cnki.net/") and not theses.click_reason("PDF下载")
    assert not theses.click_reason("下一页") and not theses.click_reason("CAJ下载")


def test_nothing_types_outside_safe_fill():
    """Static guard: the connectors never call fill/type/press/keyboard except inside safe_fill."""
    src = "\n".join((Path(theses.__file__).parent / f).read_text() for f in ("theses.py", "cnki.py", "wanfang.py"))
    calls = re.findall(r"\.(fill|type|press|press_sequentially|set_input_files|keyboard|insert_text)\(", src)
    assert calls == ["fill"], calls  # the one in safe_fill
    assert "page.fill" not in src and ".keyboard" not in src


# ----------------------------------------------------------------------------------------------------------- pacing
def test_pacer_human_pace_and_budget():
    t = [0.0]
    slept = []
    p = theses.Pacer(10, 20, 5, sleep=lambda s: (slept.append(s), t.__setitem__(0, t[0] + s)), clock=lambda: t[0], rng=random.Random(7))
    for _ in range(5):
        p.wait()
        t[0] += 1.0  # the request itself takes a second
    assert len(p.gaps) == 4 and all(10 <= g <= 20 for g in p.gaps) and len(set(round(g, 3) for g in p.gaps)) == 4
    assert all(abs(s - (g - 1.0)) < 1e-9 for s, g in zip(slept, p.gaps))
    with pytest.raises(theses.Halt) as e:
        p.wait()
    assert e.value.kind == "budget"
    with pytest.raises(ValueError):
        theses.Pacer(2, 5)


def test_profile_refused_inside_repo(tmp_path):
    (tmp_path / "repo" / ".git").mkdir(parents=True)
    with pytest.raises(SystemExit):
        theses.profile_dir("cnki", tmp_path / "repo" / "profiles")
    d = theses.profile_dir("cnki", tmp_path / "home" / ".evkit" / "profiles")
    assert d.is_dir() and d.name == "cnki"


# ---------------------------------------------------------------------------------------------------- the campaign
QUERIES = [
    {"engine": "cnki", "text": "光刻机 维护", "term_id": "T01", "fab": "", "params": ["svc.scanner.lens.recal"], "max_pages": 3},
    {"engine": "cnki", "text": "光刻机 维护 中芯国际", "term_id": "T01", "fab": "中芯国际", "params": ["svc.scanner.lens.recal"], "max_pages": 2},
    {"engine": "wanfang", "text": "TSV 减薄 键合 产能", "term_id": "T13", "fab": "", "params": ["hbm_thin.headroom"], "max_pages": 2},
]


def make_campaign(tmp_path, queries=QUERIES) -> Path:
    camp = tmp_path / "campaigns" / "cnki_test"
    camp.mkdir(parents=True)
    qp = json.dumps({"queries": queries}, ensure_ascii=False, indent=1).encode()
    (camp / theses.QUERIES_FILE).write_bytes(qp)
    sha = hashlib.sha256(qp).hexdigest()
    Ledger(camp / "ledger.jsonl", registry=tmp_path / "plans.jsonl").plan(
        parameter="svc.scanner.lens.recal,hbm_thin.headroom,etch.esc.mean_yr",
        current={"svc.scanner.lens.recal": "0.31 | 0.62 | 0.93 share"},
        narrows_if="n",
        widens_if="w",
        queries=[f"{q['engine']}: {q['text']}" for q in queries],
        source_classes=[f"query map {theses.QUERIES_FILE} sha256={sha}"],
        stop_rule="all planned queries",
    )
    return camp


def site_session(**kw):
    routes = {"光刻机 维护": ["cnki_results.html", "cnki_results_p2.html"], "光刻机 维护 中芯国际": ["cnki_results_zero.html"]}
    details = {"AAA111": "cnki_detail.html", "BBB222": "cnki_detail.html", "DDD444": "cnki_detail.html", "EEE555": "cnki_detail_esc.html"}
    return cnki.CnkiSite(), FakeSession(routes, details, **kw)


def test_run_logs_everything_and_captures_abstracts(tmp_path):
    camp = make_campaign(tmp_path)
    store = Store(tmp_path / "store")
    site, sess = site_session()
    pacer = no_sleep_pacer()
    rep = theses.run(camp, site, sess, store, pacer, tmp_path / "pages", log=lambda m: None)
    assert not rep.halted and rep.queries == 2
    recs = Ledger(camp / "ledger.jsonl").records()
    q = [r for r in recs if r["type"] == "query"]
    assert [(r["text"], r["n_results"], r["planned"]) for r in q] == [("光刻机 维护", 6, True), ("光刻机 维护 中芯国际", 0, True)]
    assert q[0]["params"] == ["svc.scanner.lens.recal"]  # a zero-hit query is a negative result for its params
    res = [r for r in recs if r["type"] == "result"]
    disp = [r["disposition"] for r in res]
    assert disp.count("irrelevant") == 1  # the car-parts thesis, by the title pre-screen
    assert disp.count("duplicate") == 1  # AAA111 again on page 2
    caps = [r for r in res if r["disposition"] == "captured"]
    assert len(caps) == 4 and all(r["capture_id"].startswith("C-") for r in caps)
    for r in caps:
        cap = store.load(r["capture_id"])
        assert store.verify(cap) and cap.tier == "browser" and cap.payload_kind == "rendered-dom"
        warc = (store.root / cap.warc_path).read_bytes()
        import gzip

        assert b"SID=secret" not in gzip.decompress(warc)  # cookies never reach evkit's WARC
    sc = theses.jl(camp / "theses_screen.jsonl")
    best = next(r for r in sc if "AAA111" in r["url"])
    assert best["screen"]["score"] == "A" and best["screen"]["fab"] == "smic" and best["supervisor"] == "刘建国"
    assert "svc.scanner.*.recal" in best["screen"]["params"]
    esc = next(r for r in sc if "EEE555" in r["url"])
    assert esc["screen"]["score"] in ("C", "D") and "etch_esc" in esc["screen"]["families"]
    assert len(list((tmp_path / "pages").glob("*.html.gz"))) == 3  # results pages kept as leads, not in the store
    assert len(pacer.gaps) == pacer.n - 1 and all(10 <= g <= 20 for g in pacer.gaps)
    # resumable: a second run makes no request
    sess2 = site_session()[1]
    rep2 = theses.run(camp, site, sess2, store, no_sleep_pacer(), tmp_path / "pages", log=lambda m: None)
    assert rep2.queries == 0 and sess2.calls == []


def test_gate_accepts_a_packet_from_a_captured_abstract(tmp_path):
    camp = make_campaign(tmp_path)
    store = Store(tmp_path / "store")
    site, sess = site_session()
    theses.run(camp, site, sess, store, no_sleep_pacer(), tmp_path / "pages", log=lambda m: None)
    r = next(x for x in theses.jl(camp / "theses_screen.jsonl") if "AAA111" in x["url"])
    raw = {
        "packet_id": "T-1",
        "target_parameter": "etch.esc.mean_yr",
        "quantity": "scanner MTBF at one SMIC fab (hours)",
        "value": 312,
        "unit": "hours",
        "as_of": "2020",
        "capture_id": r["capture_id"],
        "quote": "光刻机平均故障间隔时间（MTBF）为312小时",
        "source_type": "academic",
        "provenance": "independent",
        "query_id": r["query_id"],
        "extractor": "test",
    }
    p = ClaimPacket(**raw)
    assert ledger_checks(p, Ledger(camp / "ledger.jsonl").records()).startswith("pass")
    g = verify_packet(p, store)
    assert g.passed, g.checks


def test_probe_then_pending_abstracts(tmp_path):
    camp = make_campaign(tmp_path)
    store = Store(tmp_path / "store")
    site, sess = site_session()
    rep = theses.run_with_pending(camp, site, sess, store, no_sleep_pacer(), tmp_path / "pages", max_queries=1, max_abstracts=1, log=lambda m: None)
    assert rep.queries == 1 and rep.abstracts == 1
    assert len(theses.pending_abstracts(camp, "cnki")) == 3
    site, sess = site_session()
    rep = theses.run_with_pending(camp, site, sess, store, no_sleep_pacer(), tmp_path / "pages", log=lambda m: None)
    assert rep.abstracts == 3 and rep.queries == 1 and not theses.pending_abstracts(camp, "cnki")


def test_captcha_halts_whole_run_and_needs_acknowledgement(tmp_path):
    camp = make_campaign(tmp_path)
    store = Store(tmp_path / "store")
    routes = {"光刻机 维护": ["cnki_captcha.html"], "光刻机 维护 中芯国际": ["cnki_results_zero.html"]}
    sess = FakeSession(routes, {})
    rep = theses.run(camp, cnki.CnkiSite(), sess, store, no_sleep_pacer(), tmp_path / "pages", log=lambda m: None)
    assert rep.halted == "captcha" and rep.queries == 0
    assert not any(r["type"] == "query" for r in Ledger(camp / "ledger.jsonl").records())  # not logged as a search
    assert ("goto", cnki.CnkiSite().search_url("光刻机 维护 中芯国际")) not in sess.calls  # the whole run stopped
    stop = (camp / "STOPPED.md").read_text()
    assert "captcha" in stop and "never solves" in stop
    with pytest.raises(SystemExit):
        theses.check_not_halted(camp, False)
    theses.check_not_halted(camp, True)
    assert not (camp / "STOPPED.md").exists() and list((camp / "theses_halts").glob("acknowledged-*.md"))


def test_parser_mismatch_and_non_thesis_halt(tmp_path):
    for fixture in ("cnki_results_changed.html", "cnki_results_journals.html"):
        camp = make_campaign(tmp_path / fixture)
        sess = FakeSession({"光刻机 维护": [fixture], "光刻机 维护 中芯国际": [fixture]}, {})
        rep = theses.run(camp, cnki.CnkiSite(), sess, Store(tmp_path / "s"), no_sleep_pacer(), tmp_path / "p", log=lambda m: None)
        assert rep.halted == "parser-mismatch", fixture
        assert not any(r["type"] == "query" for r in Ledger(camp / "ledger.jsonl").records())
        assert "saved" in (camp / "STOPPED.md").read_text().lower()


def test_robots_disallow_halts_unless_overridden(tmp_path):
    camp = make_campaign(tmp_path)
    site, sess = site_session(robots=(200, "User-agent: *\nDisallow: /kns8s/\n"))
    rep = theses.run(camp, site, sess, Store(tmp_path / "s"), no_sleep_pacer(), tmp_path / "p", log=lambda m: None)
    assert rep.halted == "robots"
    (camp / "STOPPED.md").unlink()
    site, sess = site_session(robots=(200, "User-agent: *\nDisallow: /kns8s/\n"))
    rep = theses.run(camp, site, sess, Store(tmp_path / "s"), no_sleep_pacer(), tmp_path / "p", robots_override="Quinn: test", log=lambda m: None)
    assert not rep.halted
    cap = next(r for r in Ledger(camp / "ledger.jsonl").records() if r["type"] == "result" and r["disposition"] == "captured")
    assert "overridden: Quinn: test" not in cap["note"]  # the verdict sits on the capture record
    assert Store(tmp_path / "s").load(cap["capture_id"]).robots == "allowed"  # detail path /kcms2 is not disallowed


def test_fulltext_pdf_over_caj_and_login_wall(tmp_path):
    camp = make_campaign(tmp_path)
    store = Store(tmp_path / "store")
    site, sess = site_session()
    theses.run(camp, site, sess, store, no_sleep_pacer(), tmp_path / "pages", log=lambda m: None)
    keys = theses.selected_keys(camp, "cnki", "ABCD")
    pdf = b"%PDF-1.4\n" + "光刻机平均故障间隔时间为312小时".encode() + b"\n%%EOF"
    site, sess = site_session(downloads={"pdf": pdf, "caj": b"HN\x00\x00caj"})
    rep = theses.fulltext(camp, site, sess, store, no_sleep_pacer(), tmp_path / "pages", keys, 10, log=lambda m: None)
    assert not rep.halted and rep.fulltexts == len(keys)
    ft = theses.jl(camp / "theses_fulltext.jsonl")
    fmts = {r["key"]: r["format"] for r in ft}
    esc_key = next(r["key"] for r in theses.jl(camp / "theses_screen.jsonl") if "EEE555" in r["url"])
    assert fmts[esc_key] == "caj" and sorted(fmts.values()).count("pdf") == len(keys) - 1
    for r in ft:
        cap = store.load(r["capture_id"])
        assert store.verify(cap) and cap.payload_kind == "download" and cap.extra["fulltext_format"] == r["format"]
    res = [r for r in Ledger(camp / "ledger.jsonl").records() if r["type"] == "result" and "full text" in r.get("note", "")]
    assert len(res) == len(keys)
    # a download that lands on a login page halts the run
    camp2 = make_campaign(tmp_path / "b")
    site, sess = site_session()
    theses.run(camp2, site, sess, store, no_sleep_pacer(), tmp_path / "pages", log=lambda m: None)
    site, sess = site_session(downloads={"pdf": b"LOGIN"})
    rep = theses.fulltext(camp2, site, sess, store, no_sleep_pacer(), tmp_path / "pages", theses.selected_keys(camp2, "cnki", "A"), 10, log=lambda m: None)
    assert rep.halted == "login-wall" and (camp2 / "STOPPED.md").exists()


def test_added_terms_are_logged_first_and_run_unplanned(tmp_path):
    camp = make_campaign(tmp_path)
    with pytest.raises(ValueError):
        theses.add_term(camp, "cnki", "静电吸盘 寿命", "", "C-x", [])
    theses.add_term(camp, "cnki", "浸润式 光刻 宕机", "keyword of a relevant thesis", "C-abc", ["svc.scanner.lens.recal"])
    qs = theses.planned_queries(camp, "cnki")
    assert qs[-1]["text"] == "浸润式 光刻 宕机" and qs[-1]["added"]
    routes = {"光刻机 维护": ["cnki_results_zero.html"], "光刻机 维护 中芯国际": ["cnki_results_zero.html"], "浸润式 光刻 宕机": ["cnki_results_zero.html"]}
    theses.run(camp, cnki.CnkiSite(), FakeSession(routes, {}), Store(tmp_path / "s"), no_sleep_pacer(), tmp_path / "p", log=lambda m: None)
    q = [r for r in Ledger(camp / "ledger.jsonl").records() if r["type"] == "query"]
    assert q[-1]["text"] == "浸润式 光刻 宕机" and q[-1]["planned"] is False and q[-1]["params"] == ["svc.scanner.lens.recal"]


def test_refusals_before_plan_and_after_query_map_change(tmp_path):
    camp = tmp_path / "c"
    camp.mkdir()
    with pytest.raises(RuntimeError):
        theses.run(camp, cnki.CnkiSite(), FakeSession({}, {}), Store(tmp_path / "s"), no_sleep_pacer(), tmp_path / "p")
    camp = make_campaign(tmp_path)
    (camp / theses.QUERIES_FILE).write_text(json.dumps({"queries": []}))
    with pytest.raises(RuntimeError, match="changed since the plan"):
        theses.planned_queries(camp, "cnki")


def test_screen_rules():
    h = theses.ThesisHit("cnki", "某12英寸晶圆厂光刻机宕机分析", "u", institution="复旦大学", degree="硕士")
    s = theses.screen(h, "本文以S公司12英寸晶圆厂为对象，光刻机MTBF由200小时提升至260小时。", [])
    assert s.fab == "anonymized" and s.score == "B" and "scanner" in s.families
    s = theses.screen(h, "本文研究了三星西安工厂刻蚀机静电卡盘寿命，平均寿命18个月。", [])
    assert s.fab == "foreign_in_cn" and s.score == "C"
    s = theses.screen(theses.ThesisHit("cnki", "长江存储刻蚀设备备件国产化研究", "u"), "研究备件国产化路径。", [])
    assert s.fab == "ymtc" and s.score == "B"
    ok, _ = theses.prescreen(theses.ThesisHit("cnki", "设备OEE提升研究", "u", institution="吉林大学"), False)
    assert not ok
    ok, _ = theses.prescreen(theses.ThesisHit("cnki", "设备OEE提升研究", "u", institution="吉林大学"), True)
    assert ok


def test_status_counts_the_stop_rule(tmp_path):
    camp = make_campaign(tmp_path)
    site, sess = site_session()
    theses.run(camp, site, sess, Store(tmp_path / "s"), no_sleep_pacer(), tmp_path / "p", log=lambda m: None)
    st = theses.status(camp)
    assert st["cnki"]["run"] == 2 and st["cnki"]["zero_hit"] == 1 and st["screen"]["A"] == 3
    assert st["queries_total"] == 2 and st["consecutive_queries_without_new_AB"] == 1  # the zero-hit query since the last A


# ----------------------------------------------------------------------------------- phase 2: the overseas portal (live page)
OVERSEA = "https://oversea.cnki.net/kns8s/defaultresult/index?classid=B7ZYGRCM&korder=SU&kw=x"


def test_oversea_results_parse_english_layout():
    rp = cnki.CnkiSite(base="https://oversea.cnki.net").parse_results(page("cnki_oversea_results.html"), OVERSEA)
    assert rp.recognised and rp.total == 2 and not rp.zero and not rp.has_next and len(rp.rows) == 2
    r = rp.rows[0]
    assert r.title == (
        "Research on the Impact of Technology Blockades on the Innovation Performance of Semiconductor Enterprises—Taking SMIC as an Example"
    )  # no watermark, no invisible characters
    assert r.author == "刘鑫" and r.institution == "重庆理工大学" and r.degree == "硕士" and r.year == "2026"
    assert r.db == "Master's Theses" and r.url.startswith("https://oversea.cnki.net/kcms2/article/abstract?v=")
    assert rp.rows[1].institution == "广东技术师范大学"
    assert (
        cnki.CnkiSite(base="https://oversea.cnki.net").search_url("光刻机").startswith("https://oversea.cnki.net/kns8s/defaultresult/index?classid=B7ZYGRCM&")
    )


def test_english_degrees_totals_and_paging():
    assert cnki.degree_of("Master's Theses") == "硕士" and cnki.degree_of("Doctoral Dissertations") == "博士"
    assert cnki.degree_of("Journal Articles") == ""
    html = (
        '<div class="pagerTitleCell"><span>Total:</span><em>45</em><span>articles</span></div>'
        '<table class="result-table-list"><thead><tr><td></td><th>Title</th><th>Author</th><th>Degree-Granting Institution</th>'
        "<th>Database</th><th>Degree-Granting Year</th></tr></thead><tbody><tr><td>1</td>"
        '<td><a href="/kcms2/article/abstract?v=Z1">Wafer​ Fab <span class="hrc">知网</span>Lithography</a></td>'
        "<td>王五</td><td>复旦大学</td><td>Doctoral Dissertations</td><td>2023</td></tr></tbody></table>"
        '<div class="pages"><a class="pagesnums" href="#">Next</a></div>'
    )
    rp = cnki.CnkiSite(base="https://oversea.cnki.net").parse_results(html, OVERSEA)
    assert rp.total == 45 and rp.has_next and rp.rows[0].degree == "博士" and rp.rows[0].title == "Wafer Fab Lithography"
    assert rp.rows[0].institution == "复旦大学" and rp.rows[0].year == "2023"
    zero = cnki.CnkiSite().parse_results('<div><span>Total:</span> <em>0</em> articles</div><input id="totalCnt" value="0">', OVERSEA)
    assert zero.zero and zero.recognised and zero.total == 0


def test_clean_html_and_text():
    raw = 'Res⁭ea<span class="hrc">知网</span>r⁢ch ⁤on ﻿the 光刻​机'
    assert cnki.clean_html(raw) == "Research on the 光刻机"
    assert cnki.clean_text("Res知网earch 中国知网 ​") == "Research 中国知网 "  # only a token inside a word goes


def test_hidden_tencent_captcha_is_not_a_halt():
    html = page("cnki_oversea_results.html")
    assert "安全验证" in html and "tcaptcha" in html  # the widget is in the markup ...
    # ... and Playwright's innerText included its text (opacity 0 keeps text in innerText): the false halt of 2026-10-27
    s = theses.Snapshot(OVERSEA, OVERSEA, 200, dom=html, text="Total: 2 articles\n安全验证\n拖动下方拼图完成验证")
    assert theses.static_challenge(html) == {"widget": [], "iframe": [], "text": []}
    assert theses.detect_block(s, "search") is None
    s.challenge = {"widget": [], "iframe": [], "text": []}  # what the browser's own check reports for it
    assert theses.detect_block(s, "search") is None


def test_visible_challenge_halts():
    html = page("cnki_oversea_results.html")
    shown = html.replace(
        'style="opacity: 0; position: absolute; transition: opacity 0.3s linear; top: -1e+06px;"', 'style="opacity: 1; position: absolute; top: 120px;"', 1
    )
    assert shown != html
    h = theses.detect_block(theses.Snapshot(OVERSEA, OVERSEA, 200, dom=shown), "search")
    assert h is not None and h.kind == "captcha" and "widget is displayed" in h.message
    # measured by the browser: a displayed widget or iframe halts even with results on the page
    for ch in ({"widget": ["tcaptcha_transform_dy"], "iframe": [], "text": []}, {"widget": [], "iframe": ["https://turing.captcha.qcloud.com/x"], "text": []}):
        assert theses.detect_block(theses.Snapshot(OVERSEA, OVERSEA, 200, dom=html, challenge=ch), "search").kind == "captcha"
    # visible challenge text: halts where no results are shown, not where they are
    txt = {"widget": [], "iframe": [], "text": ["安全验证"]}
    assert theses.detect_block(theses.Snapshot(OVERSEA, OVERSEA, 200, dom="<p>安全验证</p>", challenge=txt), "search").kind == "captcha"
    assert theses.detect_block(theses.Snapshot(OVERSEA, OVERSEA, 200, dom=html, challenge=txt), "search") is None
    # a challenge iframe in the DOM, displayed
    ifr = '<iframe src="https://turing.captcha.qcloud.com/template/drag_ele.html" style="width:300px"></iframe>'
    assert theses.detect_block(theses.Snapshot(OVERSEA, OVERSEA, 200, dom=ifr), "search").kind == "captcha"
    assert theses.detect_block(theses.Snapshot(OVERSEA, OVERSEA, 200, dom=ifr.replace('style="', 'style="display:none;')), "search") is None


def test_obfuscated_detail_parses_clean():
    d = cnki.CnkiSite().parse_detail(page("cnki_detail_obfuscated.html"), "u")
    assert d["title"] == "12英寸晶圆厂浸没式光刻机预防性维护体系优化研究"
    assert "知网" not in d["abstract"] and "平均故障间隔时间（MTBF）为312小时" in d["abstract"]
    assert not any(ord(c) in (0x200B, 0x2063, 0x206D, 0xFEFF) for c in d["abstract"])


def test_gate_strips_format_chars_and_watermark(tmp_path):
    """A quote taken from the cleaned abstract passes the gate against the raw (obfuscated) capture."""
    from pipeline.evkit.locate import numbers, pre

    assert pre("3⁣1​2小时") == "312小时" and [n.value for n in numbers("MTBF为3⁣1​2小时")] == [312.0]
    camp = make_campaign(tmp_path)
    store = Store(tmp_path / "store")
    routes = {"光刻机 维护": ["cnki_results.html"], "光刻机 维护 中芯国际": ["cnki_results_zero.html"]}
    details = {"AAA111": "cnki_detail_obfuscated.html", "BBB222": "cnki_detail.html", "DDD444": "cnki_detail.html", "EEE555": "cnki_detail_esc.html"}
    theses.run(camp, cnki.CnkiSite(), FakeSession(routes, details), store, no_sleep_pacer(), tmp_path / "pages", log=lambda m: None)
    r = next(x for x in theses.jl(camp / "theses_screen.jsonl") if "AAA111" in x["url"])
    raw = store.payload(store.load(r["capture_id"])).decode()
    assert "⁣" in raw and 'class="hrc"' in raw  # the capture is unchanged (provenance)
    p = ClaimPacket(
        packet_id="T-2",
        target_parameter="etch.esc.mean_yr",
        quantity="scanner MTBF at one SMIC fab (hours)",
        value=312,
        unit="hours",
        as_of="2020",
        capture_id=r["capture_id"],
        quote="光刻机平均故障间隔时间（MTBF）为312小时，平均修复时间（MTTR）为6.5小时",
        source_type="academic",
        provenance="independent",
        query_id=r["query_id"],
        extractor="test",
    )
    g = verify_packet(p, store)
    assert g.passed, g.checks


def test_english_prescreen():
    hit = theses.ThesisHit("cnki", "Research on Preventive Maintenance of Lithography Scanners in a 12-inch Wafer Fab", "u")
    assert theses.prescreen(hit, False)[0]
    hit2 = theses.ThesisHit("cnki", "Research on Equipment Management of Company S", "u")
    assert not theses.prescreen(hit2, False)[0] and theses.prescreen(hit2, True)[0]
    assert not theses.prescreen(theses.ThesisHit("cnki", "Brand Strategy of a Dairy Company", "u"), True)[0]


# ------------------------------------------------------------------------- a visible challenge: pause, retry, unblock tier
def _captcha_page() -> str:
    return page("cnki_oversea_results.html").replace(
        'style="opacity: 0; position: absolute; transition: opacity 0.3s linear; top: -1e+06px;"', 'style="opacity: 1; position: absolute; top: 120px;"', 1
    )


class ChallengeSession(FakeSession):
    """Search pages: the first `n_captcha` loads show a visible challenge, then the routed fixture."""

    def __init__(self, n_captcha: int, *a, **kw):
        super().__init__(*a, **kw)
        self.n_captcha = n_captcha

    def goto(self, url, ready=""):
        if "defaultresult" in url and self.n_captcha > 0:
            self.n_captcha -= 1
            self.calls.append(("goto", url))
            return theses.Snapshot(url, url, 200, dom=_captcha_page())
        return super().goto(url, ready)


def _fallback(camp, results_html, budget=600, status=200):
    calls = []

    def lead(url):
        calls.append(("lead", url))
        return status, [("Content-Type", "text/html")], results_html, url

    fb = theses.UnblockFallback(camp, lead, lambda url: (_ for _ in ()).throw(AssertionError("no capture expected")), budget)
    return fb, calls


def test_visible_captcha_pause_then_retry_succeeds(tmp_path):
    camp = make_campaign(tmp_path)
    store = Store(tmp_path / "store")
    routes = {"光刻机 维护": ["cnki_results_zero.html"], "光刻机 维护 中芯国际": ["cnki_results_zero.html"]}
    sess = ChallengeSession(1, routes, {})
    pacer = no_sleep_pacer()
    fb, calls = _fallback(camp, "")
    rep = theses.run(camp, cnki.CnkiSite(), sess, store, pacer, tmp_path / "pages", log=lambda m: None, unblock=fb)
    assert not rep.halted and rep.queries == 2 and calls == [] and fb.used() == 0
    ev = theses.jl(camp / "theses_halts.jsonl")
    assert [e["kind"] for e in ev] == ["captcha-pause"] and ev[0]["halted"] is False
    assert pacer.clock() >= theses.CAPTCHA_PAUSE_S  # the 15-minute pause was taken
    assert not (camp / "STOPPED.md").exists()


def test_visible_captcha_persists_then_unblock_returns_results(tmp_path):
    camp = make_campaign(tmp_path)
    store = Store(tmp_path / "store")
    routes = {"光刻机 维护": ["cnki_results_zero.html"], "光刻机 维护 中芯国际": ["cnki_results_zero.html"]}
    sess = ChallengeSession(2, routes, {})
    fb, calls = _fallback(camp, page("cnki_results_zero.html"))
    rep = theses.run(camp, cnki.CnkiSite(), sess, store, no_sleep_pacer(), tmp_path / "pages", log=lambda m: None, unblock=fb)
    assert not rep.halted and rep.queries == 2 and len(calls) == 1 and fb.used() == 1
    assert [e["kind"] for e in theses.jl(camp / "theses_halts.jsonl")] == ["captcha-pause", "unblock-fallback"]
    q = theses.jl(camp / "theses_queries.jsonl")[0]
    assert any(f.endswith("_unblock.html.gz") for f in q["page_files"])


def test_visible_captcha_persists_and_unblock_has_no_results_halts(tmp_path):
    camp = make_campaign(tmp_path)
    store = Store(tmp_path / "store")
    sess = ChallengeSession(2, {"光刻机 维护": ["cnki_results_zero.html"]}, {})
    fb, calls = _fallback(camp, "<html><body><div id='app'></div></body></html>")  # a JS shell without the result data
    rep = theses.run(camp, cnki.CnkiSite(), sess, store, no_sleep_pacer(), tmp_path / "pages", log=lambda m: None, unblock=fb)
    assert rep.halted == "captcha" and rep.queries == 0 and fb.used() == 1
    assert "unblock tier did not return" in (camp / "STOPPED.md").read_text()
    # without a fallback the persisting challenge halts after the retry
    camp2 = make_campaign(tmp_path / "b")
    rep2 = theses.run(
        camp2,
        cnki.CnkiSite(),
        ChallengeSession(2, {"光刻机 维护": ["cnki_results_zero.html"]}, {}),
        store,
        no_sleep_pacer(),
        tmp_path / "pages2",
        log=lambda m: None,
    )
    assert rep2.halted == "captcha"


def test_unblock_campaign_budget_halts(tmp_path):
    camp = make_campaign(tmp_path)
    store = Store(tmp_path / "store")
    sess = ChallengeSession(2, {"光刻机 维护": ["cnki_results_zero.html"]}, {})
    fb, calls = _fallback(camp, page("cnki_results_zero.html"), budget=0)
    rep = theses.run(camp, cnki.CnkiSite(), sess, store, no_sleep_pacer(), tmp_path / "pages", log=lambda m: None, unblock=fb)
    assert rep.halted == "unblock-budget" and calls == []  # refused before anything was sent
    assert "unblock budget" in (camp / "STOPPED.md").read_text()


def test_refused_abstract_goes_through_unblock_capture(tmp_path):
    from pipeline.evkit.capture import Capture, capture_id_for, now, warc_bytes

    camp = make_campaign(tmp_path)
    store = Store(tmp_path / "store")
    site, sess = site_session(status={"cnki_detail.html": 403})
    captured = []

    def capture_fn(url):
        body = page("cnki_detail.html").encode()
        sha = hashlib.sha256(body).hexdigest()
        cap = Capture(
            capture_id=capture_id_for(url, sha),
            url=url,
            url_as_given=url,
            final_url=url,
            tier="unblock",
            tool="brightdata-web-unlocker",
            fetched_at=now(),
            http_status=200,
            content_type="text/html; charset=utf-8",
            payload_kind="served",
            payload_path="",
            payload_sha256=sha,
            payload_bytes=len(body),
            warc_path="",
            robots="allowed",
        )
        captured.append(url)
        return store.write(cap, body, warc_bytes(url, {}, 200, "OK", [("Content-Type", "text/html")], body))

    fb = theses.UnblockFallback(camp, lambda u: (_ for _ in ()).throw(AssertionError()), capture_fn, 600, store)
    rep = theses.run(camp, site, sess, store, no_sleep_pacer(), tmp_path / "pages", log=lambda m: None, unblock=fb)
    assert not rep.halted and len(captured) == 3 and fb.used() == 3  # AAA111, BBB222, DDD444 (403 on the browser tier)
    sc = theses.jl(camp / "theses_screen.jsonl")
    r = next(x for x in sc if "AAA111" in x["url"])
    assert store.load(r["capture_id"]).tier == "unblock" and r["screen"]["score"] == "A"
    res = [x for x in Ledger(camp / "ledger.jsonl").records() if x["type"] == "result" and x.get("disposition") == "captured"]
    assert any("unblock tier" in (x.get("note") or "") for x in res)


def test_watermark_token_varies():
    raw = 'Research o<span class="hrc">版权</span>n the 光刻<span class="hrc">知网</span>机 <span class="hrc">a much longer span text</span>'
    assert cnki.clean_html(raw) == 'Research on the 光刻机 <span class="hrc">a much longer span text</span>'
    assert cnki.clean_text("Research o版权n") == "Research on"


def test_robots_refused_in_session_is_read_plainly(tmp_path):
    """oversea.cnki.net (2026-10-27): the browser's robots.txt request was refused (4xx) and read as 'no robots.txt', while the
    file, read plainly, is 'Disallow: /' for every agent."""
    sess = FakeSession({}, {}, robots=(403, ""))
    url = "https://oversea.cnki.net/kcms2/article/abstract?v=x"
    with pytest.raises(theses.Halt) as e:
        theses.Robots(sess, no_sleep_pacer(), plain_get=lambda u: (200, "User-agent: *\nDisallow: /\n")).check(url)
    assert e.value.kind == "robots"
    with pytest.raises(theses.Halt):  # no plain reader: a refusal is unknown, not absent
        theses.Robots(FakeSession({}, {}, robots=(403, "")), no_sleep_pacer()).check(url)
    assert theses.Robots(FakeSession({}, {}, robots=(404, "")), no_sleep_pacer()).check(url) == "allowed (no robots.txt)"
    ok = theses.Robots(sess, no_sleep_pacer(), override="Quinn: reason", plain_get=lambda u: (200, "User-agent: *\nDisallow: /\n")).check(url)
    assert ok.startswith("disallowed (overridden")
