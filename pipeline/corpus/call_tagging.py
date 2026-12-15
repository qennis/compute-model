"""Section and speaker tagging for machine transcripts of earnings calls.

Copied from the OpticalTransceivers project (src/optics/transcribe.py: QA_BOUNDARY_RE, CLOSING_RE,
SPEAKER_RE, AFFIL_*_RE, clean_affiliation, _joined, _segment_at, find_qa_boundary, tag_segments, speaker_announcements)
unchanged, so this repo does not import from that project at runtime. The comments are the original author's, shortened,
and refer to the calls that project was built on.
"""

from __future__ import annotations

import re

QA_BOUNDARY_RE = re.compile(
    r"(?:we\s+will\s+now\s+(?:be\s+)?(?:begin|open|conduct)\w*|"
    r"now\s+(?:begin|open|conduct)(?:ing|ning)?|"
    r"(?:let[''`]?s|we[''`]?ll)\s+(?:now\s+)?(?:begin|open|take))\b[^.]{0,80}?"
    r"(?:question[\s-]and[\s-]answer|question[\s-]&[\s-]answer|\bq\s*&\s*a\b|"
    r"questions?\b)"
    r"|(?:the\s+floor\s+is\s+now\s+open\s+for\s+questions)"
    r"|(?:we\s+are\s+now\s+ready\s+(?:to\s+(?:begin|take)|for)\s+[^.]{0,40}questions?)"
    r"|(?:\bopen\s+(?:up\s+)?the\s+(?:call|line|floor)\s+(?:up\s+)?(?:for|to)\s+"
    r"(?:questions?|\bq\s*&\s*a\b|analyst))"
    # Corning hands off from management, not the operator: "Thank you, Ed.
    # Operator, we're ready for the first question." and "I will turn things back
    # over to Chris for Q&A."
    r"|(?:we(?:[''`]re|\s+are)\s+ready\s+for\s+(?:the\s+|our\s+)?first\s+question)"
    r"|(?:turn\s+(?:it|things|the\s+call)\s+(?:back\s+)?over\s+to\s+[^.]{0,40}?"
    r"for\s+(?:\bq\s*&\s*a\b|questions?))"
    # "All right, operator, we'll now turn it over to questions." -- handed
    # straight to the questions themselves, with no addressee in between.
    r"|(?:turn\s+(?:it|things|the\s+call)\s+(?:back\s+)?over\s+to\s+"
    r"(?:\bq\s*&\s*a\b|questions?))",
    re.IGNORECASE,
)

#: A call CLOSES its Q&A with wording that reads like an opening. "We'll take one
#: last question" matched the `we'll ... take ... question` branch and put Corning
#: 2025Q4's boundary at 62 minutes of a 63-minute call, leaving 20 Q&A segments.
#: The tell is the same as DEFERRED_RE's, mirrored: a handoff that is explicitly the
#: last of something is the end of the session, not the start.
CLOSING_RE = re.compile(
    r"\b(?:one\s+)?(?:last|final)\s+question\b|\bone\s+more\s+question\b",
    re.IGNORECASE,
)

#: Mishearings seen in real output, mapped to the term almost certainly said. A FLAGGING table, not a
#: substitution table: nothing here rewrites a transcript. Each hit is recorded with its timestamp for a human
#: to check against the audio, and the transcript keeps what the model emitted; correcting silently would make
#: the text look more authoritative while moving it further from the audio.
#:
#: `gallium oxide` is deliberately absent: AXT does discuss gallium oxide, so listing it would flag a real
#: product line. Entries come from searching the corpus (n-grams within edit distance of a lexicon of the
#: domain terms and the panel's company names), each read in context before it is added; guessing how a
#: model will mishear a word missed most cases (e.g. `Indian phosphide`, 128 occurrences).

SPEAKER_RE = re.compile(
    r"(?:"
    r"(?i:(?:your\s+|our\s+|the\s+)?(?:next\s+|first\s+|final\s+|last\s+)?"
    r"question(?:\s+today)?\s+(?:that\s+|which\s+|we\s+have\s+)?"
    r"(?:(?:comes|come|is|will\s+come|will\s+be)\s+)?from\s+"
    r"(?:the\s+line\s+of\s+)?)"
    r"|(?i:\b(?:it|that)\s+comes\s+from\s+the\s+line\s+of\s+)"
    r")"
    r"([A-Z][\w.'-]*(?:\s+[A-Z][\w.'-]*){0,3})"
    r"(?:\s+(?i:with|from|of|at)\s+([A-Z][\w.&'-]*(?:\s+[\w.&'-]+){0,4}))?",
)

