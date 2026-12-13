#!/usr/bin/env python3
"""Hygiene: was man beim Aufräumen vergisst, prüft eine Maschine besser.

Pflichtdateien, Versionsgleichstand, keine Artefakte, keine Geheimnisse — und **keine
persönlichen Namen**: kein eigener Host, keine eigene Domain, kein Kundenname. Das Repo ist
öffentlich; die Regel darf nicht am Vorsatz hängen.

Die allgemeinen Prüfungen und die Sperrlisten stehen in `tests/_kit/` — einer geteilten,
eingecheckten Basis, die `repokit sync` hierher schreibt. Sie ist stdlib-only und lädt zur
Testzeit nichts nach. Was hier steht, gilt nur für dieses Projekt.
"""
from __future__ import annotations

import re
import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import subprocess  # noqa: E402
from _kit import backlog, hygiene, manifest  # noqa: E402
from _kit.report import Report  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
r = Report("Hygiene — Repo")

POLICY = hygiene.lade_policy()
PROJEKTE = ["paperlaiss"]

DATEIEN = hygiene.getrackte_dateien(str(ROOT))
FILES = [ROOT / n for n in DATEIEN]


# ---- Die gevendorte Testbasis ist unverändert
# Steht bewusst VOR allem anderen: jede folgende Prüfung kommt aus genau diesen Dateien.
# Wer hier in der Kopie nachbessert statt im Kit, schwächt den Wächter still — und genau
# das ist am 2026-09-21 passiert (derselbe Backlog-Fehler zweimal behoben, das zweite Mal
# von Hand auf main). Bis 2026-09-22 gab es die Prüfung nur als `repokit check` als eigenes Kommando;
# hier lief sie nie.
_kit_drift = manifest.pruefe(str(ROOT))
r.check(f"tests/_kit unverändert (Kit {manifest.version(str(ROOT))}; sonst: repokit sync .)",
        not _kit_drift, " | ".join(_kit_drift[:3]))

# ---- Die Dateiliste selbst ist vollständig (Kit 0.14.0)
# Steht direkt danach, weil JEDE folgende Prüfung auf DATEIEN arbeitet: eine leere oder
# lückenhafte Liste ist von "alles sauber" nicht zu unterscheiden — alle Datei-Prüfungen
# wären grün und hätten nichts angesehen. Gemessen in einem anderen Repo: über
# `git archive` fehlten 6 von 1326 Dateien, nämlich das ganze `.github/`, weil
# `.gitattributes` es per `export-ignore` ausschliesst — also genau die Workflows,
# die weiter unten geprüft werden. Diese Prüfung zählt gegen `git ls-tree -r HEAD`.
_liste = hygiene.pruefe_dateiliste_plausibel(DATEIEN, root=str(ROOT))
r.check(f"Dateiliste vollständig ({len(DATEIEN)} getrackte Dateien)",
        not _liste, " | ".join(_liste[:3]))

# ---- Pflichtdateien (zweisprachig, wo es den Leser betrifft)
PFLICHT = [
    "README.md", "i18n/README.de.md", "LICENSE", "CHANGELOG.md",
    "CONTRIBUTING.md", "i18n/CONTRIBUTING.de.md", "SECURITY.md", "i18n/SECURITY.de.md",
    "CODE_OF_CONDUCT.md", "i18n/CODE_OF_CONDUCT.de.md",
    "pyproject.toml", ".ci-image", ".gitignore",
    "classify.py", "classify-config.json",
    "panel/app.py", "panel/Dockerfile", "panel/.dockerignore", "panel/requirements.txt",
    "deploy/.env.example", "deploy/docker-compose.example.yml",
    "scripts/check.sh", "scripts/_residue_check.sh", ".githooks/pre-push",
    ".github/workflows/ci.yml", ".github/workflows/release.yml", ".github/dependabot.yml",
    "tests/_kit/hygiene.py", "tests/_kit/backlog.py", "tests/_kit/manifest.py",
    "scripts/_backlog.py", "backlog/README-KONVENTION.md", "tests/run_all.py", "panel/paperlaiss.png",
]
fehlt = hygiene.pruefe_pflichtdateien(str(ROOT), PFLICHT)
r.check("alle Pflichtdateien vorhanden", not fehlt, " | ".join(fehlt))

# ---- Dependabot prüft das Basisabbild täglich
# Die docker-Wartezeit zählt ab dem letzten Push des Tags auf Docker Hub, `python:3.x-slim` wird alle paar Tage neu
# gepusht. Ein Monatslauf fand so jeden Kandidaten in der Wartezeit und behielt den alten Digest (2026-11-07).
_dep = (ROOT / ".github/dependabot.yml").read_text(encoding="utf-8")
_docker = next((e for e in re.split(r"\n  - ", _dep)[1:]
                if re.match(r"package-ecosystem:\s*docker\s*$", e.splitlines()[0])), "")
r.check("Dependabot: der `docker`-Eintrag (Basisabbild) läuft täglich",
        re.search(r"^\s*interval:\s*daily\b", _docker, re.M) is not None,
        "monatlich verpasst das Ruhefenster neu gepushter Basis-Tags")
