---
type: Task
title: 'Invented OCR text: JSON structure instead of text, count loop, low information density'
status: erledigt
id: T-34
milestone: M-1
points: 5
created: '2026-12-07'
---
# T-34 — Invented OCR text: JSON structure instead of text, count loop, low information density

A scanned letter got 18 609 characters of invented OCR text as its content although the loop check of T-10 was
in place. The OCR model returned `pages[].markdown` (the documented text field, read correctly) as a JSON layout
structure `[{"box_2d": [0, 0, 999, 999], "label": "text", "caption": "…"}]`, and the caption ran into a count
"1. 2. … 100." over and over. The loop check counted only lines and words with letters; numbers have none, and
inside the JSON string the line breaks were escaped, so it saw a single line.

**Done:** `ocr_seite_verdaechtig` has three more reasons, used per OCR page, for the whole OCR text and in the
control run — a data structure instead of text (`struktur_antwort`), a count of at least `ZAEHLFOLGE_AB` (50)
integers with only spaces and punctuation between them (`zaehlfolge`), a text of at least `DICHTE_AB` (1000)
characters that zlib compresses below `DICHTE_UNTER` (0.07) (`informationsdichte`). Rejected OCR text never
replaces the content; the document keeps its text and gets the `ocr_erfunden` finding, as before.

**Measurement (one installation, read-only, 800 documents, whole documents):** density ≥ 0.108 (median 0.54);
longest real count 31 (days of a month); no document starts with a JSON structure. Flagged by
`ocr_seite_verdaechtig` before and after: the same one document (a page with the same invented count, already
caught by the model-remark rule) — no new hit.

**Tests:** synthetic rebuild of the failure (structure, count with real and escaped line breaks, one long count,
a numeric loop without count), the normal case (year planner, time sheet, numbered questionnaire and list, account
statement), page-level `mistral_ocr` and a forced run. Mutants: 9/9 red.
