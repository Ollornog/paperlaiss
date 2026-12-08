#!/usr/bin/env python3
"""Reine Logik des Panels — ohne FastAPI, ohne Netz, ohne Dateisystem.

Warum getrennt: `app.py` laesst sich nur mit installiertem FastAPI importieren, die Testsuite
des Projekts ist aber stdlib-only. Alles, was eine Entscheidung trifft und ohne Netz auskommt,
steht deshalb hier und wird von `app.py` importiert. So ist es testbar, statt ungeprueft zu
bleiben — dieselbe Lehre wie bei `build_cfs` im Klassifizierer.
"""
import json
import os
import re

# Die ID steckt je nach Webhook-Einstellung im Pfad (`{{doc_url}}`) oder als Feld.
DOC_ID_IM_TEXT = re.compile(r"/documents/(\d+)|\"doc_id\"\s*:\s*\"?(\d+)|\bdoc(?:ument)?[_-]?id\b\D{0,4}(\d+)")


def doc_id_aus_webhook(rohtext):
    """Dokument-ID aus einem Paperless-Webhook fischen — egal in welcher Form sie ankommt.

    Mit `as_json=true` UND gesetztem `body` sendet Paperless den gerenderten String als
    JSON-WERT: Content-Type application/json, Rumpf `"{\\"doc_id\\": \\"919\\"}"` — also JSON,
    das JSON enthaelt, zweimal zu parsen. Mit `use_params=true` kommt ein sauberes Objekt.
    Statt eine Form vorzuschreiben, lesen wir beide und fallen auf eine Textsuche zurueck.

    Gibt die ID als int zurueck oder None.
    """
    kandidat = rohtext
    for _ in range(2):                       # hoechstens zweimal auspacken
        try:
            g = json.loads(kandidat)
        except (ValueError, TypeError):
            break
        if isinstance(g, str):
            kandidat = g
            continue
        if isinstance(g, dict):
            for schluessel in ("doc_id", "document_id", "id"):
                wert = str(g.get(schluessel, "")).strip()
                if wert.isdigit():
                    return int(wert)
            kandidat = json.dumps(g)
        break
    m = DOC_ID_IM_TEXT.search(str(kandidat))
    if m:
        return int(next(g for g in m.groups() if g))
    return None


def feld_typ(wert):
    """Welches Eingabeelement passt zu diesem Konfigurationswert?

    Die Konfiguration ist gewachsen und gemischt: Wahrheitswerte, Zahlen, kurze Zeichenketten,
    lange Texte (der System-Prompt), Listen und ein Wörterbuch. Statt jedes Feld einzeln zu
    pflegen — was bei jedem neuen Schlüssel vergessen würde — wird der Typ aus dem aktuellen
    Wert abgeleitet.
    """
    if isinstance(wert, bool):
        return "bool"
    if isinstance(wert, (int, float)):
        return "zahl"
    if isinstance(wert, (list, dict)):
        return "json"
    if isinstance(wert, str) and (len(wert) > 120 or "\n" in wert):
        return "text"
    return "zeile"


def config_uebernehmen(alt, eingaben):
    """Formulareingaben (alles Text) zurück in die Typen der Konfiguration bringen.

    Ein Formular liefert Zeichenketten. Würde man die ungeprüft speichern, stünde nach dem
    ersten Speichern `"true"` statt `true` und `"300"` statt `300` in der Datei — der
    Klassifizierer liest dann eine Zeichenkette, wo er eine Zahl erwartet, und das fällt erst
    im Betrieb auf.

    Der TYP DES BISHERIGEN WERTES gibt die Richtung vor. Was sich nicht umwandeln lässt, wird
    ÜBERGANGEN statt geraten — ein Tippfehler im Formular darf keinen Schlüssel zerstören.
    Rückgabe: (neue_config, liste_der_uebergangenen_felder).
    """
    neu = dict(alt)
    uebergangen = []
    for schluessel, eingabe in (eingaben or {}).items():
        if schluessel not in alt:
            uebergangen.append(f"{schluessel} (unbekannt)")
            continue
        art = feld_typ(alt[schluessel])
        try:
            if art == "bool":
                neu[schluessel] = eingabe if isinstance(eingabe, bool) else \
                    str(eingabe).strip().lower() in ("true", "1", "ja", "an", "on")
            elif art == "zahl":
                roh = str(eingabe).strip().replace(",", ".")
                neu[schluessel] = float(roh) if isinstance(alt[schluessel], float) else int(float(roh))
            elif art == "json":
                wert = json.loads(eingabe) if isinstance(eingabe, str) else eingabe
                if not isinstance(wert, type(alt[schluessel])):
                    uebergangen.append(f"{schluessel} (erwartet {type(alt[schluessel]).__name__})")
                    continue
                neu[schluessel] = wert
            else:
                neu[schluessel] = str(eingabe)
        except (ValueError, TypeError) as e:
            uebergangen.append(f"{schluessel} ({e.__class__.__name__})")
    return neu, uebergangen


