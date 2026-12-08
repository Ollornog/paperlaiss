---
type: Task
title: Links in Paperless' profile menu, configurable per installation
status: erledigt
id: T-42
milestone: M-1
points: 3
created: '2026-12-08'
---
# T-42 — Links in Paperless' profile menu, configurable per installation

Owner request 2026-12-08: the button script puts links into Paperless' profile menu (top right), each opening in a new tab. Configurable per installation (PAPERLAISS_MENU_LINKS on the Paperless container, JSON list of label/url/admin), default one entry 'paperlaiss' to the own panel. Only http(s) or a path on the same server; labels per language (de/en); robust against Angular redraws; browser test and an image test against the Paperless version the installations run.

**Done:** `PAPERLAISS_MENU_LINKS` (JSON list `{"label", "url"[, "admin"]}`), handed over base64-encoded by the init
script; checked against the Paperless 3.5.1 template (`app-frame`: user menu `aria-labelledby="userDropdown"`,
Settings `href="settings"`, Logout `accounts/logout/`). Unset: the former superuser-only panel link, now labelled
"paperlaiss". Browser test `tests/test_browser_menu.py` (12 checks, 15 mutations red) and image test
`tests/abbild_knoepfe.py` in the CI against Paperless 3.5.1. Host configuration is not part of this repo.