# docker-Dateien nie unter .github/: Dort darf Dependabot keinen PR anlegen („The request contains invalid or unauthorized
# changes“, dependency_file_not_supported — TinySesam .github/rehearsal 2026-11-12, ein weiteres Repo .github/grype
# 2026-11-05). pip unter .github/audit ist nicht betroffen.
_in_github = []
for _e in re.split(r"\n  - ", _dep)[1:]:
    if not re.match(r"package-ecosystem:\s*docker(-compose)?\s*$", _e.splitlines()[0]):
        continue
    _dirs = re.findall(r"directory:\s*(\S+)", _e)
    for _liste in re.findall(r"directories:\s*\[([^\]]*)\]", _e):
        _dirs += [d.strip().strip("\"'") for d in _liste.split(",") if d.strip()]
    _in_github += [d for d in _dirs if d.strip("\"'/").split("/")[0] == ".github"]
r.check("Dependabot: kein docker/docker-compose-Verzeichnis unter .github/ (dort entsteht kein PR)",
        not _in_github, f"{_in_github} — die Dateien aus .github/ herausziehen")

# The uv entry names PyPI as the only index (`replaces-base`): without it Dependabot's hash refresh gets a blank index URL
# from its git_source credential and the run dies with `unknown url type` whenever a release ships fewer files (uvloop
# 0.24.0, 2026-12-12; ci-infra #389). A hand bump only removes one trigger.
_uv = next((e for e in re.split(r"\n  - ", _dep)[1:]
            if re.match(r"package-ecosystem:\s*uv\s*$", e.splitlines()[0])), "")
_reg = re.search(r"^registries:\n((?:[ ]{2,}.*\n)+)", _dep, re.M)
r.check("Dependabot: der `uv`-Eintrag nutzt PyPI als einzigen Index (Falle: leere Index-URL beim Hash-Abgleich)",
        _reg is not None and "replaces-base: true" in _reg.group(1) and "type: python-index" in _reg.group(1)
        and re.search(r"^\s*registries:\s*\[pypi\]", _uv, re.M) is not None,
        "registries: pypi (python-index, replaces-base: true) und `registries: [pypi]` im uv-Eintrag fehlen")

# ---- Keine private Infrastruktur
# `admin@example.de` ist harmlos — `paperless.example.de` verrät, wo ein Paperless läuft.
# Muster und Sperrliste stehen in tests/_kit/hygiene_policy.json — einer Quelle für alle Repos.
treffer = hygiene.pruefe_private_infrastruktur(str(ROOT), DATEIEN, POLICY, PROJEKTE)
r.check(f"keine private Infrastruktur ({len(POLICY['private_muster'])} Muster"
        f" + {len(POLICY['private_namen_sha256_16'])} Namen)",
        not treffer, " | ".join(sorted(set(treffer))[:4]))

# ---- Nur neutrale Beispieladressen
# api.mistral.ai ist der echte LLM-Endpunkt, img.shields.io liefert die README-Badges,
# flaticon.com trägt den lizenzpflichtigen Bildnachweis fürs Logo,
# tailwindcss.com steht im Lizenzkopf des vendorten C22-Stylesheets und scripts.sil.org im
# OFL-Lizenztext der Schrift Inter (panel/static/c22/) — beides Pflichthinweise fremder Lizenzen.
# pypi.org is the public Python index named in .github/dependabot.yml (registries).
# Alles gehört zum Werkzeug, nicht zur privaten Infrastruktur.
adressen = hygiene.pruefe_adressen(str(ROOT), DATEIEN, POLICY,
                                   zusaetzliche_hosts=[r"mistral\.ai", r"img\.shields\.io",
                                                       r"(?:www\.)?flaticon\.com",
                                                       r"tailwindcss\.com", r"scripts\.sil\.org", r"pypi\.org"])
r.check("nur neutrale Beispieladressen", not adressen, " | ".join(sorted(set(adressen))[:4]))

# ---- ... und auch keine BLANKEN Hostnamen ohne `https://` davor (Kit 0.14.0)
# Die Lücke, durch die in einem anderen öffentlichen Repo ein realer Firmenname und zwei
# echte .at-Domains fielen: `pruefe_adressen` sucht nur URLs MIT Schema, und das Muster
# für private Infrastruktur verlangt drei Namensteile (sub.domain.tld) — eine blanke
# Second-Level-Domain rutscht durch beide.
#
# Der Grundstock unten ist die HÄNDISCH DURCHGESEHENE und freigegebene Liste der Hosts,
# die hier bereits stehen und in Ordnung sind: python.org und devguide.python.org
# (Versions-/EOL-Belege in der Python-Matrix und in der Doku), flaticon.com (der
# lizenzpflichtige Bildnachweis fürs Logo) und ghcr.io (die Registry des Release-Laufs).
# Er ist NICHT automatisch erzeugt — ab jetzt wird jede NEUE Adresse rot, und das ist der
# Zweck. Nie blind erweitern: genau so segnet man den nächsten echten Kundennamen ab.
# Dazu die Freemail-Anbieter aus classify.FREEMAIL (2026-09-27): öffentliche Mail-Dienste, über
# deren Domain paperlaiss nie einen Korrespondenten zuordnet — keine private Infrastruktur. Die
# Liste steht hier ausgeschrieben und durchgesehen; eine Ergänzung in classify.py macht den Test
# unten rot, bis jemand sie auch hier freigibt.
FREEMAIL_DURCHGESEHEN = ["gmail.com", "googlemail.com", "gmx.at", "gmx.de", "gmx.net", "gmx.ch", "web.de",
                         "outlook.com", "outlook.de", "hotmail.com", "hotmail.de", "live.com", "live.at",
                         "yahoo.com", "yahoo.de", "icloud.com", "me.com", "aon.at", "a1.net", "chello.at",
                         "t-online.de", "posteo.de", "proton.me", "protonmail.com", "mail.de", "freenet.de"]
