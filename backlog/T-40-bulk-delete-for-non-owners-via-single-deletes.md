---
type: Task
title: Bulk delete for non-owners via single deletes
status: offen
id: T-40
milestone: M-1
points: 3
created: '2026-12-08'
---
# T-40 — Bulk delete for non-owners via single deletes

Follow-up of T-39 (proposal, not built). Bulk delete in the document list stays disabled for non-owners: Paperless' bulk_edit with method delete requires owning every selected document, so enabling the menu entry would only produce a 403. A clean way would be an own entry in the Actions menu (like KI and Export) that resolves the selection as the export does (selection_data), confirms once with the count, and sends one DELETE /api/documents/<id>/ per document with the user's session — each decided by the backend, failures listed per document, nothing deleted that the user may not delete. Open: whether a second delete path next to Paperless' own is wanted (the owner asked for no parallel button in the document view).
