---
type: Task
title: Bulk delete for non-owners via single deletes
status: erledigt
id: T-40
milestone: M-1
points: 3
created: '2026-12-08'
---
# T-40 — Bulk delete for non-owners via single deletes

Follow-up of T-39 (proposal, not built). Bulk delete in the document list stays disabled for non-owners: Paperless' bulk_edit with method delete requires owning every selected document, so enabling the menu entry would only produce a 403. A clean way would be an own entry in the Actions menu (like KI and Export) that resolves the selection as the export does (selection_data), confirms once with the count, and sends one DELETE /api/documents/<id>/ per document with the user's session — each decided by the backend, failures listed per document, nothing deleted that the user may not delete. Open: whether a second delete path next to Paperless' own is wanted (the owner asked for no parallel button in the document view).

**Decision (owner, 2026-12-08):** yes — preferably Paperless' own bulk button, enabled, with its own confirmation.

**Done:** measured in the Paperless 3.5.1 sources: the bulk editor's delete button (`btn btn-sm btn-outline-danger`,
the only one in `pngx-bulk-editor`) is bound to `disabled = !userOwnsAll` over the selected documents of the page;
its click opens `pngx-confirm-dialog` (unless confirmations are switched off) and sends `POST /api/documents/delete/`
(not `bulk_edit`), which requires owning every document. The button script enables the button when every selected
document of the page is own or carries `user_can_change`, lets Paperless' confirmation open and redirects only its
confirm click: own documents through `POST /api/documents/delete/`, foreign ones by single DELETE, refusals listed,
page reloaded. Browser test `tests/test_browser_massenloeschen.py`, 17 mutations red. Acceptance on a real
installation follows the release and rollout.