blank = hygiene.pruefe_blanke_adressen(str(ROOT), DATEIEN, POLICY,
                                       grundstock=["python.org", "devguide.python.org",
                                                   "flaticon.com", "ghcr.io"] + FREEMAIL_DURCHGESEHEN)
r.check("keine blanken fremden Hostnamen", not blank, " | ".join(sorted(set(blank))[:4]))

sys.path.insert(0, str(ROOT))
import classify  # noqa: E402
_neu_freemail = sorted(set(classify.FREEMAIL) - set(FREEMAIL_DURCHGESEHEN))
r.check("jede Freemail-Domain in classify.py ist durchgesehen", not _neu_freemail, str(_neu_freemail))

# ---- Keine Geheimnisse; Version steht überall gleich
lecks = hygiene.pruefe_geheimnisse(str(ROOT), DATEIEN, POLICY)
r.check("keine Geheimnisse im Klartext", not lecks, " | ".join(lecks[:3]))

pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
version = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.M).group(1)
versionsfehler = hygiene.pruefe_versionsgleichstand(str(ROOT))
r.check(f"Version {version}: pyproject, CHANGELOG und SemVer stimmen",
        not versionsfehler, " | ".join(versionsfehler))

# ---- Keine Artefakte
artefakte = hygiene.pruefe_artefakte(DATEIEN, POLICY)
r.check("keine generierten Artefakte versioniert", not artefakte, " | ".join(artefakte[:3]))
r.check("keine .env versioniert", not [f for f in DATEIEN if Path(f).name == ".env"])
# Laufzeit-Ausgaben des Klassifizierers gehören nicht ins Repo.
r.check("kein classify.log versioniert", "classify.log" not in DATEIEN)
r.check("keine traces/ oder running/ versioniert",
        not [f for f in DATEIEN if f.startswith(("traces/", "running/"))])

# ---- Belegte Standards, maschinell erzwungen (context/repo-standards.md)
ungepinnt = hygiene.pruefe_actions_sha_gepinnt(str(ROOT), DATEIEN)
r.check("Actions per Commit-SHA gepinnt, nicht per Tag", not ungepinnt, " | ".join(ungepinnt[:3]))

ohne_rechte = hygiene.pruefe_workflow_permissions(str(ROOT), DATEIEN)
r.check("jeder Workflow setzt `permissions:`", not ohne_rechte, " | ".join(ohne_rechte[:3]))

runner = hygiene.pruefe_kein_self_hosted_runner(str(ROOT), DATEIEN)
r.check("kein self-hosted Runner (öffentliches Repo)", not runner, " | ".join(runner[:3]))

# ---- Eigene Härtung (KEIN belegter Standard) — Kit 0.14.0
# Bewusst NICHT im Block darüber: GitHub empfiehlt `persist-credentials: false` nirgends
# ausdrücklich. Es zählt dort, wo nach dem Checkout fremder Code im selben Job läuft
# (pip install -e, Build-Skript, Action eines Dritten); seit checkout@v6 liegt das Token
# in $RUNNER_TEMP statt in .git/config. Hier braucht KEIN Job das git-Token: der Release
# nutzt `gh release create` und `docker/login-action`, beide mit eigenem Token aus der
# Umgebung. Darum null Ausnahmen — käme je ein Job dazu, der selbst pusht, gehört er mit
# Grund in `ausgenommen` und nicht die Prüfung weg.
_pc = hygiene.pruefe_persist_credentials(str(ROOT), DATEIEN)
r.check("jeder actions/checkout setzt `persist-credentials: false`",
        not _pc, " | ".join(_pc[:3]))

kategorien = hygiene.pruefe_changelog_kategorien(str(ROOT), POLICY)
r.check("CHANGELOG nutzt gültige Kategorien", not kategorien, " | ".join(kategorien[:2]))

uebersetzung = hygiene.pruefe_uebersetzungs_struktur(str(ROOT), [("README.md", "i18n/README.de.md")])
r.check("README.de.md folgt der Struktur von README.md", not uebersetzung, " | ".join(uebersetzung[:2]))

# ---- Der Klassifizierer bleibt stdlib-only und importierbar
classify = (ROOT / "classify.py").read_text(encoding="utf-8")
DRITTE = ("fastapi", "requests", "httpx", "uvicorn", "pydantic", "mistralai", "openai")
importe = re.findall(r"^\s*(?:import|from)\s+([a-zA-Z_][\w.]*)", classify, re.M)
fremd = sorted({i.split(".")[0] for i in importe} & set(DRITTE))
r.check("classify.py ist stdlib-only (keine Fremd-Importe)", not fremd, ", ".join(fremd))
r.check("classify.py ist importierbar (Ausführung nur unter __main__)",
        '__name__ == "__main__"' in classify or "__name__ == '__main__'" in classify)

# ---- Konfiguration und Secrets kommen aus der Umgebung, nicht aus Vorgabewerten
r.check("PAPERLESS_TOKEN kommt aus der Umgebung", 'os.environ.get("PAPERLESS_TOKEN"' in classify)
r.check("MISTRAL_KEY kommt aus der Umgebung", 'os.environ.get("MISTRAL_KEY"' in classify)
config = (ROOT / "classify-config.json").read_text(encoding="utf-8")
import json  # noqa: E402
cfg = json.loads(config)
r.check("classify-config.json trägt keine API-Schlüssel",
        not cfg.get("api_key_text") and not cfg.get("api_key_ocr"))

