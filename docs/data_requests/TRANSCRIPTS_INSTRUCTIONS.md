# Earnings-call transcripts to pull (for a Claude in Chrome session)

The list is `transcripts_to_pull_west.csv` in this folder: 1,282 firm-quarters (2019 to 2026) for 50 Western, Japanese and Korean
firms where no free transcript was found by the automated pull. Work in priority order (column `priority`: 1 = main firms,
2023 onward, 384 rows; 2 = main firms, 2019-2022, 509 rows; 3 = second-tier firms, 389 rows).

## For each row

1. Find the call for that firm and quarter (`fiscal_label`; `results_date` is the results release date when known; the call is usually
   that day or the next; `ir_page` is the firm's investor page; `search_hint` is a starting search). Japanese firms hold a
   決算説明会 (results briefing); look for a 質疑応答 (Q&A) summary or full text, including on logmi.jp.
2. Save, in this order of preference:
   - a full transcript (HTML page saved as "Webpage, Complete" or printed to PDF; or the PDF if the firm posts one);
   - prepared remarks or a Q&A summary if no full transcript exists;
   - if neither exists, the audio: the webcast's audio/video file if it can be downloaded, otherwise the webcast URL in `notes`
     (say if it needs registration).
3. Save files to `~/Projects/MATCH_transcripts/<firm_id>/<fiscal_label>__<short source name>.<ext>`
   (for example `~/Projects/MATCH_transcripts/lam/FY2025Q3__fool.html`). One folder per firm; never rename or edit a file after
   saving it.
4. Fill in the row's `status` (one of: transcript, remarks, qa_summary, audio, webcast_link_only, none_found, not_held),
   `source_url` (the page the file came from) and `saved_as` (the file name), and anything useful in `notes`. Save the filled
   CSV as `~/Projects/MATCH_transcripts/transcripts_pulled_west.csv`.

## Notes

- Any site is fine where you can read the transcript in the browser, including ones you are signed in to; say in `notes` when a
  file came from a signed-in or paid account, so it is recorded as such.
- `not_held` is for a quarter in which the firm held no call (some Japanese and European firms brief only half-yearly).
- The lead (Claude Code in ~/Projects/MATCH) hashes and files everything into the raw layer, extracts text, and sends audio
  to the transceivers project's transcription pipeline. Nothing needs to be cleaned or converted first.
