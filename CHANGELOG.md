# Changelog

Alle nennenswerten Änderungen an diesem Projekt. Das Format folgt lose
[Keep a Changelog](https://keepachangelog.com/de/1.1.0/), die Versionen
[Semantic Versioning](https://semver.org/lang/de/).

## [Unreleased]

### Geändert
- Floor `pypdf>=7.2.0` in `pyproject.toml` (was `>=6.21.4`): 7.2.0 is the first version without the advisory CVE-2026-150312 that the update-check reported for the old floor. The panel image already ships 7.4.0, so nothing changes at runtime.
- Dependabot: PyPI is now the only Python index of the `uv` entry in `/panel` (`registries:` with `replaces-base: true`), the cause fix for the failing hash refresh (`unknown url type: '/pypi/<name>/json'`, blank index URL of the `git_source` credential; upstream dependabot-core#12260). Test in `tests/test_repo.py`. To be removed once the upstream fix is released.
- Panel: uvloop 0.23.0 → 0.24.0 by hand (`panel/requirements.in`, lock regenerated). The Dependabot `uv` job in `/panel` failed on 2026-12-12 at exactly this bump: uvloop 0.24.0 ships fewer files than 0.23.0, so Dependabot re-fetches the hashes with `hashin`, and for that it also passes the empty index URL of its `git_source` credential (`unknown url type: '/pypi/uvloop/json'`, reported as `unknown_error`). Not caused by this repo's configuration (no `registries:` block); the other bumps of that run were opened as #297 and #298. Bumping by hand leaves Dependabot nothing to do for uvloop until the next release with fewer files.
- Kontaktadresse in `CODE_OF_CONDUCT` (en/de) ist jetzt `mail@ollornog.de`.

## [0.22.2] - 2026-12-09

### Geändert

Patch-Release der Release-Automatik nach Dependabot-Merges:

- ci: bump fastapi from 0.165.1 to 0.165.2 in /panel in the klein group (#294)

## [0.22.1] - 2026-12-08

### Behoben

- Duplicate detection tolerates two-digit years read by OCR (T-44): a photo of page 1 of a long notice was not found as a copy of the digital original because the OCR read the dates as `24.05.23` where the original has `24.05.2023`, so the date numbers differed. New `jahr_vierstellig` widens a two-digit year (up to 40 = 20xx, else 19xx); `kennzahlen(text, vierstellig=True)` uses it for the copy check (`dublette`) and the date order check (`gleiche_reihenfolge`); the content search still uses the spelling of the document. Another century, another day or another document stays no copy. Tests in `tests/test_classify.py` (3 checks, mutations red); also applied to the partial-copy check (`teilkopie`). Measured read-only on one installation (1,672 documents of one owner, 40,608 pairs sharing at least 5 numbers): no pair changes, in `dublette` (56 hits before and after) and in `teilkopie` (13 before and after), so no new false hit.

### Geändert

Patch-Release der Release-Automatik (Abbild neu gebaut).

## [0.22.0] - 2026-12-08

### Hinzugefügt

- Duplicates between a digital original and its scan also for short documents (T-25, owner: only mark): below 15 numbers neither the subset rule nor `ocr_gleich` applied, so one misread number hid the pair. New `ocr_wenige` (in `gleiche_kennzahlen`, used by `dublette`): both sides have at least 8 numbers (`OCR_WENIGE_AB`), each side at most one number of its own, that number is no date or billing month, and the two are near twins (`ocr_zwillinge`). A hit is marked as before (finding "Dublette", check tag and note), never merged or deleted. Measured read-only on one installation (802 documents of one owner, 446 pairs sharing at least 70 % of their numbers): one new hit — a one-page social insurance notice and its paper scan, a nine-digit number read with a digit more and one wrong — and no other pair changes (25 duplicates found before and after). Not covered yet: a photo of the first page of a longer notice whose date the OCR read with a two-digit year. Tests in `tests/test_classify.py` (2 checks, synthetic data; 7 mutations red).

- Menu links per Paperless group (T-43): each `PAPERLAISS_MENU_LINKS` entry takes an optional `"groups": ["Verwaltung", 7]`; the link shows to superusers and to members of one of the named Paperless groups, by name (any case) or ID, and `groups` replaces `admin`. For an installation whose main user is no superuser but in a group the panel admits: `admin: true` hid the link from him, no `admin` showed it to co-users the panel rejects. Example: `[{"label": "paperlaiss", "url": "/paperlaiss/", "groups": ["Verwaltung"]}, {"label": {"de": "Rechnungen", "en": "Invoices"}, "url": "https://invoices.example.org/"}]`. Paperless' `/api/ui_settings/` names the user's groups as IDs only (checked against the 3.4.2 source and a 3.5.1 instance); names are resolved with one `/api/groups/` call per page, only when an entry names groups by name and the user is no superuser. A 403 there (no right to view groups) or any error: name entries stay hidden, ID entries still work, a console warning, no crash. An invalid `groups` (no list, nothing usable) means superusers only. Browser test `tests/test_browser_menu.py`: member by name and ID, also after a redraw with one lookup, non-member, superuser without lookup, 403, IDs only without lookup, user in no group (6 new checks, 18 in all; 8 mutations red).

## [0.21.0] - 2026-12-08

### Hinzugefügt

- Links in Paperless' profile menu (top right), configurable per installation with `PAPERLAISS_MENU_LINKS` on the Paperless container: a JSON list of `{"label", "url"[, "admin"]}`, e.g. `[{"label": "paperlaiss", "url": "/paperlaiss/", "admin": true}, {"label": {"de": "Rechnungen", "en": "Invoices"}, "url": "https://invoices.example.org/"}]`. Each entry opens in a new tab (`target="_blank"`, `rel="noopener"`) and stands above *Settings* (above *Logout* for users without the settings right), with Paperless' own classes. `label` is a text or `{de, en}` (Paperless' UI language from `/api/ui_settings/`, else the browser's); `url` only `http(s)://…` or a path on the same server — `javascript:`, `data:`, protocol-relative, other schemes and empty values are not shown, labels are inserted as text. `"admin": true` = superusers only. The init script `10-paperlaiss-knoepfe.sh` hands the value to the button script base64-encoded (any character safe, nothing to escape). Unset: one entry "paperlaiss" to `PAPERLAISS_URL`, superusers only (the former "paperlaiss-Panel" link); an invalid value shows that entry too and warns in the console. Redraws of the Angular menu insert the links again, never twice (one request for the user while waiting). Browser test `tests/test_browser_menu.py` (the real init script writes the script, headless Chrome in a page with Paperless 3.5.1's user menu: default, two entries, English, forbidden addresses and markup, admin entries, invalid JSON, redraw while waiting, menu without Settings; 12 checks, 15 mutations red). Image test `tests/abbild_knoepfe.py` in the CI against Paperless 3.5.1: init step on the image's own template (once, idempotent, base64 value) and the frontend bundle still has the user menu, logout link, bulk editor, confirmation dialog and delete button the script looks for.

## [0.20.0] - 2026-12-08

### Hinzugefügt

- Bulk delete for non-owners who may change the documents (T-40): Paperless 3.5 disables the *Delete* button of the document list's bulk editor as soon as a selected document of the page is not the user's (`!userOwnsAll`; no owner and superusers count as owner), and its request `POST /api/documents/delete/` needs ownership of every document, while the single `DELETE /api/documents/<id>/` checks the object permission. The button script (`paperlaiss-knoepfe.js`, no panel call) enables that existing button when every selected document of the page is the user's or carries `user_can_change` (owner and right heard from Paperless' own list response, user and confirmation setting from `/api/ui_settings/`; asked with the user's session only if not heard). A click opens Paperless' own confirmation; its confirm button is redirected: own documents go as before to `POST /api/documents/delete/` (only those), foreign ones one single DELETE each with the CSRF token of Paperless' cookie — the backend decides per document, Paperless' bulk request over foreign documents is never sent. Refusals (403 no right, 404 not found, own documents still there after the background task) are listed per document; counted is only what is gone. If anything was deleted, the page reloads and shows the result again. A selected document without `user_can_change` keeps the button disabled; owners, superusers and an all-own selection: no request, no change. Confirmations switched off in Paperless: the click deletes straight away. Selection changes, Angular setting `disabled` again and redraws are followed. Browser test `tests/test_browser_massenloeschen.py` (headless Chrome over a local HTTP server, stand-in for Paperless' list, bulk editor, confirmation and API: owner, superuser, mixed with the right, partial 403/404, all refused, bulk task without effect, no right, selection changes, confirmations off, cancel, list not heard; 19 checks, 17 mutations red).

### Geändert

- The amount of an invoice is its gross total, not the open remainder (T-38, owner decision): `gesamt_statt_rest` (in `felder_filtern`, every monetary field) replaces an amount that stands on a line labelled as the amount due ("Ihr fälliger Betrag", "Restforderung", "Zahlungsbetrag", "noch zu zahlen" …) with the labelled gross total ("Abrechnungsbetrag brutto", "Gesamtbetrag", "Rechnungsbetrag" …, never a net line; tables by their last column) when a line of paid instalments ("bereits bezahlte Teilbeträge", "abzüglich bezahlter Teilbeträge", "geleistete Abschläge" …) makes total − paid = remainder to the cent; also a remainder of 0.00. Anything else (no paid instalments, sums that do not add up, credit, other formats) stays. The reason names both values (trace `fields_verworfen`). The payment status still follows the remainder: `null_betrag_offen` looks at the proposal before the replacement. Prompt (`FELDREGELN_ANWEISUNG`): the amount field of an invoice holds the gross total, the summary names total and remainder. Measured read-only on one installation: 259 documents with an amount, 28 of them mention instalments, credit or advance payments; the rule changes one stored amount (a final electricity invoice that kept the remainder) and fires on no other labelled amount except the second real case of the same kind. The two prompt-only rules — "Betriebsausgabe" only on invoices to a business, topic tags by content — were counted on the same documents (54 utility documents: 14 carry "Betriebsausgabe" on invoices addressed to a private person, all classified before T-37; no energy tag left on a telecom document); a before/after comparison of the model's answers needs model calls, which tests do not make. Tests in `tests/test_classify.py` (6 checks, synthetic data; 13 mutations red, one equivalent).

### Geändert

Patch-Release der Release-Automatik nach Dependabot-Merges:

- ci: bump the klein group in /.github/audit with 4 updates
- ci: bump registry in /tools/generalprobe in the klein group

## [0.19.0] - 2026-12-08

### Hinzugefügt

- Delete for non-owners who may change the document (T-39): Paperless 3.5 renders the *Delete* button of the document view for everyone with the global right `delete_document` but sets it `disabled` unless the user owns the document (frontend `!userIsOwner`, superusers count as owners), while the backend lets the single `DELETE /api/documents/<id>/` through with the object permission. The button script (`paperlaiss-knoepfe.js`, no panel call) enables that existing button when `GET /api/documents/<id>/?fields=id,user_can_change` with the user's session says true (asked once per document and page); the API does not show the delete permission itself. The click stays Paperless' own flow — confirmation dialog, single DELETE, trash — and a refusal of the backend (403) shows as Paperless' error. A second observer for the `disabled` attribute catches Angular setting it again; a redrawn button is enabled again from the cache. Owners and superusers: no request, no change. Bulk delete stays disabled (`bulk_edit` with `delete` requires owning all documents; follow-up T-40). Browser test `tests/test_browser_loeschen.py` (headless Chrome, stand-in for Paperless' document view and handler: owner, non-owner with the right, backend 403, non-owner without the right, redraw; 9 checks, 7 mutations red).
- Two scans of one invoice are marked (T-37): page 1 of a utility invoice and its detail sheet ("Blatt 2") arrived as two files; nothing linked them, and the detail sheet got the end of the billing period as its date. New finding `folgeteil` ("Teil einer Rechnung", review tag, not the broken tag) in the classifying run and the control run: the same labelled invoice number (`rechnungsnummern`: "Rechnung: …", "Rechnungsnummer …", "Rechnungs-Nr. …", also as a table cell, at least five digits) in both documents and at most two per document (a tax return supplement lists many), exactly one of them with the letter's salutation, the same correspondent when it is known, neither a reminder or a correction. Merging stays a person's decision. The candidate search (`aehnliche_holen`) also asks for the invoice number and fetches the correspondent. Measured read-only on 802 documents of one installation: 115 with a labelled invoice number, 13 sharing one with another document, 0 marked (the first draft without the list limit and the correspondent marked 12 around one tax return supplement); the real pair, cut from the merged document, is marked both ways.

### Geändert

- Panel: TinySesam 0.32.0 → 0.37.1 (floor in `panel/requirements.in` raised to `>=0.37.1`, lock regenerated with `--upgrade-package tinysesam`, nothing else moved). Read for breaks 0.33–0.37: none for a single installation without `[tenants]`; the auth database opens unchanged (checked in the image: a 0.32.0 database opens with 0.37.1, `tests/abbild_tinysesam_upgrade.py`). Since 0.34.0 TinySesam's `[oidc]` checks ID tokens with joserfc instead of authlib, so the panel's own `authlib==1.9.10` floor — there only for a transitive package — is gone (one package less in the image); joserfc keeps its CVE floor. Dependabot (`uv`, `/panel`) now runs weekly instead of monthly.

### Behoben

- Release: the two tag jobs that attest (`release` for the assets, `abbild-beglaubigen` for the image) retry like the rehearsal: attempt 1 and 2 lenient, a pause of 20 s and 60 s, attempt 3 strict. Sigstore's transparency log sometimes answers 404 right after the write; on the tag that meant re-running the whole release run. `tests/test_repo.py` checks three attempts and two pauses in each attesting job, the kit check the form of the chain (4 mutations red).
- Utility documents (T-37), code rules where the text decides — measured read-only on 802 documents of one installation against the stored values (133 contract ends, 9 notice periods, 187 contract numbers, 72 open payment states, every document date): no value of a corrected document rejected, one hit — a contract number that the letter prints as "Vertragskontonummer", the same mistake as in the case. `versorger_feld_grund` (part of `feldvorschlag_verwerfen`, names in `ENDE_FELDER`, `VERTRAGSNUMMER_FELDER`): a contract end that the text names only right after a price guarantee ("Preisgarantie … bis zum 30. Juni 2028", "Preisfix", "Preisbindung") is not written; a field counted in months (name with "Monat") whose number the text gives in weeks and nowhere in months ("Frist von 2 Wochen" became 2) is not written; a contract number that the text labels "Vertragskonto" and nowhere as contract number is not written. `null_betrag_offen` (in `felder_filtern`, names in `ZAHLUNGSSTATUS_FELDER`): a payment status "offen" next to an amount of 0.00 (proposed or kept) is not written. `monat_belegt`: a month right after a version label ("Stand: Mai 2026", "Fassung 03/2024", "Version vom 05/2026") is no evidence for the document date — a contract summary got 01.05.2026 instead of the day it was sent; a full date ("Stand: 01.05.2026") is still evidence. Prompt (`FELDREGELN_ANWEISUNG`, always appended, also with an own prompt; `DATUM_ANWEISUNG`): the same rules, plus three only the model can follow and that are not measured (no model calls in tests) — an amount that is only the open remainder is explained in the summary with the total, "Betriebsausgabe" only on invoices to a business, topic tags by the content and not by the sender's trade (an energy supplier's internet invoice got the energy tag). Not solved: a product sheet whose terms say "befristet bis" the end of the price guarantee while the contract itself is open-ended — the one document does not tell (follow-up T-38). Tests in `tests/test_classify.py` (12 checks; 16 mutations red).
- The panel no longer sends a user to sign in when Paperless refused for another reason. `als_nutzer` (KI button, master data and export with the user's Paperless session) turned every error of Paperless except 401/403 into 502 "Paperless kennt diese Sitzung nicht — in Paperless anmelden"; a 400 of a Paperless that rejected the panel's host name (DisallowedHost) sent the user to sign in again, which could not help. New `kern.paperless_fehler`: 401 and 403 still mean the session (Paperless answers an unknown session with 403); any other status gives 502 "Paperless lehnt die Anfrage ab: HTTP <code> (<reason>)", no answer at all (connection refused, timeout) 502 "Paperless nicht erreichbar (<reason>)" instead of a 500. Each such error writes a line to the panel's log (path without query). Tests in `tests/test_panel.py` (3 checks, `als_nutzer` run against a fake Paperless; 5 mutations red).
- A sheet counter is no page count (T-36): utility letters number the sheets of a whole envelope ("Blatt 4 von 18", front side only, duplex). The part check read it as the page count of each document and flagged four complete documents of one envelope as parts (broken tag and review note), although each carried its own complete count ("Seite 12/12"). `SEITENANGABE` now reads only "Seite"/"Page" counts; "Blatt n von m" says nothing about a single document. A real missing page under the document's own count is still flagged, with or without a sheet counter next to it. Measured read-only on 802 documents of one installation: 35 parts before, 31 after — the four envelope documents gone, no new hit; "Blatt n von m" occurs in no other document. Tests in `tests/test_classify.py` (2 checks; 3 mutations red).
- Dependabot can raise TinySesam in the panel again. `panel/requirements.in` pinned `tinysesam[oidc,argon2]` exactly (`==0.32.0`); the uv resolver then rejects every new release against the old pin ("unsatisfiable"), so the package never moved. The input file now carries a floor (`>=0.32.0`); the exact version with hashes lives only in `panel/requirements.txt`. The pins for authlib and joserfc (CVE floors) and all other packages stay exact. `tests/test_repo.py` checks it (floor in `requirements.in` and `pyproject.toml`, exact lock at or above the floor; 4 mutations red).

## [0.18.0] - 2026-12-07

### Behoben

- A scan whose page image lies larger than its page arrives whole (T-35): some exports of a mobile scan app put the JPEG at 200 dpi onto an A4 page (2811 × 4167 px ≈ 1012 × 1500 pt on 595 × 842 pt), so every viewer, Paperless included, showed only a cut of the sheet. New pre-consume step `deploy/vorab/pagefit.py` (switch `fit_oversized_pages`, on by default; run by `vorab.py` first, before the blank pages and the turning, so both see the whole sheet). It follows each page's content stream with pikepdf from the Paperless image (transformation matrix, rectangular clips, form XObjects, inline images) and fits a page when its images cover at least 60 % of the visible page, reach beyond it by more than 5 % of its width or height, and the page shows less than 400 bytes of visible text; with a CropBox smaller than the MediaBox the image must reach beyond the MediaBox as well (else the crop is deliberate). The page's content — image and text layer — is wrapped in `q s 0 0 s tx ty cm … Q`, scaled by one factor and centred; image data and the old content stream stay byte for byte, `/Rotate` and boxes are kept, the result is deterministic. Never touched: encrypted, signed, with embedded files, pages with annotations; digital PDFs, right scans, images and mails stay byte-equal. The detection does not look at the producer. A release now has nine assets (new `pagefit.py`); an installation that installs the scripts one by one must add it.
- Invented OCR text slipped through and replaced a document's content (T-34): the OCR model answered a scanned letter with a JSON layout structure (`[{"box_2d": …, "label": "text", "caption": …}]`) whose caption was a count "1. 2. … 100." over and over (18 609 characters). The loop check of 0.5 counted only lines and words with letters, and inside the JSON string the line breaks were escaped, so it saw one line and no loop. `pages[].markdown` is the right field; the structure came from the model. Three new reasons in `ocr_seite_verdaechtig`, used per OCR page, for the whole OCR text and in the control run: a data structure instead of text (`struktur_antwort`), a count of 50 or more numbers with nothing but spaces and punctuation between them (`zaehlfolge`, `ZAEHLFOLGE_AB`), and a text from 1000 characters that compresses below 0.07 with zlib (`informationsdichte`, `DICHTE_AB`, `DICHTE_UNTER`). As before such text never replaces the content; the document keeps its text and gets the `ocr_erfunden` finding. Measured read-only on 800 documents of one installation: lowest density 0.108 (median 0.54), longest real count 31 (days of a month); flagged before and after: the same single document (a page with the same invented count, already caught as a model remark), no new hit.
- Comments, tests and notes no longer name private infrastructure (a host or a private tool); wording is neutral. No behaviour change.
- CI: the `concurrency` group of `ci.yml` starts with `${{ github.workflow }}`. The nightly repeat run calls `ci.yml` and shares `github.ref` with the push run on `main`; with the bare `ci-<ref>` group it displaced that run.

## [0.17.2] - 2026-12-01

### Geändert

Patch-Release der Release-Automatik nach Dependabot-Merges:

- ci: bump the klein group in /panel with 2 updates
- ci: bump the klein group in /.github/audit with 3 updates

## [0.17.1] - 2026-12-01

### Geändert

Patch-Release der Release-Automatik nach Dependabot-Merges:

- ci: bump python from '63bb298' to '08a4c22' in /panel

## [0.17.0] - 2026-11-29

### Hinzugefügt

- Upgrade-Test für die Auth-Datenbank (`tests/abbild_tinysesam_upgrade.py`, CI-Job `image`): Die TinySesam-Version der
  zuletzt veröffentlichten Version (aus dem Lock am neuesten `v*`-Tag, `scripts/_vorgaenger_tinysesam.sh`) legt in einer
  Wegwerf-venv eine Panel-Datenbank mit Admin-Konto an; die im Abbild eingebaute Version muss sie öffnen. Als Gegenprobe
  wird eine auf Schema 25 gealterte Datei mit dem Zwei-Schritt-Hinweis abgewiesen und bleibt unberührt. Grund: Der
  Umstieg 0.29.1 → 0.32.0 (Schema 25, 0.32 öffnet erst ab 26) wäre so vor dem Release aufgefallen.

### Geändert

- TinySesam im Panel von 0.29.1 auf 0.32.0 (`panel/requirements.in`, Lock neu erzeugt); die Dependabot-Sperre ab 0.31 ist
  aufgehoben. Kein Code im Panel musste angepasst werden. **Bestehende Installationen:** 0.32.0 verweigert eine Datenbank
  unter Schema 26 und alte API-Schlüssel werden abgewiesen (siehe TinySesam `CHANGELOG.md`, „Upgrading from 0.30.x“);
  das Panel stand auf 0.29.1 (Schema 26).

### Behoben

- `starlette` ist deklariert (`panel/requirements.in`, Extra `panel` in `pyproject.toml`; Lock neu erzeugt): `panel/app.py`
  importiert es selbst, bisher kam es nur über fastapi. Kit 0.73.0 prüft ungenutzte Abhängigkeiten in `scripts/check.sh`
  (scharf); `authlib` und `joserfc` bleiben als Sicherheits-Untergrenzen mit Begründung in `.github/abhaengigkeiten.json`.

## [0.16.2] - 2026-11-29

### Geändert

Interim step: TinySesam 0.30.0 migrates panel databases before 0.32. TinySesam 0.32 opens only databases at schema 26
or later, and 0.30.0 is the last release that migrates; the panels of 0.16.1 (TinySesam 0.29.1, schema 25) move to 26 at
their first start with this release. Patch release from the branch `release/0.16`; `main` already carries TinySesam
0.32.0 for the next release.

- chore: TinySesam in the panel 0.29.1 → 0.30.0 (lock regenerated for this package only)

## [0.16.1] - 2026-11-27

### Geändert

Patch-Release der Release-Automatik nach Dependabot-Merges:

- ci: bump python from '65a65fc' to '63bb298' in /panel

## [0.16.0] - 2026-11-27

Austrian payslips, the date of payslips and an unflagged broken-off run (backlog T-33).

### Geändert

- **Breaking (config): `monatsletzter_typen` is now `abrechnungsmonat_typen`, and the date is the FIRST day of the
  billing month**, no longer the last (installation rule changed). A labelled date of issue ("wurde am … erstellt",
  "Erstellungsdatum") still wins. A config that still names `monatsletzter_typen` has no effect; rename the key.
  Trace key `datum_abrechnungsmonat` (was `datum_monatsletzter`).
- Every run that breaks off flags the document (`unsicher_tag` and, with `pruef_notiz`, a note), not only one that broke
  off on an outage: a 400 from Paperless left a document without flag and note. The note asks to check the document
  when the error was not an outage.

### Behoben

- Billing month of Austrian payslips (Sage DPW): "für den Zeitraum Juli 2026" and "für den Abrechnungszeitraum …" are
  read, as are the Austrian month names "Jänner" and "Feber"; "Periode 13 <year>" / "Periode 14 <year>" (13th/14th
  salary, rollings) is December.
- Duplicate check: the billing month counts among a document's numbers also when the text names it as a word (every
  slip of a compilation). Austrian payslips print no annual totals, so two months with the same salary had the same
  numbers and were reported as copies of each other. Measured on one installation's 27 payslips: 12 hints, 5 with the
  wrong month → 9 hints, all right.
- Two runs that create the same new correspondent at once: the second got HTTP 400 (name taken) and broke off. Now it
  looks the correspondent up by its exact name and uses it.

## [0.15.1] - 2026-11-26

### Sicherheit

- Panel `/api/trace/{doc_id}`: the ID must be decimal digits and the trace path must resolve inside the trace folder
  (`kern.trace_pfad`); before, the raw path parameter went into the file path (CodeQL `py/path-injection`). Test in
  `tests/test_panel.py`.

### Geändert

Patch-Release der Release-Automatik nach Dependabot-Merges:

- ci: bump tinysesam[argon2,oidc] in /panel in the klein group

## [0.15.0] - 2026-11-26

### Geändert

- Dependabot: the root `pip` entry now excludes `panel/**` and `.github/**`; it had opened a duplicate PR for the bumps the
  `uv` entry already makes (#211 duplicated #210).
- Release rehearsal `generalprobe-beglaubigen`: the attestation retries (kit 0.54.0) — attempt 1 and 2 lenient, 20 s and
  60 s pause, attempt 3 strict — because Sigstore's transparency log sometimes answers "error fetching tlog entry -
  (404)" right after the write (PR #220). A new step verifies the probe attestation with the signer pinned.
- Docs fast lane: a classifier job runs `scripts/_nur_text.sh`; on a text-only PR the image, pre-consume and audit
  jobs skip (a skipped job is a green check; the `if:` is the fail-safe form checked by the kit). Push, schedule and
  manual runs behave as before.

## [0.14.1] - 2026-11-21

### Geändert

Patch-Release der Release-Automatik nach Dependabot-Merges:

- ci: bump the klein group in /panel with 5 updates (#210)
- ci: bump registry from 3.1.2 to 3.1.2 in /tools/generalprobe (#209)

## [0.14.0] - 2026-11-19

Lessons from a large review, the rest (backlog T-9 items 1, 7, 8, 9); upside-down pages and new versions (T-8).

### Hinzugefügt

- **Upside-down pages turned at import (T-8):** new pre-consume step `deploy/vorab/ausrichtung.py` (switch
  `kopfueber_drehen`, on by default; run by `vorab.py` after the blank pages). Every scanned page is read by Tesseract
  as it is and turned by 180° and turned when the turned reading has clearly more well-recognised words; a page that
  reads well is read once, a page lying at 90° is left to Paperless. Only `/Rotate` changes — the scanned image stays
  byte for byte, the result is deterministic. Paperless' own orientation detection had left 25 of 117 documents of a
  stack scan upside down. Measured in the Paperless 3.4.2 image: about one second per page. The release now has eight
  assets; an installation that installs the scripts one by one must add `ausrichtung.py`.
- **A new version is classified again (T-8):** rotating a document or saving it from the PDF editor as a new version
  (Paperless 3.x) runs the post-consume script under the id of the version, which the API does not show. `classify.py`
  now finds the document by the version's file name (`<id>_rotated.pdf`, `<id>_edited.pdf`), confirms it in its
  `versions`, and classifies it again like the AI button (trace `fassung`, trigger "neue Fassung"). Until now every
  rotation ended as an error in the log and the document kept the classification of its upside-down text.
- Decision record ADR-4 (what Paperless 3.4 can do itself, what paperlaiss adds); straightening per document and
  four-corner cropping split off as T-24.

- **Panel page *Prüfen* (`/pruefen`, T-9 item 7):** the documents that carry `unsicher_tag` or `kaputt_tag` now, each
  with the reasons of its last run from the trace (`pruefen`) and links to the document and the run — nobody has to
  open every document to see why it is flagged. Without a reason in the trace (flag set by hand, older run) the row
  says so. Logic in the new `panel/pruefliste.py`.
- **Probably own identifiers proposed (T-9 item 1):** an IBAN or phone number that is not learned because it is
  printed on documents of three or more correspondents is now recorded in `eigene_vorschlaege.json` (next to the
  store, under its lock; never in a dry run; trace key `eigene_vorschlaege`). *Prüfen* lists these proposals and the
  own identifiers that still sit in the master data (learned before they were configured). *Als eigene übernehmen*
  adds the value to `eigene_kennungen` and removes it, with its provenance note, from every correspondent in
  `correspondents.json`; *Aus den Stammdaten räumen* only removes it; *Nicht eigene* hides the proposal for good.
  API: `GET /api/pruefen`, `POST /api/pruefen/kennung`.
- **`titel_kennung_je_typ`:** what the identifier in the title is per document type (e.g. the tax year), so a series
  is named alike. Empty by default; in the prompt right after the title instruction.
- **Example configuration for a household** (`deploy/beispiel-config-haushalt.json`, README section): type
  descriptions for easily confused payroll and social-security forms with the correct correspondent, tag descriptions
  with counter-examples, title identifiers per type.
- `tests/abbild_pruefen.py` (CI job `image`): the real panel against a stand-in for Paperless — *Prüfen*, the three
  identifier actions, the token, and a bulk change in *Nacharbeit*. `tests/test_pruefliste.py`,
  `tests/test_browser_pruefen.py` (real Chrome: reasons in the row, buttons per kind, the click, phone width, the model
  warning).

### Geändert

- CI job `vorab` runs in the Paperless image 3.4.2 (was 3.2.1), the version the installations use.

- **Models pinned (T-9 item 9):** defaults `mistral-small-2603` and `mistral-ocr-4-1` instead of `mistral-small-latest`
  / `mistral-ocr-latest` (checked 2026-11-19 against `/v1/models`: the aliases pointed to exactly these, so nothing
  changes for an installation on the defaults). A `*-latest` in the settings shows a warning in the panel. An
  installation with `"model": "mistral-small-latest"` in its own `classify-config.json` keeps it until changed.
- **Nacharbeit is refreshed regularly (T-9 item 8):** every six hours in the background
  (`PANEL_NACHARBEIT_INTERVALL_S`, `0` = off), besides opening the page and *Neu abgleichen*.

### Behoben

- **Nacharbeit missed bulk edits (T-9 item 8):** the bulk editor of the document list and scripts change documents
  without an entry in the Paperless history, so the review of a batch of about 110 documents (a third of the
  correspondents corrected) did not show up. The run now stores the four basic fields it left (`writeback.ergebnis`);
  the comparison sets them against the document as it is now, and a difference no history entry explains counts as a
  correction *ohne Protokoll* (older traces: derived from the run, the type not for a bulk run). Changes a workflow
  logged still do not count. Such corrections reach the *Sollliste* for `eval.py` like any other.

## [0.13.1] - 2026-11-19

Panel title bar fix (backlog T-22).

### Behoben

- **Panel title bar overflowed sideways on narrow screens (backlog T-22):** at 500 px the title bar with the navigation was
  about 855 px wide on every panel page, so the page scrolled horizontally. The bar and the navigation now wrap
  (`flex-wrap`, canonical C22 class; the vendored stylesheet is untouched); desktop layout is unchanged. New
  `tests/test_browser_breite.py` measures every panel page in real Chrome at 500, 390 and 360 px
  (`scrollWidth <= innerWidth`, every navigation item inside the window) and checks the bar stays one line at 1280 px;
  `tests/test_browser_info.py` now measures the whole page, not only the content area.

## [0.13.0] - 2026-11-19

Info page in the panel, reserved custom fields (backlog T-20, T-21).

### Hinzugefügt

- **Info page rewritten (`/info`, backlog T-21):** the user guide inside the panel — what paperlaiss does, how to use
  it (flow, panel pages, buttons in Paperless, manual runs, fields and tags only people set, routing and rights), the
  settings by group and the limits. The settings list is generated from the same source as the *Settings* page
  (`EINSTELLUNGEN`), so a new key shows up by itself; secret keys never do. For details the page links to sections of
  the README, and a test checks that every anchor exists in `README.md`. New README section *Fields and tags only people
  set* (German mirror included) and the `manual_fields` row in the configuration table. Tests: `tests/test_panel_info.py`
  (structure, one source, anchors, wiring, no third-party resources) and `tests/test_browser_info.py` (real Chrome with the
  vendored C22 stylesheet: cards, navigation, jump marks, table rows, phone width). `GEHEIM_FELDER` moved to
  `panel/kern.py` as the one place; `run_all.py --no-browser` skips every `test_browser*.py`.
- Release automation (kit 0.45.2): a merged Dependabot PR that changes `panel/Dockerfile` or the panel lock now cuts a
  patch release by itself: the auto-merge dispatches `release.yml` (`automatik=vorbereiten`), `scripts/_release_automatik.py`
  opens the PR `release/v<version>` (`pyproject.toml` and this changelog), the tag follows its merge, and the tag run
  opens the pin PR in the fleet repo after publishing (`fc-pin`, target from the variable `PIN_REPO`).
- Kit 0.48.0: the pin PR can carry the release assets (scripts, buttons, `SHA256SUMS`) the fleet repo keeps next to the
  compose file — configured by the variable `PIN_ANHAENGE`, each asset checked against the `SHA256SUMS` of the release;
  `fc-pin` now waits for the `release` job. Without the variable nothing changes.
- **Reserved custom fields `reserved_fields`** (backlog T-20): field names only a person sets, e.g. a select field
  that files documents under a case. The model does not see them (name and options stay out of the prompt), and
  the classifier never sets, changes or clears them: on import, on the AI button, on a split part (which otherwise
  drops every inherited value) and in the warranty code (a reserved warranty field turns the feature off). Stricter
  than `manual_fields`. Empty by default, nothing changes without an entry; the panel lists the key among the settings.

## [0.12.0] - 2026-11-15

OCR nur für Scans und Fotos, Freigabe an den Hub ohne Tag (Backlog T-19).

### Hinzugefügt

- **OCR-Modus `ocr_modus`:** `rescue` (OCR nur bei schwachem Text, das bisherige Verhalten ohne `ocr_always`),
  `scans` (dazu jeder Scan und jedes Foto) oder `immer` (jedes Dokument). `ocr_always: true` bleibt als Kurzform für
  `immer`; ist `ocr_modus` gesetzt, gilt er. Ohne Eintrag ändert sich nichts.
- **Scan oder digital, am Original gemessen:** Im Modus `scans` liest paperlaiss das Originaldokument (im Post-Consume
  direkt von der Platte, sonst über die API) und misst jede Seite: Bedecken Rasterbilder mindestens 60 % der Seite und
  zeigt sie weniger als 400 Byte sichtbaren Text, ist sie ein Scan. Unsichtbarer Text (Render-Modus 3 oder 7, die
  OCR-Ebene eines Scanners oder von OCRmyPDF) zählt nicht. Ein Dokument mit einer Scan-Seite bekommt OCR, Fotos immer,
  Office-Dateien und Mails nie. Ein digitales PDF behält den Text von Paperless, außer die Rescue-Regeln greifen. Ist
  das Original nicht prüfbar (keine PDF-Bibliothek, Lesefehler), läuft OCR. Die Seitenprüfung nutzt pikepdf (im
  Paperless-Abbild) oder pypdf (im Panel-Abbild); der Klassifizierer bleibt ohne Pflicht-Abhängigkeit. Der Trace trägt
  `ocr.modus` und `ocr.erkennung`. Gemessen an zwei Beständen (2.740 Dokumente): 35 % bzw. 59 % der Seiten sind digital.
- **Routing `PANEL_ROUTE_SHARE_WITH_HUB`:** Dokumente der genannten Konten geben dem Hub immer Sehen und Ändern, auch ohne
  Personen-Tag (eine Person lädt über die Weboberfläche hoch, ohne ihr eigenes Tag zu setzen). Der Workflow braucht dafür
  einen Auslöser *Dokument hinzugefügt* ohne Filter.

## [0.11.2] - 2026-11-15

Neue Stammdaten ohne Besitzer (Backlog T-18).

### Behoben

- **Neue Korrespondenten und Tags gehören niemandem:** Paperless macht beim Anlegen das aufrufende Konto zum Besitzer,
  solange die Anfrage keinen nennt. Läuft paperlaiss unter einem eigenen Dienstkonto, waren neue Korrespondenten (und
  die Quelle-Tags der Ingest-API) für jede Person ohne Superuser unsichtbar. Jetzt gehen sie mit `owner: null` hinaus und
  sind wie der übrige Bestand für alle Konten sichtbar.

## [0.11.1] - 2026-11-14

Abgehackte Titel und spiegelbildliche Dokumente als Dublette (Backlog T-17).

### Behoben

- **Titel ohne Bruchstück:** Wiederholt ein Wort der Kennung die Dokumentart („Ersatzteilrechnung“ bei Rechnung), fällt
  es weg. Hing es mit einem Nachbarwort zusammen („General- und Vorsorgevollmacht“, „Strom- und Gasrechnung“,
  „Haftpflicht-/Hausratversicherung“), blieb ein Bruchstück stehen: „Vollmacht General- und“. Jetzt bleibt die Kennung
  dann ganz und ersetzt die Dokumentart: „Name – General- und Vorsorgevollmacht“. Einzelne Wörter wie
  „Ersatzteilrechnung 60565557“ und Kennungen, die mit der Dokumentart beginnen („Lohnabrechnung 10/2026“), bleiben wie
  bisher.
- **Spiegelbildliche Dokumente sind keine Dublette:** Zwei Vollmachten in Gegenrichtung (Vollmachtgeber und
  Bevollmächtigter vertauscht) tragen dieselben Geburtsdaten, Postleitzahlen und dasselbe Datum. Hatten beide mindestens
  fünf Zahlen, waren die Mengen gleich und die zweite galt als Kopie der ersten (seit 0.7 griff nur die Mindestzahl).
  Jetzt müssen die gemeinsamen Daten auch in derselben Reihenfolge stehen; eine Kopie behält sie, ein spiegelbildliches
  Formular nennt die Person des Dokuments zuerst. Beträge und andere Zahlen zählen dafür nicht, zwei OCR-Lesungen nehmen
  Tabellenspalten manchmal in anderer Reihenfolge.

## [0.11.0] - 2026-11-14

Garantie in Jahren, Ende aus dem Code (Backlog T-16).

### Hinzugefügt

- **Garantie:** Gibt es ein Zahlenfeld für die Garantie in Jahren (`garantie_jahre_feld`, Vorgabe `Garantie_Jahre`)
  und ein Datumsfeld für ihr Ende (`garantie_bis_feld`, Vorgabe `Garantie_bis`), füllt die KI bei einem Kauf von
  Geräten oder Waren die Jahre: `garantie_standard_jahre` (Vorgabe 2, gesetzliche Gewährleistung), eine längere
  Hersteller- oder Händlergarantie aus dem Text, bei Dienstleistungen, Abos, Versicherungen und Verträgen nichts. Der
  Hinweis steht an der Feldzeile der Nachricht, der System-Prompt bleibt gleich. Nur bei den `garantie_typen`
  (Vorgabe Rechnung, Kaufbeleg, Quittung, Kassenbon; leer = jeder Typ), sonst wird der Vorschlag verworfen.
- **Das Ende rechnet der Code:** Belegdatum + Jahre (Bruchteile in Monaten, 0.5 = 6 Monate, 29.02. + 1 Jahr =
  28.02.). Die KI bekommt das Feld nicht mehr angeboten; ohne Jahre wird es entfernt.
- **Täglicher Abgleich `CLASSIFY_GARANTIE=1`** (mit `CLASSIFY_DRY=1` nur zeigen): liest alle Dokumente mit einem der
  beiden Felder und stellt das Ende per Massenbearbeitung nur dieses Felds richtig — so folgt es einer Änderung von
  Jahren oder Datum von Hand. Ein gescheiterter Schreibzugriff hält die übrigen nicht auf, der Lauf endet dann mit 1.
- **`garantie_aktiv`** (Vorgabe an): aus = alles wie bisher. Ohne beide Felder ändert sich ebenfalls nichts; eine
  Installation mit nur einem Ende-Feld behält es als gewöhnliches Feld.

## [0.10.1] - 2026-11-14

### Behoben

- **Rolle mit Nummer:** „Hausverwaltung VE 38“ (Messung an einem alten Fall der Installation, Soll: die
  Wohnungsgenossenschaft) bestand die Namensregel von 0.10.0, weil „VE“ und „38“ keine Rollenwörter sind. Zahlen und
  Kürzel bis zwei Zeichen tragen jetzt keinen Namen: bleibt sonst nur eine Rolle, wird nicht angelegt. „O2 Telefonica“
  und „DB Regio“ bleiben Namen; über die 268 Korrespondenten der Installation weiter keiner gesperrt.

## [0.10.0] - 2026-11-14

Allerweltsnamen, die Marke im Trace statt als Tag, ein KI-Knopf für Stammdaten und der Eingang mit Archiv
(Backlog T-15).

### Hinzugefügt

- **KI-Knopf im Korrespondenten-Dialog** („KI: Stammdaten aus den Dokumenten vorschlagen“): paperlaiss liest die
  Dokumente des Korrespondenten, die der Nutzer sehen darf (die neuesten 30, Briefkopf und Fuß), fragt die KI einmal
  und prüft jeden Wert mit den Regeln der automatischen Erfassung gegen den Text seines Dokuments — nur, was wörtlich
  dasteht, keine eigene Kennung irgendeines Kontos (`eigene_kennungen`, `konten`), keine Personalnummer, kein Wert
  eines anderen Korrespondenten, IBAN mit Prüfziffer. Die Vorschläge stehen mit Haken und Quelle („Dokument 1234“) im
  Dialog; ein Ersatz für eine schon gefüllte Adresse oder einen Kontext ist nie vorab angehakt. „Übernehmen“ trägt
  ein, gespeichert wird erst mit „Save“. Panel: `POST /knopf/korrespondent/<id>/vorschlag`; Klassifizierer:
  `CLASSIFY_STAMMDATEN=<id>` (schreibt nichts). Erster Browser-Test des Repos (`tests/test_browser.py`, headless
  Chrome mit dem echten Knopf-Skript).
- **`allerweltsnamen`** und **`korrespondent_min_zeichen`** (Vorgabe `[]` und `3`): Ein neuer Korrespondent entsteht
  nie aus einer Rolle oder Funktion („Arbeitgeber“, „Personalabteilung“, „Die Krankenkasse“, „Vermieter (…)“;
  eingebaute Liste plus diese Wörter oder ganzen Namen), einem Platzhalter („unbekannt“) oder zu wenigen Zeichen
  („PA“; mit Rechtsform oder Ziffer gilt ein kurzer Name, „bc GmbH“, „O2“). Dann bleibt das Dokument ohne
  Korrespondent und bekommt den Prüfhinweis `allerweltsname`.
- **`konten.<user>.tags`**: Tags, die jedes Dokument dieses Kontos bekommt (mit `kennungen_je_konto`) — etwa der
  Personen-Tag für Uploads über die Weboberfläche; Paperless-Workflows können nicht nach Besitzer filtern.
- **Eingang mit Archiv** (`deploy/eingang/eingang.py`, `eingang`/`archiv`): Nur der Eingangsordner wird importiert;
  nach dem Konsum (Erfolg oder Dublette) wandert die Datei nach `Archiv/<JJJJ.MM.TT> <Originalname>` (Tag des Imports
  in `zeitzone`, Vorgabe Europe/Berlin; belegt → „ (2)“), ein Fehlschlag bleibt mit `<name>.fehler.txt` liegen und
  wird erst nach einer Änderung oder dem Löschen der Notiz neu versucht. `tags` je Konto gehen mit dem Upload.
  Ohne `archiv` bleibt das alte Verhalten (löschen, `_Fehler/`). `eingang.py` hängt ab jetzt als siebte Datei am
  Release (mit `SHA256SUMS` und Beglaubigung), damit eine Installation genau die Release-Fassung ausrollt.
- **`CLASSIFY_WIE_IMPORT`** und **`eval.py --wie-import`**: Titel, Korrespondent, Typ, Datum und Felder ausblenden,
  als käme das Dokument gerade an. Ohne das stand der schon korrigierte Wert als „bisheriger Korrespondent“ im Prompt,
  und ein Treffer belegte nichts.

### Geändert

- **Marke im Trace** statt Tag: Mit leerem `marker_tag` setzt paperlaiss keinen Tag mehr; „schon klassifiziert“
  steht als `klassifiziert` im Trace des Dokuments, ein späterer abgebrochener Lauf behält die Marke. Mit gesetztem
  `marker_tag` bleibt alles wie bisher.
- Ein Mail-Abruf, der bisher den ersten Lauf mit dem Marker-Tag blockte, übergibt Mail-Kontext und Absender
  besser gleich beim Upload (`custom_fields` von `post_document` als `{Feld-ID: Wert}`): Paperless setzt sie vor dem
  Post-Consume-Skript, der erste Lauf klassifiziert schon mit dem Kontext.

### Behoben

- **Erfundener Klammerzusatz:** „AVG (Albatros Versicherungsdienst GmbH)“ wurde neu angelegt, obwohl „AVG“ existierte
  und der Text die Langform nicht druckt. Ein Klammerzusatz, der nicht im Text steht, fällt jetzt vor dem Abgleich weg
  (außer der ganze Vorschlag ist schon ein bekannter Name oder Alias).

- **Messung:** Namensregel über die 268 Korrespondenten einer Installation: kein vorhandener Name gesperrt, die vier
  später von Hand gelöschten Kunstnamen schon. Lohnabrechnungen mit Krankenkasse im Text (ein alter Befund: Krankenkasse
  statt Arbeitgeber) mit 0.9.0 wie beim Import: 11 von 11 Läufen beim Arbeitgeber, kein Code nötig. 24 Mutanten rot.

## [0.9.0] - 2026-11-13

Lohnabrechnungs-Datum im Code statt durch die KI und USt-ID nur aus dem Text (Backlog T-14).

### Hinzugefügt

- **`monatsletzter_typen`** (Vorgabe `[]`): Bei diesen Typen (etwa „Lohnabrechnung“) ist das Datum der letzte Tag
  des Abrechnungsmonats, entschieden im Code. Der Monat kommt aus „Abrechnungsmonat …“ bzw. „Abrechnungszeitraum …“
  (auch wenn das OCR Etiketten und Werte als Spalten schreibt), aus dem Feld „Monat/Jahr 8 / 99“ alter Abrechnungen
  oder aus „Abrechnung für <Monat> <Jahr>“ — nie aus einer Zeile „Rückrechnung März 2022“. Ein Ausstellungsdatum mit
  Etikett („Erstellungsdatum“, „Datum“, „wurde am … erstellt“, „<Ort>, den“) bleibt; ein Datum aus einer Liste
  („03.10.2022 - 03.10.2022: Feiertag“) ist keines. Anlass: Die KI schlug in 43 von 67 Abrechnungen den Monatsersten
  vor und bei Rückrechnungen den korrigierten Monat. Gemessen an derselben Sollliste: 19 → 67 von 67; über den Bestand
  einer Installation (286 Abrechnungen) 132 Daten korrigiert, kein Monat verschoben.

### Behoben

- **USt-ID aus dem Prompt.** Das Modell übernahm die USt-ID eines Kandidaten aus dem Prompt (die Konzernmutter), die auf
  den Briefen der Tochter nicht steht; jeder Brief bekam den Hinweis „gehört schon zu …“. Eine USt-ID wird jetzt nur
  gelernt (und nur gemeldet), wenn sie im Text steht (`kennung_im_text`).

## [0.8.0] - 2026-11-13

Lehren aus einer vierten Durchsicht (Backlog T-13): gelochte Rückseiten im Duplex-Scan, Papierscans digitaler
Originale, Einzelbriefe aus einer Sammelmappe, Kundennummern als Liste, Namensvarianten bei der Neuanlage.

### Sicherheit

- Panel: `opentelemetry-api` 1.45.1 → 1.45.2 (CVE-2026-126360, von `pip-audit` im PR gefunden; über fastapi).

### Behoben

- **Gelochte leere Rückseiten** (`leerseiten.py`). Die Lochung (zwei runde, dunkle Flecken, gut 5 mm, rund 11 mm vom
  Rand) galt als Inhalt; keine der 41 leeren Rückseiten eines Stapels fiel weg, und Original und Scan hatten danach
  verschiedene Seitenzahlen. Jetzt zählen bis zu vier runde oder ovale, gefüllte Flecken von 4–9,5 mm mit der Mitte
  höchstens 25 mm vom Blattrand nicht als Inhalt. Gemessen an den 298 Seiten des Stapels und der Gegenstücke: 40 von 41
  leeren Seiten fallen (die letzte trägt einen Randstrichcode), keine der 257 Seiten mit Inhalt.
- **Einseitiger Papierscan eines digitalen Originals.** Ein Lohnzettel hat rund 55 Kennzahlen, das OCR verliest eine
  oder zwei; Teilmenge und T-12-Regel (erst ab zwei Seiten) griffen nicht. Jetzt gilt die OCR-Regel auch für eine
  Seite, wenn die abweichenden Zahlen nach Lesefehlern aussehen: Jede Zahl der einen Seite hat auf der anderen einen
  nahen Zwilling (höchstens zwei Ziffern anders, ab sechs Ziffern auch abgeschnitten), der Rest der anderen bleibt in
  der Toleranz. Ein Serienbrief mit eigener Nummer (T-11) bleibt keine Kopie.
- **Teilkopie aus einer Sammelmappe.** Verglichen wurde nur die erste Anrede des längeren Dokuments; jetzt jede
  (`anreden`).
- **Kundennummer als Liste.** „007/200/73702/1, 73702/1, 1160/Werkstatt ET AVG“ wurde als ein Wert gelernt. Jetzt wird
  geteilt (`kennungs_teile`), jeder Teil einzeln geprüft; eine Kostenstelle („Kostenstelle“, „Kst.“) wird nie gelernt.
- **Namensvarianten bei der Neuanlage.** Die Kandidaten für Pass 2 wurden nur nach dem Namen gewählt, nicht nach den
  Aliasen (`namens_aehnlichkeit`): „abel Prozessdienste GmbH“ (OCR ohne T, Alias „Tabel Prozessdienste“) wurde neu
  angelegt. Und ein Vorschlag, der mit dem ganzen Namen eines Kandidaten beginnt („Deutsche Bank Privat- und
  Geschäftskunden AG“ → „Deutsche Bank“, ab zwei Wörtern), besteht jetzt die Namensregel; zuordnen tut weiter Pass 2.

- **Messung** (Kontrolllauf trocken auf der Installation des Anlasses, 78 Zweitscans und Teilkopien im Stapel):
  0.7.0 erkannte 47, 0.8.0 erkennt 54 (sechs einseitige Papierscans, ein doppelter Kontoauszug, ein Arbeitsvertrag in
  der Sammelmappe). Mit den Rückseiten entfernt, wie es der Import künftig tut, kommen die 15 mehrseitigen dazu (69).
  Offen: ein Scan mit einer in drei Ziffern verlesenen Zahl, zwei Lohnsteuerbescheinigungen mit schlechtem OCR, eine
  Einzelseite eines Kontoauszugs und fünf Briefe mit weniger als acht Kennzahlen. Über alle rund 1.700 Dokumente:
  neu nur diese Paare, kein Fehlalarm.

## [0.7.0] - 2026-11-13

Lehren aus einer dritten Durchsicht eines Stapelscans (Backlog T-12): Zweitscans, Abrechnungsmonate, Datum auf
Lohnabrechnungen, Währungen, die eigene Anschrift in den Stammdaten, fremde Personen, Upload-Konten beim Routing.

### Behoben

- **Zweitscan als Dublette.** Zwei OCR-Lesungen desselben Papiers lesen je andere Zahlen falsch, keine Menge enthält
  die andere; elf erneut gescannte Steuerbescheide fand der Kontrolllauf nur zu vier. Jetzt gilt bei Dokumenten ab zwei
  Seiten auch: beide mit mindestens 15 Kennzahlen, 88 % der kleineren und 75 % der Vereinigung gemeinsam, und keine der
  abweichenden ist ein Datum oder ein Abrechnungsmonat (dort unterscheiden sich zwei Fassungen eines Formulars).
  Gemessen über rund 1.400 Dokumente einer Installation: unter den mehrseitigen Paaren nur die Zweitscans. Einseitige
  bleiben streng (ein Serienbrief darf eine eigene Nummer tragen, T-11).
- **Abrechnungsmonat zählt.** Zwei Korrekturabrechnungen desselben Tags für Januar und März galten als Dublette.
  `kennzahlen` nimmt jetzt „MM.JJJJ“ bzw. „MM/JJJJ“ (nicht als Schwanz eines vollen Datums) als `MM/JJJJ` auf.
- **Dublette braucht Zahlen auf beiden Seiten.** Zwei Vollmachten in entgegengesetzter Richtung teilten drei Daten und
  eine Postleitzahl und galten als Kopie. Das Gegenstück braucht jetzt ebenfalls mindestens fünf Kennzahlen.
- **Datum auf Lohnabrechnungen.** Sie tragen nur den Abrechnungsmonat („Monat/Jahr 8 / 99“, „12/1998“, „März 2005“);
  der Vorschlag „letzter Tag des Monats“ stand nicht im Text und wurde verworfen, 15 Abrechnungen behielten den
  Importtag. Jetzt belegt Monat und Jahr den ersten oder letzten Tag dieses Monats (`monat_belegt`).
- **Währung.** Jeder Betrag wurde EUR, auch DM-Beträge, und „2.004,98“ wurde zu „2.004“. Jetzt bleibt die Währung des
  Dokuments (ISO-Code oder Zeichen, DM → `DEM`), deutsche Tausenderpunkte und Vorzeichen werden richtig gelesen; das
  Prompt-Beispiel nennt `DEM1620.20`.
- **Eigene Anschrift als Adresse eines Gegenübers.** Der Empfängerblock (die eigene Anschrift) stand bei acht
  Korrespondenten, weil „Musterstr. 5“ und „Musterstraße 5“ verschiedene Werte waren. Adressen werden jetzt nach Straße
  und Hausnummer verglichen (`strassen`); steht die Straße am Eintrag einer eigenen Person, wird sie nicht gelernt.
- **Personalnummer mit zerrissenem Etikett.** Das OCR las „Persona Inummer“; die Nummer darunter wurde als
  Kundennummer gelernt. Das Etikett erlaubt jetzt ein abgetrenntes, als I/1/| gelesenes „l“.
- **Krankenkasse in Komposita.** „BUNDESKNAPPSCHAFT“ passte nicht auf `\bKnappschaft`, vier Lohnabrechnungen und
  SV-Meldungen bekamen die Knappschaft als Korrespondenten. Vorgabe jetzt `\w*Knappschaft`.

### Hinzugefügt

- **`fremde_namen`** (Vorgabe `[]`, je Konto auch `konten.<Benutzer>.fremde_namen`): Nennt ein Text einen dieser Namen
  und keine eigene Person, gibt es den Prüfhinweis `fremde_person` (Lauf und Kontrolllauf). Anlass: Steuerbescheide und
  Lohnabrechnungen einer früheren Partnerin in einem Stapelscan.
- **Routing: Upload-Konten** (`PANEL_ROUTE_UPLOADERS`). Ein Dokument, das noch dem Upload-Konto eines Scanners gehört,
  wird wie ein Dokument der Zentrale übergeben. Bisher wurde es nur geteilt und blieb beim Upload-Konto, wenn der
  Scanner nach dem Hochladen das Netz verlor (zehn Scans).

- **Messung:** Paare des Stapels (14 Zweitscans, 2 Teilkopien, 16 ähnliche, aber verschiedene Dokumente): Dublette
  vorher 6/14, nachher 12/14 (offen: ein Paar, bei dem das OCR ein Datum verlas, und ein einseitiger Zweitscan),
  Fehlalarme vorher 3, nachher 0. Über rund 1.400 Dokumente alle Paare gleicher Seitenzahl: neu gefunden die sechs
  mehrseitigen Zweitscans und ein doppelter Lebenslauf, weggefallen vier Fehlalarme (Korrekturabrechnungen,
  Vollmachten). Teilkopien mit verlesenen Zahlen bleiben unerkannt (ohne Seitengrenzen im Text nicht sicher, eine
  tolerante Regel brachte drei Fehlalarme).

## [0.6.2] - 2026-11-13

Nur das Panel-Abbild: neuere Abhängigkeiten. Klassifizierer und Panel-Verhalten unverändert.

### Geändert

- **TinySesam 0.25.5** (vorher 0.25.3 auf `main`, im Abbild v0.6.1 noch 0.25.1). Keine Schema-Änderung: Die Konten-Datenbank
  des Panels steht seit 0.25.0 auf Schema 16 (`SCHEMA_VERSION` in 0.25.1 bis 0.25.5 unverändert). Darüber hinaus ändern
  0.25.1 bis 0.25.5 vor allem das Gateway (B-5, B-6, B-7) und dessen Abbild, dazu einige Log- und Fehlertexte sowie die
  Passkey-Dialoge (jetzt Englisch bzw. nach `lang`). Ein Rückweg auf v0.6.1 braucht deshalb keine Sicherung, nur den
  alten Tag.
- **pypdf 7.0.0** (vorher 6.21.4, Dependabot #178) und weitere Updates aus Dependabot seit v0.6.1.

### Behoben — Dependabot konnte die Generalprobe-Ziele nicht heben

- `.github/generalprobe/` → `tools/generalprobe/`. Unter `.github/` darf Dependabot für docker-Dateien keinen PR anlegen
  („The request contains invalid or unauthorized changes“, belegt bei TinySesam am 2026-11-12 und einem weiteren Repo am
  2026-11-05). Hier lief es bisher nur nicht auf, weil kein Update anstand. `release.yml` liest von der neuen Stelle;
  `tests/test_repo.py` wird rot, wenn ein docker-Eintrag in `dependabot.yml` wieder nach `.github/` zeigt.

## [0.6.1] - 2026-11-12

Nur das Panel-Abbild: neue Python-Linie und aktueller Debian-Sicherheitsstand. Klassifizierer und Panel-Verhalten unverändert.

### Sicherheit

- **Panel-Abbild auf Python 3.15.2** (vorher 3.14.10): Basis `python:3.15-slim@65a65fc…`, neueste stabile Linie. Der Abbild-Bau zieht jetzt die Pakete aus trixie-security nach (`apt-get upgrade`), das Basisabbild hinkt hinterher. Gemessen mit syft 1.54.0 und grype 0.120.0 über die SBOM: v0.6.0 hatte 0 kritische und 5 hohe Funde (apt, libapt-pkg, zlib1g ×2, Python CVE-2026-119170), jetzt 0 und 0.
- `uvicorn[standard]` → `uvicorn` plus `httptools` und `uvloop` (uvicorn nimmt beide von selbst, der Server verhält sich wie vorher). `[standard]` zog außerdem pyyaml, watchfiles, websockets und python-dotenv, die das Panel nicht nutzt; pyyaml 6.0.3 hat kein Wheel für CPython 3.15. pydantic 2.14.3 (core 2.50.4) und httptools 0.9.0 bringen ihre 3.15-Wheels mit.

### Geändert

- **Dependabot prüft das Basisabbild täglich.** Die Wartezeit (cooldown) des docker-Ökosystems zählt ab dem letzten Push des Tags auf Docker Hub, und `python:3.x-slim` wird alle paar Tage neu gepusht. Der Monatslauf fand am 2026-11-07 jeden Kandidaten in der Wartezeit („Skipping tag … due to cooldown period“) und behielt den alten Digest. Die drei Tage Wartezeit bleiben.

## [0.6.0] - 2026-11-12

Lehren aus einer zweiten Durchsicht aller gut 700 Dokumente einer Person (Backlog T-11). Gemessen an der Sollliste dieser Durchsicht (123 Dokumente, Trockenlauf ohne OCR, je zwei Läufe 0.5.0 gegen 0.6.0): Korrespondent 122/121 → 122/121, Typ 116/119 → 119/118, Datum 121/121 → 121/121 — gleich im Rahmen der Schwankung (Arbeitsvertrag/Vertrag, Urkunde/Bescheinigung; ein Korrespondent, der in beiden Fassungen je nach Antwort auf die Rückfrage wechselt). Gezählt in denselben Läufen: IBAN-Feldwerte mit falscher Prüfziffer 7/8 → 0/0, „Vorsorge“ und „Versicherungen“ zusammen 18/17 → 1/1. Der Kontrolllauf über alle Dokumente der Person meldet die zwei Fehlalarme nicht mehr (Seitenkopf auf 13 Seiten, überlange Seite), behält alle 7 echten Befunde und findet zwei Teilkopien (eine bisher übersehen, eine zweite Fassung mit einer Seite mehr).

### Behoben

- **IBAN nur mit gültiger Prüfziffer und wie gedruckt.** Ein Feld, dessen Name „IBAN“ enthält, nimmt nur eine IBAN mit gültiger Prüfziffer (ISO 13616, mod 97) und Länge ihres Landes, die so im Text steht. Die KI setzte IBANs aus Bankleitzahl und Kontonummer alter Lohnabrechnungen zusammen (53 Feldwerte auf einer Installation). Dieselbe Prüfung gilt für die Stammdaten.
- **Keine Personal- oder Abrechnungsnummer als Vertrags-/Rechnungsnummer oder Aktenzeichen.** Ein Kennungsfeld (Text, Zahl) nimmt keine Personalnummer und keinen Wert, der eine als Teil enthält („611 7437/ 40/88901“ bei „Pers.-Nr. 88901“). Bei den Typen aus `arbeitgeber_typen` füllt die KI die Felder aus `arbeitgeber_ohne_felder` (neu, Vorgabe Vertragsnummer, Rechnungsnummer, Aktenzeichen) nie: die Nummern im Kopf einer Lohnabrechnung gehören zur Abrechnung (37 Lohnabrechnungen). Ein verworfener Vorschlag lässt das Feld, wie es war (Trace `fields_verworfen`, Logzeile `felder-verworfen`).
- **Dubletten auch zwischen Scan und Original, Teilkopien.** Eine Dublette verlangt nicht mehr genau dieselben Zahlen: es reicht, wenn die eines Textes die des anderen bis auf wenige enthalten (die OCR verlor zwei von 17). Neu ist der Befund **Teilkopie**: ein Dokument mit weniger Seiten, dessen Zahlen (mindestens 8) alle in einem längeren stehen. Kandidaten kommen außer aus „ähnliche Dokumente“ aus einer Inhaltssuche nach den zwei größten Beträgen — die Ähnlichkeitssuche von Paperless liefert nach Löschungen bis zum nächsten Reindex gar nichts.
- **Stammdaten: nichts Eigenes, nichts Fremdes.** Nicht gelernt wird ein Wert, der am Eintrag einer eigenen Person steht (alle Namen aus `eigene_kennungen.namen`, nicht nur der Besitzer), und eine Kundennummer, die schon bei einem anderen Korrespondenten gespeichert ist (die Personalnummer des Arbeitgebers beim Finanzamt, die eigene Kontonummer bei vier Gegenübern). Der Eintrag einer eigenen Person bekommt keine Kennungen mehr. Beides ist kein Prüfhinweis.
- **Kontrolllauf ohne zwei Fehlalarme.** Eine Zeile, die höchstens einmal je Seite vorkommt, ist ein Seitenkopf, keine OCR-Schleife (13 Seiten „Kontenanzeige-Druck“); die Wortschleife ohne Zeilenumbrüche greift nur ohne Zeilenstruktur oder bei kleinem Wortschatz. „Seite x van/v0n y“ zählt wie „von“, und sind alle Seiten 1 … y genannt, fehlt nichts (eine überlange Seite mit zwei Seiten darin).

### Hinzugefügt

- `tag_ausschluss`: Tags, die andere ausschließen, `[{"tag": "Vorsorge", "ohne": ["Versicherungen"], "ausser_text": ["Berufsunfähigkeit", "\\bBU\\b", "Unfall"]}]`. Steht der erste Tag am Dokument oder schlägt die KI ihn vor, fallen ihre Tags aus „ohne“ weg, außer ein Muster steht im Text (Trace `tags_verworfen`). Eine schärfere Tag-Beschreibung hatte nicht gewirkt.
- `eval.py` hält je Lauf Felder, Tags, Befunde und Stammdaten der Trockenlauf-Ausgabe fest (`roh`); der Trockenlauf gibt dafür `fields_verworfen`, `tags_verworfen` und `stammdaten` aus, `fields` ist schon gefiltert.

## [0.5.0] - 2026-11-12

Lehren aus der Durchsicht eines Stapelscans von gut 400 Altdokumenten (Backlog T-10). Gemessen an einer Sollliste aus den Korrekturen des Tages (125 Dokumente, Trockenlauf, ohne OCR): Korrespondent 118 → 122, Typ 113 → 115 (davon Schwankung Arbeitsvertrag/Vertrag), Datum unverändert 123. Der Kontrolllauf fand im selben Stapel (419 Dokumente) alle 6 von Hand als kaputt markierten Dokumente (drei leer, drei mit fehlender Seite) und einen weiteren Kandidaten („Seite 2 von 2“ bei einer Seite).

### Behoben

- **Erfundener OCR-Text ersetzt nie den Inhalt.** Auf leeren Seiten erfand Mistral-OCR Text (50× dieselbe Formelzeile, ein sinnloser Satz in Schleife), und der ersetzte den Text, den Paperless gelesen hatte. Wiederholungsschleifen gelten jetzt als erfunden (`wiederholung`); erfundene Seiten fehlen im OCR-Text, ein erfundener Gesamttext wird verworfen. Ein Dokument ohne Text wird, wo Ghostscript und `leerseiten.py` neben dem Skript liegen (Paperless-Container), vor der OCR auf leere Seiten geprüft und dann gar nicht erst gelesen. Bleibt kein Text, markiert der Lauf das Dokument, statt still abzubrechen.
- **Überlast.** Mistral-Pausen 5/15/30/60/120 s (vorher bis 60 s: zwei Dokumente blieben nach einem zweiminütigen 503 unklassifiziert). Lesezugriffe auf Paperless werden bei 429/502/503/504 und Netzfehlern wiederholt, PATCH bei 429/5xx, POST nur bei 429/503 (nach 502/504 könnte er angekommen sein); Schreibzugriffe nach einem Netzfehler nie blind. Bricht ein Lauf trotzdem an einem Ausfall ab, bekommt das Dokument den `unsicher_tag` (und mit `pruef_notiz` eine Notiz).
- **Alias statt neuer Korrespondent.** Nennt die KI einen Namen, der eindeutig Alias eines Korrespondenten ist, wird dieser zugeordnet (`alias='…'` im Log); bisher legte der Lauf einen neuen an, obwohl die Vorsuche ihn über genau diesen Alias gefunden hatte.
- **Krankenkasse oder eigene Person ist nicht der Aussteller.** Nennt die KI bei einem Typ vom Arbeitgeber (`arbeitgeber_typen`, Vorgabe Lohnabrechnung, Gehaltsabrechnung, Lohnsteuerbescheinigung, Meldebescheinigung zur Sozialversicherung, Arbeitsbescheinigung) eine Krankenkasse/Einzugsstelle (`einzugsstellen_muster`) oder eine eigene Person, fragt der Lauf in derselben Unterhaltung nach dem Aussteller. Ohne verwertbare Antwort setzt er keinen Korrespondenten und markiert („einzugsstelle“/„eigene_person“); die Absenderdaten aus Pass 1 werden dann nicht gelernt.
- **Frankiervermerk ist kein Absender.** „DV 08.22 0,85 Deutsche Post“ im Adressfeld wird für die Vorsuche und den Prompt durch „[Frankiervermerk]“ ersetzt.
- **Personalnummer im Tabellenkopf.** Steht „Personal-Nr.“/„P.-Nr.“ im Kopf einer Tabelle und die Nummer eine Zeile darunter in derselben Spalte, gilt sie ebenfalls als Personalnummer und wird nicht als Kundennummer gelernt.
- **Upload-Konten.** Für Dokumente der `technische_konten` (Scanner, Mail-Abruf) gelten alle eigenen Namen als „wir“; bisher war beim Import das Upload-Konto „wir“, und der spätere Besitzer wurde Korrespondent.
- Die Aktivität im Panel zeigt den Korrespondenten auch bei `alias=` und `gewählt=`.

### Hinzugefügt

- **Kontrolllauf** `CLASSIFY_KONTROLLE=<ids>` (z. B. `1439-1859,1900`, mit `CLASSIFY_DRY=1` nur anzeigen): die Prüfungen ohne KI über vorhandene Dokumente — leer, erfundener Text, fehlende Seiten („Seite x von y“, „Fortsetzung nächste Seite“ am Ende), Dublette, eigene Person, Krankenkasse auf Arbeitgeber-Typen. Markiert mit `kaputt_tag`/`unsicher_tag` und (mit `pruef_notiz`) einer Notiz; sonst ändert er nichts.
- `kaputt_tag`: eigener Tag für kaputte Scans (leer, fehlende Seiten, erfundener Text); leer = `unsicher_tag`.
- `pruef_notiz`: der Grund eines Prüfhinweises als Notiz am Dokument („paperlaiss: prüfen — …“), je Wortlaut einmal.

## [0.4.0] - 2026-11-11

### Behoben

Lehren aus einer großen Nacharbeit (Backlog T-9): alle 101 „KI-unsicher“-Markierungen eines Stapels waren Fehlalarme, und eigene Kennungen landeten in den Stammdaten fremder Korrespondenten.

- **Eigene Kennungen nicht mehr als Stammdaten gelernt.** Eine neue IBAN oder Telefonnummer, die auf Dokumenten von mindestens drei Korrespondenten steht (Inhaltssuche in Paperless, `VERBREITET_AB`), gilt als wahrscheinlich eigene: Sie wird nicht gespeichert, und „gehört schon zu …“ meldet sie nicht mehr als Widerspruch. Anlass: Die eigene IBAN fehlte in `eigene_kennungen`, wurde bei einer Krankenkasse gelernt, und jede Lohnabrechnung kam danach in „Prüfen“. Die Suche läuft vor der Sperre auf `correspondents.json`.
- **Personalnummer ist keine Kundennummer.** Steht „Personal-Nr.“/„Personalnummer“ im Wert oder direkt vor der Nummer im Text, wird sie nicht als `kundennummer` gespeichert, und die Vorsuche übergeht eine früher gespeicherte. Der Prompt nennt sie nicht mehr als Kennnummer. Das kehrt die Regel aus 0.1.0 um (Personalnummer als Kennnummer des Arbeitgebers).
- **Sammeldokument nicht bei Kontoauszügen.** Für die Typen in `sammeldokument_ausser_typen` (Vorgabe Kontoauszug, Kreditkartenabrechnung) entfällt der Hinweis; dort stehen naturgemäß die Kennungen vieler Gegenüber.
- **Dublette nicht bei Serienbriefen.** Eine Dublette verlangt jetzt dieselben Beträge, Daten und Nummern (statt Jaccard ≥ 0,85) und dieselbe Anrede. Ein Serienbrief an andere Empfänger unterscheidet sich in der Anrede oder einer Nummer.
- **Eigene Person als Korrespondent wird geprüft.** Ist der Korrespondent eine der eigenen Personen (`eigene_kennungen.namen`, nur Personennamen) und der Typ keiner aus `eigene_typen` (Vorgabe Bewerbung, Lebenslauf, Anschreiben, Brief, Kündigung, Antrag, Widerspruch, Vollmacht, Erklärung, Notiz), kommt der Lauf in „Prüfen“, statt die Zuordnung still zu übernehmen. Anlass: Bei Formularen nahm die KI den Empfänger.
- **Kein Datum im Text wird geprüft.** Bleibt das Datum mangels belegtem Dokumentdatum der Importtag, kommt der Lauf mit Grund in „Prüfen“, statt still das Importdatum zu behalten.
- **Ein erneuter Lauf räumt auf.** Was der vorige Lauf selbst gesetzt hat (neu im Trace: `tags_gesetzt`, `fields_gesetzt`), nimmt der nächste zurück, solange es unverändert steht und laut Änderungshistorie seitdem kein Benutzer die Klassifizierung geändert hat; die KI sieht diese Werte nicht mehr als „aktuell“. Reservierte und Personen-Tags (`PANEL_ROUTE_PERSONS`) bleiben immer, ohne lesbare Historie bleibt alles. Bisher fügte ein erzwungener Lauf nur hinzu: Tags und Felder eines Fehllaufs blieben stehen.

## [0.3.1] - 2026-11-11

### Behoben

- `POST /route` schreibt den Besitzer nur noch, wenn er sich ändert. Beim Freigeben ging bisher der gelesene Besitzer mit in den PATCH. Gab ein anderer Client das Dokument zwischen Lesen und Schreiben weiter (ein Uploader, der direkt nach dem Import den Besitzer setzt), machte das Routing die Übergabe rückgängig, und das Dokument blieb beim Uploader. Test `race: a stale owner is not written back`; die alten Prüfungen „owner stays“ hielten genau dieses Verhalten fest.

## [0.3.0] - 2026-11-10

### Hinzugefügt

- `POST /route`: Routing nach Personen-Tags mit Blick auf den Besitzer, Ziel eines Paperless-Webhooks. Ein Dokument des Hubs mit einem Personen-Tag geht an die Person über (der Hub behält Sehen und Ändern), das Dokument eines anderen Kontos wird für die getaggte Person freigegeben. Paperless-Workflows können nicht nach dem Besitzer filtern. Einstellung über `PANEL_ROUTE_PERSONS`, `PANEL_ROUTE_HUB`, `PANEL_ROUTE_TOKEN`; ohne Token oder Personen antwortet der Endpunkt 503.

## [0.2.0] - 2026-11-07

### Geändert

- Ablauf und Lauf-Popup zeichnen die Kette mit dem C22-Baustein `ol.flow` statt mit eigenen Pfeilen.
- C22 auf den Stand von `main` nachgezogen (Pack vega, `c22.js`).
- `scripts/vendor-c22.sh` holt den Lizenztext der Schrift (`OFL.txt`) aus C22.
- Der Verlauf auf der Aktivitätsseite ist ein C22-Diagramm statt eigener Balken. Ein Klick filtert weiter nach dem Tag, jetzt auch per Tastatur; statt des Browser-Titels zeigt ein Hinweisfeld die Zahlen.
- Die Textvorschau bei Eingabe und Ausgabe kommt aus C22 (`.text-clamp`), die eigene Klemme ist entfernt.
- Regeln und Feldtabellen im Ablauf brechen um, statt seitlich zu scrollen. Am Handy war die Spalte „Dann“ sonst nicht zu sehen.

## [0.1.2] - 2026-11-04

### Geändert

- Testkit 0.40.0: Text-Schnellweg im pre-push vor ci-local, Auto-Merge-Vorlage mit `create-github-app-token` v3.3.0.

### Sicherheit

- pypdf 6.21.4 (Panel-Abbild) und Boden `pypdf>=6.21.4` in `pyproject.toml`: 6.21.2 und 6.21.3 tragen
  CVE-2026-119203 bis -119209, das Schwachstellen-Tor (`audit`) war rot.
- joserfc 1.7.6 im Panel-Abbild (kam über tinysesam/authlib als 1.7.5): CVE-2026-119284.

## [0.1.1] - 2026-10-30

### Sicherheit

- Panel-Abbild auf `python:3.14-slim` mit Python 3.14.10 (vorher 3.14.8): CVE-2026-115557 (kritisch, CPython).
  Sonst unverändert; die Skripte als Anhänge sind byte-gleich mit 0.1.0.

## [0.1.0] - 2026-10-30

Erster veröffentlichter Stand. Die Versionsnummer 0.1.0 stand seit dem Bootstrap (2026-07-12) in
`pyproject.toml`, wurde aber nie getaggt; dieser Release nimmt alles seitdem auf. In `0.x` darf
MINOR brechen — die Brüche gegenüber dem Bootstrap stehen unter „Upgrade-Hinweise“.

### Hinzugefügt — Überblick

- **Klassifizierer** (`classify.py`, stdlib-only, `POST_CONSUME_SCRIPT`): eine KI-Unterhaltung für
  Typ, Titel, Datum, Felder und Korrespondent, geerdet gegen den Bestand; JSON-Schema-Antwort,
  Prompt-Caching, OCR-Fallback mit Regeln, Stammdaten der Korrespondenten, eigene Firma und
  Kennnummern, feste Zuweisungen aus Paperless.
- **Panel** (FastAPI, Abbild `ghcr.io/ollornog/paperlaiss`): Aktivität, Ablauf & Prompt,
  Stammdaten, Nacharbeit mit Sollliste für `eval.py`, Anmeldung über TinySesam (OIDC), unter einem
  Unterpfad (`PANEL_PFAD`), ohne root (uid 1000).
- **Knöpfe in Paperless** ohne Fork: KI, OCR, Export (ein PDF oder einzeln, mit
  Inhaltsverzeichnis), Stammdaten im Korrespondenten-Dialog, Link zum Panel.
- **Vorab-Schritte** (`PRE_CONSUME_SCRIPT`): weiße Seiten entfernen, Mails als Dokument mit Kopf
  und großen Bildern.

### Geändert — Upgrade-Hinweise

- Python **≥ 3.13** für `classify.py` und die Vorab-Skripte (Matrix 3.13–3.15).
- Das Panel läuft als uid/gid 1000: root-eigene Dateien in `scripts/` und `auth/` einmal auf
  1000 umschreiben (Abschnitt „Panel läuft ohne root“ unten).
- Der Vorschlagsmodus ist entfernt; „Neu klassifizieren“ schreibt direkt.

### Hinzugefügt — Release-Weg: Abbild, Skripte als Anhänge, Prüfsummen, Beglaubigung

- Ein Tag `v*` veröffentlicht das Panel-Abbild `ghcr.io/ollornog/paperlaiss:<tag>` für
  `linux/amd64` und `linux/arm64` (genau ein Tag, kein `latest`, Digest in den Release-Notizen).
- Die Skripte, die man in Paperless einhängt (`classify.py`, `vorab.py`, `leerseiten.py`,
  `mailbilder.py`, `10-paperlaiss-knoepfe.sh`, `paperlaiss-knoepfe.js`), hängen als einzelne Dateien
  am Release, mit `SHA256SUMS`.
- Abbild und Anhänge sind über Sigstore beglaubigt (`gh attestation verify … --owner Ollornog`).
  Wer die Identität hält, checkt nicht aus und startet keinen fremden Code (Prüfung in
  `tests/test_repo.py`). Auf jedem Pull Request laufen Bau, Prüfsummen und eine Probe-Beglaubigung
  als Generalprobe.

### Geändert — Python 3.13–3.15 (Testkit 0.37.0)

- Die Matrix fährt 3.13/3.14/3.15, `requires-python` ist `>=3.13` (die letzten drei stable Python-Reihen; 3.15.0 erschien am 2026-10-09).

### Sicherheit

- pypdf 6.21.1 → 6.21.3, Boden in pyproject `>=6.21.2`: drei bekannte Lücken (CVE-2026-115572, -115580, -115585;
  Pflicht-Check `audit` war rot).
- authlib 1.8.0 → 1.9.1 (kommt über tinysesam): sechs bekannte Lücken, ebenfalls im `audit`.
- pypdf 6.19.0 → 6.21.1: fünf bekannte Lücken (CVE-2026-113786, -113792 bis -113795; pip-audit im Pflicht-Check `audit` war seit 2026-10-21 rot und blockierte jeden PR).

### Geändert — Testkit 0.36.3: Text-Schnellweg, Textprüfung, Pins der Auto-Merge-Vorlage

- Ändert ein Stand nur Text von der Erlaubnisliste des Kits (`*.md` in der Wurzel, `docs/`, `backlog/`,
  `changelog.d/`), fährt `scripts/check.sh` nur `tests/test_repo.py` (Hygiene, Links, Anker, Frontmatter) statt der
  vollen Suite; die Pflicht-Checks laufen weiter und melden grün. Entscheidung: `scripts/_nur_text.sh`, im Zweifel
  volle Suite.
- Neue Prüfung auf tote Links und Anker sowie kaputtes Frontmatter in Markdown.
- Dependabot hebt `actions/create-github-app-token` hier nicht mehr (`ignore`): Den Pin besitzt die Vorlage, er
  kommt mit `repokit sync`. Vorher wurde jeder solche PR nie grün.
- Audit-Werkzeuge: certifi 2026.10.19 und uv 0.13.4 (PYSEC-2026-4320/-4321). Die Dependabot-PRs hoben je nur eines
  der beiden, der Pflicht-Check `audit` blieb auf jedem rot.
- Boden von pypdf in pyproject auf `>=6.21.1`: Das Audit prüft auch die niedrigste erlaubte Fassung.
- Panel-Abbild: Pillow 12.3.0 → 13.0.0 (18 CVEs) und certifi 2026.10.19 im Hash-Lock; die Dependabot-PRs dazu blieben am roten Audit hängen.

### Hinzugefügt — Nacharbeit als Sollliste für eval.py (T-6)

- Knopf „Sollliste“ auf der Seite Nacharbeit (`GET /api/nacharbeit/sollliste?tage=`): je Dokument, bei dem ein
  Mensch Korrespondent, Typ oder Datum korrigiert hat, ein Eintrag in der Form von `eval.py` — aus dem jüngsten
  Lauf (ist das Dokument danach neu gelaufen, ist die alte Korrektur überholt). Korrespondent und Typ kommen aus
  dem Stand, den der Mensch stehen ließ; von Hand geleert wird `null`; das Datum nur, wenn es korrigiert wurde.
  Eine `notiz` nennt KI-Wert, neuen Wert und wer. So werden Korrekturen zu Testfällen.

### Behoben — Eigene Ausgangsrechnungen landeten bei der eigenen Firma

- Nennt Pass 1 uns selbst als Korrespondenten, fragt der Lauf in derselben Unterhaltung nach dem Empfänger
  (Adressblock, ohne Anrede); nur bei einem internen Dokument oder ohne genannten Empfänger bleibt es bei uns.
  Die Stammdaten aus Pass 1 beschreiben dann unseren Briefkopf und werden verworfen, übernommen wird nur die
  Anschrift des Empfängers. Gemessen an 14 eigenen Rechnungen: vorher 0, jetzt 13 beim Kunden (die 14. ist
  ein Barverkauf ohne Empfänger). Die Regel im Prompt allein reichte nicht — der Briefkopf wog schwerer.

### Hinzugefügt — Feste Zuweisung auch für Korrespondenten

- Ein Korrespondent mit Zuweisung „Exakt“ oder „Regulärer Ausdruck“ in Paperless gewinnt vor der KI, wenn der
  Text im Dokument steht — wie schon beim Dokumenttyp. Kein neuer Korrespondent, keine Stammdaten der KI
  (sie beschreiben dann den Händler, nicht die Plattform); der Vorschlag der KI bleibt im Trace. Anlass: die
  Seite Nacharbeit zeigte Marktplatz-Rechnungen, die von Hand vom Händler auf die Plattform umgestellt wurden.
- Nie die eigene Firma (Name enthält einen eigenen Namen): eine Zuweisung „Exakt: <Inhaber>“ hätte auf einer
  Installation 664 Dokumente zu diesem Korrespondenten gelegt — gemessen vor dem Ausrollen.

### Behoben — Eigene Firma als Treffer der Vorsuche

- Die Stammdaten-Vorsuche schlug die eigene Firma als harten Kandidaten vor, wenn eine ihrer Kennungen (etwa die
  Telefonnummer) beim Korrespondenten der eigenen Firma stand, aber nicht in `eigene_kennungen`. Die KI nahm ihn,
  jede eigene Ausgangsrechnung landete bei der eigenen Firma statt beim Kunden. Ein Korrespondent, dessen Name
  einen eigenen Namen enthält, ist jetzt nie Kandidat — wie schon bei der Namenssuche.

### Hinzugefügt — Nacharbeit: was Menschen nach der KI geändert haben (T-6)

- Neue Panel-Seite **Nacharbeit** (`/nacharbeit`): Quote je Feld, je Korrespondent, je Dokumenttyp und je
  Woche, dazu jeder einzelne Fall (Feld · KI-Wert → jetzt · wer · wann) mit Link zum Dokument und zum Lauf.
- Quelle ist die Änderungshistorie von Paperless, verglichen mit dem Trace des letzten Laufs. Es zählen
  Änderungen eines angemeldeten Benutzers nach dem Lauf; Workflows (ohne Benutzer) und die Schreibvorgänge
  des Laufs selbst (Gnadenfrist 15 s) nicht. Hin und zurück geänderte Werte und Felder, die die KI nicht
  gesetzt hat (etwa Bezahlt-Am), sind keine Korrektur.
- Abgleich im Hintergrund beim Öffnen der Seite (älter als 30 min) oder per Knopf; das Ergebnis liegt in
  `nacharbeit.json` und überlebt so das Überschreiben eines Traces durch einen späteren Lauf.
- Der Trace trägt zusätzlich `ts_utc`. `ts` steht in der Ortszeit des Klassifizierers, die je nach
  Container eine andere ist; alte Traces werden mit `PAPERLESS_TIME_ZONE` umgerechnet.

### Geändert — Kennungen, die nicht im Text stehen, verankern die KI nicht mehr

- Ein bisheriger Wert eines Text- oder Ganzzahlfelds mit mindestens drei Ziffern, der im Dokumenttext
  nicht vorkommt (ein Lesefehler je acht Zeichen erlaubt), steht in der Nachricht an Pass 1 jetzt mit
  dem Zusatz „steht so NICHT im Text“; dieselben Kennungen fallen aus dem Titel der Nachricht. Anlass:
  eine Rechnung behielt beim KI-Knopf die ID ihres Ausgangsdokuments („Rechnung 1205“), obwohl die Zahl
  nirgends im Text stand. Der Trace hält die Werte unter `unbelegt` fest.
- Bewusst nur Kennzeichnung, kein Leeren: gemessen fehlen je Installation rund 20 vermutlich richtige
  Nummern im OCR-Text (von Hand nachgetragen oder anders gelesen). Sagt die KI „BEHALTEN“, bleibt der Wert.

### Behoben — Teile aus dem Aufteilen erbten die Daten des Ausgangsdokuments

- Paperless kopiert beim Aufteilen (PDF-Editor oder „Aufteilen“ mit Metadaten) Titel, Korrespondent,
  Typ, Datum, Tags und alle Feldwerte des Ausgangsdokuments in jeden Teil — auch das Marker-Tag. Der
  Import-Lauf übersprang deshalb jeden Teil als „schon klassifiziert“, und beim KI-Knopf standen die
  Feldwerte des Ausgangsdokuments als „aktuell“ im Prompt. Die KI behielt sie, obwohl der Teil eine
  ganz andere Rechnung war (Fahrzeug, Fahrgestell-Nr., Kennzeichen und Polizze eines Kaufvertrags
  auf 40 Werkstattrechnungen).
- Ein Teil (`<id>_edit_<n>.pdf`, `<id>_<von>-<bis>.pdf`), für den paperlaiss noch keinen eigenen
  Trace hat, gilt jetzt als neu: Marker, Titel, Korrespondent, Typ, Datum und Feldwerte werden
  verworfen, der Lauf entscheidet alles aus dem Text des Teils. Tags bleiben. Der Trace hält unter
  `erbe` fest, was verworfen wurde. Nach dem ersten eigenen Lauf gilt der Bestand wie bei jedem
  Dokument.
- Der Dateiname eines Teils geht nicht mehr in den Prompt: die KI nahm die ID darin als Kennung in
  den Titel („Rechnung 1205“).

### Geändert — Auto-Merge mit GitHub App (Kit 0.33.0)

- Veraltete Dependabot-Zweige (Branch-Schutz „aktuell“) zieht der Auto-Merge per App-Token und Rebase nach;
  gemergt wird mit dem App-Token, der Push startet die Workflows des Standardzweigs selbst. Ohne App unverändert.

### Sicherheit — Panel läuft ohne root (uid/gid 1000) (PO 2026-10-11)

- `panel/Dockerfile`: `USER 1000:1000`, dieselbe uid wie der Paperless-Worker mit seiner Vorgabe
  `USERMAP_UID`/`USERMAP_GID`. `/auth` gehört im Abbild schon uid 1000, ein neues benanntes Volume
  übernimmt das. Das Panel schreibt nur in `CLASSIFY_DIR` (`/scripts`), in `PANEL_AUTH_DB` (`/auth`)
  und nach `/tmp` (`EXPORT_TMP`).
- Die Startprobe (`scripts/_abbild_probe.sh`) verlangt jetzt eine uid ungleich 0 und eine TinySesam-DB
  im `/auth` des Abbilds (ohne tmpfs davor). `tests/test_repo.py` prüft die `USER`-Zeile zusätzlich
  ohne Docker.
- Bewusst ohne Entrypoint, der als root startet und danach Rechte abgibt: Nach dem einmaligen `chown`
  braucht der Betrieb keine root-Rechte, und eine root-Phase bei jedem Start wäre genau das, was
  wegfallen soll. Mit `user:` in Compose lässt sich die uid trotzdem anpassen.
- **Upgrade-Hinweis (bricht bestehende Installationen ohne diesen Schritt):** Was das Panel bisher
  angelegt hat, gehört root, teils mit Modus 0600 (`classify-config.json`, `correspondents.json`,
  `traces/`, `running/`, die TinySesam-DB samt `.key`). Als uid 1000 scheitert der Start dann mit
  `sqlite3.OperationalError: unable to open database file`, das Lesen mit `PermissionError`. Einmal
  vor dem Neustart, auf dem Host, im Ordner der Compose-Datei. `<panel>` ist der Dienstname des Panels
  in eurer Compose-Datei (in der Vorlage `panel`), `<container>` dessen laufender Container:

  ```sh
  # 1. Die Quellen auf dem Host, die im Panel unter /scripts und /auth hängen — auch tiefere Mounts
  #    wie /scripts/paperlaiss, in die ein find im Container mit -xdev nicht hinabsteigt:
  docker inspect -f '{{range .Mounts}}{{println .Destination .Source}}{{end}}' <container> \
    | awk '$1 ~ "^/(scripts|auth)" {print $2}'
  # 2. Je Quelle nur die Dateien umschreiben, die root gehören:
  sudo find <quelle> -xdev -user 0 -exec chown 1000:1000 {} +
  # 3. Nur das Panel neu starten (Paperless bleibt):
  docker compose up -d --no-deps <panel>
  ```

  Korrigiert am selben Tag: Die erste Fassung dieser Anleitung lief `find` im Container mit `-xdev`
  und fand dadurch nichts in tiefer eingehängten Ordnern, und sie nahm den Dienstnamen `panel` an.

  Das ändert nur die Dateien, die root gehören; was der Paperless-Worker angelegt hat, bleibt, wie es
  ist. Ohne Volume auf `/auth` lag die Benutzerdatenbank bisher im Container und geht beim Neuanlegen
  ohnehin verloren; dafür ein Volume einhängen (siehe `deploy/docker-compose.example.yml`). Läuft der
  Paperless-Worker mit einer anderen `USERMAP_UID`, statt `1000:1000` diesen Wert nehmen und beim
  Panel `user: "<uid>:<gid>"` setzen.

### Geändert — Generalprobe und Startprobe: auch Abbild-Updates mergen selbst (PO 2026-10-11)

- **Generalprobe auf jedem PR:** `release.yml` läuft auch auf Pull Requests durch wie beim Tag und
  schiebt das Panel-Abbild (beide Plattformen) in eine Wegwerf-Registry auf dem Runner
  (`.github/generalprobe/`). Anmeldung und schiebender Bau laufen mit genau den Actions des Tags.
- **Startprobe** (`scripts/_abbild_probe.sh`, Job `image`): das Panel im Modus `tinysesam` ohne Netz
  starten, `/health` 200. Damit nehmen die Pflicht-Checks Basis-Abbild und `panel/requirements.txt` ab;
  `uv`, `docker` und `docker_compose` mergen jetzt selbst.

### Geändert — Dependabot-Auto-Merge aus der repokit-Vorlage (Kit 0.30.1)

- Updates mergen selbst, sobald die Pflicht-Checks grün sind — **auch Majors** (PO 2026-10-11).
  Von Hand bleiben nur fremde Commits, ein Ökosystem ohne Abnahme, eine Action, die auf dem PR
  nicht läuft, und ein roter Pflicht-Workflow; dann steht ein Kommentar am PR.
- Gemergt wird erst, wenn jeder Pflicht-Workflow für genau diesen Kopf gelaufen und grün ist.
- Der Workflow kommt aus einer Vorlage; `tests/_kit/manifest.py` prüft ihn mit.

### Sicherheit — Panel: TinySesam 0.24.13

- `panel/requirements.txt`: TinySesam 0.24.12 → 0.24.13. Die CSP der Anmeldeseite trägt `form-action` (DAST-Befund
  2026-10-11). Kein Schema-Wechsel.

### Hinzugefügt — Eingangsordner (`deploy/eingang/`)

- `eingang.py` lädt jede fertig geschriebene Datei aus einem Eingangsordner je Konto mit dessen
  API-Schlüssel nach Paperless und entfernt sie danach. Dubletten gelten als erledigt; bei einem
  Fehler wandert die Datei nach `_Fehler/` mit dem Grund daneben. Dazu eine Beispiel-Unit und eine
  Anleitung. Gedacht für per Seafile-Client gespiegelte Bibliotheken.

### Hinzugefügt — Hinweise zum Prüfen: Teilstück, Dublette, Sammeldokument, erfundener OCR-Text

Nur markieren, nichts automatisch korrigieren: Ein Befund setzt den Tag für Unsicherheit, schreibt
eine `PRÜFEN`-Zeile und erscheint im Panel im Kasten „Prüfen“.
- **Teilstück:** „Seite x von y“ im Text, das Dokument hat aber weniger als y Seiten.
- **Dublette:** Unter den ähnlichsten Dokumenten laut Paperless (`more_like_id`) ist eines mit fast
  denselben Beträgen, Daten und Nummern (Jaccard ≥ 0,85) und gleicher Seitenzahl.
- **Sammeldokument:** Die Vorsuche findet harte Kennungen von mindestens drei anderen
  Korrespondenten. Beispiel: eine Beilage mit fremden Belegen.
- **Erfundener OCR-Text:** Eine Seite aus der Mistral-OCR ist überwiegend in fremder Schrift oder
  enthält einen Modell-Kommentar („The Ground Truth image …“). Gemessen auf leeren Seiten alter
  Scans.

### Geändert — Kennnummern statt nur Kundennummer

- Als Kennnummer eines Gegenübers zählt jetzt jede Nummer, unter der es uns führt: Kunden-,
  Personal-, Mitglieds-, Vertrags-, Versicherungs- oder Aktennummer. Gespeichert wird sie wie
  bisher als `kundennummer`; die Vorsuche findet den Korrespondenten darüber auch dann, wenn sein
  Name nur im Logo steht (Lohnabrechnungen).
- **Eigene Nummern** (`eigene_kennungen.nummern`, auch je Konto) und deutsche SV-Nummern (Muster)
  werden nie als Kennnummer gespeichert und zählen in der Vorsuche nicht. Sie sind bei jedem
  Gegenüber gleich, und sonst würde der erste Korrespondent, der sie erfasst, jedes spätere Dokument
  bekommen.

### Hinzugefügt — Testsammlung (Eval)

- **`eval.py --wiederholen N`:** N Läufe je Dokument. Ein Feld, das mal richtig und mal falsch ist,
  heißt „schwankend“ und zählt nicht als Rückschritt (Temperatur > 0: 950 einmal falsch, dann 3 von 3
  richtig).
- **`eval.py`:** Lässt `classify.py` für jedes Dokument einer Sollliste im Trockenlauf laufen und
  vergleicht Korrespondent, Dokumenttyp und Datum. Ergebnis sind Trefferquote je Feld und
  Abweichungen. Mit `--vergleich` werden Verbesserungen und Rückschritte gegenüber einem früheren
  Lauf ausgewiesen; Rückschritte geben Exit-Code 1. Die Sollliste mit echten Dokumenten gehört nicht
  ins Repo.
- Der Trockenlauf gibt jetzt aus, was tatsächlich geschrieben würde: `document_date` nach Beleg- und
  Office-Prüfung (`wirksames_datum()`), dazu `korrespondent_ergebnis` und `datum_bisher`.

### Behoben — Zeitüberschreitung beim Speichern stapelte Änderungen

- Die Feld-Reparatur behandelte jeden Speicherfehler als Feldfehler, auch eine Zeitüberschreitung.
  Bei einem langsamen Server gingen so bis zu sechs PATCHes auf dasselbe Dokument raus, plus vier
  unnötige KI-Aufrufe. Die abgebrochenen Anfragen liefen beim Server weiter und verklemmten
  Paperless, sodass der nächste Import hing, bis der Webserver neu startete. Jetzt gilt:
  `patch_doc()` wartet bei Zeitüberschreitung, prüft per GET, ob die Änderung angekommen ist
  (`patch_angekommen()`), und sendet höchstens einmal mit längerer Frist neu (90, dann 240 s).
  Die KI-Reparatur läuft nur noch bei HTTP-Fehlern. Bleibt es bei der Zeitüberschreitung, endet
  der Lauf als Fehler statt als „OK“.

### Behoben — Panel-Anmeldung hinter dem TinySesam-Gate (TinySesam 0.24.12)

- **Anmeldung über PocketID endete wieder auf der Anmeldeseite**, wenn ein TinySesam-Gate vor dem Panel stand: Dessen
  Proxy entfernt jedes `tinysesam_*`-Cookie vor der App, auch das OIDC-Flow-Cookie des Panels, und TinySesam wies den
  Rückweg ab („ohne passendes Flow-Cookie“). Das Panel nennt seine Cookies jetzt `paperlaiss_*`
  (`cookie_prefix`, neu in TinySesam 0.24.12). `panel/requirements.txt`: TinySesam 0.23.0 → 0.24.12. Der erste Start
  hebt die Benutzer-DB auf Schema 14 (Tabelle `gate_link`) — vorher `tinysesam.db` und `tinysesam.db.key` sichern.
  Neue Cookie-Namen: einmal neu anmelden.

### Behoben — Datumsfeld in Office-Dateien

- `office_importtag()`: Bei Word-, Excel- und ähnlichen Dateien zählt ein KI-Datum nicht, das dem
  Importtag entspricht. Ein automatisches Datumsfeld setzt beim Umwandeln das Tagesdatum ein. Eine
  Bewerbung von 2017 bekam so den Importtag als Dokumentdatum.

### Behoben — Ratenbegrenzung, erfundene Daten, Lohnunterlagen

- **Mistral-Anfragen werden bei 429/5xx und Netzfehlern wiederholt** (`mistral_senden()`: 5, 15, 30 und
  60 s, ein `Retry-After` geht vor). Ein Probelauf mit drei gleichzeitigen Dokumenten bekam 94 von
  203 Mal HTTP 429. Ohne Wiederholung blieb jedes davon unklassifiziert, so auch beim Hochladen
  vieler Dokumente auf einmal. 400, 401 und 422 werden nicht wiederholt.
- **Ein KI-Datum wird nur geschrieben, wenn es im Text steht** (`datum_belegt()`: gängige
  Schreibweisen, Leerraum egal). Bei einem Teilstück ohne Datum („Seite 2 von 7“) erfand die KI den
  01.07.2026.
- **Korrespondent:** Lohn- und Gehaltsabrechnungen, Lohnsteuer- und Meldebescheinigungen stammen vom
  Arbeitgeber. Krankenkasse, Finanzamt und Lohnsoftware sind darin nur Angaben. Die Regel greift
  nur, wenn der Arbeitgeber im Text steht; auf manchen Abrechnungen steht er nur im Logo.

### Hinzugefügt — eigene Kennungen je Konto

- **`kennungen_je_konto`** (Panel: „Eigene Kennungen je Konto“): In einem Haushalt, in dem jede Person
  für sich ablegt, ist „wir“ nur der Besitzer des Dokuments. Name und Mail kommen aus seinem
  Paperless-Konto (`/users/<id>/`), IBAN & Co. aus **`konten[<benutzername>]`**, Gemeinsames (etwa
  das Postfach eines Mail-Abrufs) aus `konten["*"]`. Die anderen Personen sind für dieses Dokument
  ein Gegenüber wie jedes andere: Sie werden Kandidaten der Vorsuche, und ihre Stammdaten werden
  erfasst. Mit einer gemeinsamen Liste konnte bei Dokumenten der einen Person keine andere
  Korrespondent werden. Ohne Schalter, ohne Besitzer oder ohne lesbares Konto gilt weiter
  `eigene_kennungen` (eine Firma: alle für die Firma).

### Hinzugefügt — feste Typ-Zuweisung aus Paperless, Beschreibungen der Dokumenttypen

- **Zuweisung „Exakt“ oder „Regulärer Ausdruck“ am Dokumenttyp in Paperless gilt vor der KI**
  (`typ_aus_regel()`). Damit lassen sich eigene Vorlagen sicher erkennen, deren Dokumente sich anders
  nennen: eine „Einverständniserklärung“ ist dann Typ „Unterrichtsvereinbarung“. Die KI traf das
  auch mit Beschreibung nicht zuverlässig. „Irgendein Wort“, „Alle Wörter“, „Ungefähr“ und
  „Automatisch“ bleiben bei der KI, weil sie zu grob sind. Bei „Exakt“ zählt jeder Leerraum als
  Leerraum (OCR-Zeilenumbrüche). Treffen mehrere Zuweisungen, gewinnt die längste. Die OK-Zeile
  zeigt `| typ per Zuweisung …`.
- **`type_descriptions`** (Panel: „Beschreibungen der Dokumenttypen“): Die Beschreibungen stehen im
  Prompt unter der Typliste und gehen dem Wortlaut des Dokuments vor.
- `TYP_ANWEISUNG` ohne das feste Beispiel „Erklärung für eine Einverständniserklärung“, das einen
  Oberbegriff erzwang. Jetzt gilt: der genaueste passende Typ, der Oberbegriff nur, wenn es keinen
  genaueren gibt.

### Behoben — Tabellenreste in Stammdaten

- `ohne_tabellenrest()` entfernt Tabellen- und Aufzählungszeichen am Rand („| Fasanenweg 20a …“), jetzt
  auch bei den Stammdaten-Werten (Adresse, Telefon, Mail …) und nicht nur beim Korrespondentennamen.

### Geändert — Dokumenttyp ohne Auswahlliste, eigene Vorlagen beim Gegenüber

- **Dokumenttyp ohne `enum` im Schema:** Mit Auswahlliste wählte Mistral für eine
  Einverständniserklärung 5 von 5 Mal „Vollmacht“, ohne Liste „Erklärung“, obwohl die
  Zusammenfassung die Art richtig nannte. Die Typen stehen weiter im Prompt. Neu `typ_zuordnen()`
  bildet die Antwort ab: genau, dann ohne Schreibweise (ä = ae, das alte `norm()` machte aus ä ein a),
  dann über das Wortende auf den Oberbegriff („Bußgeldbescheid“ → Bescheid, ab 5 Zeichen).
  Neues freies Feld `dokumentart` direkt vor dem Typ (`TYP_ANWEISUNG`) dient als Rückfall.
- **Titel in der Nachricht an Pass 1** ohne den selbst gesetzten Kopf samt Typ
  („Daniel – Vollmacht …“ → „…“). Ein erneuter Lauf übernahm sonst Korrespondent und Typ daraus.
- **Korrespondent:** Ein Dokument, das wir aufgesetzt haben und das eine andere Person unterschreibt
  oder mit uns schließt, gehört zu dieser Person.
- Probe an 17 echten Dokumenten (Trockenlauf): Einverständniserklärung → Erklärung, Zeugenaussagen
  → Zeugenaussage, Zahlungserinnerung → Mahnung, Rechnungen und Bescheide unverändert.

### Behoben — Dokumentdatum wurde nie geschrieben, Korrespondent nach Herkunft

- **Dokumentdatum:** Seit dem JSON-Schema (#71) steht `document_date` auf der obersten Ebene der
  Antwort, die Schreibstelle las es aber aus `fields`. Kein Lauf hat seither ein Datum gesetzt,
  und es blieb das Datum, das Paperless beim Import aus dem Text nimmt (oft ein Geburtsdatum).
  Neu `dokument_datum()`: oberste Ebene, `fields` als Rückfall, ungültige Tage werden verworfen.
  Ein Datumswechsel steht jetzt in der OK-Zeile (`| datum alt -> neu`).
- **Prompt, immer angehängt (auch bei eigenem `system_prompt`):** `KORRESPONDENT_ANWEISUNG`
  verlangt den Urheber des Dokuments. Eine Person, die für eine Stelle unterschreibt, ändert daran
  nichts. Werkzeuge, Plattformen, Zahlungswege und bloß erwähnte Firmen zählen nicht.
  `DATUM_ANWEISUNG` nimmt Briefkopf- bzw. Ausstellungsdatum, sonst die (letzte) Unterschrift und
  nie ein Geburtsdatum, eine Frist oder einen Zeitraum. Die bisherigen Datumssätze in
  `DEFAULT_PROMPT` und `FELD_ANWEISUNG` entfallen.
- **Kandidatenliste:** Ein Name im Text reicht nicht mehr, das Dokument muss vom Kandidaten stammen.
- **Vorsuche:** Zeilen mit einem Dateinamen (`… - Google Docs.pdf`) zählen nicht zum Briefkopf.
  Eine Zeugenaussage landete so bei „Google“. Den Titelkopf „Korrespondent – “ eines früheren Laufs
  durchsucht sie nicht mehr (`titel_ohne_eigenen_kopf()`). Vorher fand jeder erneute Lauf den
  selbst gesetzten Namen und bestätigte damit eine Fehlzuordnung.
- **Nachricht an Pass 1:** Statt „HINWEIS zum Korrespondenten“ steht jetzt „BISHER ZUGEORDNETER
  KORRESPONDENT (kann falsch sein …)“. Das von Paperless geratene Datum heißt jetzt so, weil die KI
  es als „Aktuelles Dokumentdatum“ übernahm, oft ein Geburtsdatum. Bei Firmen zählt die Marke, nicht
  die Rechtsträgerin. Tabellenreste („| Name“) werden vom Korrespondentennamen abgeschnitten.
- Probe an 17 echten Dokumenten (Trockenlauf): Zeugenaussagen bei der aussagenden Person, alle Daten
  auf Ausstellung bzw. Unterschrift, Rechnungen unverändert.

### Sicherheit — Schwachstellen-Tor und reproduzierbares Panel-Abbild

- **Neuer Workflow `audit`** (Muster aus C22): löst `pyproject.toml` samt Extra `panel` in der
  neuesten und der niedrigsten erlaubten Fassung auf und prüft beides mit `pip-audit --strict`,
  dazu den Hash-Lock des Panel-Abbilds und die Werkzeugliste selbst (`.github/audit/`, gehasht,
  von Dependabot gepflegt); nächtlich zusätzlich. Ein Lauf, der nichts auflöst, ist rot.
  `audit` wird Pflicht-Check auf `main`.
- **Untergrenzen angehoben**, gefunden vom Tor (Auflösung `boden`): `fastapi>=0.133.0` (vorher
  `>=0.115`, zog starlette 0.38 mit bekannten Lücken) und `python-multipart>=0.0.31` (vorher
  `>=0.0.20`). Das ausgelieferte Panel war nicht betroffen, es pinnte schon neuere Fassungen.
- **Panel-Abbild reproduzierbar:** `panel/requirements.in` ist die Eingabe, `panel/requirements.txt`
  der per `uv pip compile --universal --generate-hashes` erzeugte Lock mit Prüfsummen aller
  Pakete, auch der Unterabhängigkeiten (bisher ungepinnt). Das Dockerfile installiert mit
  `--require-hashes` und pinnt `python:3.14-slim` per Digest. Dependabot pflegt den Lock (`uv`,
  `/panel`) — bisher veralteten die Panel-Pins still. `tests/test_repo.py` prüft alle vier Punkte.
- **`release.yml`:** getrennt in `pruefen` (nur Lesen) und `veroeffentlichen` (Schreiben); bisher
  galten die Schreibrechte für den ganzen Lauf samt Suite. `cache-binary: false` an
  `setup-buildx-action` (zizmor `cache-poisoning`), Digest über `env`.
  Der Trockenlauf baut jetzt auch auf Branches mit `/` im Namen (Abbild-Tag ohne `/`; vorher
  „invalid reference format“).
- **`dependabot-auto-merge.yml`:** Rechte nur am Job; ausgelöst auch nach `audit`, Nachlauf mit
  `audit.yml`.

### Geändert — Panel: TinySesam 0.23.0

- `panel/requirements.txt`: TinySesam 0.22.0 → 0.23.0. Kein Bruch der API; der erste Start hebt die
  Benutzer-DB des Panels auf Schema 13 (zwei neue Tabellen) — vorher `tinysesam.db` und `tinysesam.db.key`
  sichern.

### Behoben — Auswahl über mehrere Seiten in jedem Fall

- Abwahl nach „Alles auswählen“ und von Hand über mehrere Seiten Markiertes brachen bisher mit
  einer Meldung ab („Seitengröße erhöhen“). Jetzt fragt der Knopf Paperless nach seiner Auswahl:
  er öffnet kurz ein Menü der Massenbearbeitung, Paperless schickt dabei seine Auswahl an
  `selection_data` (ID-Liste oder „Filter, außer …“), das Skript liest die Anfrage mit und
  schließt das Menü wieder. Die Anzahl muss zum Auswahlzähler passen.
- Das Menü „Actions“ schließt sich beim Klick auf einen paperlaiss-Eintrag.
- Tests: `auswahlAusAnfrage` mit beiden Formen; drei Mutationen, alle rot. Im Browser gegen das
  Testbett: Alles auswählen (93), Alles minus eines auf Seite 1 und auf Seite 2 (92), von Hand
  2 + 3 auf zwei Seiten (5) — jeweils genau die markierten IDs.

### Behoben — Export nimmt die ganze Auswahl, Knopf mit Reklick-Schutz

- **Export kürzte still auf die sichtbare Seite:** von 91 markierten Dokumenten kamen 50 an.
  Das Knopf-Skript las nur die angehakten Kästchen der Seite; bei „Alles auswählen“ hält
  Paperless 3 die übrigen IDs nirgends im Browser. Die Warnung „markiert X, sichtbar Y“ blieb
  aus, weil der Selektor zuerst das Badge eines Filters traf. Jetzt hört das Skript die
  Listenabfragen von Paperless mit (Filter, Sortierung, Anzahl) und holt bei „Alles auswählen“
  alle IDs mit genau diesen Filtern über die Sitzung des Nutzers, geprüft gegen den
  Auswahlzähler. Ist die Auswahl nicht eindeutig (Abwahl nach „Alles auswählen“, von Hand über
  mehrere Seiten), gibt es eine Meldung statt eines halben Exports. Gilt auch für den KI-Knopf.
- Das Init-Skript hängt das Knopf-Skript jetzt **im Kopf** der Seite ein (vor Paperless'
  `main.js`), damit es die erste Listenabfrage mithört; eine alte Zeile vor `</body>` wird
  umgezogen.
- **Reklick-Schutz:** höchstens ein Export-Dialog; „Exportieren“ ist gesperrt, solange
  vorbereitet oder heruntergeladen wird, und sagt das („Wird vorbereitet …“, „Wird
  heruntergeladen … 60 %“), danach „Neu exportieren“. Nie zwei Downloads gleichzeitig;
  Schließen während des Laufs fragt nach.
- **Leere Felder im Dateinamen:** ein leerer Platzhalter nimmt sein Trennzeichen und eine leere
  Klammer mit — `{datum}_{feld:Projekt}_{titel}` ohne Datum und Projekt ergibt `Rechnung`
  statt `__Rechnung`, `{korrespondent} - {titel} ({feld:Projekt})` ergibt `ACME - Rechnung`
  statt `ACME - Rechnung ()`.
- Tests: `tests/test_knoepfe_auswahl.py` (Auswahl-Logik per node, Init-Skript gegen eine
  Attrappe der Startseite), Dateinamen in `tests/test_export.py`; vier Mutationen, alle rot.
  Im Browser gegen das Testbett: 93 von 93 Dokumenten über zwei Seiten, drei Klicks → ein Export.

### Geändert — Tests

- Geteilte Testbasis auf repokit 0.27.1. `tests/test_repo.py` ruft die neue Prüfung
  `pruefe_parallel_worker`: Die Worker-Zahl paralleler Testläufe kommt aus `CI_KERNE`, nie aus
  einer Erkennung der Kerne (`nproc`, `cpu_count`, `-n auto`).

### Behoben — Kontext des Korrespondenten wird gespeichert, Widersprüche werden markiert

- **Kontext ging verloren:** Die Prompts verlangten bei neuen Korrespondenten `korrespondent_kontext`
  („was ist dieser Absender“), aber kein Code las ihn. Jetzt Teil des Antwortschemas und der
  Absender-Anweisung; der Satz füllt einen leeren `kontext` im Adressbuch (mit Herkunft) — bei neuen
  und bei bekannten Korrespondenten ohne Kontext (der eingebaute Prompt sagt jetzt „bei NEUEM
  Korrespondent und bei einem bekannten ohne [Kontext]“). Ein gepflegter Kontext bleibt.
- **Prüfen** (PO: „beim Aktualisieren schauen, ob die Daten passen“): gehört eine IBAN, USt-ID,
  Mail, Domain oder Telefonnummer des Dokuments schon einem ANDEREN Korrespondenten, oder weicht die
  USt-ID von der gespeicherten ab, bekommt der Lauf eine Zeile `PRÜFEN <dok> | …` nach der OK-Zeile,
  das Dokument den `unsicher_tag` (falls eingestellt) und der Trace `pruefen`. Die Aktivität zeigt
  einen eigenen Kasten „Prüfen“; ein späterer Lauf ohne Widerspruch gilt als gelöst. Kundennummer,
  Adresse und Kontext zählen nicht — die wiederholen sich legitim.
- **Pass 2 sieht den Kontext:** die Kandidaten stehen mit Aliasen und gespeichertem Kontext in der
  Frage, nicht mehr nur als Namen.
- Tests je Regel und im Lauf; acht Mutationen, alle rot. Trockenlauf an fünf Dokumenten des
  Testbetts: sinnvolle Kontextsätze, nur leere Kontexte gefüllt.

### Geändert — Stammdaten: Listenfelder bekommen weitere Werte, Pass 2 nur noch mit echtem Kandidaten

- **Anhängen statt nur leere Felder** (PO: „man kann doch hinzufügen?“): IBAN, Mail, Domain, Telefon
  und Kundennummer werden als weiterer Wert angehängt, wenn Pass 1 den Korrespondenten exakt nannte
  (höchstens 10 je Feld). Nie überschrieben; USt-ID und Adresse bleiben einzeln, eine zweite USt-ID
  steht als Warnung im Lauf. Neu für alle Felder: ein Wert, der schon einem anderen Korrespondenten
  gehört, wird verworfen („gehört schon zu …“) — sonst zöge eine Fehlzuordnung jedes spätere Dokument
  mit derselben IBAN zum falschen. Nach einer Zuordnung über Pass 2 wird nichts angehängt. Die
  Herkunft steht bei Listenfeldern je Wert (`erfasst[feld] = {wert: quelle}`) und im Dialog neben dem
  Wert; wer einen Wert von Hand löscht, nimmt nur dessen Vermerk mit.
- **Pass 2 nur noch mit Kandidaten, die die Namensregel bestehen** (PO: „warum 2 KI-Aufrufe?“). Bis
  jetzt fragte Pass 2 bei jeder Namensähnlichkeit ab 0,28 — 9 von 33 Läufen, davon 4 ohne Treffer und
  2 falsche Wahlen, die erst die Sperre danach abfing. Jetzt entscheidet die Regel vorher; besteht
  kein ähnlicher Name, wird ohne zweiten Aufruf neu angelegt. Ganz ersetzen kann sie Pass 2 nicht:
  gemessen an zwei echten Namenslisten hätte sie allein 23 von 210 bzw. 37 von 200 Namen einem anderen
  Korrespondenten zugeschlagen; auch eine Vorsuche über Namensteile vor Pass 1 fand nur 4–10 % mehr
  und brachte in rund 80 % der Dokumente falsche Kandidaten mit.
- **Namensregel geschärft**, an denselben Listen: Personen brauchen gleichen Nach- UND Vornamen (oder
  eine echte Abkürzung, Max/Maximilian); Tippfehler-Toleranz nur für Wörter ab 6 Zeichen und ab
  Ähnlichkeit 0,9 („Uber“ ≠ „Huber“, „Bundesnetzagentur“ ≠ „Bundesagentur“); ein gemeinsames Wort
  zählt nur, wenn höchstens ein Korrespondent es trägt („Hamburg“, „Autohaus“ nein).
- Belege: Trockenlauf alt/neu an 19 Dokumenten des Testbetts — 19-mal dieselbe Zuordnung; Tests je
  Regel und im Lauf; neun Mutationen, alle rot.

### Behoben — Verlauf zeigte bei frischer Installation nur einen Tag

- Der Verlauf in der Aktivität begann mit der ersten Logzeile: eine Installation, die erst seit
  heute protokolliert, sah einen einzigen Balken über die ganze Breite statt 60 Tage. Jetzt immer
  das volle Fenster bis heute (Zeitzone von Paperless); Tage vor der ersten Logzeile sind als
  `vor_beginn` markiert, bleiben leer und filtern nicht, darunter steht „Aufzeichnung seit …“ — ein
  Tag ohne Aufzeichnung ist etwas anderes als ein Tag, an dem nichts lief. Auch ohne Ereignis heute
  endet das Fenster heute, „seit einer Woche lief nichts“ bleibt sichtbar. Test ersetzt, der das alte
  Verhalten festschrieb („beginnt nicht vor dem ersten Ereignis“); Mutation rot.

### Hinzugefügt — komplett weiße Seiten beim Import entfernen

- **`deploy/vorab/leerseiten.py`:** Vorab-Schritt (Pre-Consume) für PDFs. Ghostscript rendert jede
  Seite in Graustufen (150 dpi); eine Seite fällt nur, wenn darauf nichts ist außer Staub — kein
  zusammenhängender dunkler Fleck ab 1 mm, höchstens 400 dunkle Punkte, Rand 2 % ausgelassen.
  Seitenzahl, Zählnummer, Barcode oder Strich lassen die Seite stehen. qpdf entfernt die Seiten mit
  `--deterministic-id` (gleiche Eingabe, gleiche Datei — die Dublettenprüfung bleibt wirksam).
  Nie angefasst: eine Seite, verschlüsselt, signiert, eingebettete Dateien (E-Rechnung), alle Seiten
  leer. Schalter `leerseiten_entfernen` (Vorgabe an), im Panel unter „Allgemein“.
- **Kalibriert an einem echten Archiv:** leere Rückseiten hatten höchstens 35 dunkle Punkte, der
  größte Fleck 0,85 mm; die knappsten Seiten mit Inhalt (6-stellige Zählnummer in 6 Punkt,
  Seitenzahl allein) Zeichen ab 1,5 mm. Lauf über alle 604 PDFs (1962 Seiten), nur lesend: genau die
  11 leeren Seiten wären gefallen, keine mit Inhalt; 44 verschlüsselte und 18 signierte blieben außen vor.
- **`deploy/vorab/vorab.py`:** Einstieg für `PAPERLESS_PRE_CONSUME_SCRIPT` — Paperless nimmt nur ein
  Skript. Ruft `mailbilder.py` und `leerseiten.py` nacheinander, endet immer mit 0, Frist je Schritt.
  **`deploy/mail-pdf/` heißt jetzt `deploy/vorab/`**; wer `mailbilder.py` direkt eingebunden hat,
  stellt auf `vorab.py` um.
- Tests: `tests/test_leerseiten.py` (Entscheidung an gebauten Rastern, Schalter, nie den Import
  aufhalten) und `tests/abbild_leerseiten.py` im Paperless-Abbild (neuer CI-Job `vorab`: Rendern,
  Entfernen, Stapelgrenzen, deterministisch, alle Ausschlüsse). Acht Mutationen, alle rot.

### Behoben — Stammdaten-Erfassung scheiterte an der Sperrdatei des Panels

- Panel (root) und Klassifizierer (uid 1000) sperren `correspondents.json` über dieselbe Nachbardatei.
  Beide öffneten sie mit `"a"`; legte das Panel sie zuerst an (root, 0644), scheiterte danach jede
  Erfassung mit `PermissionError` — nur als `stammdaten-fail` im Log, die Klassifizierung lief weiter.
  Im Testbett so gefunden. Jetzt öffnen beide die Sperre nur lesend (`flock` braucht kein
  Schreibrecht) und legen sie für alle lesbar an. Test mit nur lesbarer Sperre, Mutation rot.

### Hinzugefügt — die KI setzt den Titel

- Muster „Korrespondent – Dokumentart Kennung“, etwa „Beispiel GmbH – Rechnung RE-4711“. Die
  Kennung (Nummer, Zeitraum, sonst Betreff) liefert Pass 1 als `titel_kennung`; Korrespondent und
  Dokumenttyp sind die, die tatsächlich am Dokument stehen werden. Wörter, die nur die Dokumentart
  wiederholen („Ersatzteilrechnung“ bei Rechnung), fallen weg; höchstens 128 Zeichen.
- Überschrieben wie der Dokumenttyp: beim Import, beim KI-Knopf und im Panel, nie im
  Bestands-Durchlauf. Schalter `titel_setzen` (Vorgabe an). Trace und Trockenlauf zeigen den Titel.

### Geändert — Korrespondenten-Dialog: mehrere Werte je Kennung, Telefonnummern einheitlich

- **Listenfelder:** Aliase, Mail, Domains, Kundennummer, USt-ID, IBAN und Telefon fassen je mehrere
  Werte. Im Dialog steht jeder Wert als Zeile mit Stift (bearbeiten, Enter übernimmt, Escape bricht
  ab) und Mülleimer; darunter ein Eingabefeld mit „+“ (auch Enter). Ein doppelter Wert wird nicht
  angelegt; was eingetippt, aber nicht bestätigt ist, geht beim Speichern mit. Alte Einzelwerte und
  Kommalisten werden beim Lesen zur Liste. Die Suche im Dokument prüft jeden Wert.
- **Telefon:** gespeichert ohne Leerzeichen und Buchstaben, `0049`/`+49 (0)` werden `+49`. Eine
  nationale Nummer bleibt national — kein geratenes Land (Deutschland und Österreich kommen beide
  vor). Die Suche vergleicht über die Nummer ohne Landesvorwahl und führende Null (ab 7 Ziffern);
  zwei internationale Nummern müssen ganz gleich sein. Eigene Nummern (`eigene_kennungen.telefon`)
  zählen nie und werden nicht erfasst.

### Hinzugefügt — Link zum Panel im Profilmenü von Paperless

- „paperlaiss-Panel“ über „Settings“, öffnet einen neuen Tab; nur für Superuser sichtbar (das Panel
  lässt ohnehin nur die Admin-Gruppe hinein).

### Geändert — TinySesam 0.22.0

- Nur Methoden umbenannt, keine Konfigurationsfelder; paperlaiss ist nicht betroffen. Die Datenbank
  wird beim Start umgestellt (Schema 12) — vor dem Update sichern, zurück nur per SQL.

### Behoben — Namensabgleich (Pass 2) ordnete fremden Korrespondenten zu und verteilte deren Stammdaten

- **Sperre hinter der KI-Antwort:** Pass 2 ordnete „Anna Berger“ dem Korrespondenten „Anna Zeller“
  zu (gleicher Vorname) und „Klein + Verbrauchsmaterial“ dem Korrespondenten „Klein Werkzeughandel“ (ein
  gleiches Allerweltswort); die Stammdaten-Erfassung trug danach IBAN, Mail und Adresse des einen beim
  anderen ein. `pass2_plausibel` lässt eine Wahl nur zu, wenn der Vorschlag im Namen (oder Alias)
  steckt, bei zwei Personennamen der Nachname passt oder ein gemeinsames Wort mindestens 6 Zeichen hat.
  Sonst wird ein neuer Korrespondent angelegt — lieber einer zu viel als fremde Stammdaten beim
  falschen. Grund und Entscheidung stehen im Trace (`pass2.sperre`), eine Ablehnung im Log.
- **Prompt:** „Namensvariante heisst derselbe Name anders geschrieben — nicht ein anderer Name mit
  gleichem Vornamen oder Allerweltswort.“
- Gegen alle bisherigen Pass-2-Zuordnungen aus den Traces zweier Installationen geprüft: die drei
  falschen abgelehnt, die richtigen durchgelassen; ebenso die Beispielpaare der Configs.

### Hinzugefügt — Mails als Dokument mit Kopf und großen Bildern (Pre-Consume)

- **`deploy/mail-pdf/mailbilder.py`:** Pre-Consume-Skript für Mail-Regeln, die die ganze Mail nehmen.
  Kopf (Von/An/Datum/Betreff) oben im HTML — mit Layout „nur HTML“ keine doppelte Textseite —, je
  Foto/Scan der Mail eine eigene Seite in voller Größe, Bilder im Mailtext als Vorschau (sonst legte
  Chromium ein Handyfoto über drei Seiten). Logos, Banner und Symbole fallen (Größe, Seitenverhältnis
  über 2,5 : 1, kürzeste Seite unter 400 px, Name) — gemessen an 37 Inline-Bildern eines echten
  Postfachs: 2 bleiben, 35 fallen; der alte Mini-Bild-Filter liess 14 durch. Jeder Teil bekommt eine
  Content-ID (ein Teil ohne ID macht in Paperless aus dem cid-Ersetzen ein globales Ersetzen, und kein
  Bild erscheint). Reine Textmail mit Foto bekommt einen HTML-Teil (sonst ignoriert Paperless das
  Layout). Nur Standardbibliothek, Bildmaße aus den Dateiköpfen; endet immer mit 0.
  Tests `tests/test_mailbilder.py` (22), Mutation an Content-ID, Seitenverhältnis, Kopf und
  Textmail je rot; im Testbett mit echten Mails durch Paperless und Gotenberg gerendert.

### Behoben — unlesbarer Store brach jeden Import ab; Schreiben als root sperrte den Worker aus

- **Absturz statt Warnung:** Konnte `classify.py` beim Start eine Store-Datei nicht lesen, wollte es
  das melden — rief dafür aber `log()` vor dessen Definition auf. Folge: `NameError`, Exit 1, und
  Paperless 3 wertet das Post-Consume-Skript als Fehlschlag: der Import galt als gescheitert, das
  Dokument blieb ohne Klassifizierung. Jetzt wird der Befund gemeldet, sobald das Log bereitsteht,
  und der Lauf geht weiter. Test mit echtem Aufruf (kaputter Store), Mutation auf die alte Stelle rot.
- **Rechte bleiben beim Schreiben:** `schreibe_json` (Klassifizierer und Panel) ersetzt Dateien
  atomar — die neue Datei gehörte aber dem, der gerade schrieb. Ein Lauf als root (etwa ein Mail-Import
  per `docker exec` ohne `-u`) machte den Korrespondenten-Store root-eigen mit 0600, der Worker
  (uid 1000) konnte ihn nicht mehr lesen — und stürzte über den ersten Fehler. Jetzt übernimmt die
  Ersatzdatei Modus und Besitzer der alten, eine neue Datei den Besitzer des Ordners.

### Geändert — Export 20 Minuten abrufbar; kein Einmal-Token mehr im Log

- **Export-Aufbewahrung:** Vorgabe von `EXPORT_AUFBEWAHRUNG_MIN` 20 Minuten statt 24 Stunden
  (Wunsch aus dem Betrieb) — ein Export ist ein Download, kein Archiv.
- **TinySesam-Einmal-Token aus:** Ohne Admin schrieb TinySesam bei jedem Start einen Einmal-Token
  für `/auth/claim-admin` ins Container-Log. Das Panel braucht keinen TinySesam-Admin (Zugang über
  die OIDC-Gruppe bzw. `PANEL_ADMIN_USER`); `admin_claim_ttl_min=0` schaltet den Weg ab, es wird
  kein Token mehr erzeugt.

### Behoben — Schema mit doppeltem Pflichtfeld; gescheiterter KI-Knopf stand als „fertig" da

- **Jeder Lauf scheiterte mit 422** seit „Typ zuletzt im Schema": `document_type` stand zweimal in
  `required`, Mistral lehnt ein solches Schema ab (`has non-unique elements`). Im Labor gefunden,
  bevor es ein Produktivsystem erreichte. Ein neuer Test prüft `required` und die Auswahlliste in
  allen acht Schalter-Kombinationen auf Doppelte.
- **KI-Knopf meldete „fertig", obwohl der Lauf scheiterte:** `classify.py` endete nach einem
  protokollierten Fehler immer mit 0. Jetzt liefert ein Aufruf mit `CLASSIFY_DOC` (Panel, KI-Knopf,
  Mail-Nachlauf) Exit-Code 2, und die Anzeige zeigt den Fehler. Als Post-Consume-Skript bleibt es
  bei 0 — sonst meldete Paperless den Import als gescheitert, obwohl das Dokument gespeichert ist.

### Behoben — Dokumenttyp: Auswahlliste zwang ein falsches Wort

- **Typ zuletzt im Schema.** Seit der Antwort als JSON-Schema (Typ als Auswahlliste) wählte Pass 1
  bei Dokumenten, für die das Modell ein eigenes Wort wollte, still einen falschen Typ: ein
  Bußgeldbescheid wurde „Bewerbung" oder „Mahnung", eine Meldebestätigung einmal „Mahnung". Das
  Modell schreibt die Schlüssel in Schema-Reihenfolge; stand der Typ vorn, liess die Liste nach
  dem ersten Buchstaben nur noch Einträge mit demselben Anfang zu. Jetzt kommt der Typ nach
  Korrespondent, Feldern und Zusammenfassung. Gemessen am Bußgeldbescheid: vorher 0 von 3 Läufen
  richtig, jetzt 3 von 3 („Bescheid"); fünf weitere Dokumente unverändert richtig. Reine
  Prompt-Hinweise zur Typ-Abgrenzung halfen dagegen nicht (0 von 1).

### Behoben — Panel-Anmeldung sah hinter dem Proxy nur eine IP

- **`PANEL_TRUSTED_PROXIES`:** Das Panel gab TinySesam keine Liste vertrauenswürdiger Proxys mit.
  Im Container ist der Reverse-Proxy nie `127.0.0.1` (TinySesams Vorgabe) — TinySesam verwarf
  deshalb `X-Forwarded-For`, und jeder Nutzer erschien unter der Proxy-IP: Rate-Limit, IP-Sperre
  und Audit-Log galten für alle gemeinsam. TinySesam meldete das beim Start als Warnung. Jetzt
  nimmt das Panel die Netze aller Proxys der Kette aus `PANEL_TRUSTED_PROXIES` (Komma-Liste); ein
  Eintrag, der kein IP-Netz ist, hält den Start an.
- **`--no-proxy-headers`** für uvicorn: die Client-IP bestimmt TinySesam selbst; schriebe uvicorn
  sie vorher um, hätte dessen Prüfung nichts mehr zu prüfen (TinySesam-README).

### Hinzugefügt — Regel zum Gegenüber einstellbar (Haushalt statt Firma); Mail-Nachlauf ersetzt den Typ

- **`eigene_regel`:** Die Regel, nach der Pass 1 bei gesetzten eigenen Namen das Gegenüber wählt, war
  fest für eine Firma geschrieben (Kunden, Ausgangsrechnung, Lohnabrechnung). Ein Haushalt hat andere
  Fälle — eigener Brief an eine Behörde, Lebenslauf, Vollmacht zwischen Mitgliedern. Die Regel ist
  jetzt einstellbar (Panel: Einstellungen → Korrespondenten, und im Knoten „Pass 1"); leer bleibt die
  eingebaute. Fest bleiben der Kopf (wer „wir" sind, mit Kennungen) und der Schluss „absender enthält
  NIE unsere eigenen Stammdaten" — ohne ihn trüge die Stammdaten-Erfassung die eigene IBAN beim
  Absender ein. `{ERSTER}` setzt den ersten eigenen Namen ein. Im Panel heisst das Feld jetzt
  „Eigene Namen" statt „Eigene Firmennamen".
- **Mail-Nachlauf (`CLASSIFY_SOURCE=mail`):** Ein Mail-Import, der den Mail-Kontext erst nach dem
  Import setzen kann und deshalb mit `CLASSIFY_FORCE` nachklassifiziert, ersetzt jetzt den von der
  Paperless-Automatik vorbelegten Dokumenttyp wie ein gewöhnlicher Import. Bisher blieb er stehen,
  weil jeder Lauf mit `CLASSIFY_FORCE` und fremder Quelle als Handaufruf galt. Im Verlauf heisst der
  Auslöser „Mail-Import".

### Behoben — neuer Absender auf kurzem Beleg; Hinzugefügt — KI-Knopf mit Fortschritt und Sperre

- **Neuer Korrespondent wurde nicht angelegt:** Die KI erkannte auf einem kurzen, frisch per OCR
  gelesenen Beleg den Absender richtig; weil kein bestehender passte, hätte er angelegt werden
  müssen. Stattdessen blieb der bisherige stehen — die Faustregel `bad_ocr()` (Länge, Wortanteil)
  hielt den 576-Zeichen-Text für unsicher, auch mit ausdrücklichem Hinweis. Jetzt entscheidet das
  Urteil der KI: Der bisherige bleibt nur, wenn sie den Text selbst als unlesbar meldet und kein
  Hinweis vorliegt (`korrespondent_behalten`). Test mit echtem Lauf, Mutation auf die alte Regel rot.
- **KI-Knopf: kein Doppelstart.** Ein Dokument, das schon wartet oder läuft, nimmt das Panel nicht
  noch einmal an (`laeuft_schon`), geprüft und belegt unter derselben Sperre — auch über mehrere Tabs
  oder Nutzer. In Paperless ist der Knopf während des Laufs gesperrt und zeigt einen Spinner.
- **Fortschritt:** Unten rechts eine Karte mit Spinner, aktuellem Schritt („Text per OCR lesen",
  „KI analysiert das Dokument" …) und Balken; `/knopf/status` liefert dafür je Dokument Status,
  Schritt und einen geschätzten Prozentwert aus den Schritten, die `classify.py` meldet. Wird die
  Seite während eines Laufs neu geladen, erkennt sie ihn und zeigt ihn weiter an. Ein Wächter-Test
  wird rot, sobald `classify.py` einen Schritt meldet, den die Anzeige nicht kennt.

### Hinzugefügt — Export-Knopf in Paperless (ein PDF oder einzeln, mit Inhaltsverzeichnis)

- Neuer Eintrag **„Export"** im Menü „Actions" der Mehrfachauswahl, neben „KI". Der Dialog bietet
  zwei Varianten:
  - **Ein PDF**: alle gewählten Dokumente zusammengefügt, ein Lesezeichen je Dokument (die
    Lesezeichen der Quelle darunter), optional **Seitenzahlen** („Seite i von n", auch auf gedrehten
    und beschnittenen Seiten) und ein **Inhaltsverzeichnis** vorn: Titel und „Seite n" springen zur
    ersten Seite des Dokuments, „In Paperless öffnen" führt zur Dokumentansicht.
  - **Einzeln**: jedes Dokument unverändert (byte-gleich mit dem Download aus Paperless) als eigene
    Datei; **Dateiname aus einer Vorlage** mit `{titel}` `{korrespondent}` `{typ}` `{datum}` `{jahr}`
    `{monat}` `{hinzugefuegt}` `{id}` `{asn}` `{seiten}` `{original}` und `{feld:Name}`; optional
    **durchnummeriert** (`001_`), als **ZIP** und mit **Inhaltsverzeichnis-PDF**. Dort verlinkt der
    Titel die Nachbardatei per relativem URI — dem folgt der PDF-Betrachter von Chrome, Remote-Go-To
    ignoriert er (beides gemessen) —, „Datei: …" dieselbe zusätzlich per Remote-Go-To für Betrachter,
    die Dateien selbst öffnen; dazu der Paperless-Link.
  - Beide: **Sortierung** nach einer Variable oder einem Feld, auf- oder absteigend (Text natürlich:
    „9" vor „10", Ä wie A; ohne Wert hinten; bei Gleichstand die Reihenfolge der Auswahl).
- Quelle ist das Archiv-PDF, sonst das Original, wenn es ein PDF ist. Alles andere wird übersprungen
  und genannt — im Dialog und im Verzeichnis unter „Nicht enthalten", mit Grund.
- **Rechte wie beim KI-Knopf, aber Leserecht genügt**: `X-Paperlaiss: 1` ist Pflicht, das Panel
  fragt mit der Paperless-Sitzung, und ein nicht lesbares Dokument lehnt den ganzen Export ab (403),
  statt es still wegzulassen. Status und Download prüfen bei jedem Abruf erneut. Auch Namen
  (Korrespondent, Typ, Felder) kommen über die Sitzung des Nutzers; die PDFs lädt das Panel mit
  seinem Token.
- **Grenzen und Aufräumen**: `EXPORT_MAX_DOKUMENTE` (1000), `EXPORT_MAX_MB` (2000, Summe der PDFs,
  beim Herunterladen blockweise gemessen), `EXPORT_PARALLEL` (1), höchstens fünf offene Aufträge. Das
  Ergebnis bleibt `EXPORT_AUFBEWAHRUNG_MIN` (20 Minuten) abrufbar, dann sind Auftrag und Dateien weg;
  liegen mehr als `EXPORT_SPEICHER_MB` (10000) fertige Exporte auf der Platte, fallen die ältesten zuerst
  (Zeitgeber je Auftrag; beim Start werden Reste eines früheren Prozesses gelöscht). Ein Abbruch
  räumt sofort auf. Links nach Paperless über `PAPERLESS_PUBLIC_URL`, sonst die Adresse der
  aufrufenden Paperless-Seite (nur vom selben Ursprung); Uhrzeit in `PAPERLESS_TIME_ZONE` bzw. `TZ`.
- **Dateinamen entschärft**: keine Pfadtrenner, Steuer- und Formatzeichen (auch keine
  Richtungsumkehr U+202E), keine unter Windows verbotenen Zeichen oder Namen, kein Punkt am Rand,
  höchstens 150 Bytes; Kollisionen — ohne Rücksicht auf Groß-/Kleinschreibung — werden „ (2)", „ (3)".
- **Bibliotheken** (gepinnt, neueste stabile): `pypdf[crypto]` 6.19.0 (BSD-3-Clause) fügt zusammen,
  setzt Links, Lesezeichen und die Seitenzahl-Ebene; `[crypto]`, damit auch AES-geschützte PDFs mit
  bloßem Besitzerpasswort lesbar sind. `reportlab` 5.0.1 (BSD) zeichnet Verzeichnis und Seitenzahlen
  und misst Textbreiten fürs Kürzen. fpdf2 wäre leichter, steht aber unter LGPL-3.0; reportlab passt
  ohne Abwägung zur MIT-Lizenz. Schrift: DejaVu Sans (`fonts-dejavu-core` im Abbild), sonst
  Helvetica. Nichts wird vom Browser nachgeladen.
- Tests: `tests/test_export.py` (Logik, stdlib-only, dazu per AST: jeder Export-Endpunkt fragt die
  Sitzung — vor jeder Suche nach dem Auftrag —, Status und Download prüfen erneut, Start lehnt
  Unlesbares ab, der Download misst die Größe); `tests/abbild_export.py` prüft den PDF-Bau im gebauten Abbild (neuer Schritt im CI-Job
  `image`); `tests/test_panel_js.py` prüft jetzt auch das Knopf-Skript mit `node --check`. 25
  Mutationen — je Schutz einer abgeschaltet — alle rot. Auf dem Testbett im Browser belegt: beide
  Varianten samt Downloads (mit pypdf geprüft: Sprünge, Lesezeichen, Seitenzahlen, ZIP-Namen,
  Link-Ziele, byte-gleich mit dem API-Download), Dokumente danach unverändert; Rechte, Grenzen und
  Aufräumen aus dem Browser heraus.

### Geändert — Paperless-Typ als Vorschlag, paperlaiss darf überschreiben

- Belegt die Paperless-Automatik (Zuordnungsregeln, Workflows) beim Import schon einen Dokumenttyp,
  geht er als „von Paperless vorbelegt (nur ein Vorschlag)" in die Nachricht an Pass 1, und
  paperlaiss darf ihn ersetzen — beim echten Import (keine `CLASSIFY_SOURCE`, kein `CLASSIFY_FORCE`),
  beim KI-Knopf und im Panel. Stehen bleibt ein vorhandener Typ beim Bestands-Durchlauf (`bulk`) und
  bei jedem Handaufruf mit `CLASSIFY_FORCE` — dort kann ihn ein Mensch gesetzt haben; eine unbekannte
  Aufrufart überschreibt nie. Bisher überschrieb nur der Knopf; ein von der Automatik gesetzter Typ
  verdrängte die KI. Eine unabhängige Prüfrunde fand in der ersten Fassung („alles ausser bulk")
  genau diese Lücke beim Handaufruf und eine ungetestete Schreibstelle — beides behoben, die
  Schreibstelle ist jetzt mit echten (nicht trockenen) Läufen getestet (Mutation rot).

### Geändert — KI-Antwort per JSON-Schema, Prompt-Caching, Anfang + Ende

- **Pass 1 und Pass 2 antworten nach JSON-Schema** (`response_format: json_schema`, strict) statt nur
  „irgendein JSON" (`json_object`): Dokumenttyp nur aus der Liste oder null, Felder, Absender-Daten
  und — bei Pass 2 — nur einer der Kandidaten. Zusatzschlüssel eigener Prompts bleiben erlaubt.
  Ein gültiges Schema garantiert den Aufbau, nicht die Richtigkeit der Werte.
- **Prompt-Caching** (`prompt_cache_key`, ein Schlüssel je System-Prompt): zwischengespeicherte
  Tokens kosten 10 %. Auf dem Testbett kamen ab dem zweiten Dokument 640–870 Token des Prompts aus
  dem Cache, beim OCR-Nachlauf 4034 von 7030. Die Nutzung je Aufruf steht im Trace (`ki_nutzung`).
- **Lange Dokumente: Anfang und Ende.** `content_max_len` (neu 10000) ist die Gesamtlänge, davon
  `content_end_len` (1000) vom Schluss — Summe und Fälligkeit stehen oft dort. Bisher gingen nur die
  ersten 7000 Zeichen an die KI. Stichprobe (13 Dokumente, darunter eines mit 38 800 Zeichen):
  Zuordnungen unverändert.

### Geändert — Gegenüber-Regel aufgeweicht, Bankdaten keine Kandidaten

- „correspondent ist nie die eigene Firma" war zu hart: Bei internen Dokumenten (Lohnabrechnung,
  Überweisungsliste) wich die KI auf die Bank aus, deren Bankverbindung darauf steht. Jetzt:
  Absender bei eingehenden, Empfänger bei eigenen Dokumenten an Kunden, die eigene Firma (unter dem
  ersten Namen aus `eigene_kennungen.namen`) nur bei internen Dokumenten ohne externes Gegenüber, eine
  Bank nur als Ausstellerin.
- Die Namenssuche überspringt Zeilen mit Bankdaten (IBAN, BIC, Bank, Konto) — bei kurzen Dokumenten
  lag die Fusszeile im Briefkopf-Fenster, und die Bank wurde zum einzigen Kandidaten.
- Stichprobe Testbett (13 Dokumente): interne Dokumente → eigene Firma, eigene Rechnungen/Verträge →
  Kunde, Lieferanten unverändert; ein Barverkauf ohne Kundennamen landet bei der eigenen Firma.

### Geändert — TinySesam 0.21.0

- Panel auf TinySesam **0.21.0** (Unterpfad-Montage T-15: Weiterleitungen, `next=` und Logout tragen
  `PANEL_PFAD`; belegt auf dem Testbett hinter einem abschneidenden Caddy). Beim Update beachten:
  `cryptography` kommt als Abhängigkeit mit; TinySesam legt `<PANEL_AUTH_DB>.key` neben der
  Benutzerdatenbank an — **mitsichern, getrennt von der Datenbank**; Sitzungen ohne „Angemeldet
  bleiben" enden nach 8 Stunden Leerlauf; neue Passwörter brauchen 15 Zeichen.

### Hinzugefügt — Panel unter einem Unterpfad (`PANEL_PFAD`)

- Das Panel läuft auch unter einem Pfad derselben Domain wie Paperless (etwa `/paperlaiss`), hinter
  einem Proxy, der den Präfix abschneidet. Jeder Link, jede Stil-/Skriptdatei und jeder API-Aufruf
  bekommt den Präfix (`huelle.u()`, `PL_BASIS` in `holen()`), uvicorn startet mit `--root-path`, und
  die Anmeldeseite zeigt das Logo unter dem Pfad. Passt `PANEL_BASE_URL` nicht zum Pfad, startet der
  Container nicht. Belegt auf dem Testbett hinter einem abschneidenden Caddy; die Weiterleitungen
  von TinySesam brauchen dafür 0.21.0 (Unterpfad-Montage, T-15).
- Mit `PANEL_OIDC_GROUPS` fordert das Panel den Scope `groups` an. Ohne ihn schickt PocketID keine
  Gruppen, und die Gruppensperre wiese jeden ab — auch den Admin (TinySesam gemeldet).

### Geändert — Kandidaten ohne Pass 0, Stammdaten nachtragen, eigene Firma

- **Pass 0 entfällt.** Statt eines eigenen KI-Aufrufs, der nur einen Absendernamen riet, sucht
  paperlaiss im Text nach den Stammdaten *aller* Korrespondenten (USt-ID, IBAN, Mail, Domain,
  Kundennummer) und im Briefkopf nach ihren Namen und Aliasen; die Absender-Mail zählt mit. Alles geht
  mit Fundstelle als Kandidat an Pass 1. Stichprobe auf dem Testbett (16 Dokumente gegen den Stand in
  Paperless): gleich viele Treffer wie mit Pass 0 (10), ein KI-Aufruf weniger.
- Die Absender-Mail ist ein **Kandidat, keine Zuordnung** — ein Portal verschickt Dokumente vieler
  Firmen von einer Adresse. Mail-Abgleich über volle Adresse, dann Domain (auch Subdomain, nie
  Freemail); mehrdeutig heißt „keine Aussage“. Bisher reichte ein Teilstring.
- **Stammdaten nachtragen** (`stammdaten_erfassen`, Vorgabe an): Pass 1 liefert die Kontaktdaten des
  Gegenübers (`absender`), paperlaiss schreibt sie nach der Zuordnung nur in **leere** Felder von
  `correspondents.json`, mit Herkunft (`erfasst`), die der Paperless-Dialog zeigt. Formate werden
  geprüft, die Absender-Mail nur bei nachweislicher Zugehörigkeit übernommen. Neues Feld **IBAN**.
  Panel und Klassifizierer schreiben unter derselben Dateisperre (`correspondents.json.lock`).
- **Eigene Firma** (`eigene_kennungen`: Namen, USt-IDs, IBANs, Mail-Domains und -Adressen): zählt nie
  als Absender, wird nie nachgetragen, ist bei der Namenssuche kein Kandidat, und Pass 1 erfährt, wer
  „wir“ sind — gesucht ist immer das Gegenüber.
- Ablauf und Lauf-Popup zeigen die neue Suche und das Nachtragen; ältere Läufe mit Pass 0 werden
  weiter angezeigt.

### Geändert — Panel auf Python 3.14, Ablauf mit Textvorschau

- Panel-Abbild auf `python:3.14-slim` (vorher 3.12; der Dependabot-PR dazu hatte sich selbst
  geschlossen). Auf dem Testbett gebaut und gestartet, alle Seiten laden.
- Ablauf und Lauf-Popup: Eingabe und Ausgabe zeigen immer die ersten drei Zeilen; ist mehr Text
  da, blendet er nach unten aus, und „… mehr anzeigen" klappt ihn auf. Passt alles, gibt es weder
  Ausblenden noch Knopf. Sonderweg per Inline-Maske, weil C22 kein line-clamp hat (C22 T-9).
- Auslöser und Ende größer (Chip, Symbol, Schrift).
- Lauf-Popup: die Ausgabe von „Nach Paperless geschrieben" ist aufgeklappt; die
  Korrespondenten-Zuordnung steht als Text im Kasten statt als Chip.
- Backlog T-4 („Erneut verarbeiten" gegen „KI") verworfen: bleibt so (PO-Entscheidung).

### Geändert — Korrespondent zuordnen (Pass 2) in derselben KI-Unterhaltung wie Pass 1

- Pass 2 ist kein eigener Aufruf mit nur dem Namen mehr, sondern eine weitere Nachricht in der
  Pass-1-Unterhaltung: die KI sieht dabei das ganze Dokument und ihre eigene Analyse
  (`pass2_frage()`). Die Schnittstelle hat kein Gedächtnis — der Verlauf wird mitgeschickt, wie
  schon beim OCR-Nachlauf und der Selbstkorrektur. Test belegt die Verdrahtung (Mutation rot).
- Ablauf: Regeln als Tabelle „Wenn → Dann" in normaler Schrift, der aktuelle Stand der
  Einstellungen getrennt darunter (vorher Plaketten mit gemischtem Text).
- Aktivität: „Info" hieß in Wahrheit „Trockenlauf" (DRY, nichts geschrieben) — jetzt so
  benannt; sonstige unbekannte Zeilen heißen „Hinweis".
- Aktivität: fünf Kennzahlen wieder in einer Reihe; Verlauf über die volle Breite mit 60 Tagen als
  flache Balkenreihe (das C22-Diagramm hat ein festes Seitenverhältnis — Sonderweg, in C22 gemeldet);
  Symbole je Ereignisart.
- Lauf-Popup scrollt (der Dialoginhalt war abgeschnitten).
- Ablauf: Schritt „Mistral-OCR · Text neu lesen" mit seinen Bedingungen statt „Text brauchbar?";
  Symbole je Schrittart, größere Überschriften und Pfeile.
- Lauf-Popup: nur noch die Schritte, die in diesem Lauf passiert sind (kein OCR-Schritt ohne OCR).
- Ablauf und Lauf-Popup: Symbole getrennt neben den Chips und größer, noch größere Pfeile mit
  mehr Abstand zu den Kästen, mehr Luft zwischen Kopf und Inhalt; im Popup werden die
  Kastenränder nicht mehr abgeschnitten. Die Schritt-Kästen heben sich mit eigener Fläche und
  Schatten vom Hintergrund ab; der Chip nennt, wer den Schritt ausführt („paperlaiss" statt
  „Schritt").
- Ablauf und Lauf-Popup: ein Schritt ist jetzt ein nummerierter Container um alles, was zu ihm
  gehört (Vorbereiten · Text beschaffen · Absender erkennen · Analysieren · Korrespondent
  zuordnen · Schreiben), darin die Teilschritte mit kleinen Pfeilen. Oben stehen die Auslöser je
  mit Symbol (im Popup der eine, der den Lauf gestartet hat), unten „Ende" mit Haken bzw.
  „Abgebrochen" mit Kreuz — beide mit Abstand zum Rand.
- Panel: kleinere Schrift überall. Ablauf: jeder Block sagt in einem Satz, was er tut („OCR — Text
  neu erkennen" statt „Text neu lesen"); Eingabe und Ausgabe als abgesetzte Kästen mit farbigem
  Etikett statt schlichter Aufklapp-Zeilen.
- Pass 1: ein Feld statt zwei für den System-Prompt — die Anweisung, wie sie an die KI geht, mit
  hinterlegten eingesetzten Werten; „Bearbeiten" öffnet die Vorlage darüber, und jede Änderung
  rechnet die Vorschau live neu (`POST /api/prompt-vorschau` mit dem Entwurf, speichert nichts).
  Unverändert gespeichert heißt: eingebauter Prompt, keine Kopie.
- Die Nachrichten an Pass 0, Pass 1 und Pass 2 zeigt der Ablauf jetzt im echten Wortlaut, mit
  Beispielwerten und — bei Pass 1 — der Bedingung je Block. System-Prompt und Pass-1-Nachricht
  entstehen dafür in `classify.py` aus Stücken (`baue_system_teile`, `pass1_system_teile`,
  `pass1_nachricht_teile`, `pass0_nachricht`); der Lauf fügt sie zusammen, ein Test vergleicht
  Zeichen für Zeichen mit der bisherigen Nachricht (Mutation rot).
- Pass 1: Die Kandidatenliste ist ein Angebot, keine Pflicht. Bisher hieß es „wähle GENAU einen
  dieser Namen; nur wenn wirklich keiner passt einen neuen" — das drängte die KI zur Liste, und ein
  ähnlicher, aber falscher Name wurde exakt übernommen und direkt zugeordnet (Pass 2 prüft nur
  Namen, die nicht exakt passen). Jetzt: passt einer, seinen Namen exakt übernehmen; sonst den
  tatsächlichen Absender nennen.
- Panel: eine Spur für alle Seiten (die innere, schmalere entfällt).
- Panel: „Nachbearbeitung" heißt jetzt „Eigenes Skript danach (optional)" — sie ist nicht die
  Selbstkorrektur bei abgelehnten Werten, die gehört zum Schreiben. Mehr Luft um den Seitentitel.

### Hinzugefügt — Stammdaten der Korrespondenten im Paperless-Dialog

- Das Knopf-Skript blendet im Bearbeiten-Dialog eines Korrespondenten den Abschnitt *paperlaiss*
  ein: Kontext für die KI, Aliase, E-Mail, Mail-Domains, Kundennummer, USt-ID, Telefon, Adresse.
  Gespeichert mit Paperless' *Save* über `GET/POST /knopf/korrespondent/{id}`; berechtigt ist, wer
  den Korrespondenten in Paperless ändern darf. Import-Felder (`quelle`, `extern_id`) bleiben
  beim Speichern erhalten (`kern.korr_eintrag()`).
- Panel: der Seitenkopf mit den Aktionen (etwa „Speichern") bleibt beim Scrollen stehen.

### Geändert — ein Knopf „KI", Ablauf als Schrittliste mit Eingabe und Ausgabe

- Der OCR-Knopf und der Nur-OCR-Modus (`CLASSIFY_NUR_OCR`) entfallen — der KI-Knopf liest ohnehin
  immer per Mistral-OCR neu. Der Knopf heißt nur noch „KI", auch im Menü „Actions".
- **Ablauf & Prompt** und der **Lauf** in der Aktivität nutzen dieselbe Schrittdarstellung: Nummer,
  Art, Regeln „wenn … → …", aufklappbar Eingabe und Ausgabe — bei KI-Aufrufen Prompt und Antwort.
  Keine Rauten mehr. Der Prompt von Pass 1 ist im Ablauf direkt bearbeitbar.
- Pass 0 legt Prompt und Antwort jetzt im Trace ab; die kleinen Prompts von Pass 0/2 sind
  Konstanten (`PASS0_SYSTEM`, `PASS2_SYSTEM`) und erscheinen in der Vorschau.
- Panel: Titelleiste und Inhalt in einer begrenzten Spur; neue Seite **Info** mit GitHub-Link.

### Geändert — Knöpfe rufen paperlaiss direkt; Tag-Auslöser entfernt

- KI-/OCR-Knopf rufen das Panel direkt (`POST /knopf`, Status `GET /knopf/status`). Berechtigt
  ist, wer das Dokument in Paperless ändern darf — geprüft mit der Paperless-Sitzung des Nutzers
  (`user_can_change`, Logik `kern.knopf_rechte()`). Kein Tag, kein Hinweisfeld, kein Workflow mehr.
- **Entfernt:** Webhook `/redo`, `REDO_SECRET`, `deploy/neu-klassifizieren-einrichten.py`, die
  Config-Schlüssel `redo_tag`, `ocr_tag`, `hinweis_field`. Neu: `PAPERLAISS_URL` (Paperless-Container),
  `PAPERLAISS_KNOPF_ORIGIN` (Panel, nur bei getrennten Adressen).
- In der Mehrfachauswahl stehen KI und OCR jetzt im Menü **Actions** statt als eigene Knöpfe.

### Geändert — Panel: Navigation in der Titelleiste, Ablauf als Flussdiagramm, Einstellungen erklärt

- Keine Seitenleiste mehr; die drei Seiten stehen in der Titelleiste.
- **Ablauf & Prompt** nach den üblichen Flussdiagramm-Regeln: Oval Start/Ende, Raute Entscheidung
  mit beschrifteten Zweigen, Paperless-Schritte hinterlegt, KI-Knoten mit Eingabe → Modell →
  Ausgabe; Legende oben.
- **Einstellungen** in Gruppen, jede mit Titel und Beschreibung (`seiten.EINSTELLUNGEN`); ein Test
  stellt sicher, dass jeder Schlüssel des Klassifizierers eine hat. Der Klassifizierer gibt nur noch
  Schlüssel aus, die er kennt — veraltete Reste einer alten Datei erscheinen nicht mehr.

### Geändert — Panel neu auf C22: Aktivität mit Filtern, Lauf als Entscheidungsbaum, Ablauf-Editor

- **Aussehen aus C22** (vendort unter `panel/static/c22/`, `scripts/vendor-c22.sh`, mit Herkunft
  und dem OFL-Lizenztext der Schrift Inter). Gleiche Navigation auf jeder Seite, die aktive
  hinterlegt. Wächter `tests/test_c22_klassen.py`: jede Klasse und Variante muss im Pack stehen.
- **Aktivität:** Kennzahlen und Verlauf filtern die Liste (Filter in der Adresse, Zurück hebt ihn
  auf), 100 Einträge je Seite (`/api/aktivitaet`, Logik `kern.aktivitaet()`); eine Zeile öffnet den
  Lauf mit Entscheidungsbaum, Prompt, Ausgabe und OCR-Text als Markdown.
- **Ablauf & Prompt:** Entscheidungsbaum mit großen Pfeilen; ein Klick auf einen Knoten bearbeitet
  seine Einstellungen, auch den Prompt.
- **Einstellungen/Config:** das Panel zeigt die wirksame Config (Datei + Vorgaben,
  `CLASSIFY_DUMP_CONFIG=1`) und schreibt beim Speichern nur geänderte Schlüssel.
- **Entfernt:** Korrespondenten-Seite samt Zusammenführen (Stammdaten gehören nach Paperless bzw.
  ins eigene System), `/api/stats`, `/api/feed`, `/api/correspondents*`; `/trace/{id}` leitet in
  die Aktivität um.

### Behoben — Läufe mit OCR fehlten bei „klassifiziert"

- `log_art()` suchte Teiltexte der Reihe nach; die Erfolgszeile eines Laufs mit OCR
  („OK 913 | … | OCR-rescue(340)") traf zuerst „OCR-rescue". Jetzt entscheidet das erste Wort.
- Die OCR-Schlüsselwörter verloren in PR #58 ihre Leerzeichen (`' der '` → `der`, traf dann auch
  „oder"); wieder wörtlich.

### Geändert — Knöpfe auch in der Mehrfachauswahl, „Suggest" ausgeblendet

- KI/OCR stehen jetzt auch in der Leiste der Mehrfachauswahl und gelten für alle markierten
  (sichtbaren) Dokumente — über Paperless' Sammelbearbeitung, ein Workflow-Lauf je Dokument.
  Mit Hinweis wird nur das Hinweisfeld gesetzt, damit nicht zwei Läufe je Dokument entstehen.
- Paperless' eigenes „Suggest" ist in der Dokumentansicht ausgeblendet.
- Das Panel fährt Läufe aus Paperless höchstens `PANEL_PARALLEL` (Vorgabe 2) gleichzeitig.

### Hinzugefügt — KI- und OCR-Knopf in Paperless (ohne Fork)

- `deploy/paperless-knoepfe/`: Init-Skript für `/custom-cont-init.d` + Browser-Skript. **KI**
  (optionaler Hinweis → neu klassifizieren mit OCR), **OCR** (nur Text neu lesen). Die Knöpfe
  nutzen nur die Paperless-API mit der Sitzung des Nutzers; ausgelöst wird über den vorhandenen
  Workflow. Fertig-Signal: der Lauf setzt den Marker-Tag wieder bzw. entfernt den OCR-Tag erst
  mit dem Text — danach lädt die Seite neu.
- **Nur-OCR-Modus** (`CLASSIFY_NUR_OCR=1`, Auslöser-Tag `ocr_tag`), Einrichtungsskript legt Tag
  und dritten Workflow-Auslöser an.
- **Beim ausdrücklichen Neu-Klassifizieren** (Knopf, Panel) darf die KI einen vorhandenen
  Dokumenttyp ändern; automatisch weiterhin nur einen leeren setzen (`typ_setzen()`).

### Hinzugefügt — Ablauf & Prompt im Panel (`/ablauf`)

- Jeder Schritt eines Laufs mit den aktuellen Einstellungen (Auslöser, Schleifenschutz, OCR-Regeln,
  Pass 0/1, OCR-Nachlauf, Schreiben, Nachbearbeitung) und darunter der **System-Prompt von Pass 1,
  wie er gesendet wird**. Gebaut wird er von `classify.py` selbst (`CLASSIFY_PROMPT_VORSCHAU=1`,
  gemeinsame Funktion `pass1_system()`); ein Test belegt, dass Vorschau und gesendeter Prompt
  Zeichen für Zeichen gleich sind.

### Geändert — Neu klassifizieren schreibt direkt, immer mit OCR; Vorschlagsmodus entfernt

- **Auslöser aus Paperless** (Tag bzw. Hinweisfeld) klassifiziert neu, **immer mit Mistral-OCR**,
  und schreibt direkt. Der Lauf startet im Hintergrund (`/redo` antwortet 202), weil er mit OCR
  länger dauert, als Paperless auf einen Webhook wartet.
- **Vorschlagsmodus entfernt** (`CLASSIFY_PROPOSE`, Ablage `proposals/`, Annehmen/Verwerfen im
  Panel). paperlaiss ist Middleware; entschieden wird in Paperless.
- `deploy/vorschlagsmodus-einrichten.py` heißt jetzt `deploy/neu-klassifizieren-einrichten.py`.

### Hinzugefügt — OCR-Fallback mit Regeln und KI-Meldung (`ocr_regeln`)

- **Vor Pass 1:** einstellbare Regeln statt fest verdrahteter Heuristik, neu mit Zeichensalat-Anteil.
  Die Gründe stehen im Trace. Am Testbett (632 Dokumente) greifen die Regeln bei 33, Zeichensalat
  bei keinem sauberen Dokument.
- **Nach Pass 1:** meldet die KI unlesbaren Text (oder, wenn eingeschaltet, fehlt Typ bzw.
  Korrespondent), wird per OCR neu gelesen und erneut analysiert. Dieser Zweig war seit dem
  Aufräumen am 2026-09-21 nur noch eine Meldung — der alte Code dazu war unerreichbar. Ein Test
  lässt `main()` jetzt gegen gefälschte Aufrufe laufen und belegt die Verdrahtung.

### Hinzugefügt — Anmeldeseite für das Panel (TinySesam)

- **`PANEL_AUTH=tinysesam`:** eigene Anmeldeseite statt nur Bearer-Token. OIDC (PocketID) über
  `PANEL_OIDC_*`, Benutzername + Passwort nur mit `PANEL_PASSWORD_LOGIN=1` (Testsystem), keine
  Selbstregistrierung. Fehlkonfiguration (kein Anmeldeweg, halbe OIDC-Angaben, Admin-Konto ohne
  Passwort-Login) beendet den Start mit einer Meldung, statt offen oder unbenutzbar zu laufen.
  Abmelde-Link in jeder Panel-Seite; `PANEL_TOKEN` bleibt für Skripte gültig. Neue Abhängigkeit
  des Panels: `tinysesam[oidc,argon2]==0.20.1`.
- **Projektbild im Panel:** groß über der Anmeldeseite (mit Bildnachweis), klein in jedem
  Seitenkopf, als Favicon. Die Datei liegt jetzt unter `panel/paperlaiss.png` (vorher `docs/`),
  weil nur `panel/` ins Abbild gebaut wird — eine Quelle statt einer Kopie.

### Behoben — Bestandsprompts verloren still Tags und Zusammenfassung

Aufgefallen beim Umstieg einer Installation vom älteren Stand auf den Repo-Stand: der Lauf sah
normal aus, vergab aber keinen einzigen Tag und ließ das Zusammenfassungsfeld leer.

- **Platzhalter `{TAGS}` wird wieder ersetzt.** Der Code kannte nur noch `{TAGBLOCK}`; ein
  `system_prompt` mit dem älteren `{TAGS}` bekam keine Tag-Liste. Neu: `{TAGS}` erhält die reine
  Liste, `{TAGBLOCK}` den ganzen Block, und bei aktivem Tagging ohne beide Platzhalter wird der
  Block angehängt statt verschluckt (`baue_system()`).
- **Zusammenfassung auch aus `summary_long`/`summary_short`.** Ältere Prompts verlangen diese
  Schlüssel, und das Modell hält sich daran (`summary_aus()`).

### Geändert — Python-Untergrenze bewusst an die neueste stable Reihe gebunden (T-3)

- `requires-python` folgt weiter der Testmatrix (die drei neuesten stable Reihen) — jetzt als
  Entscheidung festgehalten statt als Nebenwirkung einer Kit-Prüfung. Mit Python 3.15 steigt die
  Untergrenze auf 3.13. Gemessen läuft `classify.py` auch unter 3.8; zugesagt wird das nicht.

### Behoben — Build-Kontext ohne `.dockerignore`

- **`panel/.dockerignore` neu.** Gebaut wird aus `./panel`, eine Ignore-Liste gab es dort nicht —
  folgenlos nur, weil das Dockerfile jede Datei gezielt kopiert. Neuer Test: jeder Build-Kontext aus
  den Workflows hat seine `.dockerignore` (mit `.env` und `**/__pycache__`), und keine liegt
  außerhalb eines Kontexts, wo sie nie griffe.

### Geändert — Testbasis auf Kit 0.16.2 (Gleichstand)

`repokit sync` verteilte bisher den **Arbeitsbaum** des Kit-Klons statt des freigegebenen
Standes auf dessen Default-Branch. Dieses Repo bekam dadurch ein `tests/_kit` mit der
Aufschrift 0.16.1, das zu dem Zeitpunkt noch nicht beschlossen war — der Inhalt war nicht
falsch, aber er war nie freigegeben. Welcher Stand ein Repo abbekam, hing allein daran, was
im Kit-Klon gerade ausgecheckt war.

Kit 0.16.2 behebt die Ursache: die Quelle wird aus `origin/<default-branch>` materialisiert
und für den ganzen Lauf festgehalten. Dieser Commit ist die Gegenprobe dazu — ein
gewöhnlicher `repokit sync .` liefert jetzt 0.16.2, ohne Kunstgriff. An den verteilten
Dateien ändert sich nichts außer der Versionsangabe: der Fehler saß im Werkzeug, nicht im
Kit-Inhalt.

### Geändert — Dependabot bündelt Patch und Minor, Auto-Merge ist aus

Jeder `updates:`-Block in `.github/dependabot.yml` hat jetzt eine Gruppe `klein`, die
**patch und minor** in EINEN PR zusammenfasst. Majors bleiben absichtlich draußen und kommen
einzeln.

Anlass ist eine Entscheidung mit Vorgeschichte: Auto-Merge war repo-weit aktiv und hat
Dependabot-PRs **selbst gemergt** — Tage nach dem Aktivieren und nach einem Rebase, den
niemand angesehen hat. Der Schalter `allow_auto_merge` ist deshalb aus, gemergt wird von
Hand. Die Bündelung ist die Gegenleistung dafür, dass „von Hand" nicht „mehr Arbeit" heißt:
ein Patch-Bump mit gepinntem SHA und grüner Suite braucht keinen eigenen PR, ein Major
schon — der kann die Laufzeit wechseln (node20 → node24) oder Eingaben entfernen.

Bei pip ersetzt `klein` die bisherige Gruppe `alle` (`patterns: ["*"]` ohne Filter). Zwei
Gruppen mit demselben Muster im selben Block überschneiden sich, und Dependabot verlangt
eindeutige, nicht überlappende Gruppen — also umbauen statt daneben setzen.

### Geändert — Testbasis auf Kit 0.16.1

`repokit sync` zieht drei Korrekturen nach:

- **oktal escapte Umlaute in `git ls-tree`**: eine vorhandene Datei mit Umlaut im Namen galt
  der Dateilisten-Prüfung als fehlend.
- **eine Subdomain namens `www` ist keine interne Dienst-Subdomain** mehr: das Muster traf
  vorher jede Quellenangabe dieser Form. Der Anker sitzt jetzt am Anfang des Hostnamens,
  damit ein Dienstname vor dem `www` nicht durchschlüpft.
- **generierte Dateien** (Lock-Dateien, IDE-Helfer) sind von den **Adress**prüfungen
  ausgenommen — ausdrücklich **nicht** von der Geheimnis-Prüfung.

### Sicherheit — jeder `actions/checkout` gibt das git-Token nicht mehr weiter

Alle Checkout-Schritte in `ci.yml` und `release.yml` setzen `persist-credentials: false`.
Ohne das legt checkout das Token so ab, dass **jeder spätere Schritt im selben Job** es lesen
kann — und nach dem Checkout läuft fremder Code (Build-Skript, Action eines Dritten). Seit
checkout@v6 liegt es in `$RUNNER_TEMP` statt in `.git/config`, damit ist es kleiner geworden,
aber nicht weg.

Kein Job hier braucht das Token: der Release veröffentlicht über `gh release create` und
`docker/login-action`, beide mit eigenem Token aus der Umgebung. Es gibt daher **keine
Ausnahme**. Das ist eigene Härtung, kein belegter Standard — GitHub empfiehlt es nirgends
ausdrücklich.

### Geändert — Testbasis auf Kit 0.14.0, drei neue Wächter scharf

`repokit sync` zieht drei Prüfungen nach, die ab jetzt auch gerufen werden:

- **Dateiliste vollständig**: eine leere oder lückenhafte Dateiliste macht jede folgende
  Hygiene-Prüfung grün, ohne dass sie etwas angesehen hat. Wird gegen `git ls-tree -r HEAD`
  gezählt.
- **`persist-credentials: false`** an jedem Checkout (siehe oben) — mechanisch statt auf Zuruf.
- **keine blanken fremden Hostnamen**: die bisherige Adressprüfung sucht nur URLs *mit*
  Schema, das Infrastruktur-Muster verlangt drei Namensteile. Eine blanke Second-Level-Domain
  fiel durch beide. Der Grundstock (`python.org`, `devguide.python.org`, `flaticon.com`,
  `ghcr.io`) ist durchgesehen und freigegeben; jede **neue** Adresse wird ab jetzt rot.

### Geändert — Python 3.12 ist die neue Untergrenze (Matrix 3.12 / 3.13 / 3.14)

`requires-python` steigt von `>=3.10` auf `>=3.12`, die CI fährt **3.12, 3.13, 3.14** statt
3.10 / 3.12 / 3.13.

Dahinter steht keine Zahl, sondern ein Fenster: **die letzten drei stable Minors**. Python 3.10
geht am 31.10.2026 EOL — eine Version, die niemand mehr fährt, ist eine Zusage ohne Deckung.
Die Obergrenze bleibt bewusst bei 3.14: 3.15 erscheint am 01.10.2026, kommt aber erst ins Gate,
wenn sie auch wirklich gelaufen ist.

Geführt wird die Matrix jetzt an **einer** Stelle (`repokit`, `tests/_kit/python_matrix.json`);
das CI-Abbild `ci-python-web` trägt dieselben drei Interpreter.

### Hinzugefügt — vier Panel-Blöcke (T-1)

- **Einstellungen** (`/einstellungen`): alle Konfigurationswerte in der Oberfläche, mit passendem
  Eingabeelement je Typ. Der Typ wird aus dem aktuellen Wert abgeleitet — ein neuer Schlüssel
  erscheint von selbst, statt vergessen zu werden. Schlüsselfelder bleiben ausgespart.
  Formulareingaben werden **typsicher** zurückgewandelt (`"350"` → `350`, `"0,2"` → `0.2`); was
  sich nicht umwandeln lässt, wird **übergangen und gemeldet** statt geraten.
- **Korrespondenten zusammenführen**: Mehrfachauswahl, Dokumente umhängen, Dubletten löschen.
  Die Metadaten werden verschmolzen — das Ziel behält seine Werte, leere Felder werden gefüllt,
  Domains und Aliase **vereinigt** (sonst legt der Feedback-Loop den Korrespondenten neu an).
- **Verlauf** (30 Tage) mit Auffälligkeiten-Liste. Lücken werden aufgefüllt: „seit drei Wochen
  läuft nichts" sieht man nur mit leeren Tagen. Ein Fehler gilt als gelöst, wenn für dasselbe
  Dokument **später** ein erfolgreicher Lauf steht.
- **Trace-Ansicht** (`/trace/{id}`): der Lauf in fünf aufklappbaren Schritten statt als
  JSON-Block. Bei der Fehlersuche ist die Frage fast immer „an welcher Stelle ist es gekippt".

### Hinzugefügt — Naht für installationseigene Schritte

Ein optionaler Konfigurationsschlüssel `nachbearbeitung` nennt ein Skript, das **nach** dem
Writeback läuft und Dokument-ID, Erfolg, Patch und die lesbare Fassung als JSON auf stdin
bekommt. Damit braucht eine Installation, die mehr will als Klassifizierung — eine Verknüpfung
in ein Fremdsystem, hauseigene Regeln —, keinen Fork mehr. Genau daraus waren mehrere
auseinanderlaufende Stände desselben Codes entstanden.

Das Skript **darf scheitern**: ein Fehler wird protokolliert, beendet aber nicht den Lauf (die
Klassifizierung ist dann bereits geschrieben). Im Trockenlauf läuft es nicht.
→ `deploy/nachbearbeitung-beispiel.py`, Begründung in `backlog/ADR-3-naht-statt-fork.md`.

### Behoben

- **`build_cfs` vermischte drei Feld-Semantiken** und machte dadurch zwei Dinge falsch, die der
  länger laufende Produktivstand richtig macht:
  - Die **Zusammenfassung landete zweimal** in der `custom_fields`-Liste — einmal mit dem alten Wert
    aus der Schleife, einmal mit dem neuen am Ende.
  - Das **Hinweisfeld wurde nie geleert.** Der Aufrufer setzte `{<Hinweisfeld>: None}`, aber die
    Prüfung auf `skip_fids` griff vorher und behielt den alten Wert. Da der Redo-Trigger auf
    „Hinweisfeld ist befüllt" hört, hätte er nach jeder Verarbeitung erneut gefeuert.

  Ursache war eine: `skip_fids` konnte nur *behalten*, musste aber auch *leeren* und *ersetzen*
  abbilden. Neu ist dafür ein eigener Kanal `code_flds={fid: wert}` — was der Klassifizierer selbst
  setzt, getrennt von dem, was die KI vorschlägt. `None` entfernt die Feldzuordnung. Der eigene Kanal
  sorgt nebenbei dafür, dass ein halluzinierter Feldname der KI **kein** geschütztes Feld erreichen
  kann; bisher schützte nur, dass solche Felder gar nicht erst im Prompt stehen.

- **`build_cfs` war ungetestet** — als einzige Funktion, die entscheidet, *was* geschrieben wird,
  und ohne Netz prüfbar. Neun Fälle ergänzt (beide Regressionen, die gewohnten Wege
  BEHALTEN/null/neuer Wert, und dass ein manuelles Feld auch dann geschützt bleibt, wenn die KI
  seinen Namen nennt).

### Geändert — Icon und Bildnachweis

Das Projektbild ist jetzt ein Papierschiffchen (`docs/paperlaiss.png`) statt der bisherigen
Klorolle. Bildnachweis entsprechend auf **Magnific** umgestellt, in beiden Sprachfassungen.

### Behoben — Backlog-Index las sich falsch

Ein Meilenstein **ohne** Aufgaben bekam im generierten `backlog/README.md` die Zeile
`… — — erledigt` (leere Quote plus das Wort „erledigt"). Der offene Meilenstein M-1 sah damit
aus wie ein abgeschlossener. Steht jetzt als „noch keine Aufgaben" da, mit einer Prüfung
in der Hygiene-Suite.

### Hinzugefügt — Backlog im Repo (`backlog/`)

Meilensteine, Aufgaben und **Entscheidungen (ADR)** liegen als Markdown mit Frontmatter unter
`backlog/`, geprüft von der Testsuite (`python3 scripts/_backlog.py list|check|index`).
Verworfene Entscheidungen werden nicht gelöscht, sondern bekommen `status: verworfen` und
`superseded_by`.

### Geändert

- **Geteilte Testbasis auf repokit 0.7.0** (`repokit sync`, von 0.6.1): bringt
  `tests/_kit/headers.py` mit — Prüfungen für Security-Header und Cookie-Flags. paperlaiss setzt
  derzeit keine eigenen Cookies, die Datei liegt für später bereit. Der Sync zieht außerdem die
  Sperrlisten auf den Stand von 0.7.0 nach (ein Namens-Hash weniger, aus 0.6.2).

### Hinzugefügt

- **Bildnachweis** fürs Logo (`docs/toilet-roll.png`) im README beider Sprachfassungen: Link auf die
  Flaticon-Autorenseite (Creaticca Creative Agency), öffnet in neuem Tab, im Format
  `Icon: … PNG Image by … - flaticon.com`. `flaticon.com` ist damit ein erlaubter Attributions-Host
  in der Hygiene.

### Hinzugefügt — Grundstock vom 2026-07-12 (Bootstrap)

- **Klassifizierer** (`classify.py`): grounded Dokumenten-Klassifizierer für Paperless-ngx als
  Ersatz für paperless-ai. Stdlib-only, mandantenunabhängig (Feld-/Tag-Auflösung per Name).
  Dokumenttyp und Korrespondent mit Feedback-Loop gegen Dubletten, typgerechte Custom-Fields
  (Wert / `null` / `BEHALTEN`), OCR-Rescue via Mistral, Dokumentdatum-Korrektur, Self-Repair-Loop
  und optionales Tagging/Summary/Redo/Herkunft-Kontext.
- **Panel** (`panel/`): schlankes FastAPI-Dashboard mit Live-Status, Kennzahlen, Trace-Inspektor,
  manuellem Klassifizieren, JSON-API und Korrespondent-Metadaten-Store; optionaler `PANEL_TOKEN`.
- **Ingest-API**: `POST /ingest` reicht externe Scans an Paperless durch und vergibt ein Quelle-Tag,
  ein Token je Eingang.
- **Repo-Gerüst** nach dem Bootstrap der übrigen öffentlichen Repos: MIT-Lizenz, zweisprachige
  Doku (Root Englisch, Übersetzungen unter `i18n/`), Verhaltenskodex, Sicherheitsrichtlinie,
  Mitwirken-Leitfaden, geteilte Testbasis (`tests/_kit/`), gehärtete Workflows (SHA-gepinnte
  Actions, `permissions:`, `ubuntu-latest`) und Dependabot.
