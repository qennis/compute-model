"""Corpus TR: the v2 customs pull (trade_data/scripts/{codes_v2,pull_v2,coverage_v2}.py, common.cached_get_v2).
No network: HTTP is replaced by a stub."""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "trade_data" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import codes_v2  # noqa: E402
import common  # noqa: E402
import coverage_v2  # noqa: E402
import pull_v2  # noqa: E402


@pytest.mark.parametrize(
    "cell, want",
    [
        ("848620", ["848620"]),
        ("8542 (854231, 854232, 854233, 854239)", ["854231", "854232", "854233", "854239"]),
        ("690390 (and 690310, 690320)", ["690390", "690310", "690320"]),
        ("284610, 284690", ["284610", "284690"]),
        ("850421-850434 (all transformer lines)", ["850421", "850422", "850423", "850431", "850432", "850433", "850434"]),
        ("6914 (691410, 691490)", ["691410", "691490"]),
    ],
)
def test_gacc_cells_parse_to_hs6_codes(cell, want):
    assert codes_v2.parse_gacc_codes(cell) == want


def test_every_gacc_row_and_every_hs_mapping_code_is_a_family():
    fams = codes_v2.families()
    for r in codes_v2.gacc_rows():
        assert any(f"gacc#{r['no']}" in f.origins for f in fams.values()), r["no"]
    prefixes = codes_v2.minimal_prefixes(fams)
    import re

    text = codes_v2.HS_MAPPING.read_text().split("## v2 pull")[0]  # the v1 codes; the v2 section names 8547.90 as excluded
    # dotted HS6 codes that are not the tail of a longer national code (8486.2039.40 -> skip "2039.40")
    dotted = {a + b for a, b in re.findall(r"(?<![\d.])(\d{4})\.(\d{2})\b", text)}
    missing = sorted(c for c in dotted if not c.startswith(tuple(prefixes)))
    assert not missing, missing


def test_minimal_prefixes_drop_codes_under_a_shorter_one():
    assert codes_v2.minimal_prefixes(["848620", "8486", "690310", "6903", "850440"]) == ["6903", "8486", "850440"]


def test_sides():
    imp, exp = codes_v2.side_prefixes("import"), codes_v2.side_prefixes("export")
    assert "8486" in imp and "820239" in imp and "680421" in imp
    assert {"811292", "280530", "284610", "850511", "850421", "854231"} <= set(exp)
    assert "848620" in exp  # GACC row 40: Chinese tool exports


def test_sanitize_url_drops_secrets():
    # built from pieces so the repository's secret scan does not see a key-shaped literal
    u = "https://api.census.gov/x?get=A,B&" + "key" + "=SECRET123&time=2024&" + "appId" + "=abc&" + "subscription-key" + "=zz"
    s = common.sanitize_url(u)
    assert "SECRET123" not in s and "appId" not in s and "abc" not in s and "zz" not in s
    assert "time=2024" in s


def test_cache_key_refuses_a_secret_param():
    with pytest.raises(AssertionError):
        common.cache_path_v2("census", {"time": "2024", "key": "x"})


class _Resp:
    def __init__(self, status, body, url):
        self.status_code, self.content, self.url = status, body, url
        self.text = body.decode()
        self.headers = {"content-type": "application/json"}


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "RAW_V2", tmp_path / "raw" / "trade_v2")
    monkeypatch.setattr(common, "MANIFEST_V2", tmp_path / "raw" / "manifests" / "trade_v2.csv")
    monkeypatch.setattr(common, "PROJECT", tmp_path)
    monkeypatch.setattr(common, "wait_for_load", lambda *a, **k: None)
    monkeypatch.setattr(common, "_throttle", lambda *a, **k: None)
    return tmp_path


def test_cached_get_v2_stores_gzip_and_a_manifest_row_without_the_key(sandbox, monkeypatch):
    calls = []

    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append(params)
        return _Resp(200, b'[["a"],["1"]]', url + "?time=2024&" + "key" + "=SECRETKEY")

    monkeypatch.setattr(common.requests, "get", fake_get)
    txt = common.cached_get_v2(
        "census",
        "https://api.example/x",
        {"time": "2024", "key": "SECRETKEY"},
        cache_params={"time": "2024"},
        meta={"reporter": "USA", "flow": "X"},
        secrets=("SECRETKEY",),
    )
    assert txt == '[["a"],["1"]]'
    # second call is served from the cache
    assert (
        common.cached_get_v2("census", "https://api.example/x", {"time": "2024", "key": "SECRETKEY"}, cache_params={"time": "2024"}) == txt and len(calls) == 1
    )
    files = list((sandbox / "raw" / "trade_v2" / "census").glob("*.json.gz"))
    assert len(files) == 1 and gzip.decompress(files[0].read_bytes()) == b'[["a"],["1"]]'
    man = (sandbox / "raw" / "manifests" / "trade_v2.csv").read_text()
    assert "SECRETKEY" not in man and "census" in man and "USA" in man
    row = pd.read_csv(sandbox / "raw" / "manifests" / "trade_v2.csv").iloc[0]
    assert row.http_status == 200 and row.body_size == len(b'[["a"],["1"]]')


