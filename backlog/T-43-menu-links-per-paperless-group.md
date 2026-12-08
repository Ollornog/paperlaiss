---
type: Task
title: Menu links per Paperless group
status: erledigt
id: T-43
milestone: M-1
points: 2
sprint: SA
created: '2026-12-08'
---
# T-43 — Menu links per Paperless group

Follow-up of T-42. On an installation where the main user is no superuser but member of a Paperless group (e.g. 'Verwaltung') that the panel lets in, admin: true hides the link from him, and without admin every co-user sees a link the panel rejects. Each PAPERLAISS_MENU_LINKS entry gets an optional field groups: ["Name", ...]; the link shows when the user is superuser or member of one of the named Paperless groups. Read from /api/ui_settings/ (user.groups, is_staff, is_superuser); resolve group IDs via /api/groups/ if needed, one call at most, no crash on 403. Browser test like T-42 plus mutation, README/README.de/CHANGELOG with example.

**Done:** optional `groups` per entry (names, any case, or IDs), superusers always; `/api/ui_settings/` gives group IDs
(Paperless source 3.4.2, a 3.5.1 instance), names via one `/api/groups/` call, 403 keeps name entries hidden and IDs
working; invalid `groups` = superusers only. Browser test plus 8 mutations, README/README.de/CHANGELOG/compose example.
