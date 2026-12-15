"""The Information key (D-RS-TI-01b 1, TI-R1-01): The Information is ONE source key across its four article source ids,
so elicitation's (b) independence counts rows from any of them as one unit."""

from pipeline.derivations import elicitation as E

TI = ("S-bd05ae8977", "S-c87cb9b562", "S-b6cab54de4", "S-914c80bdb0")


def test_the_information_ids_share_one_source_key():
    reg = E.read_testimony()
    assert all(s in reg for s in TI)
    assert {reg[s]["source_key"] for s in TI} == {"the-information"}
    assert not any(reg[s]["testimony"] for s in TI)


def test_rows_from_the_four_articles_are_one_unit():
    reg = E.read_testimony()
    basis = {f"X{i}": {"basis": "records", "speaker_key": "", "incentive_class": "", "interested_party": "n"} for i in range(4)}
    src = [E.b_source(f"X{i}", "C", 0.5, 0.6, 0.7, s, "news", "a title", [], reg, basis) for i, s in enumerate(TI)]
    assert all("src:key the-information" in s.keys for s in src)
    assert len(set(E.b_units(src).values())) == 1
    other = E.Source("Y", "C", 0.5, 0.6, 0.7, "S-someone-else", news="records")
    assert len(set(E.b_units(src + [other]).values())) == 2  # another publisher stays its own unit


# D-RS-TI-03 (TI-R2-02, FB-EV-06): relays whose rows carry TI's claim are folded into the key
RELAYS = (
    "S-d3e89dd8e5",
    "S-d8beabb53e",
    "S-9127c85ac6",
    "S-41c473db90",
    "S-0b188b5e48",
    "S-b99fd322bf",
    "S-e401969f3f",
    "S-8f2b6d39be",
    "S-e8909ed3c5",
    "S-4e09014cd9",
    "S-3400c98677",
    "S-1f0f5aefc8",
    "S-9b6877431a",
    "S-b103dda2c6",
    "S-4ecbda7125",
    "S-3d2217cdca",
    "S-682798e55e",
    "S-9ae2a35a18",
)
UNREGISTERED_FOLDS = ("S-faa596059a", "T-03a9c42a5a", "T-8a467f4c63", "S-822ecb0a6f")  # S-822ecb0a6f: FB-EV-06
REUTERS_PAIR = ("S-5e60c51774", "S-62b2501133")  # one Reuters key, not TI; unregistered (unlisted, refused for (b))
NON_RELAY = "S-a4452adecb"  # Reuters' own reporting (RCC-007..014): a separate unit


def _relay_table():
    import pandas as pd
    from pathlib import Path

    return pd.read_csv(Path(__file__).resolve().parents[1] / "validation" / "restructure" / "evfix223e" / "TI_RELAYS.csv", dtype=str, keep_default_na=False)


def test_the_registered_relays_are_the_folded_ids_of_the_relay_table():
    reg = E.read_testimony()
    t = _relay_table()
    assert set(t.source_id[(t.source_call == "fold") & (t.registered == "y")]) == set(RELAYS)
    assert set(t.source_id[(t.source_call == "fold") & (t.registered == "n")]) == set(UNREGISTERED_FOLDS)
    assert {reg[s]["source_key"] for s in RELAYS} == {"the-information"} and not any(reg[s]["testimony"] for s in RELAYS)
    assert set(t.source_id[t.source_call == "separate: one Reuters key"]) == set(REUTERS_PAIR)
    assert "T-ebeb81484e" in set(t.source_id[t.source_call == "separate"])  # our own judgement row stays out
    assert set(t.evidence_id[(t.source_id == "S-822ecb0a6f") & (t.row_call == "fold")]) == {"P2A-016", "P2A-016-q1"}  # TI's claim
    assert NON_RELAY not in reg and not any(s in reg for s in UNREGISTERED_FOLDS + REUTERS_PAIR + ("T-ebeb81484e",))


def test_relays_and_articles_are_one_unit_and_a_non_relay_is_not():
    import pandas as pd
    from pathlib import Path

    reg = E.read_testimony()
    ev = (
        pd.read_csv(Path(__file__).resolve().parents[1] / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
        .drop_duplicates("source_id")
        .set_index("source_id")
    )
    basis = {f"R{i}": {"basis": "records", "speaker_key": "", "incentive_class": "", "interested_party": "n"} for i in range(40)}

    def src(i, s):
        return E.b_source(f"R{i}", "C", 0.5, 0.6, 0.7, s, ev.loc[s, "source_type"], ev.loc[s, "source_title"], [], reg, basis)

    srcs = [src(i, s) for i, s in enumerate(TI + RELAYS)]
    assert all("src:key the-information" in s.keys for s in srcs)
    assert len(set(E.b_units(srcs).values())) == 1  # 4 articles + 18 relays: one unit
    other = src(30, NON_RELAY)
    assert "src:key the-information" not in other.keys
    assert len(set(E.b_units(srcs + [other]).values())) == 2  # Reuters' own reporting stays its own unit
    # the folds left unregistered are refused for (b) as unlisted, so they can never be a second unit beside TI
    for j, s in enumerate(UNREGISTERED_FOLDS + REUTERS_PAIR):
        u = src(31 + j, s)
        assert u.unlisted and E.LABEL_UNLISTED in "; ".join(E.b_problems(srcs[:1] + [u]))
