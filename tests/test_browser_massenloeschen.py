#!/usr/bin/env python3
"""Browser test: bulk delete in the document list for non-owners who may change the documents (T-40).

Paperless 3.5 disables the bulk editor's delete button as soon as a selected document of the page is not the user's
(`!userOwnsAll`), and its click sends `POST /api/documents/delete/`, which the backend refuses unless the user owns
every document. A single `DELETE /api/documents/<id>/` checks the object permission instead. The page here has the
structure of Paperless' document list (checkboxes `docCheck<id>`, selection badge, `pngx-bulk-editor` with the
delete button `btn btn-sm btn-outline-danger`) and a stand-in for Paperless: the binding `[disabled]="!userOwnsAll"`
(written only when its value changes, as Angular does), the click handler (confirmation dialog
`pngx-confirm-dialog`, then `POST /api/documents/delete/` with the whole selection, or straight away when the user
switched confirmations off) and the API (`fetch`). The real button script runs in it. The page is served over
HTTP (cookies for the CSRF token, `location.reload()`), headless Chrome with virtual time.

Cases: owner and superuser (Paperless' own flow, the script asks and changes nothing), mixed selection with the
right (own documents through Paperless' bulk delete, foreign ones one DELETE each, with CSRF token; Paperless' bulk
request over foreign documents never goes out; list reloaded, the result shown after the reload), partial refusal
(403/404 listed per document, only what is gone counted), all refused (no reload), a document without the right
(button stays disabled), Angular setting `disabled` again and the selection changing, confirmations switched off,
cancel in the dialog, a list response not heard (rights asked once).

Without Chrome the test is RED (not skipped).
"""
import json
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from _kit.report import Report  # noqa: E402

r = Report("Browser test — bulk delete for non-owners with the right (T-40)")
CHROME = next((shutil.which(b) for b in ("google-chrome", "chrome", "chromium", "chromium-browser") if shutil.which(b)), None)
r.check("Chrome present (else this test is worthless)", bool(CHROME))
if not CHROME:
    sys.exit(r.done())

SKRIPT = (ROOT / "deploy/paperless-knoepfe/paperlaiss-knoepfe.js").read_text(encoding="utf-8").replace(
    "%%PAPERLAISS_URL%%", "/paperlaiss")

ICH = 2
# Synthetic documents: id → owner, user_can_change. 5/6 are the user's (6 without owner), 7–9 others' with the
# right, 10 another's without it.
DOKS = {5: (ICH, True), 6: (None, True), 7: (3, True), 8: (4, True), 9: (3, True), 10: (3, False)}

