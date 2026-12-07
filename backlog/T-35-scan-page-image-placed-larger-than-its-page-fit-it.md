---
type: Task
title: 'Scan page image placed larger than its page: fit it at import'
status: erledigt
id: T-35
milestone: M-1
points: 5
created: '2026-12-07'
---
# T-35 — Scan page image placed larger than its page: fit it at import

Some exports of a mobile scan app (PDF producer "Haru Free PDF Library 2.4.3") put the page JPEG at 200 dpi onto an
A4 page: 2811 × 4167 px ≈ 1012 × 1500 pt on 595 × 842 pt. Every viewer, Paperless included, showed only a cut of the
sheet (left, right and top missing), although the whole image was in the file; in the app the scan looked complete.
Other exports of the same app (≈ 330 dpi) were right. The PDFs also carry fonts — an invisible text layer of the app.
Until now repaired by hand (extract the JPEGs losslessly, rebuild an A4 PDF, upload again).

**Done:** pre-consume step `deploy/vorab/pagefit.py` (switch `fit_oversized_pages`, on by default), run by
`vorab.py` first — before `leerseiten.py` and `ausrichtung.py`, which otherwise render only the visible cut (a page
whose visible cut is blank could go as a blank page). Detection by geometry, not by producer: the page's content
stream is followed with pikepdf (matrix, rectangular clips, form XObjects, inline images); a page is fitted when its
images cover ≥ 60 % of the visible page, reach beyond it by more than 5 % of its width or height, and it shows less
than 400 bytes of visible text (thresholds of the scan rule of T-19); with a CropBox smaller than the MediaBox the
image must reach beyond the MediaBox too. Fix: `q s 0 0 s tx ty cm … Q` around the page's content, so image and text
layer move together; image data and old content stream byte-equal (no stream decoded or recompressed), `/Rotate` and
boxes kept, deterministic. Decision: [ADR-5](ADR-5-fit-an-oversized-page-image-with-a-scale-matrix-ar.md).

**Tests:** `tests/test_pagefit.py` (geometry, decision, matrix, switch, order in `vorab.py`) and
`tests/abbild_pagefit.py` in the Paperless image (CI job `vorab`): synthetic PDFs — the field case with and without
an invisible text layer (rendered page shows the image's frame on all four sides only after the step, a word of the
text layer left of the page lies on it afterwards), mixed pages, `/Rotate 90`, CropBox ≠ MediaBox (deliberate crop
stays, image beyond the sheet is fitted into the CropBox), a digital page with an oversized background, a scanner PDF,
a typeset PDF, annotations, encrypted, signed, JPEG, mail, broken PDF, switch off, through `vorab.py`. Mutants:
26/26 red (thresholds, guards, clip and form handling, matrix, wrapping, save options, switch, order in `vorab.py`).