def test_cached_get_v2_refuses_a_response_that_echoes_the_key(sandbox, monkeypatch):
    monkeypatch.setattr(common.requests, "get", lambda url, **k: _Resp(200, b'{"echo": "SECRETKEY"}', url))
    with pytest.raises(RuntimeError, match="echoes a secret"):
        common.cached_get_v2("estat", "https://api.example/y", {"appId": "SECRETKEY"}, cache_params={"q": 1}, secrets=("SECRETKEY",))
    assert not list((sandbox / "raw" / "trade_v2" / "estat").glob("*.gz"))


def test_cached_get_v2_stops_on_quota(sandbox, monkeypatch):
    monkeypatch.setattr(common.time, "sleep", lambda s: None)
    monkeypatch.setattr(common.requests, "get", lambda url, **k: _Resp(429, b'{"statusCode": 429, "message": "Out of call volume quota"}', url))
    with pytest.raises(common.QuotaExhausted):
        common.cached_get_v2("comtrade_tl", "https://api.example/z", {}, cache_params={"q": 2})


def test_v1_cells_cover_longer_codes_and_specific_partners():
    cells = {("M", 156, "M", None, "201901", "8486"), ("M", 410, "X", 156, "201901", "8486")}
    assert pull_v2.covered(cells, "M", 156, "M", None, "201901", "848620")
    assert not pull_v2.covered(cells, "M", 156, "M", None, "201902", "848620")
    assert pull_v2.covered(cells, "M", 410, "X", 156, "201901", "848690")
    assert not pull_v2.covered(cells, "M", 410, "X", 344, "201901", "848690")  # HK not in v1


def test_plan_block_skips_v1_cells():
    cells = {("M", 410, "X", 156, p, "8486") for p in ("201901", "201902")}
    jobs = pull_v2._plan_block(cells, "M", 410, "X", [156, 344], ["8486", "820239"], ["201901", "201902"], "t", 12, 40)
    got = {(j.codes, j.partner) for j in jobs}
    assert got == {(("820239",), "156"), (("820239", "8486"), "344")}  # 8486 to CN is in v1


def test_split_halves_periods_then_codes():
    j = pull_v2.Job("M", ("201901", "201902", "201903", "201904"), 156, ("8486", "8542"), "X", None, "t")
    a, b = pull_v2.split(j)
    assert a.periods == ("201901", "201902") and b.periods == ("201903", "201904") and a.codes == j.codes
    one = pull_v2.Job("M", ("201901",), 156, ("8486", "8542", "8471"), "X", None, "t")
    a, b = pull_v2.split(one)
    assert a.codes == ("8486",) and b.codes == ("8542", "8471")
    assert pull_v2.split(pull_v2.Job("M", ("201901",), 156, ("8486",), "X", None, "t")) == []


def test_tidy_folds_flows_and_relabels_taiwan():
    d = pd.DataFrame(
        [
            dict(
                reporterISO="CHN",
                reporterCode=156,
                partnerCode=490,
                partnerISO="S19",
                flowCode="M",
                cmdCode="84862039",
                period=202401,
                freqCode="M",
                qtyUnitAbbr="u",
                qty=2,
                netWgt=1e4,
                primaryValue=1e8,
                raw_layer="v2",
            ),
            dict(
                reporterISO="USA",
                reporterCode=842,
                partnerCode=156,
                partnerISO="CHN",
                flowCode="DX",
                cmdCode="8486200000",
                period=202401,
                freqCode="M",
                qtyUnitAbbr="u",
                qty=3,
                netWgt=None,
                primaryValue=5e7,
                raw_layer="v2",
            ),
        ]
    )
    t = pull_v2.tidy(d)
    assert set(t.partner) == {"TWN", "CHN"} and set(t.flow) == {"M", "X"}
    assert t.loc[t.partner.eq("TWN"), "family"].item() == "848620"


def test_coverage_reason_for_china_after_2024_and_unpublished_months():
    r = {"source": "comtrade_tariffline", "reporter": "CHN", "period_block": "2025"}
    assert "ends 2024-12" in coverage_v2.reason(r, "202412", {})
    r = {"source": "comtrade_tariffline", "reporter": "KOR", "period_block": "2026"}
    assert coverage_v2.reason(r, "202512", {}).startswith("not yet published")
    r = {"source": "us_census", "reporter": "USA", "period_block": "2021"}
    assert coverage_v2.reason(r, "202608", {}).startswith("no trade recorded")


def test_manifest_is_committed_without_keys():
    f = common.PROJECT / "raw" / "manifests" / "trade_v2.csv"
    if not f.exists():
        pytest.skip("no v2 manifest yet")
    text = f.read_text()
    import re

    assert not re.search(r"(api[_-]?key|subscription-key|appId|[?&]key)=\w", text, flags=re.I)
    json.loads(json.dumps(text[:10]))