SEITE = """<!doctype html><html><head><meta charset="utf-8"><title>t</title><base href="/">
<meta name="cookie_prefix" content="pl_">
<script>
const FALL = %(fall)s;
const ICH = %(ich)d;
const DOKS = %(doks)s;
const S = sessionStorage;
const lies = (k, v) => JSON.parse(S.getItem(k) || JSON.stringify(v));
const schreib = (k, v) => S.setItem(k, JSON.stringify(v));
const PHASE = S.getItem("t-phase");
document.cookie = "pl_csrftoken=tok123; path=/";
const ruf = (x) => { const l = lies("t-rufe", []); l.push(x); schreib("t-rufe", l); };
// Stand-in for Paperless' API.
window.fetch = async (url, o) => {
  o = o || {};
  const u = new URL(String(url), document.baseURI);
  const pfad = u.pathname + u.search;
  const m = o.method || "GET";
  const kopf = o.headers || {};
  const weg = lies("t-weg", []);
  ruf({von: o.seite ? "seite" : "skript", methode: m, pfad, csrf: kopf["X-CSRFToken"] || "",
       body: o.body ? JSON.parse(o.body) : null});
  const antwort = (status, daten) => ({ok: status < 400, status, url: u.href, json: async () => daten,
    text: async () => JSON.stringify(daten), clone() { return this; }});
  const dok = (id) => ({id, owner: DOKS[id][0], user_can_change: DOKS[id][1]});
  const da = (id) => DOKS[id] && weg.indexOf(id) < 0;
  if (u.pathname === "/api/ui_settings/")
    return antwort(200, {user: {id: ICH, username: "u", is_superuser: FALL.superuser, groups: []},
                         settings: {bulk_edit: {confirmation_dialogs: FALL.bestaetigen}}});
  if (u.pathname === "/api/documents/" && m === "GET") {
    if (u.searchParams.has("id__in")) {
      const ids = u.searchParams.get("id__in").split(",").map(Number).filter(da);
      const felder = u.searchParams.get("fields");
      return antwort(200, {count: ids.length, next: null,
        results: ids.map((id) => felder === "id" ? {id} : dok(id))});
    }
    const ids = FALL.seite.filter(da);
    return antwort(200, {count: ids.length, next: null, results: ids.map(dok)});
  }
  if (u.pathname === "/api/documents/delete/" && m === "POST") {
    const ids = JSON.parse(o.body).documents || [];
    if (!FALL.superuser && !ids.every((id) => DOKS[id] && (DOKS[id][0] === null || DOKS[id][0] === ICH)))
      return antwort(403, {detail: "Insufficient permissions"});
    if (!FALL.auftrag_bleibt) schreib("t-weg", weg.concat(ids));   // the task runs in the background
    return antwort(200, {result: "OK", task_id: "t1"});
  }
  const einzel = u.pathname.match(/^\\/api\\/documents\\/(\\d+)\\/$/);
  if (einzel && m === "DELETE") {
    const id = Number(einzel[1]);
    if (!da(id) || FALL.verschwunden.indexOf(id) >= 0) return antwort(404, {detail: "No Document matches the given query."});
    if (FALL.verweigert.indexOf(id) >= 0 || !DOKS[id][1]) return antwort(403, {detail: "You do not have permission."});
    schreib("t-weg", weg.concat([id]));
    return antwort(204, {});
  }
  return antwort(404, {detail: "nicht da"});
};
</script>
</head><body>
<pngx-document-list>
<pngx-clearable-badge id="zaehler">Selected: 0</pngx-clearable-badge>
<div id="liste"></div>
</pngx-document-list>
<pngx-bulk-editor><div class="btn-group btn-group-sm">
<button type="button" class="btn btn-sm btn-outline-primary me-2" id="rechte">Permissions</button>
<button type="button" class="btn btn-sm btn-outline-danger" id="massen"><span>Delete</span></button>
</div></pngx-bulk-editor>
<pre id="ergebnis"></pre>
<script>%(skript)s</script>
<script>
// Stand-in for Paperless' document list and bulk editor.
const markiert = () => [...document.querySelectorAll('input[id^="docCheck"]')].filter((k) => k.checked)
  .map((k) => Number(k.id.replace("docCheck", "")));
let bindung = null;   // Angular writes [disabled] only when the value of !userOwnsAll changes
function binden() {
  const besitztAlle = FALL.superuser || markiert().every((id) => DOKS[id][0] === null || DOKS[id][0] === ICH);
  const wert = !besitztAlle;
  if (wert !== bindung) { bindung = wert; document.getElementById("massen").disabled = wert; }
  document.getElementById("zaehler").textContent = "Selected: " + markiert().length;
}
function setzen(id, an) { const k = document.getElementById("docCheck" + id); k.checked = an;
  k.dispatchEvent(new Event("change", {bubbles: true})); }
function loeschenAusfuehren(modal) {
  fetch("api/documents/delete/", {method: "POST", seite: true, headers: {"X-CSRFToken": "tok123"},
    body: JSON.stringify({documents: markiert(), from_webui: true})})
    .then((r) => { if (modal) modal.remove(); ruf({von: "seite", ergebnis: r.status}); });
}
function applyDelete() {
  if (!FALL.bestaetigen) { loeschenAusfuehren(null); return; }
  const w = document.createElement("ngb-modal-window");
  w.innerHTML = '<pngx-confirm-dialog><div class="modal-header"><button type="button" class="btn-close"></button></div>' +
    '<div class="modal-body"><p><b>Move ' + markiert().length + ' selected document(s) to the trash?</b></p></div>' +
    '<div class="modal-footer"><button type="button" class="btn btn-outline-secondary"><span>Cancel</span></button>' +
    '<button type="button" class="btn btn-danger"><span>Move to trash</span></button></div></pngx-confirm-dialog>';
  w.querySelector(".btn-outline-secondary").addEventListener("click", () => w.remove());
  w.querySelector(".btn-close").addEventListener("click", () => w.remove());
  w.querySelector(".btn-danger").addEventListener("click", () => loeschenAusfuehren(w));
  setTimeout(() => document.body.appendChild(w), 20);   // ngbModal opens asynchronously
}
document.getElementById("massen").addEventListener("click", applyDelete);
const liste = document.getElementById("liste");
FALL.seite.forEach((id) => { liste.insertAdjacentHTML("beforeend",
  '<div class="row"><input type="checkbox" id="docCheck' + id + '"></div>');
  document.getElementById("docCheck" + id).addEventListener("change", binden); });
FALL.markiert.forEach((id) => { document.getElementById("docCheck" + id).checked = true; });
binden();

(async () => {
  const warte = async (f, ms) => { for (let i = 0; i < (ms || 2000) / 50; i++) { const x = f(); if (x) return x; await new Promise(z => setTimeout(z, 50)); } return null; };
  const ruhe = (ms) => new Promise(z => setTimeout(z, ms || 600));
  const knopf = () => document.getElementById("massen");
  const ausgabe = (e) => { e.rufe = lies("t-rufe", []); e.weg = lies("t-weg", []);
    document.getElementById("ergebnis").textContent = JSON.stringify(e); };
  if (PHASE === "1") {
    // After the script's reload: Paperless starts again, the script shows its result.
    S.setItem("t-phase", "2");
    const e = lies("t-e", {});
    e.neu_geladen = true;
    await warte(() => document.getElementById("paperlaiss-knoepfe-meldung"), 2000); await ruhe(300);
    const m = document.getElementById("paperlaiss-knoepfe-meldung");
    e.meldung = m ? [m.className, m.textContent] : null;
    ausgabe(e);
    return;
  }
  S.setItem("t-phase", "1");
  // Paperless loads its settings and the list at start (the script hears both).
  await fetch("api/ui_settings/", {seite: true});
  if (!FALL.ohne_liste) await fetch("api/documents/?page=1&page_size=50&truncate_content=true", {seite: true});
  const e = {};
  await ruhe(800);
  e.frei = !knopf().disabled;
  e.markiert = knopf().classList.contains("paperlaiss-knoepfe-loeschen");
  e.titel = knopf().title;
  e.skript_fragen = lies("t-rufe", []).filter((x) => x.von === "skript").length;
  for (const schritt of FALL.schritte) {
    if (schritt[0] === "binden") { knopf().disabled = true; await ruhe(); }
    if (schritt[0] === "an") { setzen(schritt[1], true); await ruhe(); }
    if (schritt[0] === "aus") { setzen(schritt[1], false); await ruhe(); }
    e["nach_" + schritt.join("_")] = [!knopf().disabled, knopf().classList.contains("paperlaiss-knoepfe-loeschen")];
  }
  if (FALL.klick) {
    knopf().click();
    const d = await warte(() => document.querySelector("pngx-confirm-dialog"), 500);
    e.dialog = d ? d.querySelector(".modal-body").textContent : null;
    if (d) {
      d.querySelector(FALL.klick === "abbrechen" ? ".btn-outline-secondary" : ".btn-danger span").click();
      await ruhe(100);
      e.dialog_zu = !document.querySelector("pngx-confirm-dialog");
    }
  }
  schreib("t-e", e);
  await ruhe(3000);
  // Still here: no reload.
  const m = document.getElementById("paperlaiss-knoepfe-meldung");
  e.meldung = m ? [m.className, m.textContent] : null;
  e.neu_geladen = false;
  ausgabe(e);
})().catch(err => { document.getElementById("ergebnis").textContent = JSON.stringify({ausnahme: String(err)}); });
</script></body></html>"""


