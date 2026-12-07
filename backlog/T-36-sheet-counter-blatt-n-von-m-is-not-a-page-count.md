---
type: Task
title: Sheet counter 'Blatt n von m' is not a page count
status: erledigt
id: T-36
milestone: M-1
points: 3
created: '2026-12-08'
---
# T-36 — Sheet counter 'Blatt n von m' is not a page count

Utility letters number the sheets of a whole envelope ('Blatt 4 von 18', front side only, duplex). The part check read it as the page count of the document and flagged 4 complete documents as part/broken (Kaputt tag + review note). Each document carried its own complete count ('Seite 12/12'). Treat 'Blatt n von m' as envelope counter; prefer the document's own 'Seite n/m'; only flag a part when the own count is incomplete. Synthetic tests with both counters, negative case of a real missing page.

**Done:** `SEITENANGABE` in `classify.py` reads only "Seite"/"Page" counts; "Blatt n von m" no longer takes part
in the part check. A document with only a sheet counter has no own count and is not flagged; a real missing page
under the own count still is (also with a sheet counter next to it). Measured read-only on 802 documents of one
installation: 35 parts before, 31 after, the four envelope documents gone, no new hit — the sheet counter occurs
nowhere else. Not done: a gap in the sheet run ("Blatt 4, 5, 7 von 18") as a sign of a missing sheet — no case
in the stock, and an OCR miss of one footer would raise a false alarm.
