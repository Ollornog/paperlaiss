<p align="center"><img src="../panel/paperlaiss.png" alt="paperlaiss" width="250" height="250"></p>

<h1 align="center">paperlaiss</h1>

<p align="center"><a href="../README.md">English</a> · <b>Deutsch</b></p>

<p align="right">
<a href="https://github.com/Ollornog/paperlaiss/actions/workflows/ci.yml"><img src="https://github.com/Ollornog/paperlaiss/actions/workflows/ci.yml/badge.svg" alt="tests"></a>
<a href="../LICENSE"><img src="https://img.shields.io/badge/License-MIT-informational.svg" alt="License: MIT"></a>
<img src="https://img.shields.io/badge/python-3.13%2B-blue.svg" alt="Python">
</p>

> 🚧 **In Arbeit** — wird aktiv entwickelt; Schnittstellen und Struktur können sich vor einem stabilen `1.0`-Release noch ändern.

### Ein grounded Dokumenten-Klassifizierer für Paperless-ngx.

Ein schlanker, eigenständiger Ersatz für [paperless-ai](https://github.com/clusterzx/paperless-ai).
Läuft als `POST_CONSUME_SCRIPT` (oder manuell / per Panel) und schreibt Metadaten direkt über die
Paperless-REST-API zurück.

Der Klassifizierer ist **stdlib-only** — keine Pakete zu installieren — und **mandantenunabhängig**:
jedes Feld und jeder Tag wird per *Name* gegen die API aufgelöst, jedes Verhalten ist ein Schalter
in der Config. Ein optionales FastAPI-Panel bringt eine Admin-Ansicht und einen Ingest-Endpunkt dazu.

---

## Was es kann

- **Dokumenttyp** und **Korrespondent** — mit **Feedback-Loop** gegen den Bestand (Token-Match plus
  LLM-Auflösung), der Dubletten und Halluzinationen verhindert — kein „STRATO GmbH" neben „Strato".
- **Custom-Fields** typgerecht gefüllt, drei Wege je Feld: ein Wert, `null` zum Leeren oder
  `BEHALTEN`, wenn das Modell unsicher ist.
- **OCR-Rescue**: schwacher oder Müll-Text wird per **Mistral-OCR** neu gelesen — automatisch oder
  auf Anforderung des Modells.
- **Dokumentdatum** korrigiert auf das echte Ausstellungsdatum, nicht ein bloß im Text erwähntes.
- **Self-Repair**: bei einem API-Validierungsfehler korrigiert das Modell seine Feldwerte in einer
  Ping-Pong-Schleife, bis der `PATCH` sitzt.
- Optional, per Config: inhaltliches **Tagging**, adaptive **Zusammenfassung**, **Redo aus
  Paperless** (Trigger-Tag plus Hinweis-Feld) und **Herkunft-Kontext** (Mail-/Chat-Anschreiben).

**Bewusst nicht enthalten:** Owner- und Rechtevergabe (bleibt beim Paperless-Konsumpfad /
`post-consume.sh`), Vertrags- und Geräte-Verknüpfungen, Steuer-Automatik — das ist
mandantenspezifisch.

## Setup

1. **Secrets als Umgebungsvariablen** (nie in die Config oder ins Repo):
   ```bash
   export PAPERLESS_TOKEN=<paperless-api-token>
   export MISTRAL_KEY=<mistral-api-key>
   ```
2. **`classify-config.json`** anpassen (Modell, `tagging_enabled`, `marker_tag`, `reserved_tags`, …).
3. In Paperless als Post-Consume einhängen:
   ```
   PAPERLESS_POST_CONSUME_SCRIPT=/pfad/classify.py
   ```
   (Paperless setzt `DOCUMENT_ID`.) Die Python-Standardbibliothek genügt — keine Extra-Pakete.
   Unterstützt werden die drei neuesten stable Python-Reihen (derzeit 3.13–3.15); die
   Untergrenze steigt mit jeder neuen Python-Reihe mit, und zwar bewusst.

## Manuell und testen

```bash
CLASSIFY_DRY=1  CLASSIFY_DOC=<id>  python3 classify.py     # nur ausgeben, nichts schreiben
CLASSIFY_FORCE=1 CLASSIFY_DOC=<id> python3 classify.py     # schon klassifiziertes Dokument neu machen
CLASSIFY_FORCE_OCR=1 CLASSIFY_DOC=<id> python3 classify.py # Mistral-OCR erzwingen
CLASSIFY_KONTROLLE=1439-1859 [CLASSIFY_DRY=1] python3 classify.py # Kontrolllauf: nur Prüfungen, keine KI
```

Einen schon gesetzten Dokumenttyp ersetzt paperlaiss nur beim echten Import (keine `CLASSIFY_SOURCE`,
kein `CLASSIFY_FORCE`), beim Knopf in Paperless und aus dem Panel. Handaufrufe mit `CLASSIFY_FORCE`
und Bestands-Durchläufe (`CLASSIFY_SOURCE=bulk`) lassen ihn stehen — ihn kann ein Mensch gesetzt
haben. Einen Typ, den Paperless' eigene Zuordnung beim Import vorbelegt hat, bekommt die KI als
Vorschlag.

Ein erneuter Lauf nimmt zurück, was der vorige selbst gesetzt hat — KI-Tags, die er hinzugefügt, und
Feldwerte, die er geändert hat (`tags_gesetzt`/`fields_gesetzt` im Trace) —, solange sie unverändert
stehen und seitdem niemand die Klassifizierung geändert hat (Titel, Korrespondent, Typ, Datum, Tags oder
Felder durch einen Benutzer in der Änderungshistorie). Die KI entscheidet diese Felder dann neu, statt
die alten Werte als aktuell zu sehen. Reservierte Tags und die Personen-Tags aus `PANEL_ROUTE_PERSONS`
bleiben immer. Ohne lesbare Historie (Audit-Log aus, Token ohne Recht) wird nichts zurückgenommen;
Traces von vor dieser Änderung tragen keinen der beiden Schlüssel, ihre Läufe bleiben, wie sie sind.

## Panel

Ein Admin-Panel für den Fall, dass etwas hängt oder eingestellt werden muss — paperlaiss ist
Middleware, Stammdaten (Tags, Korrespondenten) bleiben in Paperless bzw. im eigenen System. Ein
FastAPI-Container im selben Docker-Netz, der sich das `scripts/`-Volume teilt. Das Aussehen kommt
aus dem Design-System [C22](https://github.com/Ollornog/C22), vendort unter `panel/static/c22/`
(`scripts/vendor-c22.sh`); `tests/test_c22_klassen.py` prüft jede Klasse dagegen.

- **Aktivität** (`/`) — fünf Kennzahlen und ein 30-Tage-Verlauf **filtern** die Liste (der Filter
  steht in der Adresse, *Zurück* hebt ihn auf), 100 Einträge je Seite. Eine Zeile öffnet den
  **Lauf**: Entscheidungsbaum, Prompt, Ausgabe der KI und den OCR-Text als Markdown.
- **Nacharbeit** (`/nacharbeit`) — was Menschen nach einem KI-Lauf geändert haben, aus der Änderungshistorie von
  Paperless und dem Vergleich mit dem, was der Lauf geschrieben hat (Trace `writeback`). Es zählen Änderungen eines
  angemeldeten Benutzers nach dem Lauf; Änderungen ganz ohne Historieneintrag (Massenbearbeitung in der Dokumentliste,
  Skripte) findet der Vergleich des heutigen Stands mit dem, was der Lauf hinterlassen hat (`writeback.ergebnis`, bei
  älteren Traces abgeleitet), sie zählen als Korrektur *ohne Protokoll*. Der Abgleich läuft alle sechs Stunden im
  Hintergrund (`PANEL_NACHARBEIT_INTERVALL_S`, `0` = aus), beim Öffnen der Seite, wenn der letzte älter als 30 Minuten
  ist, oder über *Neu abgleichen*. *Sollliste* lädt die nachgearbeiteten Dokumente als Sollliste für `eval.py`
  herunter. Nach dem Gegenlesen eines Stapels: in Paperless korrigieren (auch per Massenbearbeitung), *Neu
  abgleichen*, *Sollliste*, dann `python3 eval.py soll-nacharbeit.json --wie-import`.
- **Prüfen** (`/pruefen`) — die Dokumente, die gerade `unsicher_tag` oder `kaputt_tag` tragen, je mit den Gründen
  ihres letzten Laufs (Trace `pruefen`), ohne jedes Dokument zu öffnen; dazu Kennungen, die wahrscheinlich die eigenen
  sind: eine IBAN oder Telefonnummer auf Dokumenten von drei oder mehr Korrespondenten lernt paperlaiss nicht als
  Stammdaten (`eigene_vorschlaege.json`), und eigene Kennungen, die noch in den Stammdaten stehen. *Als eigene
  übernehmen* trägt den Wert in `eigene_kennungen` ein und entfernt ihn aus den Stammdaten aller Korrespondenten, *Aus
  den Stammdaten räumen* entfernt ihn nur, *Nicht eigene* blendet den Vorschlag aus.
- **Ablauf & Prompt** (`/ablauf`) — jeder Schritt, den ein Dokument durchläuft, aufklappbar mit Eingabe
  und Ausgabe; bei den KI-Aufrufen Prompt und Antwortformat. Der Prompt von Pass 1 ist dort
  bearbeitbar und wird auch so gezeigt, wie er gesendet wird (`CLASSIFY_PROMPT_VORSCHAU=1`). Ein Lauf
  in der Aktivität erscheint mit denselben Schritten und seinen echten Prompts und Antworten.
- **Info** (`/info`) — die Anleitung im Panel: was paperlaiss kann, wie man es benutzt (Ablauf, Knöpfe, Felder und
  Tags, die nur Menschen setzen), die Einstellungen nach Gruppen und die Grenzen. Die Liste der Einstellungen wird aus
  derselben Quelle erzeugt wie die Seite *Einstellungen*; für Einzelheiten verweist sie auf die Abschnitte dieser README.
- **Einstellungen** (`/einstellungen`) — jeder Wert der wirksamen Konfiguration (Datei plus
  Vorgaben; gespeichert werden nur geänderte Schlüssel).
- **Manuell klassifizieren** — eine Doc-ID, neu klassifiziert oder per OCR erzwungen.
- **JSON-API**: `/api/aktivitaet`, `/api/verlauf`, `/api/nacharbeit` (POST `/api/nacharbeit/abgleichen`, GET
  `/api/nacharbeit/sollliste?tage=`), `/api/pruefen` (POST `/api/pruefen/kennung` mit `feld`, `wert`, `aktion` =
  `uebernehmen`/`raeumen`/`verwerfen`), `/api/running`, `/api/trace/{id}`,
  `/api/reclassify`, `/api/config` (GET/POST), `/api/prompt-vorschau` (GET; POST mit einem Entwurf für die Live-Vorschau beim Bearbeiten).
- **Anmeldung** (`PANEL_AUTH`):
  - leer (Vorgabe) — Bearer-Token bzw. Cookie `PANEL_TOKEN`; ohne Token antwortet das Panel mit 503.
  - `none` — keine eigene Anmeldung, weil eine davorhängt (Reverse-Proxy mit Forward-Auth).
  - `tinysesam` — eigene Anmeldeseite über [TinySesam](https://github.com/Ollornog/TinySesam):
    OIDC (z. B. PocketID) über `PANEL_OIDC_ISSUER`, `PANEL_OIDC_CLIENT_ID`,
    `PANEL_OIDC_CLIENT_SECRET` (optional `PANEL_OIDC_GROUPS`, `PANEL_OIDC_NAME`); Benutzername +
    Passwort nur mit `PANEL_PASSWORD_LOGIN=1` (gedacht für ein Testsystem), erstes Konto aus
    `PANEL_ADMIN_USER` / `PANEL_ADMIN_PASSWORD`. Pflicht: `PANEL_BASE_URL` (die Adresse, unter der
    der Browser das Panel aufruft); die Benutzer liegen in `PANEL_AUTH_DB` (Vorgabe
    `/auth/tinysesam.db`, als Volume einhängen; ein benanntes Volume übernimmt die Rechte aus dem
    Abbild, ein Bind-Mount muss uid 1000 gehören). Eine halbe OIDC-Konfiguration oder gar kein
    Anmeldeweg beendet den Container mit einer Meldung. Ein gesetzter `PANEL_TOKEN` gilt weiter für
    Skripte.
- **Unter einem Unterpfad** (etwa `https://paperless.example.com/paperlaiss`, neben Paperless auf
  derselben Domain): `PANEL_PFAD=/paperlaiss` setzen und den Präfix im Reverse-Proxy abschneiden
  lassen (Caddy: `handle_path /paperlaiss/* { reverse_proxy panel:8400 }`). Das Panel setzt den
  Präfix vor jeden Link und jeden API-Aufruf und startet uvicorn mit `--root-path`. Mit TinySesam
  muss `PANEL_BASE_URL` auf denselben Pfad enden — sonst startet der Container nicht.

## Ingest-API

`POST /ingest` (multipart `file` plus optional `title`, Header `X-Ingest-Token`) reicht die Datei
an Paperless `post_document` und hängt ein **Quelle-Tag** an. Ein Token je Eingang (`INGEST_TOKENS`),
benannt nach Ort oder Person (`Scan Büro`, `Scan Werkstatt`). So liefern externe Scanner selbst
Dokumente ab, samt Herkunft, und der Klassifizierer erhält das Quelle-Tag.

```bash
curl -F "file=@scan.pdf" -H "X-Ingest-Token: geheim-scanner-buero" http://panel:8400/ingest
```

## Routing nach Personen-Tags

Paperless-Workflows können nicht nach dem Besitzer filtern; „übergeben, wenn es meins ist,
freigeben, wenn es jemand anderem gehört“ geht mit Workflows allein nicht. `POST /route` schließt
die Lücke: Ein Workflow mit **Webhook**-Aktion schickt die Dokument-ID, das Panel liest das
Dokument und entscheidet nach dem Besitzer.

* Dokument des **Hubs** (`PANEL_ROUTE_HUB`) mit genau einem Personen-Tag: Die Person wird
  Besitzer, der Hub behält Sehen und Ändern.
* Dokument eines anderen Kontos mit dem Tag einer anderen Person: Der Besitzer bleibt, die Person
  bekommt Sehen und Ändern. Der Hub kommt mit dazu.
* Mehrere Personen-Tags an einem Hub-Dokument: an alle freigegeben, nicht übergeben.
* Dokument, das noch einem **Upload-Konto** gehört (`PANEL_ROUTE_UPLOADERS`, ein Scanner, der als er selbst
  hochlädt und den Besitzer danach setzt): wird übergeben wie ein Hub-Dokument.
* Dokument eines Kontos aus `PANEL_ROUTE_SHARE_WITH_HUB`: Der Hub bekommt Sehen und Ändern auch ohne
  Personen-Tag (eine Person lädt über die Weboberfläche hoch und setzt ihr eigenes Tag nicht). Dafür braucht
  der Workflow zusätzlich einen Auslöser *Dokument hinzugefügt* ohne Filter, damit jedes neue Dokument
  `/route` erreicht; Dokumente anderer Besitzer ohne Personen-Tag bleiben unberührt.
* Rechte kommen nur dazu, nie weg; Gruppen bleiben. Ein zweiter Aufruf ändert nichts.

| Variable | Bedeutung |
|---|---|
| `PANEL_ROUTE_PERSONS` | `<Tag>=<Benutzername>,…`, z. B. `Alice=alice,Bob=bob` (Tag ohne Groß/Klein) |
| `PANEL_ROUTE_HUB` | Benutzername, dessen Dokumente übergeben werden (leer: nur freigeben) |
| `PANEL_ROUTE_UPLOADERS` | Upload-Konten, kommagetrennt, deren Dokumente ebenfalls übergeben werden (leer: keine) |
| `PANEL_ROUTE_SHARE_WITH_HUB` | Konten, kommagetrennt, deren eigene Dokumente dem Hub immer Sehen und Ändern geben, mit oder ohne Tag (leer: keine) |
| `PANEL_ROUTE_TOKEN` | Geheimnis, das der Webhook als `X-Route-Token` schickt; ohne antwortet `/route` 503 |

Workflow in Paperless: Auslöser *Dokument hinzugefügt* und *Dokument aktualisiert*, Filter *hat
eines dieser Tags* = die Personen-Tags; Aktion *Webhook*, URL `http://panel:8400/route`,
*Parameter verwenden* und *als JSON senden* mit `doc_id` = `{{ doc_id }}`, Header `X-Route-Token`.
Der Webhook trägt nur die ID: Ein Aufrufer kann ein Dokument auf die Regeln bringen, aber nie einen
Besitzer wählen. Eine neue Person braucht einen Eintrag in `PANEL_ROUTE_PERSONS` und das Tag im
Workflow-Filter.

## Korrespondent-Metadaten

Paperless **kann** Korrespondenten nativ nicht um Felder erweitern (Custom Fields hängen nur an
Dokumenten). paperlaiss löst das mit einem **eigenen Store** (`correspondents.json`, im Panel
gepflegt), gebunden **per Paperless-Korrespondent-ID**, sodass er eine Umbenennung übersteht. Pro
Korrespondent: `email`, `domains`, `telefon`, `adresse`, `kundennummer`, `ustid`, `iban`, `kontext`, `aliase`;
die Kennungen (Mail, Domains, Telefon, Kundennummer, USt-ID, IBAN, Aliase) fassen je mehrere Werte.
Telefonnummern werden ohne Leerzeichen gespeichert und ohne ein Land zu raten: `+49 (0) 30 …` und
`0049 30 …` werden `+4930…`, eine nationale `030 …` bleibt `030…`. Die Suche findet beide Formen über
die Nummer ohne Landesvorwahl und Verkehrsausscheidungsziffer; zwei internationale müssen ganz gleich sein.

Gepflegt **in Paperless selbst**: das Knopf-Skript blendet im Bearbeiten-Dialog eines Korrespondenten
einen Abschnitt *paperlaiss* ein (Kontext, Aliase, E-Mail, Mail-Domains, Kundennummer, USt-ID,
Telefon, Adresse; bei Listenfeldern jeder Wert als Zeile mit Bearbeiten und Löschen, ein neuer über
das Eingabefeld mit „+“), gespeichert zusammen mit Paperless' *Save* — erlaubt für alle, die den
Korrespondenten in Paperless ändern dürfen. Die Datei lässt sich auch von außen befüllen (eigenes
Stammdatensystem, ein Skript). Der Klassifizierer nutzt das dreifach:

- **Kandidaten finden, ohne KI-Aufruf.** Vor der Analyse sucht paperlaiss im Text nach den
  gespeicherten Kennungen *aller* Korrespondenten (USt-ID, IBAN, Mail, Domain, Kundennummer) und im
  Briefkopf (erste 1000 Zeichen) nach ihren Namen und Aliasen. Kam das Dokument per Mail, zählt auch
  die Absenderadresse. Alles Gefundene geht mit Kontext und Fundstelle als Kandidat an die Analyse.
  Die Absender-Mail ist ein starker Kandidat, keine Zuordnung: ein Portal verschickt Dokumente vieler
  Firmen von einer Adresse. (Bis 2026-09-27 riet ein eigener KI-Aufruf — „Pass 0“ — zuerst einen
  Absendernamen; die Suche ersetzt ihn.)
- **Eigene Firma.** `eigene_kennungen` (Namen, USt-IDs, IBANs, Mail-Domains/-Adressen) zählen nie als
  Absender — sie stehen auf fast jedem eingehenden Dokument. Die Analyse erfährt, wer „wir“ sind, und
  sucht das *Gegenüber*.
- **Stammdaten nachtragen.** `stammdaten_erfassen` (Vorgabe an): nach der Zuordnung werden USt-ID,
  IBAN, Mail/Domain, Telefon, Adresse und Kundennummer des Gegenübers aus dem Dokument in leere Felder
  geschrieben; IBAN, Mail, Domain, Telefon und Kundennummer werden als weiterer Wert **angehängt**, wenn
  die Analyse den Korrespondenten exakt genannt hat (höchstens 10 je Feld). Überschrieben wird nie;
  USt-ID und Adresse bleiben einzeln (eine zweite USt-ID wird gemeldet, nicht gespeichert); ein Wert,
  der schon einem anderen Korrespondenten gehört, wird verworfen — so zieht eine Fehlzuordnung keine
  späteren Dokumente zum falschen. Eine neue IBAN oder Telefonnummer, die auf Dokumenten von drei oder
  mehr Korrespondenten steht (Inhaltssuche in Paperless), ist sehr wahrscheinlich eine eigene und wird
  weder gespeichert noch gemeldet. Eine Personalnummer (Beschriftung *Personal-Nr.* im Wert oder im Text)
  ist nie eine Kundennummer — unter ihr führt der Arbeitgeber uns; die Vorsuche übergeht auch eine
  früher gespeicherte. Ein Satz, was das Gegenüber ist („Kfz-Werkstatt in Salzburg“), füllt
  einen leeren `kontext` — bei neuen Korrespondenten und bei bekannten ohne. Widerspricht das Dokument
  dem Korrespondenten (IBAN/USt-ID/Mail/Domain/Telefon eines *anderen*, oder eine andere USt-ID), wird
  der Lauf als **Prüfen** markiert: eine Zeile in der Aktivität und, falls eingestellt, der `unsicher_tag`
  am Dokument. Weitere Gründe: eine eigene *Person* als Korrespondent bei einem Typ, den man nicht selbst
  schreibt (`eigene_typen`, Vorgabe Bewerbung, Lebenslauf, Brief, Kündigung, Antrag … — ein Firmenname
  bei internen Dokumenten zählt nicht), kein Dokumentdatum im Text, während das Datum noch der Importtag
  ist, ein Sammeldokument (Kennungen dreier anderer Korrespondenten; nicht bei den Typen in
  `sammeldokument_ausser_typen`, Vorgabe Kontoauszug, Kreditkartenabrechnung) und eine Dublette (ein
  ähnliches Dokument mit denselben Beträgen, Daten und Nummern, derselben Anrede und Seitenzahl — ein
  Serienbrief an jemand anderen ist keine). Seit 0.5 bekommt ein kaputter Scan — alle Seiten leer (wo
  Ghostscript da ist, *vor* der OCR geprüft), erfundener OCR-Text (eine Zeile über die halbe Seite, fremde
  Schrift, ein Modell-Kommentar, eine Datenstruktur wie JSON-Layout-Kästen statt des Seitentexts,
  eine Zählfolge „1. 2. 3. …“ ab 50 Zahlen und ein Text, der sich auf fast nichts komprimieren lässt; solche
  Seiten ersetzen nie den Text des Dokuments), „Seite x von y“ bei
  weniger Seiten oder „Fortsetzung nächste Seite“ am Ende — stattdessen den `kaputt_tag`. Nennt die KI
  eine eigene Person oder eine Krankenkasse/Einzugsstelle bei einem Typ vom Arbeitgeber
  (`arbeitgeber_typen`, `einzugsstellen_muster`), fragt der Lauf einmal nach dem Aussteller; ohne Antwort
  setzt er keinen Korrespondenten und markiert. Mit `pruef_notiz` steht der Grund als Notiz am Dokument
  (je Wortlaut einmal). Ein Lauf, der abbricht — an einem Ausfall (Paperless oder Mistral 429/5xx nach allen
  Wiederholungen) oder seit 0.16 an jedem anderen Fehler —, bekommt den `unsicher_tag` und eine Notiz.
  Bei den Typen aus `abrechnungsmonat_typen` (bis 0.15 `monatsletzter_typen` mit dem Monatsletzten) ist das
  Datum der Erste des Abrechnungsmonats, entschieden im Code aus „Abrechnungsmonat …“, „für den Zeitraum …“ oder
  „Monat/Jahr …“ (nie aus einer Rückrechnung; österreichisch „Periode 13/14 <Jahr>“ = Dezember, „Jänner“ und
  „Feber“ zählen), außer ein Ausstellungsdatum mit Etikett steht im Text. Seit 0.16 zählt der Abrechnungsmonat
  auch als Wort zu den Zahlen eines Dokuments: zwei Abrechnungen ohne Jahreswerte mit gleichem Gehalt sind keine
  Dublette. Legen zwei Läufe gleichzeitig denselben neuen Korrespondenten an, nimmt der zweite den des ersten. Der **Kontrolllauf**
  (`CLASSIFY_KONTROLLE=<ids>`) wendet die Prüfungen ohne KI auf vorhandene Dokumente an und markiert,
  was er findet; sonst ändert er nichts. Seit 0.6 gilt eine IBAN (Feld oder Stammdaten) nur mit gültiger
  Prüfziffer (ISO 13616) und so, wie sie im Text steht; ein Kennungsfeld nimmt keine Personalnummer und
  keinen Wert, der eine enthält, und bei den Typen aus `arbeitgeber_typen` füllt die KI die Felder aus
  `arbeitgeber_ohne_felder` nie. Mit `tag_ausschluss` schließt ein Tag andere aus (außer ein Muster steht
  im Text). Eine Dublette zählt auch, wenn die Zahlen des einen Textes die des anderen bis auf wenige
  enthalten, die die OCR verloren hat (Scan eines digitalen Originals); seit 0.22 auch ein kurzes Dokument mit
  8 bis 14 Zahlen, wenn jede Seite höchstens eine eigene Zahl hat, diese kein Datum und kein Abrechnungsmonat
  ist und beide nahe Zwillinge sind (einseitiger Bescheid gegen seinen Papierscan). Ein Treffer wird nur
  markiert (Prüf-Tag und Notiz), nie zusammengeführt oder gelöscht. Ein Dokument mit weniger Seiten,
  dessen Zahlen alle in einem längeren stehen, ist eine **Teilkopie**. Kandidaten kommen aus „ähnliche
  Dokumente“ und einer Inhaltssuche nach den zwei größten Beträgen. Ein Seitenkopf auf jeder Seite ist
  keine OCR-Schleife, und „Seite x von y“ ist vollständig, wenn alle Seiten 1 … y genannt sind (überlanger
  Scan); „van“/„v0n“ gelten als „von“. Seit 0.19 ist ein Blattzähler „Blatt n von m“ keine Seitenzahl
  (Versorger nummerieren damit die Blätter eines ganzen Kuverts); es zählt nur die eigene Zählung des
  Dokuments, „Seite n/m“ oder „Seite n von m“. Ebenfalls seit 0.19 (Versorger-Dokumente): zwei Scans einer
  Rechnung — dieselbe Rechnungsnummer mit Etikett („Rechnung: …“, höchstens zwei je Dokument), eines mit der
  Anrede des Briefs, eines ohne (ein Detailblatt), derselbe Korrespondent, keine Mahnung oder Korrektur —
  bekommen den Befund „Teil einer Rechnung“ (markiert, nicht zusammengeführt; die Kandidatensuche fragt auch
  nach der Rechnungsnummer). Der Monat einer Fassung („Stand: Mai 2026“, „Fassung 03/2024“) belegt kein
  Dokumentdatum. Code-Regeln nach Feldname: ein Vertragsende (`Vertragsende`, `Laufzeitende`, …), das der Text
  nur als Ende einer Preisgarantie nennt, ein Feld in Monaten (Name mit „Monat“), dessen Zahl der Text nur in
  Wochen nennt, eine Vertragsnummer (`Vertragsnummer`), die der Text nur als Vertragskonto ausweist, und ein
  Zahlungsstatus (`Zahlungsstatus`) „offen“ neben einem Betrag von 0,00 werden nicht geschrieben. Der Betrag
  einer Rechnung ist ihr Gesamtbetrag brutto (seit 0.20): ein Betrag, der nur der Rest nach schon bezahlten
  Teilbeträgen ist, wird durch den Gesamtbetrag ersetzt, wenn der Text aufgeht — der Rest auf einer Zeile mit
  Etikett des fälligen Betrags, eine Zeile bezahlter Teilbeträge („bereits bezahlte Teilbeträge“, „abzüglich
  bezahlter Teilbeträge“) und ein ausgewiesener Bruttogesamtbetrag mit Gesamt − bezahlt = Rest; der Zahlungsstatus
  folgt weiter dem Rest. Der Prompt trägt diese Regeln auch (die Zusammenfassung nennt Gesamtbetrag und Rest),
  dazu zwei, die nur das Modell befolgen kann: „Betriebsausgabe“ nur bei Rechnungen an einen Betrieb,
  Themen-Tags nach dem Inhalt und nicht nach der Branche des Absenders. Keine Kennung wird gelernt, die am Eintrag einer eigenen Person
  steht (alle aus `eigene_kennungen.namen`), keine Kundennummer, die schon bei einem anderen
  Korrespondenten gespeichert ist, und der Eintrag einer eigenen Person bekommt keine Kennungen. Die Herkunft (`erfasst`, bei Listenfeldern je Wert) zeigt der
  Paperless-Dialog. Die Absender-Mail wird nur übernommen, wenn sie nachweislich zu diesem
  Korrespondenten gehört. Schreibzugriffe laufen über eine gemeinsame Dateisperre mit dem Panel.
- **Namensabgleich.** Passt der Name aus der Analyse zu keinem Korrespondenten exakt, fragt eine zweite
  Nachricht in derselben Unterhaltung („Pass 2“), welcher ähnliche gemeint ist — nur bei ähnlichen
  Namen, die eine feste Namensregel bestehen (der Name steckt im anderen, Tippfehler nur bei langen
  Wörtern; Personen: Nach- *und* Vorname gleich; sonst ein seltenes gemeinsames Wort ab 6 Buchstaben).
  Besteht keiner, wird ohne zweiten Aufruf neu angelegt. Allein zuordnen darf die Regel nie: an zwei
  echten Namenslisten gemessen hätte sie 10–18 % der Namen einem anderen Korrespondenten zugeschlagen.

## Deployment (Docker)

Siehe [`deploy/docker-compose.example.yml`](../deploy/docker-compose.example.yml) und
[`deploy/.env.example`](../deploy/.env.example): den bestehenden `paperless`-Service um das
`./scripts`-Volume, `POST_CONSUME` und die `CLASSIFY_*`-Variablen erweitern und den `panel`-Service
ergänzen. `scripts/` muss für beide Container schreibbar sein. Das Panel läuft als uid/gid 1000 (nicht als
root), wie der Paperless-Worker mit der Vorgabe von `USERMAP_UID`/`USERMAP_GID`; weicht das bei euch
ab, bekommt das Panel dasselbe `user:`. Update von einer Fassung, deren Panel als root lief: siehe
Upgrade-Hinweis im [Changelog](../CHANGELOG.md).

**Releases** ([GitHub-Releases](https://github.com/Ollornog/paperlaiss/releases)): Jeder Tag
veröffentlicht das Panel-Abbild `ghcr.io/ollornog/paperlaiss:<tag>` (`linux/amd64`, `linux/arm64`;
kein `latest`, den Digest aus den Release-Notizen pinnen) und hängt die Skripte an, die man in
Paperless einhängt (`classify.py`, die Vorab-Schritte, die Knopf-Dateien), samt `SHA256SUMS`. Beides
ist beglaubigt: `sha256sum -c SHA256SUMS`, dann `gh attestation verify classify.py --owner Ollornog`
bzw. `gh attestation verify oci://ghcr.io/ollornog/paperlaiss:<tag> --owner Ollornog`. Abbild und
Skripte aus demselben Release nehmen.

### Knöpfe in Paperless (optional)

Ein Knopf **KI** (Zauberstab: optional ein Hinweis, dann liest paperlaiss das Dokument per
Mistral-OCR neu und klassifiziert es neu) — in der Dokumentansicht anstelle von Paperless' eigenem
*Suggest* (ausgeblendet) und als Eintrag im Menü **Actions** der Mehrfachauswahl. Kein Fork, keine
Tags, kein Workflow:

- Paperless führt bei jedem Containerstart Skripte aus `/custom-cont-init.d` aus (*Custom Container
  Initialization*). `deploy/paperless-knoepfe/10-paperlaiss-knoepfe.sh` kopiert
  `paperlaiss-knoepfe.js` ins Static-Verzeichnis und hängt eine `<script>`-Zeile in die Startseite —
  nach jedem Update erneut, nichts zu mergen.
- Die Knöpfe rufen das Panel direkt (`POST /knopf`). Der Browser schickt die **Paperless-Sitzung**
  mit; das Panel fragt damit bei Paperless, welche Dokumente dieser Nutzer ändern darf
  (`user_can_change`), und verarbeitet nur die. Ohne gültige Sitzung: 401. Jeden anderen Fehler von
  Paperless nennt es mit Status („Paperless lehnt die Anfrage ab: HTTP 400 (Bad Request)“, 502; gar keine
  Antwort: „Paperless nicht erreichbar“) und schreibt ihn ins Log — nicht mehr als unbekannte Sitzung (bis 0.18).
- `PAPERLAISS_URL` (Paperless-Container): wo der Browser das Panel erreicht. Hinter demselben
  Reverse-Proxy genügt ein Pfad (Vorgabe `/paperlaiss`, ohne Präfix ans Panel weitergereicht); auf
  einem eigenen Port die volle Adresse. Dann zusätzlich `PAPERLAISS_KNOPF_ORIGIN` (Panel-Container)
  auf die Paperless-Adresse setzen, damit der Aufruf über Ursprünge hinweg CORS besteht.
- `PAPERLAISS_MENU_LINKS` (Paperless-Container, seit 0.21): Links im Profil-Menü von Paperless (oben rechts), jeder
  öffnet in einem neuen Tab (`target="_blank"`, `rel="noopener"`), über *Einstellungen* (bzw. *Abmelden* für Nutzer
  ohne das Einstellungsrecht). Eine JSON-Liste; `label` ist ein Text oder `{"de": …, "en": …}` (Oberflächensprache
  von Paperless, sonst die des Browsers), `url` ist `http(s)://…` oder ein Pfad auf demselben Server (`/…`) — alles
  andere (`javascript:`, `data:`, `//host`, leer) wird nicht angezeigt; `"admin": true` zeigt einen Eintrag nur
  Superusern. `"groups": ["Verwaltung", 7]` (seit 0.22) zeigt einen Eintrag Superusern und Mitgliedern einer der
  genannten Paperless-Gruppen — per Name (Groß-/Kleinschreibung egal) oder ID — und ersetzt `admin`. Paperless
  nennt die Gruppen eines Nutzers nur als IDs; Namen kosten je Seite einen Aufruf von `/api/groups/`, der das Recht
  „Gruppen ansehen“ braucht: ohne (403) bleibt ein Eintrag mit Namen verborgen, und nur IDs zählen. Ein ungültiges
  `groups` (keine Liste) heißt nur Superuser. Das Init-Skript übergibt den Wert base64-kodiert, jedes Zeichen ist also sicher. Nicht gesetzt: ein
  Eintrag „paperlaiss“ auf `PAPERLAISS_URL`, nur für Superuser (das Panel lässt nur die Admin-Gruppe hinein); ein
  ungültiger Wert zeigt ebenfalls diesen Eintrag und warnt in der Konsole. Beispiel mit zwei Einträgen — das Panel
  für Superuser und die Gruppe „Verwaltung“, Rechnungen für alle:

  ```yaml
  PAPERLAISS_MENU_LINKS: >-
    [{"label": "paperlaiss", "url": "/paperlaiss/", "groups": ["Verwaltung"]},
     {"label": {"de": "Rechnungen", "en": "Invoices"}, "url": "https://invoices.example.org/"}]
  ```
- Bei *Alle auswählen* über mehrere Seiten werden nur die sichtbaren markierten verarbeitet, und der
  Menüeintrag sagt das. Das Panel fährt höchstens `PANEL_PARALLEL` (Vorgabe 2) Läufe gleichzeitig.
  Nach dem Lauf lädt die Seite neu, damit Paperless nicht seinen alten Stand über das Ergebnis
  speichert. Baut Paperless seine Seite um, fehlen die Knöpfe — Paperless selbst läuft weiter.

Daneben steht im Menü **Actions** ein zweiter Eintrag, **Export**. Der Dialog bietet zwei Varianten:

- **Ein PDF** — alle gewählten Dokumente zusammengefügt, ein Lesezeichen je Dokument (die eigenen
  Lesezeichen der Quelle darunter), optional **Seitenzahlen** („Seite i von n") und ein
  **Inhaltsverzeichnis** vorn: Titel und Seitenzahl springen zum Dokument, *In Paperless öffnen*
  öffnet es in Paperless.
- **Einzeln** — jedes Dokument als eigene PDF-Datei, byte-gleich mit dem, was Paperless liefert. Der
  Dateiname kommt aus einer **Vorlage** mit `{titel}`, `{korrespondent}`, `{typ}`, `{datum}`,
  `{jahr}`, `{monat}`, `{hinzugefuegt}`, `{id}`, `{asn}`, `{seiten}`, `{original}` und
  `{feld:<benutzerdefiniertes Feld>}`; optional **durchnummeriert** (`001_`), optional als **ZIP** und
  mit einem **Inhaltsverzeichnis-PDF**, dessen Einträge auf die Nachbardateien verlinken (sie greifen,
  sobald das ZIP entpackt ist) und nach Paperless. Der Titel ist ein relativer URI (dem folgt der
  PDF-Betrachter von Chrome, einem Remote-Go-To nicht); *Datei: …* ist dieselbe Datei als
  Remote-Go-To für Betrachter, die Dateien selbst öffnen.
  Ein leerer Wert nimmt sein Trennzeichen und eine leere Klammer mit (`{datum}_{titel} ({feld:Projekt})`
  ohne Datum und Projekt → `Rechnung`); ist alles leer, heißt die Datei `dokument-<id>`.
- **Auswahl über mehrere Seiten:** der Export nimmt genau, was in Paperless markiert ist — auch
  „Alles auswählen“ mit einzelnen abgewählten Dokumenten und von Hand über mehrere Seiten Markiertes,
  nicht nur die sichtbare Seite. Die Auswahl kommt von Paperless selbst (die Anfrage, die es beim
  Öffnen eines Menüs der Massenbearbeitung schickt) und muss zum Auswahlzähler passen.
- Während vorbereitet und heruntergeladen wird, ist der Knopf gesperrt und zeigt den Stand; ein
  zweiter Klick stößt keinen zweiten Export an.
- Beide lassen sich nach jeder Variable oder jedem Feld **sortieren**, auf- oder absteigend. Quelle
  ist das Archiv-PDF, sonst das Original, wenn es ein PDF ist; alles andere wird übersprungen und
  genannt (im Dialog und im Verzeichnis unter *Nicht enthalten*).
- Rechte wie beim KI-Knopf, nur genügt **Leserecht**: das Panel prüft mit der Paperless-Sitzung des
  Nutzers, und ein nicht lesbares Dokument lehnt den ganzen Export ab (403), statt es still
  wegzulassen. Status und Download prüfen bei jedem Abruf erneut. Auch die Namen (Korrespondent, Typ,
  Felder) kommen über die Sitzung des Nutzers; die PDFs lädt das Panel mit seinem Token.
- Einstellungen am Panel: `EXPORT_MAX_DOKUMENTE` (Vorgabe 1000), `EXPORT_MAX_MB` (2000, Summe der
  PDFs), `EXPORT_PARALLEL` (1), `EXPORT_SPEICHER_MB` (10000 — alle fertigen Exporte zusammen; die ältesten fallen zuerst), `EXPORT_AUFBEWAHRUNG_MIN` (20 Minuten — danach sind Ergebnis und Dateien
  gelöscht), `EXPORT_TMP` (Ordner für Zwischendateien), `PAPERLESS_PUBLIC_URL` (Adresse von Paperless
  für die Links; leer: die Adresse der aufrufenden Paperless-Seite, nur vom selben Ursprung). Uhrzeiten
  folgen `PAPERLESS_TIME_ZONE`, sonst `TZ`. Das Panel muss als ein Prozess laufen (Aufträge liegen im
  Speicher).

**Löschen für Nicht-Besitzer** (seit 0.19, dasselbe Knopf-Skript, kein Aufruf ans Panel): Paperless zeigt seinen
Knopf *Löschen* in der Dokumentansicht jedem mit dem globalen Recht, Dokumente zu löschen, sperrt ihn aber für
alle außer dem Besitzer — obwohl das Backend einen einzelnen `DELETE /api/documents/<id>/` mit dem Objektrecht
durchlässt. Das Skript gibt diesen vorhandenen Knopf frei, wenn der Nutzer das Dokument ändern darf
(`user_can_change`, einmal je Seite mit seiner Sitzung gefragt) und nicht Besitzer ist; der Tooltip sagt es. Der
Klick ist Paperless' eigener Ablauf — Bestätigung, Einzel-DELETE, Papierkorb; verweigert das Backend (403), zeigt
Paperless seinen Fehler. Für Besitzer und Superuser ändert sich nichts.

**Massenlöschen für Nicht-Besitzer** (dasselbe Knopf-Skript, kein Aufruf ans Panel): Paperless sperrt den Knopf
*Löschen* der Massenauswahl in der Dokumentliste, sobald ein markiertes Dokument nicht dem Nutzer gehört, und seine
Sammelanfrage (`POST /api/documents/delete/`) verlangt den Besitz aller Dokumente. Das Skript gibt diesen
vorhandenen Knopf frei, wenn jedes markierte Dokument der Seite dem Nutzer gehört oder von ihm geändert werden darf
(`user_can_change`, aus Paperless' eigener Listenantwort mitgehört). Ein Klick öffnet Paperless' eigene Bestätigung;
danach gehen eigene Dokumente wie bisher über Paperless' Sammel-Löschen, fremde einzeln per
`DELETE /api/documents/<id>/` — das Backend entscheidet je Dokument. Abgelehnte (403, 404 …) stehen in der Meldung,
gezählt wird nur, was wirklich weg ist (eigene: nach dem Hintergrundauftrag nachgesehen), danach lädt die Seite neu
und zeigt das Ergebnis wieder. Ist ein Dokument markiert, das der Nutzer nicht ändern darf, bleibt der Knopf
gesperrt; Besitzer, Superuser und eine ganz eigene Auswahl sehen Paperless' unveränderten Ablauf. Sind Bestätigungen
in Paperless' Einstellungen abgeschaltet, löscht der Klick sofort.

### Vorab-Schritte: übergroße Seitenbilder, leere Seiten, kopfüber liegende Seiten, Mails als Dokument (optional)

`deploy/vorab/vorab.py` ist der Einstieg für `PAPERLESS_PRE_CONSUME_SCRIPT` (Paperless nimmt nur ein
Skript). Er ruft die Schritte daneben nacheinander auf; jeder entscheidet selbst, ob die Datei ihn
betrifft, ersetzt die Arbeitskopie nur am Ende und atomar, und alles endet immer mit 0 — kein Schritt
hält je einen Import auf. Nur Standardbibliothek, dazu `gs`, `qpdf` und `tesseract` aus dem Paperless-Abbild
(`pagefit.py` nutzt zusätzlich `pikepdf`, das das Abbild mit OCRmyPDF mitbringt). Reihenfolge: `mailbilder.py`,
`pagefit.py`, `leerseiten.py`, `ausrichtung.py`.

**Übergroße Seitenbilder** (`pagefit.py`, Schalter `fit_oversized_pages`, Vorgabe an): manche Scan-Apps legen das
Seitenbild mit falscher Auflösung auf die Seite — z. B. 2811 × 4167 px mit 200 dpi auf A4, also etwa 1012 × 1500 pt
auf einer Seite von 595 × 842 pt —, und jeder Betrachter, auch Paperless, zeigt nur einen Ausschnitt des Blatts. Der
Schritt verfolgt den Inhaltsstrom jeder Seite (Transformationsmatrix, rechteckige Clips, Form-XObjects,
Inline-Bilder) und passt eine Seite ein, wenn ihre Bilder mindestens 60 % der sichtbaren Seite bedecken, um mehr als
5 % ihrer Breite oder Höhe darüber hinausragen und die Seite weniger als 400 Byte sichtbaren Text zeigt (eine
unsichtbare OCR-Ebene zählt nicht). Ist die CropBox kleiner als die MediaBox, muss das Bild auch über die MediaBox
hinausragen, sonst schneidet die CropBox absichtlich zu. Die Reparatur legt `q s 0 0 s tx ty cm … Q` um den Inhalt
der Seite: Bild und Textebene werden mit einem Faktor skaliert (Seitenverhältnis bleibt, nie vergrößert) und in der
sichtbaren Fläche zentriert. Bilddaten und der alte Inhaltsstrom bleiben byte-gleich; `/Rotate` und die Boxen
bleiben. Der Schritt läuft zuerst, damit Leerseiten-Erkennung und Drehen das ganze Blatt sehen. Nie angefasst:
verschlüsselte oder signierte PDFs, PDFs mit eingebetteten Dateien, Seiten mit Annotationen. Digitale PDFs, richtige
Scans, Bilder und Mails bleiben byte-gleich.

**Leere Seiten** (`leerseiten.py`, Schalter `leerseiten_entfernen`, Vorgabe an): jede Seite eines PDFs
wird in Graustufen gerendert; eine Seite fällt nur, wenn sie *komplett* weiß ist — darauf nichts als
Staub unter 1 mm. Eine Seitenzahl, eine winzige Zählnummer, ein Barcode oder ein Strich lassen sie
stehen. Gemessen an einem echten Archiv (604 PDFs, 1962 Seiten): genau die 11 leeren Rückseiten
fallen, keine Seite mit Inhalt. Nie angefasst: PDFs mit einer Seite, verschlüsselte oder signierte,
PDFs mit eingebetteten Dateien (E-Rechnung) und ein Dokument, dessen Seiten alle fallen würden. Das
Ergebnis ist deterministisch, Paperless erkennt eine Dublette also weiter an der Prüfsumme.

**Kopfüber liegende Seiten** (`ausrichtung.py`, Schalter `kopfueber_drehen`, Vorgabe an): Paperless dreht Seiten mit
der Lageerkennung von Tesseract; die ist für 90° verlässlich, für 180° nicht (in einem Stapelscan von 117 Dokumenten
lagen 25 kopfüber und blieben so). Hier liest Tesseract jede gescannte Seite — gerendert nur mit ihren Bildern, digitale
Seiten und die unsichtbare OCR-Schicht eines Scanners bleiben außen vor — einmal wie sie ist und einmal um 180° gedreht;
gedreht wird, wenn die gedrehte Lesung klar mehr gut erkannte Wörter hat (mindestens 12 und dreimal so viele). Eine gut
lesbare Seite wird nicht zweimal gelesen, eine quer liegende bleibt für Paperless. Geändert wird nur der Eintrag
`/Rotate` der Seite, das gescannte Bild bleibt byte-gleich und lässt sich mit dem Drehen in Paperless zurücknehmen.
Sprachen aus `PAPERLESS_OCR_LANGUAGE`. Nie angefasst: verschlüsselte oder signierte PDFs und PDFs mit eingebetteten
Dateien. Rund eine Sekunde je Seite, höchstens 60 Seiten und vier Minuten.

**Von Hand in Paperless gedreht:** *Drehen* und der PDF-Editor mit *Neue Fassung* (Paperless 3.x) behalten das
Original als Fassung 0 und lesen die gedrehte Datei als neue Fassung ein. Deren Post-Consume-Lauf trägt die ID der
Fassung, die die API nicht zeigt; `classify.py` findet das Dokument über den Dateinamen, den Paperless der Fassung gibt
(`<id>_rotated.pdf`, `<id>_edited.pdf`), bestätigt es in dessen `versions` und klassifiziert es neu wie der KI-Knopf
(Typ und Titel dürfen ersetzt werden). Eine Fassung, die unter anderem Dateinamen hochgeladen wurde, wird mit einer
Logzeile übersprungen — dort hilft der KI-Knopf. Begradigen je Dokument, ein Winkel von Hand und das Zuschneiden über
vier Ecken gehören nicht zu paperlaiss (Backlog T-24).

**Mails als Dokument mit Kopf und großen Bildern** (`mailbilder.py`) für Mail-Regeln, die die **ganze Mail** übernehmen (`.eml`, PDF-Layout „nur HTML“).
Bevor Paperless die Mail rendert, setzt es einen kleinen Kopf (Von, An, Datum, Betreff) und je Bild der
Mail eine eigene Seite in voller Größe — Fotos und Scans, keine Logos, Banner oder Social-Symbole
(geurteilt nach Größe, Seitenverhältnis und Name; gemessen an einem echten Postfach: 2 von 37
Inline-Bildern bleiben, alle Logos fallen). Bilder im Mailtext erscheinen als Vorschau; jeder Teil
bekommt eine Content-ID, damit Paperless `cid:`-Verweise auflöst. Andere Dateien bleiben unberührt,
und das Skript endet immer mit 0 — es hält nie einen Import auf.

Eine Einrichtung, die keinen Anhang verliert und kein Logo einzeln ablegt: Regel 1 übernimmt echte
Anhänge (alle Typen), Regel 2 eingebettete PDFs (Anhangsverarbeitung „alle Dateien“, nur `*.pdf`),
Regel 3 die ganze Mail für alles, was die ersten beiden nicht nahmen. Paperless überspringt eine Mail in
späteren Regeln, sobald eine frühere sie im selben Lauf übernommen hat.

## Konfiguration (`classify-config.json`)

| Key | Default | Bedeutung |
|---|---|---|
| `enabled` | `true` | Klassifizierer an/aus |
| `titel_setzen` | `true` | Titel „Korrespondent – Dokumentart Kennung“; überschrieben wie der Dokumenttyp (Import, KI-Knopf, Panel — nie im Bestands-Durchlauf) |
| `leerseiten_entfernen` | `true` | komplett weiße Seiten beim Import entfernen (Vorab-Schritt `leerseiten.py`) |
| `kopfueber_drehen` | `true` | gescannte Seiten, die kopfüber liegen, beim Import drehen (Vorab-Schritt `ausrichtung.py`) |
| `fit_oversized_pages` | `true` | ein gescanntes Seitenbild, das größer als die Seite liegt, beim Import auf die Seite einpassen (Vorab-Schritt `pagefit.py`) |
| `model` / `ocr_model` | `mistral-small-2603` / `mistral-ocr-4-1` | Mistral-Modelle, auf eine Fassung festgelegt: ein Alias wie `mistral-small-latest` wechselt das Modell ohne Ankündigung, das Panel warnt davor — die Fassung bewusst anheben und vorher mit `eval.py` messen |
| `ocr_enabled` / `ocr_always` / `ocr_min_len` | `true` / `false` / `300` | OCR-Rescue-Verhalten; `ocr_always` ist der alte Schalter für `ocr_modus` `immer` |
| `ocr_modus` | leer | `rescue` (OCR nur bei schwachem Text), `scans` (dazu jeder Scan und jedes Foto, digitale PDFs behalten ihren Text) oder `immer` (jedes Dokument); leer = `immer` mit `ocr_always`, sonst `rescue` — siehe unten |
| `ocr_regeln` | siehe unten | wann ein Text als zu schwach gilt und per OCR neu gelesen wird |
| `tagging_enabled` | `false` | KI vergibt inhaltliche Tags (aus: nur Typ/Korrespondent/Felder) |
| `marker_tag` | `ai-processed` | Tag, das gesetzt wird + als „schon erledigt"-Signal dient |
| `unsicher_tag` | – | optionaler Flag-Tag (per Name) |
| `kaputt_tag` | – | optionaler Tag für einen kaputten Scan (leere Seiten, fehlende Seiten, erfundener OCR-Text); leer = `unsicher_tag` |
| `pruef_notiz` | `false` | Grund eines Prüfhinweises als Notiz am Dokument |
| `technische_konten` | `[]` | Konten, die nur hochladen (Scanner, Mail-Abruf): für ihre Dokumente gelten alle eigenen Namen als „wir“ |
| `arbeitgeber_typen` / `einzugsstellen_muster` | Lohnabrechnung, Lohnsteuer- und SV-Formulare / Krankenkassen | bei diesen Typen ist ein passender Name nie Korrespondent; die KI wird nach dem Arbeitgeber gefragt |
| `arbeitgeber_ohne_felder` | Vertragsnummer, Rechnungsnummer, Aktenzeichen | Felder, die die KI bei den Typen aus `arbeitgeber_typen` nie füllt |
| `tag_ausschluss` | `[]` | `[{"tag": "A", "ohne": ["B"], "ausser_text": ["Regex"]}]`: bei Tag A fällt der KI-Tag B weg, außer ein Muster steht im Text |
| `summary_field` / `mail_context_field` / `mail_from_field` | – | optionale Felder (per Name) |
| `manual_fields` | `[]` | Namen von Custom Fields, die nur von Hand gepflegt werden (z. B. Bezahlt-Am): die KI sieht und schreibt sie nie; ein Teil aus dem Aufteilen erbt ihren Wert nicht |
| `reserved_tags` | `[]` | Tag-Namen, die die KI nie vergibt (Status / Richtung / Marker) |
| `reserved_fields` | `[]` | Namen von Custom Fields, die nur ein Mensch setzt (z. B. ein Auswahlfeld für den Vorgang): die KI sieht sie nicht, paperlaiss setzt, ändert und leert sie nie, ein Teil aus dem Aufteilen behält sie |
| `system_prompt` | – | leer = eingebauter Prompt (`{TYPES}` / `{TAGBLOCK}` werden ersetzt; das ältere `{TAGS}` bekommt die reine Tag-Liste; bei aktivem Tagging ohne beide Platzhalter wird der Tag-Block angehängt) |
| `tag_descriptions` | `{}` | Beschreibungen je Tag (nur bei aktivem Tagging) |
| `titel_kennung_je_typ` | `{}` | was die Kennung im Titel je Dokumenttyp ist, z. B. `{"Einkommensteuerbescheid": "das Steuerjahr (JJJJ)"}` — eine Reihe heißt gleich; siehe [Beispielkonfiguration für einen Haushalt](#beispielkonfiguration-für-einen-haushalt) |
| `api_key_text` / `api_key_ocr` | – | leer = `MISTRAL_KEY` aus der Umgebung |

### Felder und Tags, die nur Menschen setzen

Drei Schlüssel halten den Klassifizierer von dem fern, was ein Mensch pflegt. Ein Name je Zeile (*Einstellungen*,
Gruppen *Felder* und *Tags*, oder die JSON-Datei); ohne Eintrag ändert sich nichts.

| Schlüssel | Wirkung |
|---|---|
| `manual_fields` | Die KI sieht das Feld nicht und schreibt es nicht. Ein Teil aus dem Aufteilen erbt seinen Wert nicht. |
| `reserved_fields` | Strenger: Name und Auswahlwerte erreichen den Prompt nie, und paperlaiss setzt, ändert und leert das Feld auf keinem Weg — ein Teil aus dem Aufteilen behält es ebenfalls. Ist es eines der beiden Garantiefelder, ist die Garantie-Funktion aus. Groß- und Kleinschreibung zählt nicht. |
| `reserved_tags` | Die KI vergibt diese Tags nie, und sie bleiben beim Schreiben erhalten (Status, Richtung, Marker). |

Die **Info**-Seite des Panels zeigt dieselbe Übersicht.

### Beispielkonfiguration für einen Haushalt

Typ- und Tag-Beschreibungen, Prompt-Hinweise und Titelregeln gehören zu einer Installation, nicht in den
Klassifizierer. [`deploy/beispiel-config-haushalt.json`](../deploy/beispiel-config-haushalt.json) ist ein Ausgangspunkt
für ein Haushaltsarchiv mit Lohn-, Sozialversicherungs- und Steuerunterlagen — die Lehren aus dem Gegenlesen von rund
110 solchen Dokumenten, bei denen das Modell ähnliche Formulare verwechselte und die Einzugsstelle oder die
beschäftigte Person für den Arbeitgeber hielt:

- `type_descriptions` für leicht verwechselte Formulare (Lohnsteuerbescheinigung, Lohnabrechnung, Meldebescheinigung
  zur Sozialversicherung, Meldebestätigung), je mit dem Korrespondenten (der Arbeitgeber aus dem Feld „Name und
  Anschrift des Arbeitgebers“, nicht das Finanzamt und nicht die Einzugsstelle);
- `tag_descriptions` mit Gegenbeispielen („Gesundheit: nicht allein deshalb, weil eine Krankenkasse absendet“);
- `titel_kennung_je_typ`, damit eine Reihe gleich heißt („… – Einkommensteuerbescheid 2023“).

Die gebrauchten Schlüssel in die eigene `classify-config.json` (oder die Einstellungen im Panel) übernehmen und die
eigenen Typ- und Tag-Namen einsetzen. Eine Änderung vorher und nachher mit `eval.py` gegen eine Sollliste messen.

### OCR-Fallback (`ocr_regeln`)

Zwei Tore entscheiden, ob ein Dokument per Mistral-OCR neu gelesen wird:

1. **Vor der Analyse — Regeln.** OCR läuft, wenn der Text kürzer als `min_zeichen` ist
   (Vorgabe: `ocr_min_len`), weniger als `min_schluesselwoerter` aus `schluesselwoerter` enthält,
   weniger als ein echtes Wort je `max_zeichen_je_wort` Zeichen hat oder mehr als
   `max_muell_anteil` seiner sichtbaren Zeichen weder Buchstaben, Ziffern noch übliche
   Satzzeichen sind.
2. **Nach der Analyse — die KI und optionale Regeln.** Meldet das Modell unlesbaren Text
   (`nach_ki_meldung`, Vorgabe an) oder — wenn eingeschaltet — keinen Dokumenttyp
   (`wenn_kein_typ`) bzw. keinen Korrespondenten (`wenn_kein_korrespondent`), wird per OCR neu
   gelesen und in derselben Unterhaltung erneut analysiert. Nur, wenn vorher noch kein OCR lief —
   ein Dokument wird nie doppelt bezahlt.

**Neu klassifizieren aus Paperless** (Auslöser-Tag oder Hinweisfeld) läuft immer mit OCR. Die
Gründe stehen im Trace.

**OCR-Modus (`ocr_modus`).** `rescue` nutzt nur die beiden Tore oben. `immer` liest jedes Dokument.
`scans` sieht sich zuerst das Original an: Ein Foto (JPG, PNG, HEIC …) oder ein PDF mit mindestens
einer gescannten Seite bekommt OCR, ein digitales PDF behält den Text, den Paperless gelesen hat (für
es gelten die beiden Tore weiter). Eine Seite gilt als Scan, wenn Rasterbilder mindestens 60 % von ihr
bedecken und sie weniger als 400 Byte sichtbaren Text zeigt; die unsichtbare Textebene, die ein Scanner
oder OCRmyPDF über das Bild legt (Render-Modus 3), zählt nicht. Office-Dateien und Mails sind digital.
Die Prüfung braucht eine PDF-Bibliothek: pikepdf (im Paperless-Abbild, mit OCRmyPDF) oder pypdf (im
Panel-Abbild); ohne sie, oder wenn das Original nicht lesbar ist, bekommt das Dokument OCR. Das Ergebnis
steht im Trace unter `ocr.erkennung`.

```json
"ocr_regeln": {"min_schluesselwoerter": 2, "max_muell_anteil": 0.25,
               "nach_ki_meldung": true, "wenn_kein_typ": false}
```

## Entwicklung

```bash
./scripts/check.sh          # Fach- und Hygiene-Tests
git config core.hooksPath .githooks
```

Der Klassifizierer ist stdlib-only; die Tests prüfen seine reinen Hilfsfunktionen und brauchen kein
Netz. Die Suite ist **wiederholbar**: zweimal laufen lassen muss zweimal grün sein. Siehe
[`CONTRIBUTING.de.md`](CONTRIBUTING.de.md).

## Sicherheit

Schwachstellen bitte vertraulich melden — siehe [`SECURITY.de.md`](SECURITY.de.md).

## Lizenz

[MIT](../LICENSE)

## Bildnachweis

Icon: <a href="https://www.flaticon.com/authors/magnific" target="_blank" rel="noopener">Origami PNG Image by Magnific - flaticon.com</a>