# Was eine Logzeile bedeutet — die Reihenfolge entscheidet, weil "OCR-rescue-fail" auch
# "OCR-rescue" enthaelt und "repair-fehlgeschlagen" auch "repariert".
LOG_ARTEN = (
    ("OCR-rescue-fail", "fehler"),
    ("repair-fehlgeschlagen", "fehler"),
    ("patch-fail", "fehler"),
    ("KI-OCR-fail", "fehler"),
    ("pass0-fail", "fehler"),
    ("nachbearbeitung-fail", "fehler"),
    ("trace-fail", "fehler"),
    ("OCR-nachgeholt-fail", "fehler"),
    ("OCR-neu-fail", "fehler"),
    ("FEHLER", "fehler"),
    ("OCR-rescue", "ocr"),
    ("OCR-nachgeholt", "ocr"),
    ("OCR-neu", "ocr"),
    ("repariert", "repariert"),
    ("VORSCHLAG", "vorschlag"),
    ("skip", "uebersprungen"),
    ("OK", "klassifiziert"),
)


def log_art(zeile):
    """Welche Art von Ereignis beschreibt diese Logzeile?

    Entscheidend ist das ERSTE Wort — es nennt das Ereignis. Bis 2026-09-27 wurde nur nach
    Teiltexten gesucht, und die Erfolgszeile eines Laufs mit OCR („OK 913 | … | OCR-rescue(340)")
    traf zuerst auf „OCR-rescue": jeder Lauf mit OCR fehlte bei „klassifiziert" und zählte doppelt
    als OCR. Die Teiltextsuche bleibt als Rückfall für Zeilen ohne bekanntes erstes Wort.
    """
    erstes = (zeile or "").split(maxsplit=1)[0] if (zeile or "").strip() else ""
    if erstes == "OK":
        return "klassifiziert"
    if erstes == "VORSCHLAG":
        return "vorschlag"
    if erstes == "skip":
        return "uebersprungen"
    if erstes == "repariert":
        return "repariert"
    if erstes == "PRÜFEN":          # Daten des Dokuments passen nicht zum Korrespondenten (seit 2026-09-27)
        return "pruefen"
    if erstes.startswith("FEHLER") or erstes.endswith("-fail") or erstes.endswith("fehlgeschlagen"):
        return "fehler"
    if erstes.startswith("OCR-"):
        return "ocr"
    if erstes == "DRY":
        return None
    for muster, art in LOG_ARTEN:
        if muster in zeile:
            return art
    return None


def verlauf(zeilen, tage=30, heute=None):
    """Taegliche Zaehlung je Ereignisart, aelteste zuerst.

    Erwartet Logzeilen der Form "JJJJ-MM-TT HH:MM:SS <text>". Zeilen ohne Datum werden
    uebergangen; ein unlesbares Log soll keine Auswertung sprengen.

    Das Fenster sind immer `tage` Tage bis `heute` (Datum als Text, JJJJ-MM-TT; ohne Angabe der
    spaeteste Tag im Log — so bleibt die Funktion ohne Uhr testbar). Tage vor der ersten Logzeile
    tragen `vor_beginn`: dort gab es noch keine Aufzeichnung, das ist etwas anderes als „nichts
    lief“. Bis 2026-09-27 begann der Verlauf erst mit der ersten Logzeile — bei einer frischen
    Installation war er ein einziger Balken über die ganze Breite (PO).
    """
    proTag = {}
    for zeile in zeilen or []:
        if len(zeile) < 19 or zeile[4] != "-" or zeile[7] != "-":
            continue
        tag = zeile[:10]
        art = log_art(zeile[20:])
        if not art:
            continue
        proTag.setdefault(tag, {}).setdefault(art, 0)
        proTag[tag][art] += 1
    if not proTag and not heute:
        return []
    letzter = heute or max(proTag)
    # Luecken auffuellen: ein Verlauf ohne leere Tage ist eine Liste, keine Kurve. Gerade die
    # Luecke ist oft die Aussage — "seit drei Wochen laeuft nichts" sieht man nur, wenn die
    # leeren Tage da sind.
    import datetime as _dt
    ende = _dt.date.fromisoformat(letzter)
    start = ende - _dt.timedelta(days=tage - 1)
    beginn = min(proTag) if proTag else None
    out, tag = [], start
    while tag <= ende:
        schluessel = tag.isoformat()
        if beginn is None or schluessel < beginn:
            out.append({"tag": schluessel, "vor_beginn": True})
        else:
            out.append({"tag": schluessel, **proTag.get(schluessel, {})})
        tag += _dt.timedelta(days=1)
    return out


