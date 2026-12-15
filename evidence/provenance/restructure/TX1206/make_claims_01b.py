"""D-RS-TX-01b: superseding rows for lane TX1206's own rows (Fable's check, CHECK_TX1206_FABLE.csv).

Reads the lane's claims files (claims_tx1206.csv, claims_tx1206_asml.csv) and writes claims_tx1206_01b.csv (transcript rows) and
claims_tx1206_01b_asml.csv (capture rows): same quote, locator, grade and audio check, with
- TX-LP-01..06 -> -p1: notes without any internal-interview text, figure, structure or naming; XLG ids cited as pointers only;
- TX-MK-01 -> -a1: the operative clause cited from the ANS text (TEXT_DIFF-003.1-q1, Q5-R2-042 as depends_on), the transcribed
  re-check window corrected (AUDIO_CHECKS.csv);
- TX-MK-03 -> -a1: attribution 'attributed from context'; re-check window corrected;
- TX-AS-01 -> -d1: depends_on W2-058 (one statement in two documents); TX-AS-02 -> -u1: value in EUR m with a unit.
Run: python evidence/provenance/restructure/TX1206/make_claims_01b.py
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
WHY = "D-RS-TX-01b item {n}. "
LP_SPEAKER = {"TX-LP-01": "Speaker: Lithos Graphein, confirmed by context: two-person podcast; the host's question addresses his own article "
                          "(00:44:02-00:44:19) and this is the answer.",
              "TX-LP-05": "Speaker: Lithos Graphein, confirmed by context: his own extended explanation of the service ban (00:35:04-00:37:29)."}
LP_CLASS = ("Class: named-on-record testimony under his public pseudonym (register: oem, n, key lithos-graphein). C: one practitioner, "
            "identity behind the pseudonym unverified. Public podcast.")
LP_NOTES = {
    "TX-LP-01": f"{LP_CLASS} Fade context (D-RS-TX-01 item 7); see XLG-001-q1. Continues: 'I'm sure every fab in China, just knowing "
                "what's coming next, has their own staff doing this preventive maintenance' (00:45:28-00:45:42).",
    "TX-LP-02": "Class and grade as TX-LP-01-p1. Fade context; see XLG-001-q1. 'since April' is his belief ('I believe'), not an "
                "observation; no quantity of quarters held.",
    "TX-LP-03": "Class and grade as TX-LP-01-p1. Continues: 'It's really a rare event that one of these tools goes down hard and you "
                "would need to bring ASML in.' (00:46:48-00:46:51). Fade context; see XLG-002-q1. No number of hard-down events is given here.",
    "TX-LP-04": "Class and grade as TX-LP-01-p1. Fade context; see XLG-001-q1 and XLG-007-q1. Here no runout of spares is named and the "
                "reverse engineering is expected to keep pace ('may not even cripple it over time').",
    "TX-LP-05": "Class and grade as TX-LP-01-p1. The order of reverse engineering; see XLG-007-q1. Continues: 'but they will then go on "
                "to ... a particular lens manipulator inside the latest tool' (00:36:45-00:37:04).",
    "TX-LP-06": "Class and grade as TX-LP-01-p1. Not an independent count: he endorses 'reports and estimates out there'. Widen-only "
                "context for litho.N_W0-type rows; maps to no row.",
}
WINDOW = {  # requested section -> transcribed window (align_windows.py; AUDIO_CHECKS.csv)
    "TX-MK-01": ("04:23:50-04:24:30", "04:23:28-04:24:24"),
    "TX-MK-03": ("04:38:28-04:38:58", "04:38:16-04:38:55"),
}


def read(name: str) -> list[dict]:
    return list(csv.DictReader((HERE / name).open()))


def tail(notes: str) -> str:
    return notes[notes.index("Machine transcript: lossy"):]


def fix_window(r: dict, old: str) -> None:
    req, got = WINDOW[old]
    r["verifier_notes"] = r["verifier_notes"].replace(
        f"over {req}", f"over {got} (section requested {req}; it starts at an earlier keyframe, so the transcribed window is aligned to "
                       f"the committed srt, AUDIO_CHECKS.csv window_basis)")
    assert got in r["verifier_notes"], old


def main() -> None:
    out, out_asml = [], []
    for r in read("claims_tx1206.csv"):
        old = r["claim_id"]
        if old in LP_NOTES:
            r["claim_id"], r["supersedes"] = old + "-p1", old
            spk = LP_SPEAKER.get(old) or ("Speaker: Lithos Graphein, confirmed by context: as TX-LP-05-p1." if old == "TX-LP-06" else
                                          "Speaker: Lithos Graphein, confirmed by context: as TX-LP-01-p1, same answer.")
            r["verifier_notes"] = r["verifier_notes"][:r["verifier_notes"].index("Speaker:")] + spk
            t = tail(r["notes"])
            t = t[:t.index("Speaker:")] + spk + " No parameter change (D-RS-TX-01 item 8)."
            r["notes"] = WHY.format(old=old, n=1) + "Notes rewritten so that the row carries no internal-source content. " + LP_NOTES[old] + " " + t
            out.append(r)
        elif old == "TX-MK-01":
            r["claim_id"], r["supersedes"] = old + "-a1", old
            r["item"] = ("member's description at markup: under the ANS, allied companies need a BIS licence to continue servicing "
                         "(the bill's operative clause is cited from the ANS text, depends_on)")
            r["depends_on"] = "TEXT_DIFF-003.1-q1;Q5-R2-042"
            fix_window(r, old)
            r["notes"] = (WHY.format(old=old, n="3 and 4") + "The operative clause is garbled in the machine transcript; it is cited from the "
                          "bill texts: the ANS, sec. 3(f)(3)(B): 'require a license for all servicing of any applicable item located in any "
                          "key semiconductor manufacturing facility' with no stated licensing policy (TEXT_DIFF-003.1-q1, A); the introduced "
                          "text added 'and implement a policy of denial for such servicing' (Q5-R2-042, A). 'Scaled back' is the reading of "
                          "the two texts (licence kept, policy of denial dropped), an inference, not the transcript's words. " + r["notes"])
            out.append(r)
        elif old == "TX-MK-03":
            r["claim_id"], r["supersedes"] = old + "-a1", old
            fix_window(r, old)
            spk_old = "Speaker: the chair (Chairman Brian Mast), confirmed by role: the presiding officer's motion."
            spk = ("Speaker: the presiding officer, attributed from context (named Chairman Brian Mast in the transcript manifest, "
                   "not in this segment); main decides whether the attribution stands.")
            assert spk_old in r["verifier_notes"] and spk_old in r["notes"]
            r["verifier_notes"] = r["verifier_notes"].replace(spk_old, spk)
            r["notes"] = WHY.format(old=old, n="3 and 6") + r["notes"].replace(spk_old, spk)
            out.append(r)
    for r in read("claims_tx1206_asml.csv"):
        old = r["claim_id"]
        if old == "TX-AS-01":
            r["claim_id"], r["supersedes"], r["depends_on"] = old + "-d1", old, "W2-058"
            r["notes"] = (WHY.format(old=old, n=5) + "Duplicate of W2-058 (depends_on): one statement in two documents; cite W2-058, never "
                          "count both. " + r["notes"])
            out_asml.append(r)
        elif old == "TX-AS-02":
            r["claim_id"], r["supersedes"] = old + "-u1", old
            r["value"], r["unit"] = "3300", "EUR m"
            r["notes"] = WHY.format(old=old, n=5) + "Value in EUR m (3.3 bn = 3300), unit set. " + r["notes"].replace(
                "Unit: billion euros (all regions; no China split given).", "All regions; no China split given.")
            out_asml.append(r)
    for name, rows in (("claims_tx1206_01b.csv", out), ("claims_tx1206_01b_asml.csv", out_asml)):
        with (HERE / name).open("w", newline="") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(name, [r["claim_id"] for r in rows])


if __name__ == "__main__":
    main()