# ---- Release-Workflow: kein latest, Registry-Name kleingeschrieben, Tag geprüft
release = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
# Kommentare AUSNEHMEN, sonst verbietet die Pruefung, ihre eigene Regel zu erklaeren:
# der Hinweis "setup-qemu-action zieht per Vorgabe tonistiigi/binfmt:latest" machte sie
# rot (2026-09-22). Dieselbe Falle, die das Kit bei `self-hosted` schon geloest hat —
# eine Wortsuche im Zeilentext trifft den Kommentar mit, der die Regel begruendet.
_release_code = "\n".join(
    re.sub(r"(^|\s)#.*$", "", ln) for ln in release.splitlines())
r.check("kein latest-Tag im Release", ":latest" not in _release_code)
# Gegenprobe: die Pruefung muss einen ECHTEN Treffer weiterhin finden.
r.check("Selbsttest — ein echtes :latest im Code wuerde auffallen",
        ":latest" in "\n".join(re.sub(r"(^|\s)#.*$", "", ln)
                                for ln in ["  tags: ghcr.io/x/y:latest"]))
tags_zeile = [ln for ln in release.splitlines() if ln.strip().startswith("tags:")]
r.check("repository_owner steht nicht in der tags-Zeile",
        not any("repository_owner" in ln for ln in tags_zeile), str(tags_zeile))
r.check("Release prüft den Tag gegen die Paketversion", "Tag und Paketversion" in release)
r.check("Release nutzt gh release create --verify-tag", "--verify-tag" in release)


def _release_jobs(text: str) -> dict[str, str]:
    """Job-Name → Text des Jobs (ohne Kommentare), textuell wie das Kit (kein PyYAML im ci-Abbild)."""
    jobs: dict[str, str] = {}
    name = None
    in_jobs = False
    for ln in text.splitlines():
        code = re.sub(r"(^|\s)#.*$", "", ln)
        if re.match(r"^jobs:", code):
            in_jobs = True
            continue
        if not in_jobs:
            continue
        m = re.match(r"^  ([A-Za-z_][\w-]*):\s*$", code)
        if m:
            name = m.group(1)
            jobs[name] = ""
        elif name:
            jobs[name] += code + "\n"
    return jobs


# Release automation (kit 0.45.2): these two jobs hold an app token with contents: write AND check out — `main` in the
# dispatch from the auto-merge, the tag in the tag run, never PR code. They install nothing and run exactly one command,
# the stdlib-only kit script scripts/_release_automatik.py; no dependency can reach them. Checked below, word for word.
AUTOMATIK_JOBS = {"automatik", "fc-pin"}


def automatik_verstoesse(text: str) -> list[str]:
    """Was die Ausnahme AUTOMATIK_JOBS verletzt: anderes als genau `scripts/_release_automatik.py` in `run:`, Installation, Anmeldedaten
    im Checkout, PR-Code als Auslöser."""
    jobs = _release_jobs(text)
    aus = []
    for name in sorted(AUTOMATIK_JOBS):
        rumpf = jobs.get(name)
        if rumpf is None:
            aus.append(f"{name}: fehlt")
            continue
        laeufe = re.findall(r"^\s+run:\s*(.+)$", rumpf, re.M)
        if not laeufe or any(not z.startswith("scripts/_release_automatik.py ") for z in laeufe):
            aus.append(f"{name}: run ist nicht genau scripts/_release_automatik.py ({laeufe})")
        if re.search(r"\bpip\b|\bnpm\b|\buv\b|check\.sh|run:\s*\|", rumpf):
            aus.append(f"{name}: installiert oder startet anderes")
        if "actions/checkout" in rumpf and "persist-credentials: false" not in rumpf:
            aus.append(f"{name}: Checkout behält Anmeldedaten")
    if not re.search(r"if: github\.event_name == 'workflow_dispatch' && inputs\.automatik != ''", jobs.get("automatik", "")):
        aus.append("automatik: läuft nicht nur im Anstoß der Automatik")
    if "if: github.ref_type == 'tag'" not in jobs.get("fc-pin", ""):
        aus.append("fc-pin: läuft nicht nur am Tag")
    return aus


def identitaet_mit_fremdcode(text: str) -> list[str]:
    """Jobs, die eine Identität halten (id-token/contents: write) UND auschecken oder Code starten."""
    befunde = []
    for name, rumpf in _release_jobs(text).items():
        if name in AUTOMATIK_JOBS:
            continue    # eigene, engere Prüfung: automatik_verstoesse
        if re.search(r"id-token:\s*write|contents:\s*write", rumpf) and \
                re.search(r"actions/checkout|\bpip\b|\bpython3?\b|check\.sh", rumpf):
            befunde.append(name)
    return befunde


# Seit 0.1.0: Anhänge mit SHA256SUMS und Beglaubigung (Muster TinySesam). Wer eine Identität hält,
# checkt nicht aus und startet keinen fremden Code — sonst könnte jede Abhängigkeit eine
# Beglaubigung für ein beliebiges Artefakt fälschen.
_idf = identitaet_mit_fremdcode(release)
r.check("kein Job mit Identität checkt aus oder startet Code", not _idf, str(_idf))
_auv = automatik_verstoesse(release)
r.check("Release-Automatik: Jobs mit App-Token führen nur scripts/_release_automatik.py aus", not _auv, str(_auv))
r.check("Selbsttest — ein Automatik-Job mit pip fiele auf",
        any("installiert" in v for v in automatik_verstoesse(release.replace(
            'run: scripts/_release_automatik.py fc-pin', 'run: scripts/_release_automatik.py fc-pin; pip install x'))))
