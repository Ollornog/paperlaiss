---
type: Task
title: Menu links per Paperless group
status: offen
id: T-43
milestone: M-1
points: 2
sprint: SA
created: '2026-12-08'
---
# T-43 — Menu links per Paperless group

Follow-up of T-42. On an installation where the main user is no superuser but member of a Paperless group (e.g. 'Verwaltung') that the panel lets in, admin: true hides the link from him, and without admin every co-user sees a link the panel rejects. Each PAPERLAISS_MENU_LINKS entry gets an optional field groups: ["Name", ...]; the link shows when the user is superuser or member of one of the named Paperless groups. Read from /api/ui_settings/ (user.groups, is_staff, is_superuser); resolve group IDs via /api/groups/ if needed, one call at most, no crash on 403. Browser test like T-42 plus mutation, README/README.de/CHANGELOG with example.
