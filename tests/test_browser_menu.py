#!/usr/bin/env python3
"""Browser test: links in Paperless' profile menu, each opening in a new tab (PAPERLAISS_MENU_LINKS).

The init script `10-paperlaiss-knoepfe.sh` runs for real in a temporary directory (as in the Paperless container at
start) and writes the button script with the configured links; that output runs in headless Chrome inside a page
with the structure of Paperless 3.5.1's user menu (`[aria-labelledby="userDropdown"]`: My Profile, Settings
`href="settings"`, Logout `href="accounts/logout/"`, Documentation). `fetch` answers `/api/ui_settings/` in place of
Paperless (superuser or not, group IDs as Paperless 3.5.1 sends them, UI language) and `/api/groups/` (the group
list, or 403 for a user without the right to view groups).

Cases: no setting (one entry "paperlaiss" on the own panel, superusers only — as before), two configured entries
(relative path and absolute https URL, label per language, new tab with rel=noopener, before Settings), English UI,
addresses that are not shown (javascript:, data:, protocol-relative, ftp, empty) and a label with markup (text, not
HTML), invalid JSON (only the default entry), Angular drawing while the user is asked and redrawing the menu
(inserted again, never twice), a menu
without Settings (before Logout), the placeholder safety of the init script (any character in the setting), and
`groups` (T-43): a member by group name (any case) or ID sees the entry, a non-member does not, a superuser always;
names cost one `/api/groups/` call per page, IDs none; a 403 there hides name entries but keeps ID entries; an invalid
`groups` means superusers only.

Without Chrome or bash the test is RED (not skipped).
"""
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from _kit.report import Report  # noqa: E402

r = Report("Browser test — links in the profile menu (PAPERLAISS_MENU_LINKS)")
CHROME = next((shutil.which(b) for b in ("google-chrome", "chrome", "chromium", "chromium-browser") if shutil.which(b)), None)
BASH = shutil.which("bash")
r.check("Chrome and bash present (else this test is worthless)", bool(CHROME and BASH))
if not (CHROME and BASH):
    sys.exit(r.done())