r.check("Selbsttest — ein Job mit id-token und Checkout fiele auf",
        identitaet_mit_fremdcode("jobs:\n  x:\n    permissions:\n      id-token: write\n"
                                 "    steps:\n      - uses: actions/checkout@abc\n") == ["x"])
_rj = _release_jobs(release)
r.check("Release beglaubigt die Anhänge über SHA256SUMS",
        "subject-checksums: dist/SHA256SUMS" in _rj.get("release", ""))
r.check("Abbild wird beglaubigt und die Beglaubigung liegt in der Registry",
        "attest-build-provenance" in _rj.get("abbild-beglaubigen", "")
        and "push-to-registry: true" in _rj.get("abbild-beglaubigen", ""))
r.check("Prüfsummen werden auf jedem Lauf gegen die Dateien gehalten",
        "sha256sum -c SHA256SUMS" in _rj.get("pruefsummen", "")
        and "if:" not in _rj.get("pruefsummen", ""))

# ---- Jede Suite läuft im Sammellauf mit
sammel = hygiene.pruefe_run_all_sammelt_automatisch(str(ROOT))
r.check("run_all.py findet die Suiten automatisch", not sammel, " | ".join(sammel))

# ---- Ausführbarkeit
nicht_x = hygiene.pruefe_ausfuehrbar(str(ROOT), ["scripts/check.sh", ".githooks/pre-push"])
r.check("scripts/check.sh und pre-push sind ausführbar", not nicht_x, " | ".join(nicht_x))

# ---- Backlog: Struktur, Verweise, generierter Index
for _v in backlog.alle_pruefungen(str(ROOT)):
    r.check(f"Backlog: {_v}", False)
r.check("Backlog hat Eintraege", bool(backlog.lade(str(ROOT))))
_idx = subprocess.run([sys.executable, "scripts/_backlog.py", "index", "--dry-run"],
                      cwd=ROOT, capture_output=True, text=True)
r.check("backlog/README.md ist aktuell (sonst: scripts/_backlog.py index)", _idx.returncode == 0)

# ---- Panel: Zusagen, die sich ohne FastAPI-Import statisch pruefen lassen.
# Am 2026-09-21 stand das Panel im Testbett ohne jede Anmeldung im LAN, weil guard()
# bei leerem PANEL_TOKEN einfach zurueckkehrte. Diese Pruefungen halten fest, dass die
# Schutzfunktion GESCHLOSSEN ausfaellt und dass keine Schluessel nach aussen gehen.
panel = (ROOT / "panel" / "app.py").read_text(encoding="utf-8")

r.check("guard() faellt geschlossen aus (kein stilles return bei leerem Token)",
        'if not PANEL_TOKEN:\n        if PANEL_AUTH == "none":' in panel
        and 'raise HTTPException(503' in panel)
r.check("Token-Vergleich ist laufzeitkonstant (hmac.compare_digest statt ==)",
        "hmac.compare_digest" in panel and 'auth == f"Bearer {PANEL_TOKEN}"' not in panel)
r.check("/api/config liefert keine Geheimnisfelder aus",
        "_cfg_oeffentlich()" in panel and "return _cfg()\n" not in panel)
r.check("/api/config nimmt keine Geheimnisfelder entgegen",
        "verboten = sorted(k for k in body if k in GEHEIM_FELDER)" in panel)
# Per AST statt per Textsuche: ein Docstring, der das schlechte Muster ZITIERT, ist kein
# Verstoss. Die erste Fassung dieser Pruefung schlug genau darauf an — Fehlalarm.
def _dump_in_open(quelle):
    """json.dump(..., open(...)) als AUFRUF finden, nicht als Text."""
    treffer = []
    for knoten in ast.walk(ast.parse(quelle)):
        if not isinstance(knoten, ast.Call):
            continue
        f = knoten.func
        if not (isinstance(f, ast.Attribute) and f.attr == "dump"
                and isinstance(f.value, ast.Name) and f.value.id == "json"):
            continue
        if len(knoten.args) >= 2 and isinstance(knoten.args[1], ast.Call) \
                and isinstance(knoten.args[1].func, ast.Name) and knoten.args[1].func.id == "open":
            treffer.append(knoten.lineno)
    return treffer


_dumps = _dump_in_open(panel)
r.check("JSON wird atomar geschrieben (kein truncate-dann-schreiben)",
        "def schreibe_json" in panel and "os.replace(tmp, pfad)" in panel and not _dumps,
        f"json.dump(..., open(...)) in Zeile {_dumps}" if _dumps else "")

# Der Generator haengte an einen Meilenstein ohne Aufgaben "— — erledigt" an: eine leere
# Quote plus das Wort "erledigt". Ein offener Meilenstein las sich damit als fertiger.
_bl = (ROOT / "backlog" / "README.md").read_text(encoding="utf-8")
r.check("Backlog-Index behauptet nichts Erledigtes ohne Aufgaben",
        "— — erledigt" not in _bl and "—  erledigt" not in _bl)
r.check("offene Meilensteine sind als offen erkennbar",
        all("☑" not in z for z in _bl.splitlines()
            if "M-1" in z and "offen" not in z.lower()) or "☐ **[M-1]" in _bl)

