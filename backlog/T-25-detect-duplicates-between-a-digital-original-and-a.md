---
type: Task
title: Detect duplicates between a digital original and a scan
status: erledigt
id: T-25
milestone: M-1
points: 5
sprint: SA
created: '2026-11-22'
---
# T-25 — Detect duplicates between a digital original and a scan

Paperless detects duplicates only by file checksum, so the same invoice as an original PDF and as a scan are two files and never show up. To work out with the owner. Approaches: match key fields (correspondent, invoice number, amount, date), text similarity after OCR, Paperless' own similar documents. Open: what happens on a hit (tag 'duplicate?', merge, delete the scan copy). Migrated from the old central backlog page (status 2026-10-14).

**Decision (owner, 2026-12-08):** only mark a hit; never merge or delete anything.

**Done (2026-12-08):** most of this was already covered by the duplicate finding of T-11 to T-13 (numbers of one text
contain the other's, OCR misreadings as near twins, candidates from "more like this" plus a content search), which
only marks (check tag and note). Measured read-only over 802 documents of one owner: of the original/scan pairs only
short documents below 15 numbers with one misread number were missed. New rule `ocr_wenige` (8–14 numbers, at most one
own number per side, no date, near twins): one new hit, no other change. Left open: a photo of page 1 of a longer
notice with a two-digit year in its date (`29.09.12` against `29.09.2012`), see the partial copy rule.
