#!/usr/bin/env python3
"""The button script's init step in the Paperless image: hook-in, profile menu links, the real frontend bundle.

Runs where the step runs — in the Paperless image (its bash, base64, sed, its index.html template and its built
frontend); the stdlib suite has none of them:

  docker run --rm --entrypoint python3 -v "$PWD/tests:/tests:ro" -v "$PWD/deploy:/deploy:ro" \\
      ghcr.io/paperless-ngx/paperless-ngx:<version> /tests/abbild_knoepfe.py

Checked: `10-paperlaiss-knoepfe.sh` puts the script line before `</head>` of a copy of the image's own template and
a second run changes nothing; the written script carries PAPERLAISS_MENU_LINKS base64-encoded (any character, also
quotes and umlauts) and no placeholder; and the image's frontend bundle still has the structure the script looks
for: the user menu `aria-labelledby="userDropdown"`, the logout link `accounts/logout/`, the bulk editor and the
confirmation dialog (T-40), the document view's delete button classes (T-39).
"""
from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _kit.report import Report  # noqa: E402

DEPLOY = Path(os.environ.get("DEPLOY", "/deploy"))
SRC = Path(os.environ.get("PAPERLESS_SRC", "/usr/src/paperless"))
VORLAGE = SRC / "src/documents/templates/index.html"
INIT = DEPLOY / "paperless-knoepfe/10-paperlaiss-knoepfe.sh"
JS = DEPLOY / "paperless-knoepfe/paperlaiss-knoepfe.js"

r = Report("Abbild-Test — button script init and profile menu links")
r.check("bash, base64, sed and the Paperless template present (else this test is worthless)",
        all(shutil.which(b) for b in ("bash", "base64", "sed")) and VORLAGE.is_file(), str(VORLAGE))
if not VORLAGE.is_file():
    sys.exit(r.done())

LINKS = json.dumps([{"label": "paperlaiss", "url": "/paperlaiss/"},
                    {"label": {"de": "Rechnungen „Ü“ & 'x'", "en": "Invoices"}, "url": "https://invoices.example.org/?a=1&b=2"}],
                   ensure_ascii=False)
with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    (t / "static").mkdir()
    shutil.copy(VORLAGE, t / "index.html")
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PAPERLAISS_URL": "/paperlaiss",
           "PAPERLAISS_MENU_LINKS": LINKS, "PAPERLAISS_KNOEPFE_JS": str(JS),
           "PAPERLESS_STATICDIR": str(t / "static"), "PAPERLESS_INDEX_HTML": str(t / "index.html")}
    p1 = subprocess.run(["bash", str(INIT)], env=env, capture_output=True, text=True, timeout=60)
    nach1 = (t / "index.html").read_text(encoding="utf-8")
    p2 = subprocess.run(["bash", str(INIT)], env=env, capture_output=True, text=True, timeout=60)
    nach2 = (t / "index.html").read_text(encoding="utf-8")
    skript = (t / "static/paperlaiss-knoepfe.js").read_text(encoding="utf-8")
kopf = nach1.split("</head>", 1)[0]
r.check("the script line stands in the head of the image's template, once",
        p1.returncode == 0 and "eingehängt" in p1.stdout and kopf.count("paperlaiss-knoepfe.js") == 1
        and nach1.count("paperlaiss-knoepfe.js") == 1, p1.stdout + p1.stderr)
r.check("a second start changes nothing", p2.returncode == 0 and "schon eingehängt" in p2.stdout and nach2 == nach1,
        p2.stdout + p2.stderr)
b64 = base64.b64encode(LINKS.encode("utf-8")).decode("ascii")
r.check("the menu links arrive base64-encoded, the panel address as given, no placeholder left",
        f'const MENU_LINKS_B64 = "{b64}";' in skript and '"/paperlaiss".replace' in skript and "%%" not in skript)

bundles = [b for b in (SRC / "static/frontend").rglob("main*.js")] if (SRC / "static/frontend").is_dir() else []
inhalt = "".join(b.read_text(encoding="utf-8", errors="replace") for b in bundles[:3])
r.check("frontend bundle found in the image", bool(bundles), str(SRC / "static/frontend"))
for name, zeichen in (("user menu", "userDropdown"), ("logout link", "accounts/logout/"),
                      ("bulk editor", "pngx-bulk-editor"), ("confirmation dialog", "pngx-confirm-dialog"),
                      ("document view delete button", "btn-outline-danger me-md-4")):
    r.check(f"the bundle still has the {name} ({zeichen})", zeichen in inhalt)

sys.exit(r.done())