# Python meldet ungueltige Escape-Sequenzen (\d, \s in normalen Strings) nur als Warnung —
# sie verschwindet im Rauschen und die Datei laeuft trotzdem. In den HTML-Bloecken des Panels
# stehen JavaScript-Regexe, genau dort entsteht das leicht. Hier wird die Warnung zum Fehler.
import warnings as _warnings
_escape_fehler = []
for _py in sorted(ROOT.glob("*.py")) + sorted((ROOT / "panel").glob("*.py")) + sorted((ROOT / "scripts").glob("*.py")):
    with _warnings.catch_warnings(record=True) as _w:
        _warnings.simplefilter("always")
        try:
            compile(_py.read_text(encoding="utf-8"), str(_py), "exec")
        except SyntaxError as _e:
            _escape_fehler.append(f"{_py.name}: {_e}")
            continue
        for _warnung in _w:
            if issubclass(_warnung.category, SyntaxWarning):
                _escape_fehler.append(f"{_py.relative_to(ROOT)}:{_warnung.lineno}: {_warnung.message}")
r.check("kein Python-Quelltext erzeugt SyntaxWarnings", not _escape_fehler, " | ".join(_escape_fehler[:3]))

# Das Panel-Abbild muss JEDE Python-Datei aus panel/ enthalten. Beim Aufteilen in app.py und
# kern.py fiel kern.py zunaechst heraus — der Container startete mit ModuleNotFoundError,
# und das faellt erst beim Ausrollen auf, nicht in der Suite.
_dockerfile = (ROOT / "panel" / "Dockerfile").read_text(encoding="utf-8")
_panel_module = sorted(p.name for p in (ROOT / "panel").glob("*.py"))
_fehlend = [m for m in _panel_module if m not in _dockerfile]
r.check("Panel-Dockerfile kopiert alle Module aus panel/", not _fehlend, ", ".join(_fehlend))

# ---- Panel-Abbild reproduzierbar (M6/B2, seit 2026-10-08)
# Bis dahin: FROM per Tag, requirements.txt mit direkten Pins ohne Prüfsummen, die
# Unterabhängigkeiten ungepinnt — zwei Bauläufe desselben Commits ergaben verschiedene Abbilder.
r.check("Panel-Dockerfile: jedes FROM per Digest gepinnt",
        all("@sha256:" in z for z in re.findall(r"^FROM\s+\S+", _dockerfile, re.M))
        and re.search(r"^FROM\s", _dockerfile, re.M) is not None)
# ---- Panel ohne root (PO 2026-10-11). Die Startprobe (scripts/_abbild_probe.sh) prüft die laufende
# uid; das hier fängt es schon in der stdlib-Suite ab, ohne Docker.
_user = re.findall(r"^USER\s+(\S+)", _dockerfile, re.M)
r.check("Panel-Dockerfile: letzte USER-Zeile ist nicht root",
        bool(_user) and _user[-1].split(":")[0] not in ("0", "root"), str(_user))
r.check("Panel-Dockerfile: /auth gehört im Abbild dem Panel-Nutzer",
        bool(_user) and re.search(r"chown " + re.escape(_user[-1]) + r" /auth\b", _dockerfile) is not None)
r.check("Panel-Dockerfile installiert mit --require-hashes",
        re.search(r"^RUN pip install [^\n]*--require-hashes -r requirements\.txt", _dockerfile, re.M)
        is not None)
_panel_req = (ROOT / "panel" / "requirements.txt").read_text(encoding="utf-8")
_bloecke = re.split(r"\n(?=[A-Za-z0-9])", _panel_req)
_ohne_hash = [b.split()[0] for b in _bloecke if b.strip() and not b.startswith("#")
              and "--hash=sha256:" not in b]
r.check("jede Paketzeile in panel/requirements.txt trägt eine Prüfsumme",
        not _ohne_hash and "==" in _panel_req, " | ".join(_ohne_hash[:5]))
_kopf = _panel_req.split("\n", 2)[:2]
r.check("panel/requirements.txt ist per `uv pip compile --universal --generate-hashes` erzeugt",
        len(_kopf) == 2 and "uv pip compile" in _kopf[1] and "--universal" in _kopf[1]
        and "--generate-hashes" in _kopf[1] and "requirements.in" in _kopf[1], " / ".join(_kopf))

# ---- TinySesam: the exact pin (with hashes) lives ONLY in panel/requirements.txt. panel/requirements.in carries a floor
# (`>=`), pyproject.toml none or a floor. An exact `==` in an input file makes the Dependabot uv resolver fail on every
# release ("tinysesam[...]==old and tinysesam==new are unsatisfiable"), so the bump never comes. Own packages only:
# the CVE floor (joserfc) and the other pins stay exact.
_SESAM = re.compile(r"^\s*\"?tinysesam(?:\[[a-z0-9,]+\])?\s*(>=|==|~=|<=|>|<)\s*(\d+\.\d+\.\d+)\"?,?\s*$", re.M)
_ver = lambda v: tuple(int(x) for x in v.split("."))
_pp_text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
_in_text = (ROOT / "panel" / "requirements.in").read_text(encoding="utf-8")
_in_sesam, _pp_sesam = _SESAM.findall(_in_text), _SESAM.findall(_pp_text)
r.check("panel/requirements.in names TinySesam exactly once, as a floor (>=), not exact",
        len(_in_sesam) == 1 and _in_sesam[0][0] == ">=", str(_in_sesam))
r.check("pyproject.toml names TinySesam at most as a floor (>=), never exact",
        all(o == ">=" for o, _ in _pp_sesam), str(_pp_sesam))
_lock = re.search(r"^tinysesam==(\d+\.\d+\.\d+) ", _panel_req, re.M)
r.check("panel/requirements.txt pins TinySesam exactly, at or above the floor of requirements.in",
        bool(_lock and _in_sesam and _ver(_lock.group(1)) >= _ver(_in_sesam[0][1])),
        "regenerate requirements.txt, command in its header")

