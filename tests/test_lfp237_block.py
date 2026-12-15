"""D-RS-A2-07c: the LFP cathode block rests on China's CN8 28429040 record (evidence LFP237-001..008), S2's anode part
is unchanged, TW is unchanged (stop rule), and the captures behind the evidence are intact."""

import csv
import hashlib
from pathlib import Path

import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
STATES = ROOT / "econ/west_econ/states_v2"
CAP = ROOT / "sourcing/captures_2026-12-09"
FACTOR = 1.65  # QS-MIR-012
EV = {"US": ("LFP237-001", "LFP237-005"), "JP": ("LFP237-002", "LFP237-006"), "KR": ("LFP237-003", "LFP237-007")}
ANODE = {"US": (225.7, 1350), "JP": (2240.78, 4471), "KR": (1594.88, 2898.3)}  # D-RS-A2-07a item 7
S2_OLD_U0 = {"US": (5000, 15000), "JP": (5000, 9000), "KR": (3500, 6000)}
TW = {"S4_policed": ([22.1, 309], [309, 379]), "S2_policed": ([130, 745], [800, 1500]), "S2_tolerated": ([130, 745], [800, 1500])}


@pytest.fixture(scope="module")
def ev():
    e = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, low_memory=False)
    e = e[e.iloc[:, 0].str.startswith("LFP237-", na=False)].set_index(e.columns[0])
    return e


def rate(ev, cid):
    return float(ev.loc[cid, "value"]) / 12


def block(state, c):
    st = yaml.safe_load((STATES / f"{state}.yaml").read_text())
    k = next(k for k in st["countries"][c] if k.startswith("ann58_"))
    return st["countries"][c][k]


def test_evidence_rows(ev):
    assert len(ev) == 8
    vals = {cid: rate(ev, cid) * 12 for cid in ev.index}
    assert vals["LFP237-001"] == pytest.approx(45.167) and vals["LFP237-005"] == pytest.approx(3681.16)
    assert vals["LFP237-008"] == pytest.approx(32369.787)


@pytest.mark.parametrize("c", ["US", "JP", "KR"])
def test_s4_block_from_record(ev, c):
    b = block("S4_policed", c)
    lo, mo = rate(ev, EV[c][0]), rate(ev, EV[c][1])
    o = b["buyer_classes"]["other_civilian"]["O"]
    assert o == {"dist": "pert", "min": round(lo, 1), "mode": round(mo, 1), "max": round(mo * FACTOR, 1)}
    assert b["baseline_use"] == [round(mo, 1), round(mo * FACTOR, 1)]
    text = (STATES / "S4_policed.yaml").read_text()
    assert f"[{EV[c][0]}, A]" in text and f"[{EV[c][1]}, A]" in text


@pytest.mark.parametrize("state", ["S2_policed", "S2_tolerated"])
@pytest.mark.parametrize("c", ["US", "JP", "KR"])
def test_s2_anode_part_unchanged(ev, state, c):
    b = block(state, c)
    lo, mo = rate(ev, EV[c][0]), rate(ev, EV[c][1])
    o = b["buyer_classes"]["other_civilian"]["O"]
    assert o[0] - round(lo, 1) == pytest.approx(ANODE[c][0], abs=0.051)
    assert o[1] - round(mo * FACTOR, 1) == pytest.approx(ANODE[c][1], abs=0.051)
    u = b["baseline_use"]
    assert u[0] - round(mo, 1) == pytest.approx(S2_OLD_U0[c][0], abs=0.051)
    assert u[1] - round(mo * FACTOR, 1) == pytest.approx(S2_OLD_U0[c][1], abs=0.051)


@pytest.mark.parametrize("state", list(TW))
def test_tw_unchanged(state):
    b = block(state, "TW")
    assert b["buyer_classes"]["other_civilian"]["O"] == TW[state][0]
    assert b["baseline_use"] == TW[state][1]


def test_captures_intact():
    man = list(csv.DictReader((CAP / "manifest.csv").open()))
    assert man
    for r in man:
        assert hashlib.sha256((CAP / r["file"]).read_bytes()).hexdigest() == r["sha256"], r["file"]