#: The affiliation group is allowed several trailing tokens so "Bank of America
#: Securities" survives whole, and that latitude runs past the firm name: it
#: captured "Raymond James. Your line is", and once matching moved to the joined
#: text it could run into the NEXT segment entirely ("Acme Research. Are you seeing").
#:
#: Cut at the sentence end -- but a naive cut on any period splits "J.P. Morgan"
#: into "J.". The period that ends a sentence follows a WORD; the periods in an
#: initialism follow a single letter. So the cut requires two letters before it.
AFFIL_STOP_RE = re.compile(r"(?<=[A-Za-z]{2})\.\s.*$", re.DOTALL)

#: Operator filler that follows an affiliation with no sentence break at all.
AFFIL_TAIL_RE = re.compile(
    r"\s*(?:your\s+line\s+is|please\s+(?:go\s+ahead|proceed)|you\s+may\s+(?:ask|go)|"
    r"your\s+question\s+please|thank\s+you)\b.*$",
    re.IGNORECASE,
)


def clean_affiliation(raw: str) -> str | None:
    """The firm name alone: sentence tail removed, then operator filler."""
    out = AFFIL_TAIL_RE.sub("", AFFIL_STOP_RE.sub("", raw or "").strip()).strip()
    return out.rstrip(".,;:") or None


DEFERRED_RE = re.compile(
    r"\b(?:later"
    r"|(?:at|after|before)\s+the\s+end\b"
    r"|(?:after|following|at\s+the\s+conclusion\s+of)\s+"
    r"(?:the\s+|our\s+|his\s+|her\s+|their\s+)*"
    r"(?:end\s+of\s+(?:the\s+|our\s+)*)?"
    r"(?:presentation|remarks|comments|prepared\s+\w+)"
    r"|will\s+be\s+held)\b",
    re.IGNORECASE,
)


def _joined(segments: list[dict]) -> tuple[str, list[int]]:
    """One string of the whole call, plus each segment's start offset within it.

    Everything that looks for a phrase must look here rather than at individual
    segments: Whisper's segment breaks fall wherever the audio pauses, which is
    frequently in the middle of the exact sentences these patterns match.
    """
    parts, starts, pos = [], [], 0
    for seg in segments:
        text = (seg.get("text") or "").strip()
        starts.append(pos)
        parts.append(text)
        pos += len(text) + 1  # + the joining space
    return " ".join(parts), starts


def _segment_at(starts: list[int], pos: int) -> int:
    """Index of the segment containing character offset `pos`."""
    import bisect

    return max(0, bisect.bisect_right(starts, pos) - 1)


