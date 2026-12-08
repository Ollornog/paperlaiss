<p align="center"><img src="panel/paperlaiss.png" alt="paperlaiss" width="250" height="250"></p>

<h1 align="center">paperlaiss</h1>

<p align="center"><b>English</b> · <a href="i18n/README.de.md">Deutsch</a></p>

<p align="right">
<a href="https://github.com/Ollornog/paperlaiss/actions/workflows/ci.yml"><img src="https://github.com/Ollornog/paperlaiss/actions/workflows/ci.yml/badge.svg" alt="tests"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-informational.svg" alt="License: MIT"></a>
<img src="https://img.shields.io/badge/python-3.13%2B-blue.svg" alt="Python">
</p>

> 🚧 **Work in progress** — under active development; interfaces and structure may still change before a stable `1.0` release.

### A grounded document classifier for Paperless-ngx.

A lean, self-contained replacement for [paperless-ai](https://github.com/clusterzx/paperless-ai).
It runs as a `POST_CONSUME_SCRIPT` (or by hand, or from the panel) and writes metadata straight
back through the Paperless REST API.

The classifier is **stdlib-only** — no packages to install — and **tenant-agnostic**: every field
and tag is resolved by *name* against the API, and every behaviour is a switch in the config. An
optional FastAPI panel adds an admin view and an ingest endpoint.

---

## What it does

- **Document type** and **correspondent**, with a **feedback loop** against what already exists
  (token match plus an LLM pass) that prevents duplicates and hallucinations — no "STRATO GmbH"
  next to "Strato".
- **Custom fields** filled type-correctly, three ways per field: a value, `null` to clear it, or
  `BEHALTEN` ("keep") when the model is unsure.
- **OCR rescue**: weak or garbage text is re-read with **Mistral OCR** — automatically, or on the
  model's own request.
- **Document date** corrected to the real issue date, not a date merely referenced in the body.
- **Self-repair**: on an API validation error the model fixes its own field values in a ping-pong
  loop until the `PATCH` lands.
- Optional, per config: content **tagging**, an adaptive **summary**, **redo from Paperless** (a
  trigger tag plus a hint field), and **origin context** (a mail or chat cover note).

**Deliberately out of scope:** owner and permission assignment (that stays with the Paperless
consume path / `post-consume.sh`), contract and device links, tax automation — those are
tenant-specific.

## Setup

1. **Secrets as environment variables** (never in the config or the repo):
   ```bash
   export PAPERLESS_TOKEN=<paperless-api-token>
   export MISTRAL_KEY=<mistral-api-key>
   ```
   The token belongs to a **service account** with superuser rights (classification, the routing and the
   warranty run read and change documents of every account, routing also sets owner and permissions), not to a
   person: then a person can work without superuser and sees only their own documents. Correspondents and tags
   paperlaiss creates have no owner (since 0.11.2), so every account sees them.
2. Adjust **`classify-config.json`** (model, `tagging_enabled`, `marker_tag`, `reserved_tags`, …).
3. Wire it in as a post-consume script in Paperless:
   ```
   PAPERLESS_POST_CONSUME_SCRIPT=/path/to/classify.py
   ```
   (Paperless sets `DOCUMENT_ID`.) The Python standard library is enough — no extra packages.
   Supported are the three most recent stable Python releases (currently 3.13–3.15); the minimum
   rises with each new Python release on purpose.

## Manual runs and testing

```bash
CLASSIFY_DRY=1  CLASSIFY_DOC=<id>  python3 classify.py     # print only, write nothing
CLASSIFY_FORCE=1 CLASSIFY_DOC=<id> python3 classify.py     # redo an already-classified document
CLASSIFY_FORCE_OCR=1 CLASSIFY_DOC=<id> python3 classify.py # force Mistral OCR
CLASSIFY_KONTROLLE=1439-1859 [CLASSIFY_DRY=1] python3 classify.py # control run: checks only, no model
CLASSIFY_STAMMDATEN=<correspondent id> python3 classify.py # master-data proposals from its documents, writes nothing
CLASSIFY_DRY=1 CLASSIFY_WIE_IMPORT=1 CLASSIFY_DOC=<id> python3 classify.py # as on import (metadata hidden)
CLASSIFY_GARANTIE=1 [CLASSIFY_DRY=1] python3 classify.py   # daily warranty reconciliation, no model
```

`eval.py --wie-import` measures the same way: without it, the already corrected correspondent reaches the
model as the "current correspondent", and a hit proves nothing.

A document type that is already set is replaced only on a real import (no `CLASSIFY_SOURCE`, no
`CLASSIFY_FORCE`), by the button in Paperless and from the panel. Manual runs with `CLASSIFY_FORCE`
and bulk runs (`CLASSIFY_SOURCE=bulk`) leave it alone — a person may have set it. A type that
Paperless' own matching pre-set on import reaches the model as a suggestion.

A re-run takes back what the previous run set itself — KI tags it added, field values it changed
(`tags_gesetzt`/`fields_gesetzt` in the trace) — as long as they are still unchanged and nobody has
changed the classification since (title, correspondent, type, date, tags or fields by a user in the
document history). The model then decides those fields afresh instead of seeing the old values as
current. Reserved tags and the person tags of `PANEL_ROUTE_PERSONS` are never touched. Without a
readable history (audit log off, token without permission) nothing is taken back; traces from before
this change carry neither key, so their runs are left as they are.

## Panel

An admin panel for when something hangs or needs adjusting — paperlaiss is middleware, master data
(tags, correspondents) stays in Paperless or your own system. A FastAPI container in the same
Docker network, sharing the `scripts/` volume. Its look comes from the
[C22](https://github.com/Ollornog/C22) design system, vendored under `panel/static/c22/`
(`scripts/vendor-c22.sh`); `tests/test_c22_klassen.py` checks every class against it.

- **Activity** (`/`) — five counters and a 30-day chart that **filter** the list (the filter lives in
  the address, so *Back* undoes it), 100 entries per page. A row opens the **run**: decision tree,
  prompt, AI output, and the OCR text rendered as Markdown.
- **Rework** (`/nacharbeit`) — what people changed after an AI run, read from the Paperless change
  history (`/api/documents/<id>/history/`) and compared with what the run wrote (trace `writeback`).
  Counted are changes by a signed-in user after the run (changes without a user, e.g. workflows,
  and the run's own writes are not). Changes that leave no history entry at all — the bulk editor of the
  document list, scripts — are found by comparing the document now with what the run left (trace
  `writeback.ergebnis`; older traces: derived) and count as corrections *ohne Protokoll*. Rate per field, per correspondent, per document type and per
  week, plus every single case with a link to the document and the run. Documents nobody touched
  count as correct, so the rate is a lower bound. The comparison runs in the background every six hours
  (`PANEL_NACHARBEIT_INTERVALL_S`, `0` = off), when the page is opened and the last one is older than
  30 minutes, or via *Neu abgleichen*; results are
  kept in `nacharbeit.json` next to the traces, so a run survives when its trace is overwritten.
  The token user needs to see the document history (admin or owner). *Sollliste* downloads the
  reworked documents as a target list for `eval.py` (`soll-nacharbeit.json`): one entry per document
  whose correspondent, type or date was corrected, from its latest run only; the uncorrected
  correspondent and type count as confirmed, a value cleared by hand becomes `null`, and a `notiz`
  says what was changed. Review it before merging it into your own target list. After a review of a
  whole batch this is the way to turn the corrections into a target list: correct in Paperless (bulk edits
  count too), *Neu abgleichen*, *Sollliste*, then `python3 eval.py soll-nacharbeit.json --wie-import`.
- **Check** (`/pruefen`) — the documents that carry `unsicher_tag` or `kaputt_tag` now, each with the reasons of
  its last run (trace `pruefen`), so nobody has to open every document; and the identifiers that are probably
  your own: an IBAN or phone number printed on documents of three or more correspondents is not learned as master
  data (`eigene_vorschlaege.json`), and own identifiers that still sit in the master data. *Als eigene übernehmen*
  adds the value to `eigene_kennungen` and removes it from every correspondent in the store, *Aus den Stammdaten
  räumen* only removes it, *Nicht eigene* hides the proposal.
- **Flow & prompt** (`/ablauf`) — every step a document goes through, each with its input and output
  to expand; for the AI calls the prompt and the answer format. The Pass-1 prompt is editable in
  place and also shown exactly as it is sent (`CLASSIFY_PROMPT_VORSCHAU=1`). A run in the activity
  list is shown with the same steps and its real prompts and answers.
- **Info** (`/info`) — the user guide inside the panel: what paperlaiss does, how to use it (flow, buttons, fields
  and tags only people set), the settings by group and its limits. The settings list is generated from the same
  source as the *Settings* page; for details it links back to the sections of this README.
- **Settings** (`/einstellungen`) — every value of the effective configuration (file plus defaults;
  saving writes only the changed keys).
- **Classify manually** — a document ID, reclassified or forced through OCR.
- **JSON API**: `/api/aktivitaet`, `/api/verlauf`, `/api/nacharbeit` (POST `/api/nacharbeit/abgleichen`, GET `/api/nacharbeit/sollliste?tage=`), `/api/pruefen` (POST `/api/pruefen/kennung` with `feld`, `wert`, `aktion` = `uebernehmen`/`raeumen`/`verwerfen`), `/api/running`, `/api/trace/{id}`,
  `/api/reclassify`, `/api/config` (GET/POST), `/api/prompt-vorschau` (GET; POST with a draft for the live preview while editing).
- **Sign-in** (`PANEL_AUTH`):
  - empty (default) — bearer token / cookie `PANEL_TOKEN`; without a token the panel answers 503.
  - `none` — no sign-in of its own, because one sits in front of it (reverse proxy with forward-auth).
  - `tinysesam` — its own sign-in page via [TinySesam](https://github.com/Ollornog/TinySesam):
    OIDC (e.g. PocketID) through `PANEL_OIDC_ISSUER`, `PANEL_OIDC_CLIENT_ID`,
    `PANEL_OIDC_CLIENT_SECRET` (optional `PANEL_OIDC_GROUPS`, `PANEL_OIDC_NAME`); username + password
    only with `PANEL_PASSWORD_LOGIN=1` (meant for a test instance), first account from
    `PANEL_ADMIN_USER` / `PANEL_ADMIN_PASSWORD`. Required: `PANEL_BASE_URL` (the address browsers
    use); the user store lives in `PANEL_AUTH_DB` (default `/auth/tinysesam.db`, mount it as a
    volume; a named volume takes over the image's ownership, a bind mount must belong to uid 1000). A half-configured OIDC or no sign-in method at all stops the container with a message.
    A set `PANEL_TOKEN` stays valid for scripts. Behind a reverse proxy set `PANEL_TRUSTED_PROXIES`
    (comma-separated networks of **every** proxy in the chain, e.g. the Docker network
    `172.16.0.0/12` plus an upstream proxy) — otherwise all users share the proxy's IP and rate
    limiting, lockout and the audit log apply to everyone at once.
- **Under a sub-path** (e.g. `https://paperless.example.com/paperlaiss`, next to Paperless on the same
  domain): set `PANEL_PFAD=/paperlaiss` and let the reverse proxy strip the prefix (Caddy:
  `handle_path /paperlaiss/* { reverse_proxy panel:8400 }`). The panel prefixes every link and API
  call, and starts uvicorn with `--root-path`. With TinySesam, `PANEL_BASE_URL` must end in the same
  path — otherwise the container refuses to start.

## Ingest API

`POST /ingest` (multipart `file` plus an optional `title`, header `X-Ingest-Token`) hands the file
to Paperless `post_document` and attaches a **source tag**. One token per intake (`INGEST_TOKENS`),
named by place or person (`Scan office`, `Scan workshop`). External scanners can then deliver
documents on their own, carrying their origin, and the classifier receives that source tag.

```bash
curl -F "file=@scan.pdf" -H "X-Ingest-Token: secret-office-scanner" http://panel:8400/ingest
```

## Routing by person tags

Paperless workflows cannot filter by owner, so "hand over if it is mine, share if it is someone
else's" is not expressible with workflows alone. `POST /route` fills that gap: a workflow with a
**webhook** action sends the document id, the panel reads the document and decides by its owner.

* Document of the **hub** (`PANEL_ROUTE_HUB`) with exactly one person tag: that person becomes
  owner, the hub keeps view and change rights.
* Document of anyone else with another person's tag: the owner stays, the person gets view and
  change rights. The hub is added too.
* Several person tags on a hub document: shared with all of them, not handed over.
* Document still owned by an **upload account** (`PANEL_ROUTE_UPLOADERS`, a scanner that uploads as itself
  and sets the owner afterwards): handed over like a hub document, so a scan whose uploader lost the
  network after the upload does not stay with the upload account.
* Document owned by an account on `PANEL_ROUTE_SHARE_WITH_HUB`: the hub gets view and change rights even
  without any person tag (a person who uploads through the web interface without setting the own tag).
  For this the workflow also needs a trigger *Document added* without filter, so that every new
  document reaches `/route`; documents of other owners without a person tag stay untouched.
* Rights are only ever added, never removed; groups stay. A second call changes nothing.

| Variable | Meaning |
|---|---|
| `PANEL_ROUTE_PERSONS` | `<tag>=<username>,…`, e.g. `Alice=alice,Bob=bob` (tag case-insensitive) |
| `PANEL_ROUTE_HUB` | username whose documents are handed over (empty: only share) |
| `PANEL_ROUTE_UPLOADERS` | upload accounts, comma-separated, whose documents are handed over too (empty: none) |
| `PANEL_ROUTE_SHARE_WITH_HUB` | accounts, comma-separated, whose own documents always give the hub view and change rights, tag or not (empty: none) |
| `PANEL_ROUTE_TOKEN` | secret the webhook sends as `X-Route-Token`; without it `/route` answers 503 |

Workflow in Paperless: triggers *Document added* and *Document updated*, filter *has any of these
tags* = the person tags; action *Webhook*, URL `http://panel:8400/route`, *use parameters* and
*send as JSON* with `doc_id` = `{{ doc_id }}`, header `X-Route-Token`. The webhook carries only the
id, so a caller can make a document converge to the rules but never choose an owner. A new person
needs an entry in `PANEL_ROUTE_PERSONS` and the tag in the workflow filter.

## Correspondent metadata

Paperless **cannot** natively extend correspondents with fields (custom fields hang off documents
only). paperlaiss solves this with its **own store** (`correspondents.json`, edited in the panel),
keyed **by Paperless correspondent ID** so it survives a rename. Per correspondent: `email`,
`domains`, `telefon`, `adresse`, `kundennummer`, `ustid`, `iban`, `kontext`, `aliase`; the identifiers
(e-mail, domains, phone, customer number, VAT ID, IBAN, aliases) can hold several values each. Phone
numbers are stored without spaces and without guessing a country: `+49 (0) 30 …` and `0049 30 …`
become `+4930…`, a national `030 …` stays `030…`. The search matches both forms via the number
without country code and trunk zero; two international numbers must match completely.

Edited **in Paperless itself**: the buttons script adds a section *paperlaiss* to the correspondent
edit dialog (context, aliases, e-mail, mail domains, customer number, VAT ID, phone, address; each
value of a list field as a line with edit and delete, a new one via the input with „+“),
saved together with Paperless' *Save* — allowed for whoever may change that correspondent in
Paperless. Since 0.10 the section has a button **KI: Stammdaten aus den Dokumenten vorschlagen**: paperlaiss
reads the correspondent's documents that this user may see (newest 30, letterhead and footer of each), asks the
model once and checks every value by the rules of the automatic run — it must stand verbatim in one of the
documents (shown as its source), no own identifier of any account (`eigene_kennungen`, `konten`), no personnel
number, no value another correspondent holds, IBAN check digit. The proposals come with check boxes (a
replacement for an address or context already filled is never ticked in advance); *Übernehmen* puts the ticked
ones into the fields above, *Save* stores them. Nothing is written before. The file can also be filled from outside (your master data system, a script). The
classifier uses it in three ways:

- **Finding candidates, without an LLM call.** Before the analysis, paperlaiss searches the text for
  the stored identifiers of *all* correspondents (VAT ID, IBAN, e-mail, domain, customer number) and,
  in the letterhead (first 1000 characters), for their names and aliases. A document that came by
  mail also counts its sender address. Everything found goes to the analysis as a candidate, with
  context and where it was found. The mail sender is a strong candidate, not an assignment: a portal
  sends documents of many companies from one address. (Until 2026-09-27 a separate LLM call —
  "Pass 0" — guessed a sender name first; the search replaces it.)
- **Own company or household.** `eigene_kennungen` (names, VAT IDs, IBANs, mail domains/addresses)
  never count as a sender: they appear on almost every incoming document. The analysis is told who
  "we" are and to look for the *counterpart*. The built-in rule for that is written for a company
  (customers, outgoing invoices, payroll); `eigene_regel` replaces it — a household names its own
  cases there (own letters, CV, a power of attorney between members). `{ERSTER}` inserts the first
  own name.
- **Filling in master data.** `stammdaten_erfassen` (on by default): after assignment, the
  counterpart's VAT ID, IBAN, e-mail/domain, phone, address and customer number from the document
  fill empty fields; IBAN, e-mail, domain, phone and customer number are **appended** as a further
  value when the analysis named the correspondent exactly (at most 10 per field). Nothing is ever
  overwritten; VAT ID and address stay single (a second VAT ID is reported, not stored); a value that
  already belongs to another correspondent is dropped, so one wrong assignment cannot pull later
  documents to the wrong correspondent. A new IBAN or phone number that appears on documents of three or
  more correspondents (Paperless content search) is most likely your own and is neither stored nor
  reported. A personnel number (labelled *Personal-Nr.* in the value or the text) is never a customer
  number: it is how an employer files you; the candidate search ignores one stored earlier. A one-sentence description of the counterpart ("car repair
  shop in Salzburg") fills an empty `kontext` — for new correspondents and known ones without one. If
  the document contradicts the correspondent (an IBAN/VAT ID/e-mail/domain/phone of *another*
  correspondent, or a different VAT ID), the run is marked **Prüfen**: a line in the activity, and
  the `unsicher_tag` on the document if set. Further reasons: one of your own *persons* as
  correspondent of a type you do not write yourself (`eigene_typen`, default Bewerbung, Lebenslauf,
  Brief, Kündigung, Antrag … — a company name for internal documents does not count), no document date
  in the text while the date is still the import day, a collective document (identifiers of three
  other correspondents; not for the types in `sammeldokument_ausser_typen`, default Kontoauszug,
  Kreditkartenabrechnung), and a duplicate (a similar document with the same amounts, dates and
  numbers, the same salutation and page count — a form letter to someone else is none). Since 0.5: a
  broken scan — all pages blank (checked with Ghostscript *before* OCR where it is available), invented
  OCR text (a line repeated over half a page, foreign script, a model remark, a data
  structure such as JSON layout boxes instead of the page's text, a count "1. 2. 3. …" of 50 numbers or
  more, and a text that compresses to almost nothing; such pages never replace the document's text), "page x of y" with fewer pages or "Fortsetzung nächste Seite" at the end — gets
  the `kaputt_tag` instead. If the model names an own person, or a health insurer/collecting agency on a
  type the employer issues (`arbeitgeber_typen`, `einzugsstellen_muster`), it is asked once for the
  issuer; without an answer it sets no correspondent and the run is marked. With `pruef_notiz` the
  reason is written as a note on the document (once per wording). A run that breaks off — on an outage
  (Paperless or Mistral 429/5xx after all retries) or, since 0.16, on any other error — gets the `unsicher_tag`
  and a note. The **control
  run** (`CLASSIFY_KONTROLLE=<ids>`) applies the checks without the model to documents already in
  Paperless and flags what it finds; nothing else changes. Since 0.6: an IBAN (field or master data) is
  taken only with valid check digits (ISO 13616) and as printed in the text; an identifier field takes no
  personnel number nor a value containing one, and on the types of `arbeitgeber_typen` the fields in
  `arbeitgeber_ohne_felder` are never filled from the model. `tag_ausschluss` lets a tag exclude others
  (unless a pattern is in the text). A duplicate also counts when one text's numbers contain the other's
  but for a few the OCR missed (scan of a digital original); a document with fewer pages whose numbers all
  appear in a longer one is a **partial copy**. Candidates come from "more like this" and a content search
  for the two largest amounts. A header on every page is no OCR loop, and "page x of y" is complete when
  all pages 1 … y are named (an overlong scan); "van"/"v0n" count as "von". Since 0.19 a sheet counter
  "Blatt n von m" is no page count (utility letters number the sheets of a whole envelope with it); only the
  document's own "Seite n/m" or "Seite n von m" decides. Also since 0.19 (utility documents): two scans of one
  invoice — the same labelled invoice number ("Rechnung: …", at most two per document), one with the letter's
  salutation, one without (a detail sheet), the same correspondent, no reminder or correction — get the
  finding "Teil einer Rechnung" (marked, not merged; the candidate search also asks for the invoice number). The
  month of a version ("Stand: Mai 2026", "Fassung 03/2024") is no evidence for the document date. Code rules by
  field name: a contract end (`Vertragsende`, `Laufzeitende`, …) that the text names only as the end of a price
  guarantee, a field counted in months (name with "Monat") whose number the text gives only in weeks, a contract
  number (`Vertragsnummer`) that the text labels only as the contract account ("Vertragskonto"), and a payment
  status (`Zahlungsstatus`) "offen" next to an amount of 0.00 are not written. The amount of an invoice is its
  gross total (since 0.20): an amount that is only the remainder after instalments already paid is replaced by the
  total when the text adds up — the remainder on a line labelled as the amount due, a line of paid instalments
  ("bereits bezahlte Teilbeträge", "abzüglich bezahlter Teilbeträge"), and a labelled gross total with total −
  paid = remainder; the payment status still follows the remainder. The prompt carries these rules too (the
  summary names total and remainder), and two that only the model can follow: "Betriebsausgabe" only on invoices
  to a business, topic tags by the content and not by the sender's trade. No identifier is learned that
  is in the entry of an own person (all of `eigene_kennungen.namen`), no customer number already stored at
  another correspondent, and the entry of an own person gets no identifiers. The origin (`erfasst`, per value for list fields) is shown in
  the Paperless dialog. Since 0.7: an address is compared by street and house number in any spelling
  ("Musterstr. 5" = "Musterstraße 5"), so the own address (the addressee block) is not learned as a
  counterpart's; a two-page document or longer also counts as a duplicate when two OCR readings of the same
  paper share 88 % of their numbers and no date or billing month differs; billing months ("03.2005") are
  part of the compared numbers; a date that is the first or last day of a month the text names only as
  month and year (a payslip's "8 / 99") counts as backed by the text; amounts keep the document's currency
  (DM → `DEM`) and German thousands points. Since 0.8: a one-page document counts the same way when the
  numbers only one side has look like misreadings (each has a near twin on the other side, the rest stays
  within the tolerance) — a paper payslip against its digital original; since 0.22 also a short document with
  8 to 14 numbers, when each side has at most one number of its own, it is no date or billing month and the two
  are near twins — a one-page notice against its paper scan (a hit is only marked, with the check tag and a
  note, never merged or deleted); a partial copy may sit anywhere in a
  folder of letters (its salutation is one of the folder's); a customer number the model returns as a list
  is split and checked part by part, a cost centre ("Kostenstelle") is never one; the name similarity that
  picks the pass-2 candidates also looks at aliases, and a proposal that starts with a candidate's whole
  name (two words or more, "Deutsche Bank Privat- und Geschäftskunden AG" → "Deutsche Bank") goes to pass 2.
  Since 0.9: on the types of `abrechnungsmonat_typen` (up to 0.15 `monatsletzter_typen`, which set the last day)
  the date is the first day of the billing month, decided in code from "Abrechnungsmonat …" / "für den Zeitraum …"
  / "Monat/Jahr …" (never from a correction line; Austrian "Periode 13/14 <year>" is December; "Jänner" and
  "Feber" count), unless a labelled date of issue is printed; a VAT ID is only learned when the text prints it.
  Since 0.16 the billing month counts among a document's numbers also when the text names it as a word, so two
  payslips without annual totals and with the same salary are no duplicate; when two runs create the same new
  correspondent at once, the second takes the one the first created.
  Since 0.10: a role, a placeholder or two letters never become a new correspondent (`allerweltsnamen`,
  `korrespondent_min_zeichen`), and a bracket the text does not print is dropped before matching ("AVG
  (Albatros Versicherungsdienst GmbH)" → "AVG").
  Since 0.11.1: a word of the identifier that repeats the document type is only dropped when it stands alone
  ("Ersatzteilrechnung 60565557"); joined to a neighbour ("General- und Vorsorgevollmacht") the identifier stays
  whole and replaces the type in the title. A copy also has the dates both texts share in the same order, so two
  mirrored documents of one form (powers of attorney in opposite directions) are no duplicate.
  The mail sender is only taken over if it demonstrably belongs to that
  correspondent. Writes are serialised with a file lock shared with the panel.
- **Warranty (since 0.11).** With a number field for the warranty in years (`garantie_jahre_feld`, default
  `Garantie_Jahre`) and a date field for its end (`garantie_bis_feld`, default `Garantie_bis`), the model fills
  the years on a purchase of goods (types in `garantie_typen`): `garantie_standard_jahre` (default 2, the
  statutory period) unless the text names a longer manufacturer warranty; nothing on services, subscriptions,
  insurances or contracts. The end date is never the model's: code sets it to document date + years (fractions
  in months, 0.5 = 6 months) and removes it when the years are empty. `CLASSIFY_GARANTIE=1` does the same for
  every document that carries one of the fields — run it daily (a timer), so a hand change of years or date
  follows; exit code 1 if a write failed. A scheduled Paperless workflow on the end field (e.g. −30 days, tag and
  mail) does the reminding. Without both fields, or with `garantie_aktiv` off, nothing changes.
- **Fixed assignment first.** A document type or correspondent whose matching in Paperless is set to
  *Exact* or *Regular expression* wins over the model when its text occurs in the document (longest
  match wins; *Any word*, *All words*, *Fuzzy* and *Auto* stay with the model — they are too coarse).
  Meant for what the model reliably gets "wrong" by the archive's own convention, e.g. marketplace
  invoices that name the individual seller but are filed under the platform ("Paid to the account of
  …"). With a fixed correspondent no new correspondent is created and the model's sender data are not
  stored with it (they describe the seller). The trace keeps what the model proposed. A correspondent
  whose name contains one of your own names is never assigned this way — your name is on nearly every document.
- **Matching the name.** If the name from the analysis matches no correspondent exactly, a second
  message in the same conversation ("Pass 2") asks which similar correspondent is meant — only for
  similar names that pass a fixed name rule (the name is contained in the other, typos only in long
  words; persons: same last *and* first name; otherwise a rare shared word of 6+ letters). If none
  passes, a new correspondent is created without a second call. The rule alone never assigns:
  measured against two real name lists it would have merged 10–18 % of the names into a different
  correspondent.

## Deployment (Docker)

See [`deploy/docker-compose.example.yml`](deploy/docker-compose.example.yml) and
[`deploy/.env.example`](deploy/.env.example): extend your existing `paperless` service with the
`./scripts` volume, `POST_CONSUME` and the `CLASSIFY_*` variables, and add the `panel` service.
`scripts/` must be writable by both containers. The panel runs as uid/gid 1000 (not root), the
same as the Paperless worker's default `USERMAP_UID`/`USERMAP_GID`; if yours differs, give the panel
the same `user:`. Upgrading from a version whose panel ran as root: see the upgrade note in the
[changelog](CHANGELOG.md).

**Releases** ([GitHub releases](https://github.com/Ollornog/paperlaiss/releases)): each tag publishes
the panel image `ghcr.io/ollornog/paperlaiss:<tag>` (`linux/amd64`, `linux/arm64`; no `latest`, pin
the digest from the release notes) and attaches the scripts you mount into Paperless (`classify.py`,
the pre-consume steps, the button files, since 0.10 the inbox script `eingang.py`) together with `SHA256SUMS`. Both are attested:
`sha256sum -c SHA256SUMS`, then `gh attestation verify classify.py --owner Ollornog` or
`gh attestation verify oci://ghcr.io/ollornog/paperlaiss:<tag> --owner Ollornog`. Take image and
scripts from the same release.

### Buttons in Paperless (optional)

One **KI** button (magic wand: optional hint, then paperlaiss re-reads the document with Mistral OCR
and re-classifies it) — in the document view instead of Paperless' own *Suggest* (hidden), and as an
entry in the **Actions** menu of the multi-select. No fork, no tags, no workflow:

- Paperless runs scripts from `/custom-cont-init.d` on every container start (*Custom Container
  Initialization*). `deploy/paperless-knoepfe/10-paperlaiss-knoepfe.sh` copies
  `paperlaiss-knoepfe.js` into the static directory and adds one `<script>` line to the start page —
  again after every update, nothing to merge.
- The buttons call the panel directly (`POST /knopf`). The browser sends the **Paperless session**
  along; the panel asks Paperless with it which documents this user may change
  (`user_can_change`) and processes only those. Without a valid session: 401. Any other error of Paperless
  is named with its status ("Paperless lehnt die Anfrage ab: HTTP 400 (Bad Request)", 502; no answer at all:
  "Paperless nicht erreichbar") and logged by the panel — not as an unknown session (until 0.18).
- `PAPERLAISS_URL` (Paperless container): where the browser reaches the panel. Behind the same
  reverse proxy a path is enough (default `/paperlaiss`, proxied to the panel without the prefix);
  on a separate port the full address. In that case also set `PAPERLAISS_KNOPF_ORIGIN` (panel
  container) to the Paperless address, so the cross-origin call passes CORS.
- `PAPERLAISS_MENU_LINKS` (Paperless container, since 0.21): links in Paperless' profile menu (top right), each
  opening in a new tab (`target="_blank"`, `rel="noopener"`), above *Settings* (or *Logout* for users without the
  settings right). A JSON list; `label` is a text or `{"de": …, "en": …}` (Paperless' UI language, else the
  browser's), `url` is `http(s)://…` or a path on the same server (`/…`) — anything else (`javascript:`, `data:`,
  `//host`, empty) is not shown; `"admin": true` shows an entry to superusers only. `"groups": ["Verwaltung", 7]`
  (since 0.22) shows an entry to superusers and to members of one of the named Paperless groups — by name (any
  case) or ID — and replaces `admin`. Paperless names a user's groups only as IDs; names cost one call of
  `/api/groups/` per page, which needs the right to view groups: without it (403) a name entry stays hidden and
  only IDs count. An invalid `groups` (no list) means superusers only. The init script hands the value
  over base64-encoded, so any character is safe. Unset: one entry "paperlaiss" to `PAPERLAISS_URL`, superusers
  only (the panel admits only the admin group); an invalid value shows that entry too and warns in the console.
  Example with two entries — the panel for superusers and the group "Verwaltung", invoices for everyone:

  ```yaml
  PAPERLAISS_MENU_LINKS: >-
    [{"label": "paperlaiss", "url": "/paperlaiss/", "groups": ["Verwaltung"]},
     {"label": {"de": "Rechnungen", "en": "Invoices"}, "url": "https://invoices.example.org/"}]
  ```
- With *Select all* across pages only the visible selected documents are processed, and the menu
  entry says so. The panel runs at most `PANEL_PARALLEL` (default 2) jobs at once. After the run the
  page reloads, so Paperless does not save its stale state back over the result. If Paperless
  changes its page, the buttons are missing — Paperless itself keeps working.

A second entry, **Export**, sits next to it in the **Actions** menu. Its dialog offers two variants:

- **One PDF** — all selected documents merged, one bookmark per document (the source's own
  bookmarks nested below), optional **page numbers** ("Seite i von n") and an optional **table of
  contents** in front: title and page number jump to the document, *In Paperless öffnen* opens it in
  Paperless.
- **Separately** — every document as its own PDF, byte-identical to what Paperless delivers. The file
  name comes from a **template** with `{titel}`, `{korrespondent}`, `{typ}`, `{datum}`, `{jahr}`,
  `{monat}`, `{hinzugefuegt}`, `{id}`, `{asn}`, `{seiten}`, `{original}` and `{feld:<custom field>}`;
  optionally **numbered** (`001_`), optionally as a **ZIP** and with a **table-of-contents PDF** whose
  entries link to the neighbouring files (they work once the ZIP is unpacked) and to Paperless. The
  title is a relative URI (Chrome's PDF viewer follows it, but not a remote go-to); *Datei: …* is the
  same file as a remote go-to for viewers that open files themselves.
  An empty value takes its separator and an empty bracket with it (`{datum}_{titel} ({feld:Projekt})`
  without date and project → `Rechnung`); if everything is empty, the file is `dokument-<id>`.
- **Selection across pages:** the export takes exactly what is selected in Paperless — including
  "Select all" with some documents deselected and documents picked by hand across pages, not just
  the visible page. The selection comes from Paperless itself (the request it sends when a bulk-edit
  menu opens) and must match the selection counter.
- While preparing and downloading, the button is locked and shows the progress; a second click does
  not start a second export.
- Both can be **sorted** by any variable or custom field, ascending or descending. Source is the
  archive PDF, otherwise the original if it is a PDF; anything else is skipped and listed (in the
  dialog and under *Nicht enthalten* in the table of contents).
- Rights as for the KI button, but **read** permission is enough: the panel checks with the user's
  Paperless session, and one unreadable document rejects the whole export (403) instead of silently
  leaving it out. Status and download check again on every call. Names (correspondent, type, fields)
  are fetched with the user's session as well; the PDFs are downloaded with the panel's token.
- Panel settings: `EXPORT_MAX_DOKUMENTE` (default 1000), `EXPORT_MAX_MB` (2000, sum of the PDFs),
  `EXPORT_PARALLEL` (1), `EXPORT_SPEICHER_MB` (10000 — all finished exports together; the oldest go first), `EXPORT_AUFBEWAHRUNG_MIN` (20 minutes — afterwards the result and its files are
  deleted), `EXPORT_TMP` (temporary directory), `PAPERLESS_PUBLIC_URL` (Paperless address for the
  links; unset: the address of the Paperless page that called, same origin only). Times follow
  `PAPERLESS_TIME_ZONE`, otherwise `TZ`. The panel must run as a single process (jobs live in memory).

**Delete for non-owners** (since 0.19, same button script, no panel call): Paperless renders its *Delete* button
in the document view for everyone with the global right to delete documents, but disables it unless the user
owns the document — although the backend lets a single `DELETE /api/documents/<id>/` through with the object
permission. The script enables that existing button when the user may change the document
(`user_can_change`, asked once per page with the user's session) and is not the owner; the tooltip says so. The
click is Paperless' own flow — confirmation, single DELETE, trash; if the backend refuses (403), Paperless shows
its error. Owners and superusers see no change.

**Bulk delete for non-owners** (same button script, no panel call): Paperless disables the *Delete* button of the
document list's bulk editor as soon as a selected document is not the user's, and its bulk request
(`POST /api/documents/delete/`) needs ownership of every document. The script enables that existing button when
every selected document of the page is the user's or may be changed by them (`user_can_change`, heard from
Paperless' own list response). A click opens Paperless' own confirmation; confirming it deletes the user's own
documents as before through Paperless' bulk delete and the others one `DELETE /api/documents/<id>/` each — the
backend decides per document. Refusals (403, 404 …) are listed in the message, counted is only what is really gone
(own documents: checked after the background task), then the page reloads and shows the result again. A selection
with a document the user may not change keeps the button disabled; owners, superusers and an all-own selection see
Paperless' unchanged flow. If confirmations are switched off in Paperless' settings, the click deletes straight away.

### Pre-consume steps: oversized page images, blank pages, upside-down pages, mails as documents (optional)

`deploy/vorab/vorab.py` is the entry for `PAPERLESS_PRE_CONSUME_SCRIPT` (Paperless takes only one
script). It runs the steps lying next to it, one after the other; each decides itself whether the
file concerns it, replaces the working copy only at the end and atomically, and everything always
exits 0 — no step ever blocks an import. Stdlib only, plus `gs`, `qpdf` and `tesseract` from the Paperless image
(`pagefit.py` also uses `pikepdf`, which the image ships with OCRmyPDF). Order: `mailbilder.py`, `pagefit.py`,
`leerseiten.py`, `ausrichtung.py`.

**Oversized page images** (`pagefit.py`, switch `fit_oversized_pages`, on by default): some scan apps write the page
image at the wrong resolution onto the page — e.g. 2811 × 4167 px at 200 dpi on A4, about 1012 × 1500 pt on a
595 × 842 pt page — so every viewer, Paperless included, shows only a cut of the sheet. The step follows each page's
content stream (transformation matrix, rectangular clips, form XObjects, inline images) and fits a page when its
images cover at least 60 % of the visible page, reach beyond it by more than 5 % of its width or height, and the page
shows less than 400 bytes of visible text (an invisible OCR layer does not count). With a CropBox smaller than the
MediaBox the image must also reach beyond the MediaBox, else the CropBox crops on purpose. The fix puts
`q s 0 0 s tx ty cm … Q` around the page's content: image and text layer are scaled by one factor (aspect ratio kept,
never enlarged) and centred in the visible box. Image data and the old content stream stay byte for byte; `/Rotate`
and the boxes are kept. It runs first, so blank-page detection and turning see the whole sheet. Never touched:
encrypted or signed PDFs, PDFs with embedded files, pages with annotations. Digital PDFs, right scans, images and
mails stay byte-equal.

**Blank pages** (`leerseiten.py`, switch `leerseiten_entfernen`, on by default): every page of a PDF
is rendered in greyscale; a page goes only if it is *completely* white — nothing on it but dust
specks under 1 mm. A page number, a tiny counter, a barcode or a line keeps the page. Measured
against a real archive (604 PDFs, 1962 pages): exactly the 11 blank backs go, no page with content.
Punched holes do not count as content: a round or oval filled spot of 4–9.5 mm whose centre lies at most
25 mm from the edge, at most four of them (the back of a punched sheet in a duplex scan; measured on a
batch of 106 scans: 40 of 41 blank backs go, none of 257 pages with content).
Never touched: single-page PDFs, encrypted or signed ones, PDFs with embedded files (e-invoices),
and a document whose pages would all go. The result is deterministic, so Paperless still detects a
duplicate by its checksum.

**Upside-down pages** (`ausrichtung.py`, switch `kopfueber_drehen`, on by default): Paperless turns pages with
Tesseract's orientation detection, which is reliable for 90° but not for 180° (in a stack scan of 117 documents 25 lay
upside down and stayed so). Here every scanned page — rendered with images only, so digital pages and a scanner's
invisible OCR layer are left out — is read by Tesseract as it is and turned by 180°; it is turned when the turned
reading has clearly more well-recognised words (at least 12 and three times as many). A page that reads well is not
read twice; a page lying at 90° is left to Paperless. Only the page's `/Rotate` entry changes, the scanned image stays
byte for byte, so it can be undone with Paperless' own rotate. Languages from `PAPERLESS_OCR_LANGUAGE`. Never touched:
encrypted or signed PDFs and PDFs with embedded files. About one second per page; at most 60 pages and four minutes.

**Turned by hand in Paperless:** *Rotate* and the PDF editor with *new version* (Paperless 3.x) keep the original as
version 0 and consume the turned file as a new version. Its post-consume run carries the id of the version, which the
API does not show; `classify.py` finds the document by the file name Paperless gives the version (`<id>_rotated.pdf`,
`<id>_edited.pdf`), confirms it in the document's `versions`, and classifies it again like the AI button (type and
title may be replaced). A version uploaded under another file name is skipped with a log line — use the AI button.
Straightening per document, a hand-set angle and four-corner cropping are not part of paperlaiss (backlog T-24).

**Mails as documents with header and large images** (`mailbilder.py`) for mail rules that consume the **whole mail** (`.eml`, PDF layout "HTML only"). Before Paperless
renders the mail it adds a small header (from, to, date, subject) and one full-size page per image
in the mail — photos and scans, not logos, banners or social icons (judged by size, aspect ratio and
name; measured against a real mailbox: 2 of 37 inline images kept, all logos dropped). Images in
the mail body are shown as a preview; every part gets a Content-ID so Paperless can resolve `cid:`
links. Other files are left untouched, and the script always exits 0 — it never blocks an import.

A setup that never loses an attachment and never files a logo on its own: rule 1 consumes real
attachments (all types), rule 2 inline PDFs (`attachment type: everything`, include `*.pdf`), rule 3
the whole mail for everything the first two did not take. Paperless skips a mail in later rules once
an earlier rule consumed it in the same run.

## Configuration (`classify-config.json`)

| Key | Default | Meaning |
|---|---|---|
| `enabled` | `true` | classifier on/off |
| `titel_setzen` | `true` | title "Correspondent – document type identifier"; overwritten like the document type (import, AI button, panel — never in a bulk run) |
| `leerseiten_entfernen` | `true` | remove completely white pages at import (pre-consume step `leerseiten.py`) |
| `kopfueber_drehen` | `true` | turn scanned pages that lie upside down at import (pre-consume step `ausrichtung.py`) |
| `fit_oversized_pages` | `true` | fit a scanned page image that is placed larger than its page onto the page at import (pre-consume step `pagefit.py`) |
| `model` / `ocr_model` | `mistral-small-2603` / `mistral-ocr-4-1` | Mistral models, pinned to a version: an alias such as `mistral-small-latest` changes the model without notice, and the panel warns about it — raise the pin on purpose and measure with `eval.py` first |
| `ocr_enabled` / `ocr_always` / `ocr_min_len` | `true` / `false` / `300` | OCR rescue behaviour; `ocr_always` is the old switch for `ocr_modus` `immer` |
| `ocr_modus` | empty | `rescue` (OCR only for weak text), `scans` (also every scan and photo, digital PDFs keep their text) or `immer` (every document); empty = `immer` with `ocr_always`, else `rescue` — see below |
| `ocr_regeln` | see below | when a text counts as too weak and is re-read by OCR |
| `tagging_enabled` | `false` | AI assigns content tags (off: type/correspondent/fields only) |
| `marker_tag` | `ai-processed` | tag written, and used as the "already done" signal; empty = no tag, the mark sits invisibly in the document's trace (`traces/<id>.json`, key `klassifiziert`) |
| `unsicher_tag` | – | optional flag tag (by name) |
| `kaputt_tag` | – | optional tag for a broken scan (blank pages, missing pages, invented OCR text); empty = `unsicher_tag` |
| `pruef_notiz` | `false` | write the reason of a finding as a note on the document |
| `technische_konten` | `[]` | upload-only accounts (scanner, mail fetch): for their documents all own names count as "we" |
| `arbeitgeber_typen` / `einzugsstellen_muster` | payslip, wage tax and social insurance forms / health insurers | on these types a matching name is never the correspondent; the model is asked for the employer |
| `arbeitgeber_ohne_felder` | Vertragsnummer, Rechnungsnummer, Aktenzeichen | fields the model never fills on the types of `arbeitgeber_typen` |
| `fremde_namen` | `[]` | people whose documents do not belong here: a text naming one of them and no own person is flagged (`fremde_person`); per account also `konten.<user>.fremde_namen` |
| `allerweltsnamen` / `korrespondent_min_zeichen` | `[]` / `3` | never create a correspondent from a role or function ("Arbeitgeber", "Personalabteilung"; built-in list plus these words or whole names), a placeholder ("unbekannt") or fewer letters/digits than the minimum ("PA") — no correspondent and a finding instead |
| `konten.<user>.tags` | – | tags every document of that account gets (needs `kennungen_je_konto`), e.g. for uploads from the web — Paperless workflows cannot filter by owner |
| `tag_ausschluss` | `[]` | `[{"tag": "A", "ohne": ["B"], "ausser_text": ["regex"]}]`: with tag A the model's tag B is dropped, unless a pattern is in the text |
| `summary_field` / `mail_context_field` / `mail_from_field` | – | optional fields (by name). A mail poller best passes them at the upload (`custom_fields` of `post_document` as `{id: value}`): Paperless sets them before the post-consume script runs |
| `manual_fields` | `[]` | custom field names that are only kept by hand (e.g. a paid-on date): the AI never sees or writes them; a split part does not inherit their value |
| `reserved_tags` | `[]` | tag names the AI never assigns (status / direction / marker) |
| `reserved_fields` | `[]` | custom field names only a person sets (e.g. a select field for the case a document belongs to): the AI never sees them, paperlaiss never sets, changes or clears them, a split part keeps them |
| `system_prompt` | – | empty = built-in prompt (`{TYPES}` / `{TAGBLOCK}` are substituted; the older `{TAGS}` gets the bare tag list; with tagging on and neither placeholder, the tag block is appended) |
| `tag_descriptions` | `{}` | per-tag descriptions (only when tagging is on) |
| `titel_kennung_je_typ` | `{}` | what the identifier in the title is per document type, e.g. `{"Einkommensteuerbescheid": "das Steuerjahr (JJJJ)"}` — a series gets the same title pattern; see [Example configuration for a household](#example-configuration-for-a-household) |
| `api_key_text` / `api_key_ocr` | – | empty = `MISTRAL_KEY` from the environment |

### Fields and tags only people set

Three keys keep the classifier away from what a person maintains. Enter one name per line (*Settings*, groups
*Fields* and *Tags*, or the JSON file); without an entry nothing changes.

| Key | Effect |
|---|---|
| `manual_fields` | The AI does not see the field and does not write it. A split part does not inherit its value. |
| `reserved_fields` | Stricter: name and select options never reach the prompt, and paperlaiss sets, changes or clears the field on no path — a split part keeps it too. If it is one of the two warranty fields, the warranty feature is off. Case-insensitive. |
| `reserved_tags` | The AI never assigns these tags, and they survive a write-back (status, direction, marker). |

The panel's **Info** page shows the same summary.

### Example configuration for a household

Type and tag descriptions, prompt hints and title rules belong to an installation, not to the classifier.
[`deploy/beispiel-config-haushalt.json`](deploy/beispiel-config-haushalt.json) is a starting point for a household
archive with payroll, social security and tax documents — the lessons of a review of about 110 such documents, where
the model mixed up similar forms and took the collecting health insurer or the employee for the employer:

- `type_descriptions` for forms that are easily confused (Lohnsteuerbescheinigung, Lohnabrechnung, Meldebescheinigung
  zur Sozialversicherung, Meldebestätigung), each saying who the correspondent is (the employer from the field
  „Name und Anschrift des Arbeitgebers“, not the tax office or the collecting agency);
- `tag_descriptions` with counter-examples („Gesundheit: nicht allein deshalb, weil eine Krankenkasse absendet“);
- `titel_kennung_je_typ`, so that a series is named alike („… – Einkommensteuerbescheid 2023“).

Copy the keys you need into your `classify-config.json` (or the panel's settings) and use your own type and tag
names. Measure a change with `eval.py` against a target list before and after.

### OCR fallback (`ocr_regeln`)

Two gates decide whether a document is re-read by Mistral OCR:

1. **Before the analysis — rules.** OCR runs if the text is shorter than `min_zeichen`
   (default: `ocr_min_len`), contains fewer than `min_schluesselwoerter` of `schluesselwoerter`,
   has fewer than one real word per `max_zeichen_je_wort` characters, or more than
   `max_muell_anteil` of its visible characters are neither letters, digits nor ordinary
   punctuation.
2. **After the analysis — the AI and optional rules.** If the model reports unreadable text
   (`nach_ki_meldung`, default on) or — when switched on — found no document type
   (`wenn_kein_typ`) or no correspondent (`wenn_kein_korrespondent`), the document is read by
   OCR and analysed again in the same conversation. Only if no OCR ran before, so a document is
   never paid for twice.

**Re-classifying from Paperless** (redo tag or hint field) always runs OCR. The reasons end up in
the trace.

**OCR mode (`ocr_modus`).** `rescue` uses only the two gates above. `immer` reads every document.
`scans` looks at the original first: a photo (JPG, PNG, HEIC …) or a PDF with at least one scanned
page gets OCR, a digital PDF keeps the text Paperless read (the two gates still apply to it). A page
counts as a scan when raster images cover at least 60 % of it and it shows fewer than 400 bytes of
visible text; the invisible text layer a scanner or OCRmyPDF lays over the image (render mode 3)
does not count. Office files and mails are digital. The check needs a PDF library: pikepdf (in the
Paperless image, with OCRmyPDF) or pypdf (in the panel image); without one, or when the original
cannot be read, the document gets OCR. The trace keeps the result under `ocr.erkennung`.

```json
"ocr_regeln": {"min_schluesselwoerter": 2, "max_muell_anteil": 0.25,
               "nach_ki_meldung": true, "wenn_kein_typ": false}
```

## Development

```bash
./scripts/check.sh          # unit + hygiene tests
git config core.hooksPath .githooks
```

The classifier is stdlib-only; the tests exercise its pure helpers and need no network. The suite
is **repeatable**: running it twice must be green twice. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Security

Report vulnerabilities privately — see [`SECURITY.md`](SECURITY.md).

## Licence

[MIT](LICENSE)

## Credits

Icon: <a href="https://www.flaticon.com/authors/magnific" target="_blank" rel="noopener">Origami PNG Image by Magnific - flaticon.com</a>