def init_lauf(links=None, url="/paperlaiss"):
    """Runs the real init script; returns (exit code, output text, script written to the static directory)."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "static").mkdir()
        (t / "index.html").write_text("<html><head><title>x</title></head><body></body></html>", encoding="utf-8")
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PAPERLAISS_URL": url,
               "PAPERLAISS_KNOEPFE_JS": str(ROOT / "deploy/paperless-knoepfe/paperlaiss-knoepfe.js"),
               "PAPERLESS_STATICDIR": str(t / "static"), "PAPERLESS_INDEX_HTML": str(t / "index.html")}
        if links is not None:
            env["PAPERLAISS_MENU_LINKS"] = links
        p = subprocess.run([BASH, str(ROOT / "deploy/paperless-knoepfe/10-paperlaiss-knoepfe.sh")], env=env,
                           capture_output=True, text=True, timeout=60)
        ziel = t / "static" / "paperlaiss-knoepfe.js"
        return p.returncode, p.stdout + p.stderr, ziel.read_text(encoding="utf-8") if ziel.exists() else ""


MENU = """<div ngbdropdownmenu class="dropdown-menu-end shadow me-2 dropdown-menu" aria-labelledby="userDropdown">
<button class="nav-link dropdown-item">My Profile</button>
%(settings)s
<a class="nav-link d-flex dropdown-item" href="accounts/logout/">Logout</a>
<div class="dropdown-divider"></div>
<a class="nav-link dropdown-item" target="_blank" rel="noopener noreferrer" href="https://docs.example.org">Documentation</a>
</div>"""
SETTINGS = '<a class="nav-link dropdown-item" href="settings">Settings</a>'

SEITE = """<!doctype html><html><head><meta charset="utf-8"><title>t</title></head><body>
<nav><li id="nutzermenu"><button id="userDropdown">u</button>%(menu)s</li></nav>
<pre id="ergebnis"></pre>
<script>
const FALL = %(fall)s;
const RUFE = [];
const WARN = [];
const w = console.warn; console.warn = (...a) => { WARN.push(a.join(" ")); w(...a); };
window.fetch = async (url, o) => {
  RUFE.push(String(url));
  const antwort = (status, daten) => ({ok: status < 400, status, json: async () => daten,
    text: async () => JSON.stringify(daten), clone() { return this; }});
  if (String(url).indexOf("/api/ui_settings/") >= 0) {
    await new Promise((z) => setTimeout(z, 300));   // a slow answer: Angular keeps drawing meanwhile
    return antwort(200, {user: {id: 2, username: "u", is_staff: false, is_superuser: FALL.superuser, groups: FALL.gruppen},
                         settings: {language: FALL.sprache}});
  }
  if (String(url).indexOf("/api/groups/") >= 0) {
    if (FALL.gruppen_status !== 200) return antwort(FALL.gruppen_status, {detail: "no permission"});
    return antwort(200, {count: 3, next: null, results: [{id: 1, name: "Basis"}, {id: 2, name: "Household"},
                                                          {id: 3, name: "Verwaltung"}]});
  }
  return antwort(404, {});
};
</script>
<script>%(skript)s</script>
<script>
(async () => {
  const ruhe = (ms) => new Promise(z => setTimeout(z, ms || 600));
  const lies = () => [...document.querySelectorAll('[aria-labelledby="userDropdown"] > *')].map((el) => ({
    text: el.textContent.trim(), href: el.getAttribute("href"), target: el.getAttribute("target"),
    rel: el.getAttribute("rel"), title: el.getAttribute("title"), unser: el.classList.contains("paperlaiss-knoepfe"),
    klasse: el.className, html: el.innerHTML.indexOf("<img") >= 0}));
  for (let i = 0; i < 5; i++) { document.body.appendChild(document.createElement("i")); await ruhe(40); }   // mutations while waiting
  await ruhe();
  const e = {eintraege: lies()};
  if (FALL.neu_zeichnen) {
    // Angular redraws the menu: a fresh element without the links, then more mutations.
    const alt = document.querySelector('[aria-labelledby="userDropdown"]');
    const neu = document.createElement("div"); neu.innerHTML = %(menu_js)s;
    alt.replaceWith(neu.firstElementChild); await ruhe();
    document.body.appendChild(document.createElement("span")); await ruhe(200);
    document.body.appendChild(document.createElement("span")); await ruhe();
    e.nach_neuzeichnen = lies();
  }
  e.warnungen = WARN;
  e.fragen = RUFE.filter((u) => u.indexOf("ui_settings") >= 0).length;
  e.gruppen_fragen = RUFE.filter((u) => u.indexOf("/api/groups/") >= 0).length;
  document.getElementById("ergebnis").textContent = JSON.stringify(e);
})().catch(err => { document.getElementById("ergebnis").textContent = JSON.stringify({ausnahme: String(err)}); });
</script></body></html>"""


def lauf(links=None, superuser=True, sprache="de-de", neu_zeichnen=False, settings=True, gruppen=(), gruppen_status=200):
    code, _, skript = init_lauf(links)
    if code != 0 or not skript:
        return {"ausnahme": "init script failed"}
    menu = MENU % {"settings": SETTINGS if settings else ""}
    fall = {"superuser": superuser, "sprache": sprache, "neu_zeichnen": neu_zeichnen, "gruppen": list(gruppen),
            "gruppen_status": gruppen_status}
    html = SEITE % {"fall": json.dumps(fall), "menu": menu, "menu_js": json.dumps(menu),
                    "skript": skript.replace("</script", "<\\/script")}
    with tempfile.TemporaryDirectory() as tmp:
        seite = Path(tmp) / "index.html"
        seite.write_text(html, encoding="utf-8")
        p = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run",
                            "--disable-extensions", f"--user-data-dir={tmp}/profil", "--virtual-time-budget=10000",
                            "--dump-dom", seite.as_uri()], capture_output=True, text=True, timeout=120)
    roh = p.stdout.split('<pre id="ergebnis">', 1)[-1].split("</pre>", 1)[0]
    try:
        return json.loads(roh.replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))
    except ValueError:
        return {"ausnahme": (roh or p.stderr)[-400:]}


def unsere(e, key="eintraege"):
    return [x for x in e.get(key, []) if x["unser"]]


def reihenfolge(e, key="eintraege"):
    return [x["text"] for x in e.get(key, [])]


# The init script: any character in the setting reaches the script safely (base64), nothing left unreplaced.
ZWEI = json.dumps([{"label": "paperlaiss", "url": "/paperlaiss/"},
                   {"label": {"de": "Rechnungen – „Ü“", "en": "Invoices"}, "url": "https://invoices.example.org/app?x=1&y='2'"}],
                  ensure_ascii=False)
code, out, skript = init_lauf(ZWEI)
b64 = base64.b64encode(ZWEI.encode("utf-8")).decode("ascii")
r.check("init script: exit 0, the setting arrives base64-encoded, no placeholder left",
        code == 0 and f'const MENU_LINKS_B64 = "{b64}";' in skript and "%%" not in skript, out)
code0, _, skript0 = init_lauf()
r.check("init script without setting: empty value, still exit 0", code0 == 0 and 'const MENU_LINKS_B64 = "";' in skript0)

a = lauf()
r.check("no setting, superuser: one entry 'paperlaiss' on the own panel, new tab, before Settings, Paperless' classes",
        [(x["text"], x["href"], x["target"], x["rel"]) for x in unsere(a)] == [("paperlaiss", "/paperlaiss/", "_blank", "noopener")]
        and reihenfolge(a) == ["My Profile", "paperlaiss", "Settings", "Logout", "", "Documentation"]
        and unsere(a)[0]["klasse"].startswith("nav-link dropdown-item") and a.get("fragen") == 1, json.dumps(a))
b = lauf(superuser=False)
r.check("no setting, not a superuser: no entry (the panel admits only the admin group)",
        unsere(b) == [] and "ausnahme" not in b, json.dumps(b))

c = lauf(ZWEI, superuser=False)
r.check("two entries for everyone: relative path and absolute https URL, German labels and tooltip, new tab each",
        [(x["text"], x["href"], x["target"], x["rel"]) for x in unsere(c)]
        == [("paperlaiss", "/paperlaiss/", "_blank", "noopener"),
            ("Rechnungen – „Ü“", "https://invoices.example.org/app?x=1&y='2'", "_blank", "noopener")]
        and all(x["title"] == "öffnet in einem neuen Tab" for x in unsere(c))
        and reihenfolge(c)[:4] == ["My Profile", "paperlaiss", "Rechnungen – „Ü“", "Settings"], json.dumps(c))
d = lauf(ZWEI, superuser=False, sprache="en-us")
r.check("English UI: English label and tooltip",
        [x["text"] for x in unsere(d)] == ["paperlaiss", "Invoices"]
        and all(x["title"] == "opens in a new tab" for x in unsere(d)), json.dumps(d))

BOESE = json.dumps([{"label": "js", "url": "javascript:alert(1)"}, {"label": "data", "url": "data:text/html,x"},
                    {"label": "proto", "url": "//evil.example/"}, {"label": "ftp", "url": "ftp://x.example/"},
                    {"label": "leer", "url": ""}, {"label": "", "url": "/ohne-label/"}, {"label": "space", "url": "/a b"},
                    {"label": "<img src=x onerror=alert(1)>", "url": "https://ok.example/"},
                    {"label": "nur admin", "url": "/admin/", "admin": True}])
e = lauf(BOESE, superuser=False)
r.check("only http(s) or a path on the same server; markup in a label stays text; admin entries hidden for others",
        [(x["text"], x["href"]) for x in unsere(e)] == [("<img src=x onerror=alert(1)>", "https://ok.example/")]
        and not any(x["html"] for x in e.get("eintraege", [])), json.dumps(e))
e2 = lauf(BOESE, superuser=True)
r.check("admin entry shown to a superuser", [x["href"] for x in unsere(e2)] == ["https://ok.example/", "/admin/"],
        json.dumps(e2))

f = lauf("[{kaputt", superuser=True)
r.check("invalid JSON: only the default entry, a warning in the console",
        [x["href"] for x in unsere(f)] == ["/paperlaiss/"]
        and any("kein gültiges JSON" in w for w in f.get("warnungen", [])), json.dumps(f))

g = lauf(ZWEI, superuser=False, neu_zeichnen=True)
r.check("Angular redraws the menu: the links come back, never twice, the user is asked once",
        [x["text"] for x in unsere(g, "nach_neuzeichnen")] == ["paperlaiss", "Rechnungen – „Ü“"]
        and g.get("fragen") == 1, json.dumps(g))

h = lauf(ZWEI, superuser=False, settings=False)
r.check("menu without Settings (no permission): the links stand before Logout",
        reihenfolge(h)[:4] == ["My Profile", "paperlaiss", "Rechnungen – „Ü“", "Logout"], json.dumps(h))

# groups (T-43): superuser or member of one of the named Paperless groups (name in any case, or ID).
GRUPPEN = json.dumps([{"label": "paperlaiss", "url": "/paperlaiss/", "admin": True, "groups": ["VERWALTUNG"]},
                      {"label": "Rechnungen", "url": "https://invoices.example.org/", "groups": [2]},
                      {"label": "Alle", "url": "/alle/"},
                      {"label": "kaputt", "url": "/kaputt/", "groups": "Verwaltung"}])
i = lauf(GRUPPEN, superuser=False, gruppen=[2, 3], neu_zeichnen=True)
r.check("groups: a member by name (other case, admin: true replaced) and by ID sees both; invalid groups hidden; "
        "one /api/groups/ call, also after a redraw",
        [x["text"] for x in unsere(i)] == ["paperlaiss", "Rechnungen", "Alle"]
        and [x["text"] for x in unsere(i, "nach_neuzeichnen")] == ["paperlaiss", "Rechnungen", "Alle"]
        and i.get("gruppen_fragen") == 1 and i.get("fragen") == 1, json.dumps(i))
j = lauf(GRUPPEN, superuser=False, gruppen=[1])
r.check("groups: a non-member sees only the entry without restriction",
        [x["text"] for x in unsere(j)] == ["Alle"], json.dumps(j))
k = lauf(GRUPPEN, superuser=True)
r.check("groups: a superuser sees every entry (also the invalid groups one) and needs no /api/groups/ call",
        [x["text"] for x in unsere(k)] == ["paperlaiss", "Rechnungen", "Alle", "kaputt"]
        and k.get("gruppen_fragen") == 0, json.dumps(k))
m = lauf(GRUPPEN, superuser=False, gruppen=[2, 3], gruppen_status=403)
r.check("groups: /api/groups/ answers 403 — name entry hidden (never open), ID entry shown, a warning, no crash",
        [x["text"] for x in unsere(m)] == ["Rechnungen", "Alle"]
        and any("403" in w for w in m.get("warnungen", [])) and "ausnahme" not in m, json.dumps(m))
NUR_IDS = json.dumps([{"label": "Rechnungen", "url": "/r/", "groups": [3, 9]}])
o = lauf(NUR_IDS, superuser=False, gruppen=[3])
r.check("groups with IDs only: shown to a member without any /api/groups/ call",
        [x["text"] for x in unsere(o)] == ["Rechnungen"] and o.get("gruppen_fragen") == 0, json.dumps(o))
o2 = lauf(NUR_IDS, superuser=False, gruppen=[])
r.check("groups: a user in no group sees nothing restricted and needs no /api/groups/ call",
        unsere(o2) == [] and o2.get("gruppen_fragen") == 0 and "ausnahme" not in o2, json.dumps(o2))

sys.exit(r.done())