def auffaelligkeiten(zeilen, geloest_nach=None):
    """Fehlerzeilen, und ob sie inzwischen geloest sind.

    „Geloest" heisst: fuer dasselbe Dokument gibt es SPAETER einen erfolgreichen Lauf. Ohne
    diese Unterscheidung steht ein Fehler vom Juli ewig in der Liste, obwohl er am selben Tag
    behoben wurde — und eine Liste, in der alles steht, liest irgendwann niemand mehr.
    """
    import re
    doc_re = re.compile(r"(?:\bOK|\bVORSCHLAG|\bskip|\bFEHLER|\bOCR-rescue|\bOCR-rescue-fail|\bpatch-fail|"
                        r"\brepariert|\brepair-fehlgeschlagen|\bKI-OCR-fail|PRÜFEN)\s+(\d+)")
    erfolg_zuletzt = {}
    for zeile in zeilen or []:
        if len(zeile) < 19:
            continue
        art = log_art(zeile[20:])
        m = doc_re.search(zeile[20:])
        if art in ("klassifiziert", "vorschlag") and m:
            erfolg_zuletzt[m.group(1)] = zeile[:19]
    out = []
    for zeile in zeilen or []:
        art = log_art(zeile[20:]) if len(zeile) >= 19 else None
        if art not in ("fehler", "pruefen"):
            continue
        m = doc_re.search(zeile[20:])
        doc = m.group(1) if m else None
        ts = zeile[:19]
        out.append({"ts": ts, "doc": doc, "art": art, "text": zeile[20:].strip()[:200],
                    "geloest": bool(doc and erfolg_zuletzt.get(doc, "") > ts)})
    out.sort(key=lambda e: e["ts"], reverse=True)
    return out


def trace_pfad(trace_dir, doc_id):
    """Path of a document's trace file, or None. Only a decimal document ID counts, and the resolved path must stay inside
    `trace_dir` (CodeQL py/path-injection: the ID comes from the URL)."""
    doc_id = str(doc_id)
    if not doc_id.isascii() or not doc_id.isdigit():
        return None
    basis = os.path.realpath(trace_dir)
    pfad = os.path.realpath(os.path.join(basis, f"{int(doc_id)}.json"))
    if not pfad.startswith(basis + os.sep):
        return None
    return pfad


def panel_pfad(env) -> str:
    """Der Pfad, unter dem das Panel im Browser erreichbar ist (`PANEL_PFAD`, etwa `/paperlaiss`
    hinter derselben Domain wie Paperless). Leer = an der Wurzel. Nur einfache Pfadteile — der Wert
    landet in HTML und JavaScript; alles andere zählt als leer, und die Anmeldeprüfung meldet dann,
    dass er nicht zu PANEL_BASE_URL passt."""
    p = (env.get("PANEL_PFAD") or "").strip().rstrip("/")
    return p if re.fullmatch(r"(/[A-Za-z0-9._-]+)*", p) else ""