def lauf(seite, markiert, klick=None, bestaetigen=True, superuser=False, verweigert=(), verschwunden=(),
         schritte=(), ohne_liste=False, auftrag_bleibt=False):
    fall = {"seite": list(seite), "markiert": list(markiert), "klick": klick, "bestaetigen": bestaetigen,
            "superuser": superuser, "verweigert": list(verweigert), "verschwunden": list(verschwunden),
            "schritte": [list(s) for s in schritte], "ohne_liste": ohne_liste,
            "auftrag_bleibt": auftrag_bleibt}
    html = SEITE % {"fall": json.dumps(fall), "ich": ICH,
                    "doks": json.dumps({k: list(v) for k, v in DOKS.items()}),
                    "skript": SKRIPT.replace("</script", "<\\/script")}

    class Seite(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 — http.server API
            daten = html.encode("utf-8")
            self.send_response(200 if self.path.startswith("/documents/") else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(daten)))
            self.end_headers()
            self.wfile.write(daten)

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Seite)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run",
                                "--disable-extensions", f"--user-data-dir={tmp}/profil", "--virtual-time-budget=60000",
                                "--dump-dom", f"http://127.0.0.1:{server.server_address[1]}/documents/"],
                               capture_output=True, text=True, timeout=120)
    finally:
        server.shutdown()
    roh = p.stdout.split('<pre id="ergebnis">', 1)[-1].split("</pre>", 1)[0]
    try:
        return json.loads(roh.replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))
    except ValueError:
        return {"ausnahme": (roh or p.stderr)[-400:]}