def find_qa_boundary(segments: list[dict]) -> dict | None:
    """Where prepared remarks stop and analyst questions start.

    THE MARKER IS THE FIRST ANALYST INTRODUCTION, not the handoff phrase. That was
    established from real audio rather than assumed, and the assumption was wrong in
    both directions on the very first file transcribed (AXT 2023Q3):

      18.7s  "Later, we will conduct a question and answer session."   <- a PROMISE
     965.0s  "Morris and I would be glad to answer your questions now."<- MANAGEMENT
     995.0s  "your first question comes from the line of Richard Shannon..."

    The handoff was spoken by management, not the operator, and in wording no
    reasonable regex would enumerate. What IS reliable is the operator naming the
    first analyst -- the same construct that captures speaker attribution, so the
    boundary and the speaker come from one pattern instead of two that can disagree.

    Both signals are used and the EARLIEST wins. Preferring the analyst
    introduction outright would be wrong the other way: where an operator really
    does say "we will now begin the question-and-answer session" before naming
    anyone, that sentence is already inside the Q&A and the operator's own words
    would be filed as prepared remarks. AXT 2023Q3 has no valid handoff phrase at
    all, so the analyst introduction carries it there; a call with both gets the
    earlier one.

    MATCHED OVER THE JOINED TEXT, NOT SEGMENT BY SEGMENT. Whisper cuts a segment
    every few seconds without regard for sentences, so a marker routinely straddles
    two of them and a per-segment search cannot see it. AXT 2025Q4 ends one segment
    with "We will now begin" and opens the next with "the question and answer
    session", and was tagged `unsegmented` for its whole 52 minutes because of it.
    The match is attributed to the segment its START falls in, which is where the
    handoff actually begins.
    """
    full, starts = _joined(segments)
    if not full:
        return None
    positions = []
    for m in SPEAKER_RE.finditer(full):
        # "our LAST question comes from John Roberts" is an introduction inside the
        # Q&A, not the start of it. In Corning 2025Q4 it was the only introduction
        # matched at all, so it became the boundary and filed 580 segments of Q&A
        # as prepared remarks. It still counts as an ANNOUNCEMENT -- it just cannot
        # be the thing that opens the session.
        if CLOSING_RE.search(full[max(0, m.start() - 60) : m.end()]):
            continue
        positions.append(m.start())
        break
    for m in QA_BOUNDARY_RE.finditer(full):
        # A promise is not a handoff. The window looks BEHIND the match because
        # "Later, we will conduct..." puts the tell before the phrase it defers.
        # THE TWO GUARDS NEED DIFFERENT WINDOWS.
        #
        # A deferral can sit on either side of the phrase it defers: "LATER, we will
        # conduct a question and answer session" precedes, while "We'll take
        # questions AFTER THE END OF our prepared comments" follows. Looking only
        # behind caught the first and missed the second, which tagged three Broadcom
        # calls as Q&A from 40 seconds in.
        #
        # A closing marker does NOT extend forward. "one last question" is part of
        # the handoff phrase itself, and a forward window let a farewell 120
        # characters LATER veto a genuine handoff -- an operator opening the session
        # and closing it in the same paragraph would lose its boundary entirely.
        if DEFERRED_RE.search(full[max(0, m.start() - 100) : m.end() + 120]):
            continue
        if CLOSING_RE.search(full[max(0, m.start() - 60) : m.end()]):
            continue
        positions.append(m.start())
        break
    if not positions:
        return None
    return segments[_segment_at(starts, min(positions))]


def tag_segments(segments: list[dict]) -> tuple[list[dict], float | None]:
    """Tag each segment prepared_remarks | qa, and attach announced speakers.

    Where no boundary is found the whole call is tagged `unsegmented` rather than
    silently called prepared_remarks -- an untagged call should look untagged.
    """
    boundary = find_qa_boundary(segments)
    at = boundary["start"] if boundary else None

    # Introductions are found over the joined text for the same reason the boundary
    # is -- an operator's "...from the line of" and the name can land in different
    # segments -- then attributed to the segment the match starts in.
    full, starts = _joined(segments)
    announced: dict[int, tuple[str, str | None]] = {}
    for m in SPEAKER_RE.finditer(full):
        # Trailing sentence punctuation is not part of the name. An interior period
        # is ("J.P. Morgan"), so only the trailing run is stripped -- the same
        # distinction the cninfo reader had to make between a row label and a label
        # followed by a full stop.
        name = m.group(1).strip().rstrip(".,;:")
        announced.setdefault(_segment_at(starts, m.start()), (name, clean_affiliation(m.group(2) or "")))

    out = []
    for i, seg in enumerate(segments):
        text = seg.get("text") or ""
        if at is None:
            section = "unsegmented"
        elif seg["start"] < at:
            section = "prepared_remarks"
        else:
            section = "qa"
        speaker, affil = announced.get(i, (None, None))
        out.append(
            {
                "start": round(float(seg["start"]), 2),
                "end": round(float(seg["end"]), 2),
                "text": text.strip(),
                "section": section,
                # ONLY on the segment carrying the operator's announcement. Carrying the
                # name forward would put the analyst's name on MANAGEMENT'S ANSWERS:
                # it is inference from turn order, and turn order is
                # exactly what a transcript without diarization does not record. An
                # attributed quote that is wrong about who said it is worse than an
                # unattributed one, so everything else stays null and
                # `speaker_announcements` records where the introductions were.
                "announced_speaker": speaker,
                "announced_affiliation": affil,
            }
        )
    return out, at


def speaker_announcements(segments: list[dict]) -> list[dict]:
    """Where the operator named someone, in time order. Positions, not assignments."""
    return [{"start": s["start"], "speaker": s["announced_speaker"], "affiliation": s["announced_affiliation"]} for s in segments if s.get("announced_speaker")]


# --------------------------------------------------------------------------- #
# the run
# --------------------------------------------------------------------------- #