def auth_einstellungen(env):
    """Wie sich das Panel anmeldet — aus der Umgebung gelesen, ohne etwas zu importieren.

    Drei Modi ueber PANEL_AUTH:
      ""          (Vorgabe) Bearer-Token PANEL_TOKEN bzw. Cookie panel_token
      "none"      keine eigene Anmeldung, weil eine davorhaengt
      "tinysesam" Anmeldeseite von TinySesam: PocketID/OIDC und, nur wenn ausdruecklich
                  eingeschaltet, Benutzername + Passwort (zum Debuggen im Testbett)

    Rueckgabe: {"modus", "tinysesam": Keyword-Argumente fuer TinySesamConfig oder None,
    "admin": (name, passwort) oder None, "fehler": [..]}. Fehler heisst: das Panel darf so
    nicht starten — eine Anmeldung, die still in einen offenen oder unbenutzbaren Zustand
    faellt, ist schlimmer als ein Container, der mit einer klaren Meldung aussteigt.
    """
    from urllib.parse import urlsplit
    modus = (env.get("PANEL_AUTH") or "").strip().lower()
    out = {"modus": modus, "tinysesam": None, "admin": None, "fehler": []}
    if modus in ("", "none"):
        return out
    if modus != "tinysesam":
        out["fehler"].append(f"PANEL_AUTH={modus!r} unbekannt — erlaubt: leer, none, tinysesam")
        return out

    base = (env.get("PANEL_BASE_URL") or "").strip().rstrip("/")
    teile = urlsplit(base)
    if teile.scheme not in ("http", "https") or not teile.hostname:
        out["fehler"].append("PANEL_BASE_URL fehlt oder ist keine http(s)-Adresse — TinySesam "
                             "braucht sie für Weiterleitungen und den OIDC-Rückruf")
        return out
    if teile.path.rstrip("/") != panel_pfad(env):
        out["fehler"].append(f"PANEL_BASE_URL endet auf {teile.path or '/'!r}, PANEL_PFAD ist "
                             f"{panel_pfad(env) or '/'!r} — beide müssen denselben Pfad nennen, sonst "
                             "führen Anmeldung und Rückruf ins Leere")
        return out
    https = teile.scheme == "https"
    passwort = (env.get("PANEL_PASSWORD_LOGIN") or "").strip().lower() in ("1", "true", "ja", "yes")
    issuer = (env.get("PANEL_OIDC_ISSUER") or "").strip()
    client_id = (env.get("PANEL_OIDC_CLIENT_ID") or "").strip()
    secret = (env.get("PANEL_OIDC_CLIENT_SECRET") or "").strip()
    oidc_teile = [bool(issuer), bool(client_id), bool(secret)]
    oidc = all(oidc_teile)
    if any(oidc_teile) and not oidc:
        out["fehler"].append("PocketID/OIDC halb konfiguriert — PANEL_OIDC_ISSUER, "
                             "PANEL_OIDC_CLIENT_ID und PANEL_OIDC_CLIENT_SECRET gehören zusammen")
    if not oidc and not passwort:
        out["fehler"].append("PANEL_AUTH=tinysesam ohne Anmeldeweg — OIDC konfigurieren oder "
                             "PANEL_PASSWORD_LOGIN=1 setzen")
    cfg = {
        "db_path": (env.get("PANEL_AUTH_DB") or "/auth/tinysesam.db").strip(),
        "lang": "de",
        "rp_name": "paperlaiss",        # Titel der Anmeldeseite (sonst „TinySesam")
        # Projektbild gross ueber den eingebauten Seiten (Anmeldung, Konto); /logo.png liefert
        # das Panel ohne Anmeldung aus. Zentriert per brand_css statt style-Attribut — die CSP
        # von TinySesam laesst Inline-Styles nicht zu.
        "brand_icon": panel_pfad(env) + "/logo.png",
        "brand_header": ('<div class="pl-logo"><img src="' + panel_pfad(env)
                         + '/logo.png" alt="paperlaiss" width="160" height="160"></div>'),
        # Logo und Karte als EIN Block mittig: TinySesam gibt .tsmain sonst die ganze Resthoehe
        # (flex:1) und zentriert die Karte darin — das Logo bliebe oben kleben.
        "brand_css": ("body{justify-content:center}.tsmain{flex:0 0 auto}"
                      ".pl-logo{text-align:center;margin:0 0 -12px}"
                      ".pl-credit{text-align:center;font-size:11px;opacity:.6;margin:18px 0}"
                      ".pl-credit a{color:inherit}"),
        # Bildnachweis dort, wo das Bild oeffentlich zu sehen ist (Lizenz des Icons).
        "brand_footer": ('<p class="pl-credit">Icon: <a href="https://www.flaticon.com/authors/magnific" '
                         'rel="noopener">Origami by Magnific – flaticon.com</a></p>'),
        "base_url": base,
        "origin": f"{teile.scheme}://{teile.netloc}",
        "rp_id": teile.hostname,
        # Ueber http gibt es kein Secure-Cookie; TinySesam erlaubt das nur, wenn man es sagt.
        "cookie_secure": https,
        "https_mode": "warn" if https else "off",
        "password_enabled": passwort,
        "oidc_enabled": oidc,
        # Keine Selbstregistrierung: wer hier hinein darf, legt der Admin an bzw. die PocketID fest.
        "allow_signup": False,
        # Kein Einmal-Token für den TinySesam-Admin: das Panel braucht keinen (Zugang über die
        # PocketID-Gruppe bzw. PANEL_ADMIN_USER), und TinySesam schrieb ihn bei jedem Start ohne
        # Admin ins Container-Log (2026-09-27, PO: „einfach entfernen").
        "admin_claim_ttl_min": 0,
        # Eigene Cookie-Namen (TinySesam 0.24.12): Vor dem Panel steht ein TinySesam-Gate, dessen Proxy jedes
        # tinysesam_*-Cookie vor der App entfernt — auch das OIDC-Flow-Cookie des Panels. Der Rückweg von PocketID
        # scheiterte dann („ohne passendes Flow-Cookie“), man landete wieder auf der Anmeldeseite (2026-10-10).
        "cookie_prefix": "paperlaiss_",
    }
    if oidc:
        cfg.update({"oidc_issuer": issuer, "oidc_client_id": client_id,
                    "oidc_client_secret": secret,
                    "oidc_name": (env.get("PANEL_OIDC_NAME") or "PocketID").strip()})
        # Leer = jeder, den die PocketID durchlaesst (Freigabe dort ueber die Gruppen am Client).
        gruppen = [g.strip() for g in (env.get("PANEL_OIDC_GROUPS") or "").split(",") if g.strip()]
        if gruppen:
            cfg["oidc_allowed_groups"] = gruppen
            # Ohne den Scope `groups` schickt PocketID keine Gruppen mit — dann käme bei gesetzter
            # Gruppensperre niemand hinein, auch der Admin nicht.
            cfg["oidc_scopes"] = "openid profile email groups"
    # Hinter einem Reverse-Proxy im Container ist der direkte Peer nie 127.0.0.1 (TinySesams Vorgabe).
    # Ohne diese Liste wertet TinySesam X-Forwarded-For nicht aus, und alle Nutzer erscheinen unter
    # der Proxy-IP — Rate-Limit, IP-Sperre und Audit-Log gelten dann für alle gemeinsam (2026-09-27,
    # Warnung von TinySesam im Produktivlog). Einzutragen sind ALLE Proxys der Kette: TinySesam nimmt die
    # rechteste Adresse, die nicht in der Liste steht.
    proxies = [p.strip() for p in (env.get("PANEL_TRUSTED_PROXIES") or "").split(",") if p.strip()]
    if proxies:
        import ipaddress
        schlecht = []
        for p in proxies:
            try:
                ipaddress.ip_network(p, strict=False)
            except ValueError:
                schlecht.append(p)
        if schlecht:
            out["fehler"].append(f"PANEL_TRUSTED_PROXIES enthält Einträge, die kein IP-Netz sind: {schlecht} "
                                 "— erwartet z. B. 172.16.0.0/12,192.0.2.1/32")
        cfg["trusted_proxies"] = proxies
    out["tinysesam"] = cfg
    name = (env.get("PANEL_ADMIN_USER") or "").strip()
    pw = env.get("PANEL_ADMIN_PASSWORD") or ""
    if name and pw:
        if not passwort:
            out["fehler"].append("PANEL_ADMIN_USER/PANEL_ADMIN_PASSWORD gesetzt, aber "
                                 "PANEL_PASSWORD_LOGIN aus — das Konto könnte sich nie anmelden")
        out["admin"] = (name, pw)
    return out