# ---- .dockerignore liegt dort, wo Docker sie liest: im Build-KONTEXT
# Docker liest die Ignore-Liste nur im Wurzelverzeichnis des Kontexts. Bis 2026-09-24 lag sie hier
# gar nicht (bzw. neben dem Repo), gebaut wird aber aus einem Unterordner — die Liste griff nie.
# Harmlos nur, solange jedes COPY gezielt kopiert; die Prüfung macht es unabhängig davon wahr.
_kontexte = set()
for _wf in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
    _text = _wf.read_text(encoding="utf-8")
    _kontexte.update(re.findall(r"docker build\b[^\n]*?\s(\.\S*)\s*$", _text, re.M))
    _kontexte.update(re.findall(r"^\s*context:\s*(\S+)\s*$", _text, re.M))
_kontexte = {k.removeprefix("./").rstrip("/") or "." for k in _kontexte}
r.check("Build-Kontexte aus den Workflows gefunden", bool(_kontexte), "kein `docker build`/`context:`")
for _k in sorted(_kontexte):
    _ignore = ROOT / _k / ".dockerignore"
    r.check(f"{_k}/.dockerignore liegt im Build-Kontext", _ignore.is_file())
    if _ignore.is_file():
        _zeilen = {z.strip() for z in _ignore.read_text(encoding="utf-8").splitlines()}
        r.check(f"{_k}/.dockerignore hält .env und __pycache__ fern",
                {".env", "**/__pycache__"} <= _zeilen, str(sorted({".env", "**/__pycache__"} - _zeilen)))
_tot = [d for d in DATEIEN if d.endswith(".dockerignore")
        and (str(Path(d).parent) if str(Path(d).parent) != "." else ".") not in _kontexte]
r.check("keine .dockerignore außerhalb eines Build-Kontexts (sie griffe nie)", not _tot, " | ".join(_tot))

# ---- Python-Matrix: EINE Quelle, mechanisch gehalten (Kit 0.12.0, 2026-09-22)
# Bis 2026-09-22 stand die Matrix an drei Stellen — im Abbild (/opt/ci-matrix), in
# dieser ci.yml und implizit in requires-python. Gemessen am 2026-09-21 waren alle
# drei VERSCHIEDEN; jede sah für sich richtig aus, zusammen war die Zusage "wir
# testen, was wir versprechen" unbelegt. Die Quelle ist jetzt
# tests/_kit/python_matrix.json, und diese drei Prüfungen halten alles daran.
#
# Die Prüffunktionen lagen seit dem Kit-Sync in tests/_kit/, wurden aber von
# KEINEM Repo aufgerufen — gefunden beim Nachzählen am 2026-09-22. Eine Prüfung,
# die niemand ruft, ist keine.
_mx = hygiene.pruefe_python_matrix(str(ROOT), DATEIEN)
r.check("ci.yml-Matrix entspricht der geführten Python-Matrix", not _mx, " | ".join(_mx[:3]))

_rp = hygiene.pruefe_requires_python(str(ROOT))
r.check("requires-python nennt die Untergrenze der Matrix", not _rp, " | ".join(_rp[:3]))

# Die Rolling-Regel MELDET, sie ändert nichts: sonst zöge ein Python-Release die
# Flotte ungefragt mit. Sie wird erst rot, wenn das Prüfdatum in der Quelle
# verstrichen ist (naechste_pruefung) — dann ist eine Entscheidung fällig.
_rr = hygiene.pruefe_python_matrix_regel()
r.check("geführte Matrix widerspricht der Rolling-Regel nicht", not _rr, " | ".join(_rr[:3]))

# ---- cancel-in-progress darf auf dem Default-Branch nicht unbedingt greifen
# Der Schaden ist gemessen, nicht befürchtet: paperlaiss verlor am 2026-09-21 vier
# main-Läufe in 33 Sekunden, DashMyBoard drei am 2026-07-10. An einem abgebrochenen
# main-Lauf hängt hinterher kein Abbild und kein Required Check.
_cip = hygiene.pruefe_kein_abbruch_auf_default_branch(str(ROOT), DATEIEN)
r.check("kein unbedingtes cancel-in-progress auf main", not _cip, " | ".join(_cip[:3]))

# ---- Der Wächter über den Wächtern (repokit 0.13.0)
# Er meldet jede Kit-Prüfung, die ausgeliefert, aber nicht gerufen wird — genau der
# Fehler, der die Matrix-Prüfungen ein Jahr lang unbemerkt stillgelegt hätte.
# Ausnehmen ist erlaubt, aber nur mit Grund im Aufruf.
# ---- Die Ausnahmen und die Policy selbst werden geprüft (Kit 0.17.x)
# Beide gegen dieselbe Falle: eine Ausnahme oder ein Vorgabewert, den niemand ansieht,
# verdeckt irgendwann den nächsten echten Befund. `belegstellen` ist hier leer — dieses
# Repo hat kein Zitatverzeichnis; der Aufruf steht trotzdem, damit ein späterer Eintrag
# geprüft wird, statt still zu gelten.
_beleg = hygiene.pruefe_belegstellen_eng(str(ROOT), DATEIEN, [])
r.check("Belegstellen-Muster treffen keinen Code", not _beleg, " | ".join(_beleg[:3]))
_tab = hygiene.pruefe_tabelle_vollstaendig()
r.check("jede Kit-Prüfung steht in genau einer Liste", not _tab, " | ".join(_tab[:3]))
_pk = hygiene.pruefe_policy_schluessel_gelesen(POLICY)
r.check("jeder Policy-Schlüssel wird gelesen", not _pk, " | ".join(_pk[:3]))

