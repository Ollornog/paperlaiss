#!/usr/bin/env python3
"""Upgrade chain of the panel's auth database — runs IN the built panel image (new TinySesam installed).

Background: the panels ran TinySesam 0.29.1 (schema 25); 0.32 opens schema 26 and newer only, which needs the
intermediate release 0.30. No test noticed that at the switch. This test makes the chain a check:

1. A database is CREATED by the TinySesam version of the last published paperlaiss release (OLD_TINYSESAM, from
   `scripts/_vorgaenger_tinysesam.sh`; installed into a throw-away venv) with the panel's own configuration
   (`kern.auth_einstellungen`) and an admin account.
2. The version baked into this image OPENS it: the account must still be there.
3. Control: the same file aged to schema 25 is refused with the upgrade hint (the library's own guard), and the file
   stays untouched.

If the last release pins a version whose schema is below the baseline of the new one, step 2 turns red: ship an
intermediate release first.

    docker build -t paperlaiss-panel:ci ./panel
    docker run --rm -e OLD_TINYSESAM="$(scripts/_vorgaenger_tinysesam.sh)" -v "$PWD/tests:/tests:ro" \\
        -v "$PWD/scripts:/scripts:ro" paperlaiss-panel:ci python /tests/abbild_tinysesam_upgrade.py

Needs network (pip). No OLD_TINYSESAM is a failure, not a skip.
"""
from __future__ import annotations

import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
from _kit.report import Report  # noqa: E402

for kandidat in (os.environ.get("PANEL_DIR"), "/app", str(HIER.parent / "panel")):
    if kandidat and (Path(kandidat) / "kern.py").exists():
        sys.path.insert(0, kandidat)
        break
import kern  # noqa: E402

r = Report("Image test — TinySesam upgrade chain (database of the last release opened by this version)")
ALT = (os.environ.get("OLD_TINYSESAM") or "").strip()
if not r.check("OLD_TINYSESAM is set (version pinned by the last release)", bool(ALT)):
    sys.exit(r.done())

from tinysesam import TinySesam, TinySesamConfig  # noqa: E402
from tinysesam.errors import ConfigError  # noqa: E402
from tinysesam.store import Store  # noqa: E402

ARBEIT = Path(tempfile.mkdtemp(prefix="paperlaiss-upgrade-"))
DB = ARBEIT / "auth" / "tinysesam.db"
ENV = {"PANEL_AUTH": "tinysesam", "PANEL_BASE_URL": "http://192.0.2.10:8400", "PANEL_PASSWORD_LOGIN": "1",
       "PANEL_AUTH_DB": str(DB), "PANEL_ADMIN_USER": "admin", "PANEL_ADMIN_PASSWORD": "Upgrade-Test-0815!"}
cfg = kern.auth_einstellungen(ENV)
r.check("panel configuration is valid", not cfg["fehler"] and cfg["tinysesam"], str(cfg["fehler"]))
DB.parent.mkdir(parents=True)

# Step 1: the old version creates the database in its own venv (the panel's configuration goes in as JSON).
venv = ARBEIT / "venv-alt"
subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
pip = subprocess.run([str(venv / "bin" / "python"), "-m", "pip", "install", "-q", "--disable-pip-version-check",
                      f"tinysesam[oidc,argon2]=={ALT}"], capture_output=True, text=True)
r.check(f"tinysesam {ALT} installs into a throw-away venv", pip.returncode == 0, pip.stderr[-400:])
ERZEUGEN = (
    "import json, sys\n"
    "from tinysesam import TinySesam, TinySesamConfig\n"
    "cfg = json.loads(sys.argv[1])\n"
    "s = TinySesam(TinySesamConfig(**cfg['tinysesam']))\n"
    "s.ensure_admin(*cfg['admin'])\n"
)
import json  # noqa: E402
if pip.returncode == 0:
    lauf = subprocess.run([str(venv / "bin" / "python"), "-c", ERZEUGEN,
                           json.dumps({"tinysesam": cfg["tinysesam"], "admin": list(cfg["admin"])})],
                          capture_output=True, text=True)
    r.check(f"tinysesam {ALT} creates the panel database", lauf.returncode == 0 and DB.exists(),
            (lauf.stderr or lauf.stdout)[-400:])


def kopieren(quelle, ziel) -> None:
    """Copy through SQLite itself: the old version leaves a -wal file, a plain file copy would lose its content."""
    schluessel = Path(f"{quelle}.key")  # the key for the secrets at rest sits next to the database
    if schluessel.exists():
        shutil.copy(schluessel, f"{ziel}.key")
    a, b = sqlite3.connect(quelle), sqlite3.connect(ziel)
    try:
        a.backup(b)
    finally:
        a.close()
        b.close()


def stempel(pfad) -> int:
    con = sqlite3.connect(f"file:{pfad}?mode=ro", uri=True)
    try:
        return con.execute("PRAGMA user_version").fetchone()[0]
    finally:
        con.close()


def konten(pfad) -> list:
    con = sqlite3.connect(f"file:{pfad}?mode=ro", uri=True)
    try:
        return [x[0] for x in con.execute("SELECT username FROM users")]
    finally:
        con.close()


if DB.exists():
    alt_stempel = stempel(DB)
    ziel = Store.BASELINE_SCHEMA
    r.check(f"schema stamp of the old file ({alt_stempel}) reaches the baseline of this version ({ziel}) — "
            f"otherwise an intermediate release (TinySesam {Store.LAST_MIGRATING_RELEASE}) must ship first",
            alt_stempel >= ziel)
    kopie = ARBEIT / "kopie.db"
    kopieren(DB, kopie)
    r.check("account of the old file exists before the upgrade", "admin" in konten(kopie))

    # Step 2: the new version (the one in this image) opens it.
    neu = dict(cfg["tinysesam"], db_path=str(kopie))
    try:
        TinySesam(TinySesamConfig(**neu))
        r.check(f"this version (schema {Store.SCHEMA_VERSION}) opens the file written by {ALT}", True)
    except Exception as exc:  # noqa: BLE001
        r.check(f"this version opens the file written by {ALT}", False, f"{type(exc).__name__}: {exc}"[:300])
    r.check("account survives the upgrade", "admin" in konten(kopie))

    # Step 3: control — a file aged below the baseline is refused with the update hint and not touched.
    alt25 = ARBEIT / "alt25.db"
    kopieren(DB, alt25)
    con = sqlite3.connect(alt25)
    con.execute(f"PRAGMA user_version = {ziel - 1}")
    con.commit()
    con.close()
    vorher = alt25.read_bytes()
    try:
        TinySesam(TinySesamConfig(**dict(cfg["tinysesam"], db_path=str(alt25))))
        r.check(f"file at schema {ziel - 1} is refused", False, "opened without complaint")
    except ConfigError as exc:
        text = str(exc)
        r.check(f"file at schema {ziel - 1} is refused with the two-step update hint",
                Store.LAST_MIGRATING_RELEASE in text and "two steps" in text, text[:200])
    r.check("refused file is byte-identical (nothing written)", alt25.read_bytes() == vorher)

shutil.rmtree(ARBEIT, ignore_errors=True)
sys.exit(r.done())
