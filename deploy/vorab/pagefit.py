#!/usr/bin/env python3
"""paperlaiss — pre-consume step: fit a scanned page image that is placed larger than its page (backlog T-35).

Some scan apps export a PDF whose page is A4 (595 × 842 pt) while the scanned image on it is drawn at the wrong
resolution, e.g. 2811 × 4167 px at 200 dpi ≈ 1012 × 1500 pt. Every viewer, Paperless included, then shows only a cut
of the sheet: left, right and top are missing, although the full image is in the file. Seen with a mobile scan app
(PDF producer "Haru Free PDF Library"); other exports of the same app were right. The detection does not rely on the
producer name: it reads the page's content stream and computes where every image lands (current transformation
matrix, rectangular clips, form XObjects, inline images).

A page is fitted when all of this holds:
- its images cover at least MIN_COVER of the visible page (a scan, not a logo or a photo in a layout),
- it shows less than MAX_VISIBLE_TEXT bytes of visible text (the invisible OCR layer of a scan app does not count —
  render mode 3/7 — a digital page with an oversized background keeps its layout),
- the images reach beyond the visible page box by more than MIN_OVERFLOW of its width or height on some side,
- and, when the CropBox is smaller than the MediaBox, the images reach beyond the MediaBox too (an image that fits the
  sheet but not the CropBox is a deliberate crop and stays).

The fix wraps the page's content in `q s 0 0 s tx ty cm … Q`: the whole content — image and text layer alike — is
scaled by one factor s (aspect ratio kept, never enlarged) and centred in the visible box (CropBox ∩ MediaBox). The
image data stays byte for byte as it was (no re-encoding); only a new, small content stream is added before and after
the old one. /Rotate, boxes and every other page are left as they are. The result is deterministic (same input, same
file), so Paperless still recognises a duplicate by its checksum.

Never touched: files that are no PDF, encrypted or signed PDFs (a signature would break), PDFs with embedded files
(e-invoice), pages with annotations (they would no longer line up). The step ends ALWAYS with 0 and replaces the
working copy only at the end and atomically: an error or a missing pikepdf leaves the PDF as it was.

On and off with `fit_oversized_pages` in classify-config.json (default: on). Runs before leerseiten.py and
ausrichtung.py, so that those render the whole sheet, not the visible cut. Needs pikepdf (part of the Paperless image,
it comes with OCRmyPDF); the geometry below is plain Python and tested without it.
"""
import importlib.util
import json
import os
import sys

MIN_COVER = 0.6                 # share of the visible page covered by images (as the scan rule of classify.py)
MAX_VISIBLE_TEXT = 400          # bytes of visible text from which a page counts as digital (as classify.py)
MIN_OVERFLOW = 0.05             # images reach this share of the box width/height beyond it on some side
GRID = 40                       # coverage is counted on a GRID × GRID raster (union of the images, not their sum)
MAX_DEPTH = 6                   # nested form XObjects followed at most
CONFIG_KEY = "fit_oversized_pages"
SUFFIX = ".paperlaiss"
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def _neighbour(name):
    """leerseiten.py from the same folder (exclusions, PDF check) — one place for every step."""
    spec = importlib.util.spec_from_file_location(f"paperlaiss_{name}",
                                                  os.path.join(os.path.dirname(os.path.abspath(__file__)), f"{name}.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def enabled(folder):
    path = os.environ.get("CLASSIFY_CONFIG") or os.path.join(folder, "classify-config.json")
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f).get(CONFIG_KEY, True) is not False
    except (OSError, ValueError, AttributeError):
        return True


# ---- geometry (library-neutral, tested with plain lists of operators)

def mat_mul(m, n):
    """m × n for PDF matrices (a b c d e f): first m, then n."""
    a, b, c, d, e, f = m
    A, B, C, D, E, F = n
    return (a * A + b * C, a * B + b * D, c * A + d * C, c * B + d * D, e * A + f * C + E, e * B + f * D + F)


def apply(m, x, y):
    a, b, c, d, e, f = m
    return a * x + c * y + e, b * x + d * y + f


def rect_of(points):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def intersect(r, s):
    if r is None:
        return s
    if s is None:
        return r
    x0, y0, x1, y1 = max(r[0], s[0]), max(r[1], s[1]), min(r[2], s[2]), min(r[3], s[3])
    return (x0, y0, x0, y0) if x1 <= x0 or y1 <= y0 else (x0, y0, x1, y1)


def normal_box(box):
    x0, y0, x1, y1 = (float(v) for v in box)
    return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)


