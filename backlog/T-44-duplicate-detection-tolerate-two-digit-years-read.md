---
type: Task
title: 'Duplicate detection: tolerate two-digit years read by OCR'
status: erledigt
points: 2
sprint: S1
id: T-44
milestone: M-1
created: '2026-12-08'
---
# T-44 — Duplicate detection: tolerate two-digit years read by OCR

Follow-up from T-25 (PO 2026-12-08): a photo of page 1 of a long notice is not recognised as a duplicate of the digital original because OCR read the year with two digits (e.g. 24.05.23 vs 24.05.2023), so the date-number check fails. Normalise two-digit years against the other document's four-digit year before comparing; measure on the owner's documents (no new false positives), mutation-tested.