# Felder der Config, die Geheimnisse tragen koennen: werden nie ausgeliefert und nie ueber die API geschrieben
# und stehen nie auf der Info-Seite. Sie gehoeren in die Umgebung (MISTRAL_KEY), nicht in eine Datei, die eine
# offene Weboberflaeche lesen kann.
GEHEIM_FELDER = ("api_key_text", "api_key_ocr")
KENNZAHL_ARTEN = ("klassifiziert", "ocr", "repariert", "fehler", "pruefen", "uebersprungen")
_DOC = None


def eintrag_lesen(zeile):
    """Eine Protokollzeile als Eintrag für die Aktivitätsliste — oder None ohne Zeitstempel.

    Die Rohzeile ist für den Klassifizierer geschrieben („OK 913 | exakt='X' id=13 | typ=21 | …").
    Für die Liste werden die Teile herausgelöst, die man beim Überfliegen braucht; die Rohzeile
    bleibt als `text` erhalten, damit nichts verloren geht.
    """
    import re
    global _DOC
    if _DOC is None:
        _DOC = re.compile(r"^\S+(?:\s+\S+)?\s+(\d+)\b")
    if len(zeile) < 20 or zeile[4] != "-" or zeile[7] != "-" or zeile[13] != ":":
        return None
    rest = zeile[20:].strip()
    # Trockenläufe (DRY) haben nichts geschrieben — eigene Art, damit man sie nicht für Fehler
    # oder echte Läufe hält. Alles Übrige ohne bekanntes erstes Wort ist ein Hinweis.
    art = "trockenlauf" if rest.startswith("DRY") else (log_art(rest) or "hinweis")
    m = re.match(r"^(?:DRY\s+)?\S+\s+(\d+)\b", rest)
    doc = int(m.group(1)) if m else None
    korr = re.search(r"(exakt|alias|gewählt|NEU|zuweisung|kandidat\w*)='([^']*)'", rest)
    typ = re.search(r"\btyp=(\d+|[^|\s][^|]*?)\s*(?:\||$)", rest)
    ocr = re.search(r"(OCR-[a-z]+\((\d+)\))", rest)
    return {"ts": zeile[:19], "tag": zeile[:10], "art": art, "doc": doc,
            "korrespondent": korr.group(2) if korr else None,
            "korrespondent_neu": bool(korr and korr.group(1) == "NEU"),
            "typ": typ.group(1).strip() if typ else None,
            "ocr": ocr.group(1) if ocr else None,
            "text": rest[:400]}