def schreibend(e, von=None):
    return [[x["methode"], x["pfad"]] + ([x["body"]["documents"]] if x.get("body") else [])
            for x in e.get("rufe", []) if x.get("methode") in ("POST", "DELETE") and (von is None or x["von"] == von)]


def meldung(e):
    return (e.get("meldung") or ["", ""])


# Owner: everything selected is the user's (6 has no owner) — Paperless' own flow, the script stays out.
a = lauf([5, 6, 7], [5, 6], klick="bestaetigen")
r.check("owner: Paperless enables the button itself, the script asks nothing and marks nothing",
        a.get("frei") is True and a.get("markiert") is False and a.get("skript_fragen") == 0, json.dumps(a))
r.check("owner: the click is Paperless' own bulk delete over the selection, no single DELETE, no reload",
        schreibend(a) == [["POST", "/api/documents/delete/", [5, 6]]] and schreibend(a, "skript") == []
        and a.get("neu_geladen") is False and a.get("meldung") is None, json.dumps(a))

su = lauf([5, 7, 10], [5, 7, 10], klick="bestaetigen", superuser=True)
r.check("superuser: Paperless' own flow untouched, the script asks nothing",
        su.get("frei") is True and su.get("markiert") is False and su.get("skript_fragen") == 0
        and schreibend(su) == [["POST", "/api/documents/delete/", [5, 7, 10]]], json.dumps(su))

# Mixed selection with the right.
b = lauf([5, 6, 7, 8, 10], [5, 6, 7, 8], klick="bestaetigen")
r.check("mixed with the right: the button is enabled and says why, without an extra request (list and settings heard)",
        b.get("frei") is True and b.get("markiert") is True and "einzeln" in (b.get("titel") or "")
        and b.get("skript_fragen") == 0, json.dumps(b))
r.check("mixed: Paperless' own confirmation opens with the whole count and closes after confirming",
        "Move 4 selected" in (b.get("dialog") or "") and b.get("dialog_zu") is True, json.dumps(b))
r.check("mixed: own documents through Paperless' bulk delete, foreign ones one DELETE each — "
        "Paperless' bulk request over foreign documents never goes out",
        schreibend(b, "seite") == [] and schreibend(b, "skript") == [["POST", "/api/documents/delete/", [5, 6]],
                                                                    ["DELETE", "/api/documents/7/"],
                                                                    ["DELETE", "/api/documents/8/"]], json.dumps(b))
r.check("mixed: every write carries the CSRF token from the prefixed cookie",
        all(x["csrf"] == "tok123" for x in b.get("rufe", []) if x.get("methode") in ("POST", "DELETE")), json.dumps(b))
