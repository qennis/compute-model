"""D-RS-TX-01b item 3 (Fable TX-F03): the window each audio re-check actually transcribed.

Local cuts (kept or re-downloaded audio, cut with ffmpeg -ss/-to) start where requested. yt-dlp --download-sections (YouTube) and
the Debat Direct HLS segments start at a keyframe / segment boundary before the requested time, so for those the transcribed window
is estimated by aligning the re-transcription's first and last 6 words with the committed srt (best fuzzy match of a cue run).
Rewrites validation/restructure/tx1206/AUDIO_CHECKS.csv with requested_window (the old recheck_window), recheck_window (the
transcribed window) and window_basis. Run: python evidence/provenance/restructure/TX1206/align_windows.py
"""
import csv
import difflib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CHECKS = ROOT / "validation/restructure/tx1206/AUDIO_CHECKS.csv"
TR = ROOT / "evidence/provenance/transcripts"


def hms(s: float) -> str:
    s = int(round(s))
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def sec(t: str) -> float:
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def words(s: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", s.lower())


def cues(rec: str):
    out = []
    for b in (TR / f"{rec}.whisper.srt").read_text().strip().split("\n\n"):
        ln = b.splitlines()
        if len(ln) >= 3 and "-->" in ln[1]:
            a, z = ln[1].split(" --> ")
            out.append((sec(a), sec(z), words(" ".join(ln[2:]))))
    return out


def locate(cs, target: list[str], lo: float, hi: float, first: bool):
    """Where `target` (a few words) lies in the cues between lo and hi: (match ratio, (start, end) of the cue that holds the first
    matched word when first=True, the last matched word otherwise). Each cue is joined with its neighbour so a run may cross a cue
    boundary; the cue returned is the one actually holding that word (D-RS-TX-01d item 5: before, the joined pair's first cue)."""
    best = (0.0, None)
    n = len(target)
    for i, (a, z, w) in enumerate(cs):
        if z < lo or a > hi:
            continue
        if first:
            nb = cs[i + 1] if i + 1 < len(cs) else None
            ww = w + (nb[2] if nb else [])
        else:
            nb = cs[i - 1] if i else None
            ww = (nb[2] if nb else []) + w
        for j in range(max(1, len(ww) - n + 1)):
            r = difflib.SequenceMatcher(None, ww[j:j + n], target).ratio()
            if first:
                cue = (a, z) if j < len(w) or nb is None else (nb[0], nb[1])
            else:
                k = min(j + n, len(ww)) - 1                                   # index of the last matched word in ww
                cue = (a, z) if nb is None or k >= len(nb[2]) else (nb[0], nb[1])
            if r > best[0] or (not first and r == best[0] and r > 0):   # first words: earliest best; last words: latest best
                best = (r, cue)
    return best


def main() -> None:
    rows = list(csv.DictReader(CHECKS.open()))
    cache = {}
    for r in rows:
        req = r.get("requested_window") or r["recheck_window"]
        r["requested_window"] = req
        if not (r["method"].startswith("window re-fetched")):
            r["recheck_window"], r["window_basis"] = req, "cut as requested (ffmpeg -ss/-to on the whole file)"
            continue
        cs = cache.setdefault(r["recording"], cues(r["recording"]))
        a, z = (sec(x) for x in req.split("-"))
        w = words(r["retranscription"])
        r1, p1 = locate(cs, w[:6], a - 40, z + 5, True)
        r2, p2 = locate(cs, w[-6:], max(p1[0], a - 5) if p1 else a - 5, z + 40, False)
        if r1 < 0.6 or r2 < 0.6:
            r["recheck_window"], r["window_basis"] = req, f"requested window (alignment inconclusive: {r1:.2f}/{r2:.2f})"
            continue
        r["recheck_window"] = f"{hms(p1[0])}-{hms(p2[1])}"
        r["window_basis"] = (f"section start before the request (keyframe/segment); transcribed window estimated from the committed srt: "
                             f"first 6 words in the cue at {hms(p1[0])} (match {r1:.2f}), last 6 in the cue ending {hms(p2[1])} (match {r2:.2f})")
    cols = ["evidence_id", "recording", "quote_window", "requested_window", "recheck_window", "window_basis", "model", "method",
            "tokens_matched_share", "differences", "retranscription"]
    with CHECKS.open("w", newline="") as f:
        wr = csv.DictWriter(f, cols, extrasaction="ignore")
        wr.writeheader()
        wr.writerows(rows)
    for r in rows:
        if r["requested_window"] != r["recheck_window"]:
            print(r["evidence_id"], r["model"], r["requested_window"], "->", r["recheck_window"])


if __name__ == "__main__":
    main()