def aktivitaet(zeilen, art=None, tag=None, doc=None, seite=1, je=100):
    """Die Aktivitätsliste, neueste zuerst, gefiltert und in Seiten zu `je` Einträgen.

    Filter lassen sich kombinieren (Art UND Tag UND Dokument). `seite` wird in den gültigen
    Bereich gezogen, damit ein veralteter Link auf „Seite 9" nach einem Filter nicht ins Leere
    zeigt. `kennzahlen` zählt über ALLE Zeilen, nicht über die gefilterten — die Kästen oben
    sind die Einstiege in die Filter und dürfen nicht mitschrumpfen.
    """
    alle = [e for e in (eintrag_lesen(z) for z in (zeilen or [])) if e]
    kennzahlen = {a: 0 for a in KENNZAHL_ARTEN}
    for e in alle:
        if e["art"] in kennzahlen:
            kennzahlen[e["art"]] += 1
    treffer = [e for e in reversed(alle)
               if (not art or e["art"] == art) and (not tag or e["tag"] == tag)
               and (doc is None or e["doc"] == doc)]
    je = max(1, int(je))
    seiten = max(1, -(-len(treffer) // je))
    seite = min(max(1, int(seite)), seiten)
    return {"eintraege": treffer[(seite - 1) * je: seite * je], "gesamt": len(treffer),
            "seite": seite, "seiten": seiten, "je": je, "kennzahlen": kennzahlen,
            "filter": {"art": art, "tag": tag, "doc": doc}}


def knopf_rechte(antwort, gewuenscht):
    """Welche der gewünschten Dokumente darf der angemeldete Paperless-Nutzer ändern?

    `antwort` ist die JSON-Antwort von `GET /api/documents/?id__in=…&fields=id,user_can_change`,
    abgefragt MIT der Sitzung des Nutzers. Ein Dokument, das dort fehlt, darf er nicht einmal
    sehen — es zählt als verweigert, nicht als erlaubt. Rückgabe: (erlaubt, verweigert), sortiert.
    """
    darf = {int(d["id"]) for d in (antwort or {}).get("results", []) if d.get("user_can_change")}
    gewuenscht = sorted({int(x) for x in gewuenscht})
    return [d for d in gewuenscht if d in darf], [d for d in gewuenscht if d not in darf]


def paperless_fehler(code, grund=""):
    """HTTP status and message for the browser when a request to Paperless with the user's session failed.

    `code` is Paperless' HTTP status, None when Paperless did not answer at all; `grund` its reason or the
    connection error. Only 401 and 403 mean the session: Paperless answers an unknown session with 403. Until
    0.19 every other error also said "Paperless kennt diese Sitzung nicht — in Paperless anmelden" — a 400 of a
    Paperless that rejected the panel's host name (DisallowedHost) sent the user to sign in again, which could
    not help."""
    grund = " ".join(str(grund or "").split())[:200]
    if code in (401, 403):
        return 401, "Paperless kennt diese Sitzung nicht — in Paperless anmelden"
    if code is None:
        return 502, "Paperless nicht erreichbar" + (f" ({grund})" if grund else "")
    return 502, f"Paperless lehnt die Anfrage ab: HTTP {code}" + (f" ({grund})" if grund else "")


# Die Felder des Adressbuchs (correspondents.json), die der Korrespondenten-Dialog in Paperless
# zeigt — Name, Beschriftung, mehrzeilig. Mehrere Werte (Domains, Aliase) stehen kommagetrennt,
# so liest sie classify.py (calias, Domain-Abgleich).
# (Feld, Titel, Art) — Art: "text" eine Zeile, "lang" mehrzeilig, "liste" mehrere Werte mit „+“ im Dialog.
# Listenfelder werden seit 2026-09-27 als Liste gespeichert; ältere Einträge (Einzelwert oder
# Kommaliste) liest korr_anzeige() weiter.
KORR_FELDER = (
    ("kontext", "Kontext für die KI", "lang"),
    ("aliase", "Andere Schreibweisen", "liste"),
    ("email", "E-Mail", "liste"),
    ("domains", "Mail-Domains", "liste"),
    ("kundennummer", "Unsere Kundennummer dort", "liste"),
    ("ustid", "USt-ID", "liste"),
    ("iban", "IBAN", "liste"),
    ("telefon", "Telefon", "liste"),
    ("adresse", "Adresse", "lang"),
)
_LISTE = {f for f, _, art in KORR_FELDER if art == "liste"}


def vorschlag_aus_ausgabe(ausgabe):
    """The proposals classify.py printed in the master-data mode (CLASSIFY_STAMMDATEN, T-15): its last JSON line,
    reduced to fields of the dialog. Anything else is an error the dialog shows."""
    for zeile in reversed(str(ausgabe or "").strip().splitlines()):
        try:
            d = json.loads(zeile)
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        if d.get("fehler"):
            return {"fehler": str(d["fehler"])[:300]}
        felder = {f for f, _, _ in KORR_FELDER}
        vorschlag = {f: [x for x in liste if isinstance(x, dict) and str(x.get("wert") or "").strip()]
                     for f, liste in (d.get("vorschlag") or {}).items() if f in felder and isinstance(liste, list)}
        return {"korrespondent": d.get("korrespondent"), "dokumente": int(d.get("dokumente") or 0),
                "vorschlag": {f: v for f, v in vorschlag.items() if v}, "verworfen": d.get("verworfen") or {}}
    return {"fehler": "keine Antwort vom Klassifizierer"}


def sperre_oeffnen(pfad):
    """Die Sperrdatei für flock öffnen — nur lesend (flock braucht kein Schreibrecht), angelegt mit 0666.

    Panel und Klassifizierer (uid 1000) sperren dieselbe Datei (das Panel lief bis 2026-10-11 als root,
    ältere Installationen können also noch so laufen). Bis 2026-09-27 öffneten beide
    mit "a": legte das Panel die Datei zuerst an (root, 0644), scheiterte danach jede Stammdaten-
    Erfassung des Klassifizierers mit PermissionError — still, nur als Zeile im Log."""
    return os.fdopen(os.open(pfad, os.O_RDONLY | os.O_CREAT, 0o666), "rb")


def norm_telefon(v):
    """Telefonnummer bereinigt, ohne Annahme über das Land: international bleibt international, national
    bleibt national (PO 2026-09-27: Deutschland und Österreich kommen beide vor — „0“ → „+49“ wäre falsch).

    „+49 (0) 30 123 45“ und „0049 30 12345“ → „+493012345“; „030 12345“ → „03012345“. Buchstaben,
    Leerzeichen, / - . ( ) fallen weg; eine nach der Landesvorwahl stehen gebliebene 0 („+43 0662 …“)
    bei AT/DE/CH ebenso. Unter 6 Ziffern: „“ (keine Nummer). Gleiche Regel wie classify.norm_telefon."""
    s = re.sub(r"\(\s*0\s*\)", "", str(v or ""))
    erstes = re.search(r"[+\d]", s)                  # „Tel. +43 …“: das + vor der ersten Ziffer zählt
    plus = bool(erstes and erstes.group() == "+")
    s = re.sub(r"\D", "", s)
    if plus:
        s = "+" + s
    elif s.startswith("00"):
        s = "+" + s[2:]
    s = re.sub(r"^\+(43|49|41)0(?=\d)", r"+\1", s)
    return s if len(re.sub(r"\D", "", s)) >= 6 else ""


def _liste_von(v):
    teile = v if isinstance(v, (list, tuple)) else re.split(r"[,;\n]", str(v or ""))
    return [str(t).strip() for t in teile if str(t).strip()]


def _einheitlich(feld, w):
    """Ein Wert eines Listenfelds in der Form, in der er gespeichert und gesucht wird."""
    if feld == "telefon":
        return norm_telefon(w) or w
    if feld == "email":
        return w.lower()
    if feld == "domains":
        return re.sub(r"^(www\.|@)", "", w.lower())
    if feld == "ustid":
        return re.sub(r"[\s.\-/]", "", w).upper()
    if feld == "iban":
        i = re.sub(r"\s", "", w).upper()
        return " ".join(i[k:k + 4] for k in range(0, len(i), 4))
    return w


def korr_anzeige(eintrag):
    """Ein Eintrag für den Dialog: Listenfelder als Liste, auch aus alten Einzelwerten/Kommalisten."""
    e = dict(eintrag or {})
    if not e.get("ustid") and e.get("uid"):
        e["ustid"] = e["uid"]
    for f in _LISTE:
        if f in e:
            e[f] = _liste_von(e[f])
    return e


def korr_eintrag(alt, eingabe):
    """Einen Adressbuch-Eintrag aus der Formulareingabe bilden.

    Nur bekannte Felder; Text getrimmt; Listenfelder als Liste, je Wert vereinheitlicht (Telefon ohne
    Leerzeichen, IBAN in Vierergruppen …), doppelte fallen weg; leere Felder fallen weg. Was der
    Dialog nicht kennt (`quelle`, `extern_id` aus einem Import), bleibt erhalten — sonst löschte
    jedes Speichern im Dialog die Herkunft eines importierten Eintrags.
    """
    alt = alt or {}
    alt_anz = korr_anzeige(alt)
    neu = {k: v for k, v in alt.items() if k not in {f for f, _, _ in KORR_FELDER} and k != "uid"}
    erfasst = dict(alt.get("erfasst") or {})
    for feld, _, art in KORR_FELDER:
        roh = (eingabe or {}).get(feld)
        if art == "liste":
            wert = list(dict.fromkeys(_einheitlich(feld, w[:400]) for w in _liste_von(roh)))
            vorher = list(dict.fromkeys(_einheitlich(feld, w) for w in alt_anz.get(feld, [])))
        else:
            wert = str(roh or "").strip()[:4000]
            vorher = str(alt.get(feld) or "").strip()
        if wert:
            neu[feld] = wert
        # Herkunft je Wert (Listenfeld, seit 2026-09-27): bleibt für die Werte, die noch da sind.
        if art == "liste" and isinstance(erfasst.get(feld), dict):
            rest = {w: q for w, q in erfasst[feld].items() if _einheitlich(feld, str(w)) in wert}
            if rest:
                erfasst[feld] = rest
            else:
                erfasst.pop(feld, None)
        # Von Hand geändert oder geleert: der Wert stammt nicht mehr von der KI.
        elif wert != vorher:
            erfasst.pop(feld, None)
    if erfasst:
        neu["erfasst"] = erfasst
    else:
        neu.pop("erfasst", None)
    return neu


# ---- KI-Knopf: Sperre gegen Doppelstart und Fortschritt fürs Paperless-Fenster ----
# Die Schritte meldet classify.py über set_stage() in scripts/running/<id>.json. Der Prozentwert ist
# eine Schätzung nach der Reihenfolge der Schritte, keine gemessene Restzeit.
KNOPF_SCHRITTE = (
    ("OCR-Rescue", "Text per OCR lesen", 15), ("Kandidaten", "Korrespondenten suchen", 30),
    ("Pass 1", "KI analysiert das Dokument", 50), ("OCR-Nachlauf", "OCR nachholen, erneut analysieren", 60),
    ("Korrespondent", "Korrespondent zuordnen", 75), ("Tags & Schreiben", "In Paperless schreiben", 90),
    ("Feld-Korrektur", "Felder korrigieren", 93),
)
_KNOPF_AKTIV = ("wartet", "laeuft")


def knopf_annehmen(jobs, ids):
    """(starten, laeuft_schon): ein Dokument, das schon wartet oder läuft, wird nicht noch einmal
    angenommen — ein zweiter Klick, ein zweiter Tab oder ein Kollege startet sonst einen zweiten Lauf
    auf dasselbe Dokument, und der spätere überschreibt den früheren."""
    starten, schon = [], []
    for d in ids:
        (schon if (jobs.get(d) or {}).get("status") in _KNOPF_AKTIV else starten).append(d)
    return starten, schon


def knopf_fortschritt(status, stufe=None):
    """{"status", "schritt", "prozent"} für die Anzeige in Paperless."""
    if status == "wartet":
        return {"status": status, "schritt": "wartet auf einen freien Platz", "prozent": 3}
    if status == "laeuft":
        for name, text, prozent in KNOPF_SCHRITTE:
            if stufe and str(stufe).startswith(name):
                return {"status": status, "schritt": text, "prozent": prozent}
        return {"status": status, "schritt": "startet", "prozent": 8}
    if status == "fertig":
        return {"status": status, "schritt": "fertig", "prozent": 100}
    return {"status": status, "schritt": status, "prozent": 100 if status == "fehler" else 0}