r.check("mixed: deleted are 5, 6 (no owner counts as own), 7, 8; the list reloads and the result shows after it",
        sorted(b.get("weg", [])) == [5, 6, 7, 8] and b.get("neu_geladen") is True
        and "alert-success" in meldung(b)[0] and "4 von 4" in meldung(b)[1], json.dumps(b))

# Partial refusal: 8 refused by the backend, 9 deleted by someone else after the list was loaded.
c = lauf([5, 7, 8, 9], [5, 7, 8, 9], klick="bestaetigen", verweigert=[8], verschwunden=[9])
r.check("partial refusal: 403 and 404 listed per document, only what is gone counted, list reloaded",
        sorted(c.get("weg", [])) == [5, 7] and c.get("neu_geladen") is True and "alert-warning" in meldung(c)[0]
        and "2 von 4" in meldung(c)[1] and "#8 (403 kein Recht)" in meldung(c)[1]
        and "#9 (404 nicht gefunden)" in meldung(c)[1], json.dumps(c))

# Paperless' bulk task for the own documents is accepted but does not delete: counted is what is gone, not the answer.
f = lauf([5, 7], [5, 7], klick="bestaetigen", auftrag_bleibt=True)
r.check("own documents still there after the bulk task: listed, not counted",
        f.get("weg") == [7] and "1 von 2" in meldung(f)[1] and "#5 (noch da" in meldung(f)[1]
        and "alert-warning" in meldung(f)[0], json.dumps(f))

d = lauf([7, 8], [8], klick="bestaetigen", verweigert=[8])
r.check("all refused: nothing claims success, the error stays visible, no reload",
        d.get("weg") == [] and d.get("neu_geladen") is False and "alert-danger" in meldung(d)[0]
        and "0 von 1" in meldung(d)[1] and "#8 (403" in meldung(d)[1], json.dumps(d))

# A selected document without the right: no way around Paperless.
o = lauf([5, 10], [5, 10], klick="bestaetigen")
r.check("a selected document without the right: the button stays disabled, nothing deleted",
        o.get("frei") is False and o.get("markiert") is False and schreibend(o) == [] and o.get("dialog") is None,
        json.dumps(o))

# Angular sets disabled again, the selection changes.
z = lauf([5, 7, 8, 10], [5, 7], schritte=[("binden",), ("an", 10), ("aus", 10), ("aus", 7)])
r.check("Angular sets disabled again: enabled again", z.get("nach_binden") == [True, True], json.dumps(z))
r.check("a document without the right joins the selection: disabled again; it leaves: enabled again",
        z.get("nach_an_10") == [False, False] and z.get("nach_aus_10") == [True, True], json.dumps(z))
r.check("only own documents left: Paperless' state (enabled), no longer marked by the script",
        z.get("nach_aus_7") == [True, False], json.dumps(z))

# Confirmations switched off in Paperless: no dialog, the click goes straight to the redirect.
g = lauf([5, 7], [5, 7], klick="bestaetigen", bestaetigen=False)
r.check("confirmations off: no dialog, own through bulk delete, foreign by single DELETE, Paperless' request not sent",
        g.get("dialog") is None and schreibend(g, "seite") == []
        and schreibend(g, "skript") == [["POST", "/api/documents/delete/", [5]], ["DELETE", "/api/documents/7/"]]
        and g.get("neu_geladen") is True, json.dumps(g))

h = lauf([5, 7], [5, 7], klick="abbrechen")
r.check("cancel in Paperless' dialog: nothing deleted, nothing sent, no reload",
        h.get("dialog_zu") is True and schreibend(h) == [] and h.get("weg") == [] and h.get("neu_geladen") is False,
        json.dumps(h))

# No list response heard (e.g. the page came from cache): the rights are asked once for the selection.
i = lauf([5, 7], [5, 7], ohne_liste=True)
fragen = [x["pfad"] for x in i.get("rufe", []) if x["von"] == "skript"]
r.check("list not heard: owner and right asked once for the selected documents with the user's session, then enabled",
        i.get("frei") is True and i.get("markiert") is True and len(fragen) == 1 and "id__in=5%2C7" in fragen[0]
        and "fields=id%2Cowner%2Cuser_can_change" in fragen[0], json.dumps(i))

sys.exit(r.done())
