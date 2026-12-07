#!/usr/bin/env python3
"""Oversized page images in the Paperless image: read (pikepdf), fit (scale matrix), render (Ghostscript) — T-35.

Runs where the step runs — in the Paperless image with pikepdf, PIL, gs and qpdf; the stdlib suite has none of them:

  docker run --rm --entrypoint python3 -v "$PWD/tests:/tests:ro" -v "$PWD/deploy:/deploy:ro" \\
      ghcr.io/paperless-ngx/paperless-ngx:<version> /tests/abbild_pagefit.py

The test builds its own PDFs: a scan image with a black frame along its edges, drawn the way the broken scan app did
(2811 × 4167 px at 200 dpi on an A4 page, so the frame lies outside the page), with and without an invisible text
layer, mixed with right pages, rotated, with a CropBox, a digital page with an oversized background, a scanner PDF
and a typeset PDF. Checked: oversized pages are fitted (the rendered page shows the frame on every side), the text
layer moves with the image, everything else stays byte for byte, the image data is byte-equal, the result is
deterministic, and the step works through vorab.py and stays out when switched off or for files that are no PDF.
"""
from __future__ import annotations

import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _kit.report import Report  # noqa: E402

VORAB = Path(os.environ.get("VORAB", "/deploy/vorab"))
spec = importlib.util.spec_from_file_location("pagefit", VORAB / "pagefit.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

r = Report("Abbild-Test — oversized page images (pikepdf, Ghostscript)")
r.check("gs and qpdf present (else this test is worthless)", bool(shutil.which("gs") and shutil.which("qpdf")))
try:
    import pikepdf
    from PIL import Image, ImageDraw
except ImportError as e:
    r.check("pikepdf and PIL in the Paperless image", False, repr(e))
    sys.exit(r.done())

A4 = (595, 842)
HARU = (1012, 1500, -208.5, 0)          # 2811 × 4167 px at 200 dpi, centred left/right, standing on the bottom edge
WORDS = "Sehr geehrte Frau Mustermann, anbei erhalten Sie die Abrechnung für das Jahr 2025. "


def scan_jpeg(w=2811, h=4167, frame=110):
    """A grey JPEG: white sheet, black frame along every edge, a grey block in the middle."""
    img = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, h - 1], outline=0, width=frame)
    d.rectangle([w // 3, h // 3, 2 * w // 3, h // 2], fill=128)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=60)
    return buf.getvalue(), w, h


JPEG = scan_jpeg()


def build(path, pages):
    """A PDF from page specs: media, crop, rotate, image (w, h, x, y in pt), text (None|invisible|visible), annot."""
    pdf = pikepdf.new()
    for spec_ in pages:
        media = spec_.get("media", (0, 0) + A4)
        pdf.add_blank_page(page_size=(media[2] - media[0], media[3] - media[1]))
        page = pdf.pages[-1]
        page.obj.MediaBox = pikepdf.Array(media)
        if spec_.get("crop"):
            page.obj.CropBox = pikepdf.Array(spec_["crop"])
        if spec_.get("rotate"):
            page.obj.Rotate = spec_["rotate"]
        res = pikepdf.Dictionary()
        ops = []
        if spec_.get("image"):
            data, pw, ph = JPEG
            im = pikepdf.Stream(pdf, data, Type=pikepdf.Name.XObject, Subtype=pikepdf.Name.Image, Width=pw, Height=ph,
                                ColorSpace=pikepdf.Name.DeviceGray, BitsPerComponent=8, Filter=pikepdf.Name.DCTDecode)
            res.XObject = pikepdf.Dictionary(Im0=im)
            w, h, x, y = spec_["image"]
            ops.append(f"q {w} 0 0 {h} {x} {y} cm /Im0 Do Q")
        if spec_.get("text"):
            res.Font = pikepdf.Dictionary(F1=pikepdf.Dictionary(Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1,
                                                                 BaseFont=pikepdf.Name.Helvetica))
            mode = 3 if spec_["text"] == "invisible" else 0
            x0 = spec_["image"][2] + 40 if spec_.get("image") else 40
            ops.append(f"BT {mode} Tr /F1 11 Tf {x0} 1400 Td (LEFTEDGE) Tj ET")
            for i in range(12):
                ops.append(f"BT {mode} Tr /F1 11 Tf 60 {700 - 20 * i} Td ({WORDS}) Tj ET")
        if spec_.get("annot"):
            page.obj.Annots = pdf.make_indirect(pikepdf.Array([pikepdf.Dictionary(
                Type=pikepdf.Name.Annot, Subtype=pikepdf.Name.Link, Rect=[100, 100, 200, 120], Border=[0, 0, 0])]))
        page.obj.Resources = res
        data = "\n".join(ops).encode("latin-1")
        if spec_.get("hex"):        # an older encoding a writer that decodes streams would turn into Flate
            page.obj.Contents = pikepdf.Stream(pdf, data.hex().encode() + b">", Filter=pikepdf.Name.ASCIIHexDecode)
        else:
            page.obj.Contents = pdf.make_stream(data)
    pdf.save(path, deterministic_id=True, compress_streams=not any(p.get("hex") for p in pages),
             stream_decode_level=pikepdf.StreamDecodeLevel.none)


def images(path):
    """Raw bytes of every image stream (not decoded: byte-equal means not re-encoded)."""
    with pikepdf.open(path) as pdf:
        return sorted(o.read_raw_bytes() for o in pdf.objects
                      if isinstance(o, pikepdf.Stream) and o.get("/Subtype") == "/Image")


def contents(path, raw=True):
    """Per page the bytes of its content streams (raw: as stored, else decoded)."""
    with pikepdf.open(path) as pdf:
        out = []
        for page in pdf.pages:
            c = page.obj.Contents
            out.append([s.read_raw_bytes() if raw else s.read_bytes() for s in (c if isinstance(c, pikepdf.Array) else [c])])
        return out


def rotate(path):
    with pikepdf.open(path) as pdf:
        return [int(p.obj.get("/Rotate", 0)) for p in pdf.pages]


def frame_visible(path, page=1, dpi=40):
    """Does the rendered page show ink in a band along each of its four edges (left, right, bottom, top)?

    Rendered as a viewer shows it (CropBox). A band leaves out the corners, so the bottom frame does not count as
    left or right."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp, "p.pgm")
        subprocess.run(["gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", "-sDEVICE=pgmraw", f"-r{dpi}", "-dUseCropBox",
                        f"-dFirstPage={page}", f"-dLastPage={page}", "-o", str(out), str(path)],
                       check=True, capture_output=True, timeout=120)
        w, h, px = P._neighbour("leerseiten").pgm_lesen(out.read_bytes())
    bw, bh = max(2, int(w * 0.06)), max(2, int(h * 0.06))

    def ink(x0, x1, y0, y1):
        return any(px[y * w + x] < 80 for y in range(y0, y1) for x in range(x0, x1))
    # PGM rows run from the top
    return (ink(0, bw, h // 5, h - h // 5), ink(w - bw, w, h // 5, h - h // 5),
            ink(w // 5, w - w // 5, h - bh, h), ink(w // 5, w - w // 5, 0, bh))


def text_spans(path, page=1):
    """(text, x0) of the words Ghostscript extracts — the invisible layer included."""
    out = subprocess.run(["gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", "-sDEVICE=txtwrite", "-dTextFormat=0",
                          f"-dFirstPage={page}", f"-dLastPage={page}", "-o", "-", str(path)],
                         capture_output=True, text=True, timeout=120).stdout
    spans = []
    for m in re.finditer(r'<span bbox="(-?[\d.]+) [^"]*"[^>]*>(.*?)</span>', out, re.S):
        spans.append(("".join(re.findall(r'<char [^>]*c="([^"]*)"', m.group(2))), float(m.group(1))))
    return spans, out


def union_after(path):
    """Per page: how far the images reach beyond the visible box after the step (0 = inside)."""
    with pikepdf.open(path) as pdf:
        res = []
        for page in pdf.pages:
            def xobject(res_, name):
                xo = res_.get("/XObject") if res_ is not None else None
                x = xo.get(str(name)) if xo is not None else None
                return None if x is None else (str(x.get("/Subtype", "")), list(x.get("/Matrix", [1, 0, 0, 1, 0, 0])),
                                               x, x.get("/Resources"))
            ops = (lambda o, _p=page.obj: ((list(a), str(b)) for a, b in pikepdf.parse_content_stream(_p if o is None else o)))
            c = P.page_content(ops, xobject, lambda v: 0, page.obj.get("/Resources"))
            media = P.normal_box(page.obj.MediaBox)
            box = P.intersect(media, P.normal_box(page.obj.CropBox)) if "/CropBox" in page.obj else media
            u = P.rect_of([p for q in c["images"] for p in ((q[0], q[1]), (q[2], q[3]))]) if c["images"] else box
            res.append(round(P.overflow(u, box), 4))
        return res


with tempfile.TemporaryDirectory() as td:
    td = Path(td)

    # ---- the case from the field: oversized scan with an invisible text layer
    a = td / "a.pdf"
    build(a, [{"image": HARU, "text": "invisible"}])
    r.check("Before: the rendered page misses the frame left, right and top (only a cut is shown)",
            frame_visible(a) == (False, False, True, False), str(frame_visible(a)))
    img_before, cont_before = images(a), contents(a)
    msg = P.fit_pdf(str(a))
    r.check("Oversized scan with text layer → fitted, reason in the message",
            msg.startswith("1 of 1 pages fitted: 1 (image 1012×1500 pt on a 595×842 pt page, scaled to 56%)"), msg)
    r.check("After: the frame shows on all four sides (the whole sheet)", frame_visible(a) == (True, True, True, True),
            str(frame_visible(a)))
    r.check("Image data byte-equal (no re-encoding)", images(a) == img_before and len(img_before) == 1)
    after, decoded = contents(a)[0], contents(a, raw=False)[0]
    r.check("Old content stream kept byte for byte, wrapped by q … cm and Q",
            len(after) == 3 and after[1] == cont_before[0][0] and after[0].startswith(b"q 0.561333 0 0 0.561333 ")
            and decoded[0].rstrip().endswith(b"cm") and decoded[2].strip() == b"Q", str([x[:60] for x in decoded]))
    spans, raw = text_spans(a)
    left = [x for t, x in spans if "LEFTEDGE" in t]
    r.check("The invisible text layer moved with the image (a word left of the page now lies on it)",
            len(left) == 1 and 0 <= left[0] < 100, f"{left} {raw[:300]}")
    r.check("Images inside the page after the step", union_after(a) == [0.0], str(union_after(a)))
    r.check("Result is a valid PDF (qpdf --check)", subprocess.run(["qpdf", "--check", str(a)], capture_output=True).returncode == 0)
    again = a.read_bytes()
    msg2 = P.fit_pdf(str(a))
    r.check("Second run changes nothing", msg2.startswith("no oversized page image") and a.read_bytes() == again, msg2)

    # ---- without text layer, deterministic
    b1, b2 = td / "b1.pdf", td / "b2.pdf"
    build(b1, [{"image": HARU}])
    shutil.copy(b1, b2)
    P.fit_pdf(str(b1))
    time.sleep(1.5)             # a writer that derives the file ID from the clock would differ now
    P.fit_pdf(str(b2))
    r.check("Oversized scan without text layer → fitted", frame_visible(b1) == (True, True, True, True))
    r.check("Deterministic: same input, byte-equal result", b1.read_bytes() == b2.read_bytes())

    # ---- several pages, mixed: right scan, oversized, typeset page, oversized with text, digital with background
    m = td / "m.pdf"
    build(m, [{"image": (595, 842, 0, 0)}, {"image": HARU}, {"text": "visible"},
              {"image": HARU, "text": "invisible", "hex": True}, {"image": HARU, "text": "visible"}])
    cont_before, img_before = contents(m), images(m)
    msg = P.fit_pdf(str(m))
    cont_after = contents(m)
    r.check("Mixed: only the oversized scan pages 2 and 4 are fitted",
            msg.startswith("2 of 5 pages fitted: 2 (") and ", 4 (" in msg, msg)
    r.check("Mixed: right scan, typeset page and digital page keep their content streams",
            [cont_after[i] for i in (0, 2, 4)] == [cont_before[i] for i in (0, 2, 4)])
    r.check("Mixed: pages 2 and 4 wrapped around their old stream, stored bytes kept (page 4: ASCIIHex, not recoded)",
            all(len(cont_after[i]) == 3 and cont_after[i][1] == cont_before[i][0] for i in (1, 3))
            and cont_before[3][0].endswith(b">"))
    r.check("Mixed: frame visible on the fitted pages 2 and 4", frame_visible(m, 2) == frame_visible(m, 4)
            == (True, True, True, True), f"{frame_visible(m, 2)} {frame_visible(m, 4)}")
    r.check("Mixed: image data byte-equal", images(m) == img_before and len(img_before) == 4)
    r.check("Mixed: digital page with oversized background stays (visible text)", "5 digital page" in P.fit_pdf(str(m)))

    # ---- /Rotate 90: the page is turned for display, the geometry is the same
    t = td / "t.pdf"
    build(t, [{"image": HARU, "rotate": 90}, {"image": (595, 842, 0, 0), "rotate": 90}])
    cont_before = contents(t)
    msg = P.fit_pdf(str(t))
    r.check("/Rotate 90: oversized page fitted, right page stays", msg.startswith("1 of 2 pages fitted: 1 (")
            and contents(t)[1] == cont_before[1], msg)
    r.check("/Rotate 90 kept", rotate(t) == [90, 90], str(rotate(t)))
    r.check("/Rotate 90: frame on all four sides of the turned page", frame_visible(t) == (True, True, True, True),
            str(frame_visible(t)))

    # ---- CropBox other than MediaBox
    c1 = td / "c1.pdf"
    build(c1, [{"media": (0, 0, 700, 950), "crop": (50, 54, 645, 896), "image": (700, 950, 0, 0)}])
    before = c1.read_bytes()
    msg = P.fit_pdf(str(c1))
    r.check("CropBox crops a scan that fits the sheet → deliberate, byte-equal", c1.read_bytes() == before
            and "on purpose" in msg, msg)
    c2 = td / "c2.pdf"
    build(c2, [{"media": (0, 0, 700, 950), "crop": (50, 54, 645, 896), "image": (1012, 1500, -156, -275)}])
    msg = P.fit_pdf(str(c2))
    r.check("Image beyond the sheet with a CropBox → fitted into the CropBox", msg.startswith("1 of 1 pages fitted")
            and union_after(c2) == [0.0], f"{msg} {union_after(c2)}")
    r.check("CropBox: frame visible on all four sides", frame_visible(c2) == (True, True, True, True),
            str(frame_visible(c2)))
    with pikepdf.open(c2) as pdf:
        r.check("CropBox and MediaBox kept", [float(v) for v in pdf.pages[0].obj.CropBox] == [50, 54, 645, 896]
                and [float(v) for v in pdf.pages[0].obj.MediaBox] == [0, 0, 700, 950])

    # ---- never touched, byte for byte
    scanner = td / "scanner.pdf"
    Image.new("L", (1654, 2339), 250).save(scanner, "PDF", resolution=200)          # A4 at 200 dpi, as a scanner
    ps = td / "s.ps"
    ps.write_text("%!PS\n<< /PageSize [595 842] >> setpagedevice\n/Helvetica findfont 11 scalefont setfont\n"
                  "60 780 moveto (Rechnung 2025-0815) show\nshowpage\n")
    digital = td / "digital.pdf"
    subprocess.run(["gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", "-sDEVICE=pdfwrite", "-o", str(digital), str(ps)],
                   check=True, capture_output=True)
    annot = td / "annot.pdf"
    build(annot, [{"image": HARU, "annot": True}])
    for name, path, word in (("Scanner PDF (image = page)", scanner, "image within the page"),
                             ("Typeset PDF (no image)", digital, "no image"),
                             ("Page with annotations", annot, "annotations")):
        before = path.read_bytes()
        msg = P.fit_pdf(str(path))
        r.check(f"{name} → byte-equal", path.read_bytes() == before and word in msg, msg)
    e0, enc = td / "e0.pdf", td / "enc.pdf"
    build(e0, [{"image": HARU}])
    subprocess.run(["qpdf", "--encrypt", "", "owner", "256", "--", str(e0), str(enc)], check=True)
    before = enc.read_bytes()
    r.check("Encrypted → byte-equal", "verschlüsselt" in P.fit_pdf(str(enc)) and enc.read_bytes() == before)
    sig = td / "sig.pdf"
    build(sig, [{"image": HARU}])
    sig.write_bytes(sig.read_bytes() + b"%% /ByteRange [0 1 2 3]\n")
    before = sig.read_bytes()
    r.check("Signed → byte-equal", "signiert" in P.fit_pdf(str(sig)) and sig.read_bytes() == before)

    # ---- as Paperless calls it: vorab.py with DOCUMENT_WORKING_PATH; switched off; files that are no PDF
    def vorab(path, config):
        return subprocess.run([sys.executable, str(VORAB / "vorab.py")], capture_output=True, text=True, timeout=600,
                              env={**os.environ, "DOCUMENT_WORKING_PATH": str(path), "CLASSIFY_CONFIG": str(config)})
    v = td / "v.pdf"
    build(v, [{"image": HARU, "text": "invisible"}, {"image": (595, 842, 0, 0)}])
    run = vorab(v, td / "none.json")
    r.check("Entry vorab.py: page 1 fitted, exit 0, message in the log", run.returncode == 0
            and "pagefit: 1 of 2 pages fitted: 1 (" in run.stdout and frame_visible(v) == (True, True, True, True),
            run.stdout[-400:] + run.stderr[-400:])
    r.check("Entry vorab.py: pagefit runs before leerseiten and ausrichtung",
            0 <= run.stdout.find("pagefit:") < run.stdout.find("leerseiten:") < run.stdout.find("ausrichtung:"),
            run.stdout[-400:])
    off = td / "off.json"
    off.write_text('{"fit_oversized_pages": false, "leerseiten_entfernen": false, "kopfueber_drehen": false}')
    k = td / "k.pdf"
    build(k, [{"image": HARU}])
    before = k.read_bytes()
    run = vorab(k, off)
    r.check("fit_oversized_pages: false → byte-equal", run.returncode == 0 and k.read_bytes() == before, run.stdout[-200:])
    jpg = td / "photo.jpg"
    jpg.write_bytes(JPEG[0])
    eml = td / "mail.eml"
    eml.write_bytes(b"From: a@example.org\r\nTo: b@example.org\r\nSubject: Test\r\n\r\nHallo\r\n")
    for path in (jpg, eml):
        before = path.read_bytes()
        run = subprocess.run([sys.executable, str(VORAB / "pagefit.py")], capture_output=True, text=True, timeout=60,
                             env={**os.environ, "DOCUMENT_WORKING_PATH": str(path)})
        r.check(f"{path.suffix}: no PDF → byte-equal, silent, exit 0", run.returncode == 0 and path.read_bytes() == before
                and "pagefit" not in run.stdout + run.stderr, run.stdout + run.stderr)
    broken = td / "broken.pdf"
    broken.write_bytes(b"%PDF-1.4\n1 0 obj << /Type /Catalog >>\nthis is not a pdf\n")
    before = broken.read_bytes()
    run = subprocess.run([sys.executable, str(VORAB / "pagefit.py")], capture_output=True, text=True, timeout=60,
                         env={**os.environ, "DOCUMENT_WORKING_PATH": str(broken)})
    r.check("Broken PDF → exit 0, unchanged, error in the log", run.returncode == 0 and broken.read_bytes() == before
            and "pagefit: error" in run.stderr, run.stdout + run.stderr)
    r.check("No helper file left behind", not list(td.glob("*.paperlaiss")))

sys.exit(r.done())
