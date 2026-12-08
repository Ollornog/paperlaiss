#!/usr/bin/env python3
"""Browser test: the delete button of the document view for non-owners who may change the document (T-39).

Paperless 3.5 renders its delete button for everyone with the global right delete_document and sets it `disabled`
unless the user owns the document (`!userIsOwner`); the backend lets the single DELETE through with the object
permission. The page here has the structure of Paperless' document view (`pngx-document-detail`, the button
`btn btn-sm btn-outline-danger me-md-4`, the bulk editor's delete button) and a stand-in for Paperless' own click
handler: confirmation, then `DELETE /api/documents/<id>/`, a toast for success or error — as the real frontend does.
The real button script runs in it; `fetch` answers in place of Paperless. Headless Chrome with virtual time.

Cases: owner (button already enabled — the script asks nothing and changes nothing), non-owner who may change
(enabled; the click is Paperless' single DELETE, not bulk_edit; a 403 of the backend shows as Paperless' error and
nothing claims success), non-owner who may not change (stays disabled), Angular redraws the button or sets
`disabled` again (enabled again, asked once). The bulk delete button (nothing selected) stays disabled; bulk delete
is tested in test_browser_massenloeschen.py (T-40).

Without Chrome the test is RED (not skipped).
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from _kit.report import Report  # noqa: E402

r = Report("Browser test — delete button for non-owners with the right (T-39)")
CHROME = next((shutil.which(b) for b in ("google-chrome", "chrome", "chromium", "chromium-browser") if shutil.which(b)), None)
r.check("Chrome present (else this test is worthless)", bool(CHROME))
if not CHROME:
    sys.exit(r.done())

SKRIPT = (ROOT / "deploy/paperless-knoepfe/paperlaiss-knoepfe.js").read_text(encoding="utf-8").replace(
    "%%PAPERLAISS_URL%%", "/paperlaiss")

SEITE = """<!doctype html><html><head><meta charset="utf-8"><title>t</title></head><body>
<pngx-document-detail><div class="d-flex">
<button type="button" class="btn btn-sm btn-outline-danger me-md-4" aria-label="Löschen" %(disabled)s>Löschen</button>
</div></pngx-document-detail>
<pngx-bulk-editor><button type="button" class="btn btn-sm btn-outline-danger" id="massenloeschen" disabled>Löschen</button></pngx-bulk-editor>
<div id="toasts"></div>
<pre id="ergebnis"></pre>
<script>
const FALL = %(fall)s;
const RUFE = [];
window.fetch = async (url, o) => {
  o = o || {};
  const pfad = String(url);
  RUFE.push({pfad, methode: o.method || "GET", credentials: o.credentials || ""});
  const antwort = (status, daten) => ({ok: status < 400, status, url: pfad, json: async () => daten,
    text: async () => JSON.stringify(daten), clone() { return this; }});
  if (pfad.endsWith("/api/documents/7/?fields=id,user_can_change")) return antwort(200, {id: 7, user_can_change: FALL.darf_aendern});
  if (pfad.endsWith("/api/documents/7/") && o.method === "DELETE")
    return FALL.backend_403 ? antwort(403, {detail: "You do not have permission to perform this action."}) : antwort(204, {});
  return antwort(404, {detail: "nicht da"});
};
// Stand-in for Paperless' handler: delete() -> confirm modal -> documentsService.delete -> DELETE /api/documents/<id>/.
function paperlessKlick() {
  const toast = (text, art) => { const d = document.createElement("div"); d.className = "toast " + art; d.textContent = text;
    document.getElementById("toasts").appendChild(d); };
  fetch(new URL("api/documents/7/", document.baseURI).href, {method: "DELETE", credentials: "include"})
    .then(async (r) => r.ok ? toast("in den Papierkorb verschoben", "ok")
      : toast("Fehler beim Löschen des Dokuments: " + r.status + " " + (await r.json()).detail, "fehler"));
}
function verdrahten(b) { b.addEventListener("click", paperlessKlick); }
verdrahten(document.querySelector("pngx-document-detail button"));
</script>
<script>%(skript)s</script>
<script>
(async () => {
  const warte = async (f, ms) => { for (let i = 0; i < (ms || 2000) / 50; i++) { const x = f(); if (x) return x; await new Promise(z => setTimeout(z, 50)); } return null; };
  const ruhe = () => new Promise(z => setTimeout(z, 600));
  const knopf = () => document.querySelector("pngx-document-detail button");
  const e = {};
  await warte(() => !knopf().disabled, 1500); await ruhe();
  e.frei = !knopf().disabled;
  e.markiert = knopf().classList.contains("paperlaiss-knoepfe-loeschen");
  e.titel = knopf().title;
  e.fragen = RUFE.filter(x => x.pfad.indexOf("user_can_change") >= 0).length;
  e.fragen_mit_sitzung = RUFE.filter(x => x.pfad.indexOf("user_can_change") >= 0).every(x => x.credentials === "include");
  if (FALL.neu_zeichnen) {
    // Angular sets `disabled` again (binding changed) and later replaces the element (redraw).
    knopf().disabled = true; await ruhe();
    e.nach_disabled = !knopf().disabled;
    const alt = knopf(); const neu = alt.cloneNode(true); neu.disabled = true; neu.className = "btn btn-sm btn-outline-danger me-md-4";
    neu.removeAttribute("title"); verdrahten(neu); alt.replaceWith(neu); await ruhe();
    e.nach_neuzeichnen = !knopf().disabled;
    e.fragen = RUFE.filter(x => x.pfad.indexOf("user_can_change") >= 0).length;
  }
  knopf().click(); await ruhe();
  e.loeschrufe = RUFE.filter(x => x.methode !== "GET").map(x => [x.methode, x.pfad.replace(/^.*(\\/api\\/)/, "$1")]);
  e.toasts = [...document.querySelectorAll("#toasts .toast")].map(t => [t.className.replace("toast ", ""), t.textContent]);
  e.massen_frei = !document.getElementById("massenloeschen").disabled;
  e.paperlaiss_meldungen = document.querySelectorAll("#paperlaiss-knoepfe-meldung").length;
  document.getElementById("ergebnis").textContent = JSON.stringify(e);
})().catch(err => { document.getElementById("ergebnis").textContent = JSON.stringify({ausnahme: String(err)}); });
</script></body></html>"""


def lauf(darf_aendern=True, besitzer=False, backend_403=False, neu_zeichnen=False):
    fall = {"darf_aendern": darf_aendern, "backend_403": backend_403, "neu_zeichnen": neu_zeichnen}
    html = SEITE % {"fall": json.dumps(fall), "disabled": "" if besitzer else "disabled",
                    "skript": SKRIPT.replace("</script", "<\\/script")}
    with tempfile.TemporaryDirectory() as tmp:
        # The script reads the document ID from the path (/documents/<id>/…), as in Paperless.
        seite = Path(tmp) / "documents" / "7" / "details" / "index.html"
        seite.parent.mkdir(parents=True)
        seite.write_text(html, encoding="utf-8")
        p = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run",
                            "--disable-extensions", f"--user-data-dir={tmp}/profil", "--virtual-time-budget=20000",
                            "--dump-dom", seite.as_uri()], capture_output=True, text=True, timeout=120)
    roh = p.stdout.split('<pre id="ergebnis">', 1)[-1].split("</pre>", 1)[0]
    try:
        return json.loads(roh.replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))
    except ValueError:
        return {"ausnahme": (roh or p.stderr)[-400:]}


b = lauf(besitzer=True)
r.check("owner (or superuser): the enabled button stays as it is, the script asks nothing and marks nothing",
        b.get("frei") is True and b.get("fragen") == 0 and b.get("markiert") is False and not b.get("titel"), json.dumps(b))
r.check("owner: the click is Paperless' own single DELETE", b.get("loeschrufe") == [["DELETE", "/api/documents/7/"]]
        and b.get("toasts") == [["ok", "in den Papierkorb verschoben"]], json.dumps(b))

n = lauf()
r.check("non-owner who may change: the button is enabled and says why, asked once with the session",
        n.get("frei") is True and n.get("markiert") is True and "entscheidet Paperless" in n.get("titel", "")
        and n.get("fragen") == 1 and n.get("fragen_mit_sitzung") is True, json.dumps(n))
r.check("non-owner who may change: the click takes the single DELETE (no bulk_edit), the trash toast is Paperless'",
        n.get("loeschrufe") == [["DELETE", "/api/documents/7/"]] and n.get("toasts") == [["ok", "in den Papierkorb verschoben"]],
        json.dumps(n))

v = lauf(backend_403=True)
r.check("backend refuses (403): Paperless' error shows with the status, nothing claims success",
        v.get("frei") is True and v.get("loeschrufe") == [["DELETE", "/api/documents/7/"]]
        and len(v.get("toasts") or []) == 1 and v["toasts"][0][0] == "fehler" and "403" in v["toasts"][0][1]
        and v.get("paperlaiss_meldungen") == 0, json.dumps(v))

o = lauf(darf_aendern=False)
r.check("non-owner who may not change: the button stays disabled, a click deletes nothing",
        o.get("frei") is False and o.get("markiert") is False and o.get("loeschrufe") == [] and o.get("toasts") == [],
        json.dumps(o))

z = lauf(neu_zeichnen=True)
r.check("Angular sets disabled again or redraws the button: enabled again, the right asked only once",
        z.get("nach_disabled") is True and z.get("nach_neuzeichnen") is True and z.get("fragen") == 1
        and z.get("loeschrufe") == [["DELETE", "/api/documents/7/"]], json.dumps(z))

r.check("the bulk delete button with nothing selected stays disabled in every case (bulk delete: T-40)",
        all(x.get("massen_frei") is False for x in (b, n, v, o, z)))

sys.exit(r.done())