# ---- Nichts wird von Dritten nachgeladen (Kit 0.18.0, PO-Regel 2026-09-23)
# Die Trennlinie: ein Link ist eine Tür, ein `src` ist ein Bote, den wir ungefragt
# losschicken. Die Ausnahmeliste ist LEER und soll es bleiben — eine Freigabe für eine
# Stelle, die man beseitigen könnte, wäre keine Ausnahme, sondern eine Billigung.
_fremd = hygiene.pruefe_keine_fremdressourcen(str(ROOT), DATEIEN, POLICY)
r.check("nichts wird von Dritten nachgeladen", not _fremd, " | ".join(_fremd[:3]))

# Kit 0.28 (PO 2026-10-08): jede vollständige Seite trägt ein Favicon.
_favicon = hygiene.pruefe_favicon(str(ROOT), DATEIEN, POLICY)
r.check("jede Seite hat ein Favicon", not _favicon, " | ".join(_favicon[:3]))

# ---- Wird jede Testdatei überhaupt gerufen? (Kit 0.21.0)
# Von AUSSEN gefragt: ein nicht verkabelter Hygiene-Test besteht seine eigene
# Aufruf-Prüfung dadurch, dass er schweigt. Autodiscovery (run_all+glob, pytest)
# erkennt die Prüfung und schweigt dann.
_td = hygiene.pruefe_testdateien_gerufen(str(ROOT))
r.check("jede Testdatei wird von einem Läufer gerufen", not _td, " | ".join(_td[:3]))

# ---- Veröffentlichen hängt am Tag (Kit 0.21.8)
# Ein tag-getriggerter Workflow MIT `workflow_dispatch` ist der einzige, den man vor dem Tag
# prüfen kann — und genau dort lag die Falle: der Knopf war da, aber ein Druck hätte aus einem
# BRANCH heraus ein Abbild geschoben und ein Release angelegt.
_vt = hygiene.pruefe_veroeffentlichen_am_tag(str(ROOT))
r.check("in tag-Workflows hängt jedes Veröffentlichen am Tag", not _vt, " | ".join(_vt[:3]))
# Attestation retry on the tag too (todo after the auto sprint 2026-11-22): the kit checks the form of a chain wherever
# one stands, but demands one only in the rehearsal. A Sigstore 404 on the tag would otherwise mean re-running the
# release run, so both tag jobs that attest carry three attempts with pauses (form: the kit check above).
_, _rjobs = hygiene._workflow_bloecke(release)
_versuche = {j["name"]: sum(1 for st in j["steps"] if hygiene._ATTEST_USES.search(st["text"])) for j in _rjobs}
_pausen = {j["name"]: sum(1 for st in j["steps"] if hygiene._NACH_FEHLSCHLAG.search(st["if"])
                          and hygiene._PAUSE.search(st["text"])) for j in _rjobs}
r.check("release.yml: the tag jobs attest with three attempts and two pauses (release, abbild-beglaubigen)",
        all(_versuche.get(j) == 3 and _pausen.get(j) == 2 for j in ("release", "abbild-beglaubigen", "generalprobe-beglaubigen")),
        f"{_versuche} {_pausen}")

# Kit 0.27.0: Die Worker-Zahl paralleler Läufe kommt aus `CI_KERNE`, nie aus einer Erkennung.
_pw = hygiene.pruefe_parallel_worker(str(ROOT), DATEIEN)
r.check("Worker-Zahl paralleler Läufe aus CI_KERNE", not _pw, " | ".join(_pw[:3]))

# Das Schwachstellen-Tor (Kit 0.31.0, M6/B1): audit.yml mit pip-audit existiert; deshalb GERUFEN, nicht ausgenommen.
_aw = hygiene.pruefe_audit_workflow(str(ROOT), DATEIEN)
r.check("Schwachstellen-Tor existiert und ist scharf", not _aw, " | ".join(_aw[:3]))

# Kit 0.35.0 (T-16): Textprüfung (tote Links und Anker, Frontmatter) und der Text-Schnellweg
# (verdrahtet in scripts/check.sh, Erlaubnisliste nur verengt).
_tx = hygiene.pruefe_texte(str(ROOT), [d for d in DATEIEN if d.endswith(".md")])
r.check("Texte: Links, Anker, Frontmatter", not _tx, " | ".join(_tx[:3]))
_nt = hygiene.pruefe_nur_text(str(ROOT))
r.check("Text-Schnellweg verdrahtet, Erlaubnisliste nur verengt", not _nt, " | ".join(_nt[:3]))

_ng = hygiene.pruefe_kit_prueffunktionen_gerufen(str(ROOT), ausgenommen={
    "pruefe_extras_imports":
        "kein CI-Job ohne Extras (`minimal`) — die Suite läuft immer mit allen Extras, ein ungeschützter Extra-Import kann hier nicht brechen (Kit 0.24.0, T-9)",
})
r.check("jede Kit-Prüfung wird gerufen oder ist begründet ausgenommen",
        not _ng, " | ".join(_ng[:3]))

# Kit 0.22.0 (M-1, Stufe 3): Hat jede Prüfung davor etwas GESEHEN? Eine Prüfung über eine
# leere Menge ist immer grün. Muss als LETZTE laufen, sie wertet die Fallzahlen davor aus.
_ns = hygiene.pruefe_etwas_gesehen()
r.check("jede Kit-Prüfung hat etwas gesehen (keine lief über eine leere Menge)",
        not _ns, " | ".join(_ns[:3]))

sys.exit(r.done())
