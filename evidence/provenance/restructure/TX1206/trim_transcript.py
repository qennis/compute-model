"""D-RS-TX-01b item 2 / D-RS-TX-01c: the subcomponents-hearing trim, cue by cue, from the original files.

Removes the 'Thank you.' cues whose own span is silence (mean level below -60 dB by ffmpeg volumedetect on the kept audio, whose
sha256 must equal the manifest's), keeps every other cue (00:04:25, -44.5 dB, is the chair's real 'Thank you.'), renumbers the srt,
drops the same lines from the txt, and rewrites validation/restructure/tx1206/TRANSCRIPT_TRIM.csv (per-cue dB) and the committed
hashes in TRANSCRIPTS.csv. Also lists, as 'flagged, not trimmed', the long short-text cues of the other transcripts.
Run: python evidence/provenance/restructure/TX1206/trim_transcript.py
"""
import csv
import glob
import hashlib
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = Path("/Volumes/Data/q_transcripts_2026-12-06")
SLUG = "hfac_sca_sme_subcomponents_2025-11-21"
AUDIO = SRC / "_audio_kept" / f"{SLUG}__audio.webm"
AUDIO_SHA = "54ff73639b470eaa2cb29baca41d7ce9a187ad34a781aa771a038f7dcf7a735a"
OUT = ROOT / "evidence/provenance/transcripts" / f"2025-11-21_{SLUG}.whisper.srt"
OUT_TXT = OUT.with_name(OUT.name.replace(".srt", ".txt"))
VAL = ROOT / "validation/restructure/tx1206"
SILENT_DB = -60.0
SPEECH_REF = "-33.5 dB in speech at 00:28:00-00:28:20"


def sec(t: str) -> float:
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def mean_db(a: float, z: float) -> float:
    r = subprocess.run(["ffmpeg", "-nostdin", "-ss", f"{a}", "-to", f"{z}", "-i", str(AUDIO), "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    return float(re.search(r"mean_volume: (-?[\d.]+) dB", r.stderr).group(1))


def blocks(p: Path):
    for b in p.read_text().strip().split("\n\n"):
        ln = b.splitlines()
        if len(ln) < 2 or " --> " not in ln[1]:
            continue
        a, z = ln[1].split(" --> ")
        yield int(ln[0]), a, z, "\n".join(ln[2:])


def main() -> None:
    assert hashlib.sha256(AUDIO.read_bytes()).hexdigest() == AUDIO_SHA
    srt0, txt0 = SRC / SLUG / f"{SLUG}.srt", SRC / SLUG / f"{SLUG}.txt"
    keep, log, cut_starts = [], [], set()
    for n, a, z, text in blocks(srt0):
        if text.strip() == "Thank you.":
            db = mean_db(sec(a), sec(z))
            cut = db < SILENT_DB
            log.append(dict(file="srt", cue=n, start=a, end=z, text=text, mean_db=f"{db:.1f}", action="trimmed" if cut else "kept",
                            reason=(f"hallucinated on silence: own span {db:.1f} dB vs {SPEECH_REF} (threshold {SILENT_DB:.0f} dB)" if cut else
                                    f"real speech: own span {db:.1f} dB (above {SILENT_DB:.0f} dB)")))
            if cut:
                cut_starts.add(a.split(",")[0])
                continue
        keep.append((a, z, text))
    OUT.write_text("\n\n".join(f"{i}\n{a} --> {z}\n{t}" for i, (a, z, t) in enumerate(keep, 1)) + "\n")
    lines = txt0.read_text().splitlines(keepends=True)
    out = []
    for ln in lines:
        m = re.match(r"\[(\d\d:\d\d:\d\d)\] (.*)$", ln.rstrip("\n"))
        if m and m.group(2).strip() == "Thank you." and m.group(1) in cut_starts:
            log.append(dict(file="txt", cue="", start=m.group(1), end="", text=m.group(2), mean_db="", action="trimmed",
                            reason="the srt cue of the same start was trimmed"))
            continue
        out.append(ln)
    OUT_TXT.write_text("".join(out))
    assert sum(x["action"] == "trimmed" for x in log if x["file"] == "srt") == sum(x["file"] == "txt" for x in log)
    for f in sorted(glob.glob(str(SRC / "*" / "*.srt"))):
        if SLUG in f:
            continue
        for n, a, z, text in blocks(Path(f)):
            if sec(z) - sec(a) >= 20 and len(text.split()) <= 4:
                log.append(dict(file=Path(f).name, cue=n, start=a, end=z, text=text, mean_db="", action="flagged, not trimmed",
                                reason="long cue with short text (a typical whisper hallucination); in no evidence row's window (D-RS-TX-01c)"))
    with (VAL / "TRANSCRIPT_TRIM.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, ["file", "cue", "start", "end", "text", "mean_db", "action", "reason"])
        w.writeheader()
        w.writerows(log)
    rows = list(csv.DictReader((VAL / "TRANSCRIPTS.csv").open()))
    for r in rows:
        if r["slug"] == SLUG:
            r["committed_srt_sha256"] = hashlib.sha256(OUT.read_bytes()).hexdigest()
            r["committed_txt_sha256"] = hashlib.sha256(OUT_TXT.read_bytes()).hexdigest()
            n = sum(x["action"] == "trimmed" and x["file"] == "srt" for x in log)
            r["trimmed"] = f"{n} silent 'Thank you.' cues trimmed by level, cue 00:04:25 kept (D-RS-TX-01b/c; TRANSCRIPT_TRIM.csv)"
    with (VAL / "TRANSCRIPTS.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for x in log:
        if x["file"] == "srt":
            print(x["start"], x["mean_db"], x["action"])


if __name__ == "__main__":
    main()
