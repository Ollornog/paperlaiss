#!/usr/bin/env python3
"""Fachtest: deploy/vorab/pagefit.py — the decision whether a scanned page image lies larger than its page (T-35).

Reading real PDFs (pikepdf) runs in the Paperless image (`tests/abbild_pagefit.py`); here the pure parts: following
the transformation matrix through q/Q, cm, clips and form XObjects, the coverage, the decision per page, the matrix
that fits the image, the content streams around the old content, the switch in the config and the place in vorab.py.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from _kit.report import Report  # noqa: E402

spec = importlib.util.spec_from_file_location("pagefit", ROOT / "deploy" / "vorab" / "pagefit.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

r = Report("Fachtest — deploy/vorab/pagefit.py")

A4 = [0, 0, 595, 842]


class S(str):
    """A string operand (the byte length counts as text)."""


def content(*streams, xobjects=None):
    """A page from operator lists: streams[0] is the page, xobjects maps a name to (subtype, matrix, stream index)."""
    xobjects = xobjects or {}

    def ops(obj):
        return iter(streams[0 if obj is None else obj])

    def xobject(res, name):
        x = xobjects.get(name)
        return None if x is None else (x[0], x[1], x[2], None)
    return P.page_content(ops, xobject, lambda v: len(v) if isinstance(v, S) else 0)


def draw(w, h, x=0, y=0, name="/Im0"):
    return [([], "q"), ([w, 0, 0, h, x, y], "cm"), ([name], "Do"), ([], "Q")]


IMG = {"/Im0": ("/Image", None, None)}
INVISIBLE = [([], "BT"), ([3], "Tr"), ([S("Sehr geehrte Frau Mustermann, " * 20)], "Tj"), ([], "ET")]
VISIBLE = [([], "BT"), ([0], "Tr"), ([S("Sehr geehrte Frau Mustermann, " * 20)], "Tj"), ([], "ET")]

# ---- geometry
c = content(draw(1012, 1500, -208.5, 0), xobjects=IMG)
r.check("Image rectangle from the matrix (scan app: 2811 × 4167 px at 200 dpi on A4)",
        c["images"] == [(-208.5, 0.0, 803.5, 1500.0)], str(c["images"]))
c = content([([0.5, 0, 0, 0.5, 10, 20], "cm")] + draw(100, 200), xobjects=IMG)
r.check("cm multiplies onto the current matrix (outer scale applies to the inner placement)",
        c["images"] == [(10.0, 20.0, 60.0, 120.0)], str(c["images"]))
c = content([([], "q"), ([2, 0, 0, 2, 0, 0], "cm"), ([], "Q")] + draw(100, 100), xobjects=IMG)
r.check("Q restores the matrix", c["images"] == [(0.0, 0.0, 100.0, 100.0)], str(c["images"]))
c = content([([0, 1, -1, 0, 595, 0], "cm")] + draw(842, 595), xobjects=IMG)
r.check("A rotated placement gives the rotated rectangle", c["images"] == [(0.0, 0.0, 595.0, 842.0)], str(c["images"]))
c = content([([0, 0, 595, 842], "re"), ([], "W"), ([], "n")] + draw(1012, 1500, -208.5, 0), xobjects=IMG)
r.check("A rectangular clip cuts the image (an app that crops with a clip path)",
        c["images"] == [(0.0, 0.0, 595.0, 842.0)], str(c["images"]))
c = content([([], "q"), ([0, 0, 10, 10], "re"), ([], "W"), ([], "n"), ([], "Q")] + draw(1012, 1500, -208.5, 0),
            xobjects=IMG)
r.check("The clip ends with Q", c["images"] == [(-208.5, 0.0, 803.5, 1500.0)], str(c["images"]))
c = content([([0, 0, 595, 842], "re"), ([], "W"), ([], "n"), ([], "q"), ([], "Q")] + draw(1012, 1500, -208.5, 0),
            xobjects=IMG)
r.check("A clip set before q … Q stays in force after Q", c["images"] == [(0.0, 0.0, 595.0, 842.0)], str(c["images"]))
c = content([([0, 0, 595, 842], "re"), ([], "f")] + draw(1012, 1500, -208.5, 0), xobjects=IMG)
r.check("A filled rectangle without W is no clip", c["images"] == [(-208.5, 0.0, 803.5, 1500.0)], str(c["images"]))
c = content([([2, 0, 0, 2, 0, 0], "cm"), (["/Fm0"], "Do")], draw(300, 400),
            xobjects={"/Fm0": ("/Form", [1, 0, 0, 1, 5, 5], 1), "/Im0": ("/Image", None, None)})
r.check("Form XObject: its /Matrix and the page matrix apply", c["images"] == [(10.0, 10.0, 610.0, 810.0)],
        str(c["images"]))
c = content([([1012, 0, 0, 1500, -208.5, 0], "cm"), ([None], "INLINE IMAGE")])
r.check("Inline image counts like an image XObject", c["images"] == [(-208.5, 0.0, 803.5, 1500.0)], str(c["images"]))
c = content(INVISIBLE + VISIBLE[:2] + [([[S("ab"), -120, S("cde")]], "TJ"), ([], "ET")])
r.check("Text: render mode 3 is invisible, TJ counts its strings", c["invisible"] == 600 and c["visible"] == 5,
        f"{c['visible']}/{c['invisible']}")
c = content([([], "Q"), ([], "Q"), ([], "q"), ([], "Q")])
r.check("Q without q on the page is counted (the fix absorbs it)", c["underflow"] == 2, str(c["underflow"]))
c = content(draw(100, 100), xobjects={})
r.check("Unknown XObject name is skipped", c["images"] == [], str(c["images"]))

r.check("Coverage: whole page", P.coverage([(-208.5, 0, 803.5, 1500)], (0, 0, 595, 842)) == 1.0)
r.check("Coverage: left half", abs(P.coverage([(0, 0, 297.5, 842)], (0, 0, 595, 842)) - 0.5) < 0.03)
r.check("Coverage: union, not sum", abs(P.coverage([(0, 0, 297.5, 842)] * 3, (0, 0, 595, 842)) - 0.5) < 0.03)
r.check("Overhang: largest side as share of the box",
        abs(P.overflow((-208.5, 0, 803.5, 1500), (0, 0, 595, 842)) - 658 / 842) < 1e-9)
r.check("Overhang: inside → 0", P.overflow((10, 10, 500, 800), (0, 0, 595, 842)) == 0.0)

s, tx, ty = P.fit_matrix((-208.5, 0, 803.5, 1500), (0, 0, 595, 842))
r.check("Fit: one factor (aspect ratio kept), limited by the height here", abs(s - 842 / 1500) < 1e-12, str(s))
fitted = (s * -208.5 + tx, s * 0 + ty, s * 803.5 + tx, s * 1500 + ty)
r.check("Fit: the image lands inside the page, centred",
        fitted[1] > -1e-9 and fitted[3] < 842 + 1e-9 and abs(fitted[0] - (595 - fitted[2])) < 1e-9 and fitted[0] >= 0,
        str(fitted))
r.check("Fit: never enlarged", P.fit_matrix((100, 100, 200, 200), (0, 0, 595, 842))[0] == 1.0)
s, tx, ty = P.fit_matrix((10, 20, 1210, 1720), (50, 60, 545, 760))
f = (s * 10 + tx, s * 20 + ty, s * 1210 + tx, s * 1720 + ty)
r.check("Fit: into an offset box (CropBox), touching top and bottom, centred left and right",
        abs(f[1] - 60) < 1e-9 and abs(f[3] - 760) < 1e-9 and abs((f[0] - 50) - (545 - f[2])) < 1e-9 and f[0] >= 50, str(f))

# ---- decision per page
m, why = P.decide(content(draw(1012, 1500, -208.5, 0) + INVISIBLE, xobjects=IMG), A4)
r.check("Oversized scan with invisible text layer → fit, reason names the sizes",
        m is not None and "1012×1500 pt on a 595×842 pt page" in why and "scaled to 56%" in why, why)
m, why = P.decide(content(draw(1012, 1500, -208.5, 0), xobjects=IMG), A4)
r.check("Oversized scan without text layer → fit", m is not None, why)
m, why = P.decide(content(draw(595, 842), xobjects=IMG), A4)
r.check("Scan that fits the page → stays", m is None and why == "image within the page", why)
m, why = P.decide(content(draw(615, 862, -10, -10), xobjects=IMG), A4)
r.check("Small overhang (scanner edge, 10 pt) → stays", m is None and "overhang" in why, why)
m, why = P.decide(content(draw(1012, 1500, -208.5, 0) + VISIBLE, xobjects=IMG), A4)
r.check("Digital page with an oversized background and visible text → stays", m is None and "digital page" in why, why)
m, why = P.decide(content(draw(150, 150, 500, 760), xobjects=IMG), A4)
r.check("Small image reaching beyond the corner (layout) → stays", m is None and why.startswith("no scan"), why)
m, why = P.decide(content(VISIBLE), A4)
r.check("Page without image → stays", m is None and why == "no image", why)
m, why = P.decide(content(draw(700, 950), xobjects=IMG), [0, 0, 700, 950], [50, 54, 645, 896])
r.check("Image fits the sheet, CropBox smaller → deliberate crop, stays", m is None and "on purpose" in why, why)
m, why = P.decide(content(draw(1012, 1500, -100, -100), xobjects=IMG), [0, 0, 700, 950], [50, 54, 645, 896])
r.check("Image beyond the sheet, CropBox smaller → fit into the CropBox", m is not None, why)
s, tx, ty = m
r.check("… and lands inside the CropBox", s * -100 + tx >= 50 - 1e-9 and s * 912 + tx <= 645 + 1e-9
        and s * -100 + ty >= 54 - 1e-9 and s * 1400 + ty <= 896 + 1e-9, str(m))
m, why = P.decide(content(draw(1012, 1500, -208.5, 0), xobjects=IMG), [595, 842, 0, 0])
r.check("Box written the other way round is normalised", m is not None, why)
m, why = P.decide(content(draw(1012, 1500, -208.5, 0), xobjects=IMG), A4, annotated=True)
r.check("Page with annotations → stays", m is None and "annotations" in why, why)
m, why = P.decide(content(draw(1012, 1500, -208.5, 0), xobjects=IMG), [0, 0, 0, 0])
r.check("Empty page box → stays", m is None and why == "empty page box", why)
m, why = P.decide(content([([0, 0, 595, 842], "re"), ([], "W"), ([], "n")] + draw(1012, 1500, -208.5, 0), xobjects=IMG), A4)
r.check("Oversized image clipped to the page → stays (nothing is cut off)", m is None and why == "image within the page", why)

# ---- content streams
pre, post = P.wrap(842 / 1500, 130.4675, 0)
r.check("Prefix: q, one scale for x and y, translation, cm", pre == b"q 0.561333 0 0 0.561333 130.4675 0 cm\n", pre)
r.check("Suffix: Q on its own line", post == b"\nQ\n")
r.check("Prefix absorbs Q without q of the page", P.wrap(0.5, 1, 2, underflow=2)[0].endswith(b"cm\nq\nq\n"))
r.check("Numbers: deterministic, no -0", P.num(-0.0000001) == "0" and P.num(12.5) == "12.5" and P.num(3) == "3")

with tempfile.TemporaryDirectory() as tmp:
    r.check("Switch: without config on", P.enabled(tmp) is True)
    Path(tmp, "classify-config.json").write_text(json.dumps({"leerseiten_entfernen": False}))
    r.check("Switch: config without the key → on", P.enabled(tmp) is True)
    Path(tmp, "classify-config.json").write_text(json.dumps({"fit_oversized_pages": False}))
    r.check("Switch: fit_oversized_pages false → off", P.enabled(tmp) is False)
    Path(tmp, "classify-config.json").write_text("{broken")
    r.check("Switch: broken config → on (as the other steps)", P.enabled(tmp) is True)
    Path(tmp, "classify-config.json").write_text("[]")
    r.check("Switch: config that is no object → on", P.enabled(tmp) is True)

vorab = (ROOT / "deploy/vorab/vorab.py").read_text(encoding="utf-8")
r.check("vorab.py runs the step before the blank pages and the turning",
        re.search(r'SCHRITTE = \("mailbilder.py", "pagefit.py", "leerseiten.py", "ausrichtung.py"\)', vorab) is not None)
r.check("pagefit.py is executable", os.access(ROOT / "deploy/vorab/pagefit.py", os.X_OK))
classify = (ROOT / "classify.py").read_text(encoding="utf-8")
r.check("classify.py carries the default (the panel shows and saves it)", '"fit_oversized_pages": True' in classify)
sys.exit(r.done())
