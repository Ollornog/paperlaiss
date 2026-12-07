---
type: Decision
title: Fit an oversized page image with a scale matrix around the page content
status: erledigt
id: ADR-5
tags: [scan, pre-consume, architecture]
created: '2026-12-07'
---
# ADR-5 — Fit an oversized page image with a scale matrix around the page content

## Problem

A scan app wrote the page image at the wrong resolution onto an A4 page, so the image is far larger than the page and
every viewer shows only a cut (T-35). The file holds the whole image and an invisible text layer. The repair runs
before the import (pre-consume), must not lose quality and must leave every other file byte-equal.

## Options

1. **Rebuild the PDF** from the extracted images (as by hand: `pdfimages -j` + `img2pdf --fit into`). Lossless for
   JPEG, but the text layer, metadata and any other page content are lost, and a new tool would be needed in the
   Paperless image (img2pdf is not part of it).
2. **Enlarge the page** (MediaBox to the image size). One number per page, but the page is then 36 × 53 cm, prints and
   displays oddly, and the CropBox case needs its own rules.
3. **Scale the page content**: put `q s 0 0 s tx ty cm` before and `Q` after the page's content, one factor for x and
   y, centred in the visible box (CropBox ∩ MediaBox).

## Decision

Option 3, with pikepdf from the Paperless image (it comes with OCRmyPDF; no new dependency). Image and text layer move
together, so the text layer still lies over the words; the image data and the old content stream keep their stored
bytes (saved without decoding or recompressing streams); `/Rotate`, boxes and every other page stay; the result is
deterministic, so Paperless still recognises duplicates by checksum. Unbalanced `Q` in the old content is absorbed
by extra `q` after the matrix. Pages with annotations are left alone (their rectangles would no longer match).

Detection is geometric, not by producer: images must cover ≥ 60 % of the visible page and reach beyond it by more than
5 % on some side, with less than 400 bytes of visible text (the scan rule of T-19), so digital pages with an oversized
background keep their layout. An image that fits the sheet but not a smaller CropBox is a deliberate crop and stays.

## Consequences

- A release has nine assets (new `pagefit.py`); an installation that lists the pre-consume steps one by one must add it.
- `vorab.py` runs the step first, so `leerseiten.py` and `ausrichtung.py` see the whole sheet.
- A visible text layer over an oversized image (if an app wrote one) blocks the fix; then the page stays as it was.