def page_content(ops, xobject, length, res=None):
    """Where the images of a page land and how much text it shows.

    `ops(obj)` yields (operands, operator name) of a content stream (`obj` None = the page), `xobject(res, name)` gives
    (subtype, matrix, stream, resources) of a named XObject or None, `length(operand)` the byte length of a string
    operand (0 for anything else). Returns a dict: `images` (list of rectangles in default user space, each already
    cut to the rectangular clip in force), `visible` and `invisible` (text bytes), `underflow` (how many `Q` of the
    page itself had no `q` — the fix has to absorb them)."""
    images, text, underflow = [], [0, 0], [0]

    def image(ctm, clip):
        r = intersect(rect_of([apply(ctm, x, y) for x, y in ((0, 0), (1, 0), (0, 1), (1, 1))]), clip)
        if r[2] > r[0] and r[3] > r[1]:
            images.append(r)

    def run(obj, res, ctm, clip, depth):
        stack, tr, path, pending = [], 0, [], False
        for operands, op in ops(obj):
            if op == "q":
                stack.append((ctm, clip, tr))
            elif op == "Q":
                if stack:
                    ctm, clip, tr = stack.pop()
                elif depth == 0:
                    underflow[0] += 1
            elif op == "cm" and len(operands) == 6:
                ctm = mat_mul(tuple(float(v) for v in operands), ctm)
            elif op == "re" and len(operands) == 4:
                x, y, w, h = (float(v) for v in operands)
                path += [apply(ctm, x, y), apply(ctm, x + w, y), apply(ctm, x, y + h), apply(ctm, x + w, y + h)]
            elif op in ("m", "l") and len(operands) == 2:
                path.append(apply(ctm, float(operands[0]), float(operands[1])))
            elif op in ("c", "v", "y") and len(operands) >= 4:
                vals = [float(v) for v in operands]
                path += [apply(ctm, vals[i], vals[i + 1]) for i in range(0, len(vals) - 1, 2)]
            elif op in ("W", "W*"):
                pending = True
            elif op in ("n", "f", "F", "f*", "S", "s", "B", "B*", "b", "b*"):
                if pending and path:
                    clip = intersect(clip, rect_of(path))       # the bounding box of the clip path: conservative
                path, pending = [], False
            elif op == "Tr" and operands:
                tr = int(float(operands[0]))
            elif op in ("Tj", "'", '"', "TJ") and operands:
                n = sum(length(x) for x in operands[0]) if op == "TJ" else length(operands[-1])
                text[1 if tr in (3, 7) else 0] += n
            elif op == "INLINE IMAGE":
                image(ctm, clip)
            elif op == "Do" and operands:
                x = xobject(res, operands[0])
                if not x:
                    continue
                kind, matrix, stream, child_res = x
                if kind == "/Image":
                    image(ctm, clip)
                elif kind == "/Form" and depth < MAX_DEPTH:
                    run(stream, child_res if child_res is not None else res,
                        mat_mul(tuple(float(v) for v in matrix), ctm), clip, depth + 1)

    run(None, res, IDENTITY, None, 0)
    return {"images": images, "visible": text[0], "invisible": text[1], "underflow": underflow[0]}


