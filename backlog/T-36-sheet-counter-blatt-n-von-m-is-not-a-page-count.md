---
type: Task
title: Sheet counter 'Blatt n von m' is not a page count
status: offen
id: T-36
milestone: M-1
points: 3
created: '2026-12-08'
---
# T-36 — Sheet counter 'Blatt n von m' is not a page count

Utility letters number the sheets of a whole envelope ('Blatt 4 von 18', front side only, duplex). The part check read it as the page count of the document and flagged 4 complete documents as part/broken (Kaputt tag + review note). Each document carried its own complete count ('Seite 12/12'). Treat 'Blatt n von m' as envelope counter; prefer the document's own 'Seite n/m'; only flag a part when the own count is incomplete. Synthetic tests with both counters, negative case of a real missing page.
