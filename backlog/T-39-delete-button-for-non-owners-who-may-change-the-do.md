---
type: Task
title: Delete button for non-owners who may change the document
status: erledigt
id: T-39
milestone: M-1
points: 3
created: '2026-12-08'
---
# T-39 — Delete button for non-owners who may change the document

Paperless disables the delete button of the document view for everyone but the owner (frontend: userIsOwner), although the backend lets a single DELETE through with the object permission delete_document. Users who handle documents of others (change and delete rights, no superuser) could not delete them. The button script enables the existing button when the user may change the document and is not the owner; Paperless' own confirmation and single DELETE run unchanged, and the backend decides (a refusal shows as Paperless' own error). Bulk delete stays disabled: bulk_edit with method delete requires owning every document.

**Done:** measured in the frontend bundle of Paperless 3.5.1: the button (`button.btn.btn-sm.btn-outline-danger.me-md-4`
in `pngx-document-detail`) is rendered with the global right `delete_document` and only bound to
`disabled = !userIsOwner`; its click opens Paperless' confirmation and calls `documentsService.delete` → single
`DELETE /api/documents/<id>/`, not `bulk_edit`. The button script enables it when `user_can_change` is true for the
user's session and the button is disabled (owners and superusers: untouched, no request); a second observer
catches Angular setting `disabled` again. Bulk delete untouched (follow-up T-40). Browser test
`tests/test_browser_loeschen.py`, 7 mutations red. Acceptance on a real installation follows the release.