def coverage(images, box):
    """Share of the box covered by the union of the image rectangles (counted on a GRID × GRID raster)."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return 0.0
    cells = set()
    for r in images:
        i0, i1 = max(0, int((r[0] - x0) / w * GRID)), min(GRID, -int(-(r[2] - x0) / w * GRID // 1))
        j0, j1 = max(0, int((r[1] - y0) / h * GRID)), min(GRID, -int(-(r[3] - y0) / h * GRID // 1))
        cells.update((i, j) for i in range(i0, i1) for j in range(j0, j1))
    return len(cells) / GRID ** 2


def overflow(r, box):
    """How far the rectangle reaches beyond the box: the largest overhang of a side as share of the box width/height."""
    w, h = box[2] - box[0], box[3] - box[1]
    return max((box[0] - r[0]) / w, (r[2] - box[2]) / w, (box[1] - r[1]) / h, (r[3] - box[3]) / h, 0.0)


def fit_matrix(r, box):
    """(s, tx, ty): scale the rectangle by s (never up) and centre it in the box."""
    rw, rh = r[2] - r[0], r[3] - r[1]
    bw, bh = box[2] - box[0], box[3] - box[1]
    s = min(1.0, bw / rw, bh / rh)
    return s, box[0] + (bw - s * rw) / 2 - s * r[0], box[1] + (bh - s * rh) / 2 - s * r[1]


def decide(content, mediabox, cropbox=None, annotated=False):
    """(None or (s, tx, ty), reason) for one page."""
    media = normal_box(mediabox)
    visible = intersect(media, normal_box(cropbox)) if cropbox is not None else media
    if visible[2] - visible[0] < 1 or visible[3] - visible[1] < 1:
        return None, "empty page box"
    if not content["images"]:
        return None, "no image"
    union = rect_of([p for r in content["images"] for p in ((r[0], r[1]), (r[2], r[3]))])
    over = overflow(union, visible)
    if over <= MIN_OVERFLOW:
        return None, "image within the page" if over <= 0.001 else f"image within the page (overhang {over:.0%})"
    cover = coverage(content["images"], visible)
    if cover < MIN_COVER:
        return None, f"no scan (images cover {cover:.0%})"
    if content["visible"] >= MAX_VISIBLE_TEXT:
        return None, f"digital page ({content['visible']} bytes of visible text)"
    if visible != media and overflow(union, media) <= MIN_OVERFLOW:
        return None, "image fits the sheet, the CropBox crops on purpose"
    if annotated:
        return None, "page has annotations"
    m = fit_matrix(union, visible)
    iw, ih = union[2] - union[0], union[3] - union[1]
    return m, (f"image {iw:.0f}×{ih:.0f} pt on a {visible[2] - visible[0]:.0f}×{visible[3] - visible[1]:.0f} pt page, "
               f"scaled to {m[0]:.0%}")


def num(v):
    """A number for a content stream: fixed, short, deterministic."""
    t = f"{v:.6f}".rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t


def wrap(s, tx, ty, underflow=0):
    """(prefix, suffix) content streams around the old content."""
    pre = f"q {num(s)} 0 0 {num(s)} {num(tx)} {num(ty)} cm\n" + "q\n" * underflow
    return pre.encode("ascii"), b"\nQ\n"


# ---- PDF access (pikepdf, from the Paperless image)

def _inherited(obj, key):
    for _ in range(32):
        if obj is None:
            return None
        v = obj.get(key)
        if v is not None:
            return v
        obj = obj.get("/Parent")
    return None


def fit_pdf(path, pikepdf=None):
    """Fit oversized page images of the PDF (in place). Returns the message for the Paperless log."""
    L = _neighbour("leerseiten")
    reason = L.ausschluss(path)
    if reason:
        return f"unchanged ({reason})"
    if pikepdf is None:
        try:
            import pikepdf
        except ImportError:
            return "unchanged (pikepdf missing)"

    def xobject(res, name):
        xo = res.get("/XObject") if res is not None else None
        x = xo.get(str(name)) if xo is not None else None
        if x is None:
            return None
        return str(x.get("/Subtype", "")), list(x.get("/Matrix", [1, 0, 0, 1, 0, 0])), x, x.get("/Resources")

    def length(x):
        return len(bytes(x)) if isinstance(x, pikepdf.String) else 0

    tmp = path + SUFFIX
    fitted, reasons = [], {}
    with pikepdf.open(path) as pdf:
        for no, page in enumerate(pdf.pages, start=1):
            obj = page.obj
            media = _inherited(obj, "/MediaBox")
            if media is None:
                reasons[no] = "no MediaBox"
                continue
            crop = _inherited(obj, "/CropBox")
            ops = (lambda o, _p=obj: ((list(a), str(b)) for a, b in pikepdf.parse_content_stream(_p if o is None else o)))
            content = page_content(ops, xobject, length, _inherited(obj, "/Resources"))
            m, reasons[no] = decide(content, media, crop, annotated=len(obj.get("/Annots", [])) > 0)
            if m is None:
                continue
            pre, post = wrap(*m, underflow=content["underflow"])
            page.contents_add(pikepdf.Stream(pdf, pre), prepend=True)
            page.contents_add(pikepdf.Stream(pdf, post), prepend=False)
            fitted.append(no)
        total = len(pdf.pages)
        if not fitted:
            return f"no oversized page image ({total} pages: " + "; ".join(f"{s} {g}" for s, g in reasons.items())[:400] + ")"
        # No stream is decoded, recoded or compressed: the image and the old content keep their stored bytes (the two
        # new streams are a few bytes and stay plain).
        pdf.save(tmp, deterministic_id=True, compress_streams=False, stream_decode_level=pikepdf.StreamDecodeLevel.none)
    os.replace(tmp, path)
    return f"{len(fitted)} of {total} pages fitted: " + ", ".join(f"{s} ({reasons[s]})" for s in fitted)


def main():
    path = os.environ.get("DOCUMENT_WORKING_PATH") or (sys.argv[1] if len(sys.argv) > 1 else "")
    folder = os.path.dirname(os.path.abspath(__file__))
    try:
        if not path or not os.path.isfile(path) or not _neighbour("leerseiten").ist_pdf(path):
            return 0
        if not enabled(folder):
            return 0
        print("pagefit: " + fit_pdf(path), flush=True)       # stdout: Paperless logs it as INFO
    except Exception as e:      # never hold up an import
        if os.path.exists(path + SUFFIX):
            os.remove(path + SUFFIX)
        print(f"pagefit: error, PDF stays unchanged: {e!r}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
