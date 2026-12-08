#!/usr/bin/env python3
"""Convert the site's PNG/JPG images to WebP and rewrite references in HTML and CSS.

Usage:  python3 -I tools/convert_webp.py [--out public]
Run it after tools/mirror_webflow.py (the mirror brings back the original PNG/JPG links).

- photos: lossy WebP (quality 82); graphics: lossless when that is not much bigger
- keeps the original when WebP would not save at least 10 %
- favicon and apple-touch-icon stay PNG (not every platform accepts WebP icons)
- deletes originals that are no longer referenced
"""
import argparse
import io
import os
import re
import urllib.parse

from PIL import Image, ImageOps

KEEP = re.compile(r"_(favicon|webclip)\.png$", re.I)
REF = re.compile(r"/assets/[^\"'\s(),]+?\.(?:png|jpe?g)(?=[\"'\s),])", re.I)


def encode(img, lossless):
    buf = io.BytesIO()
    if lossless:
        img.save(buf, "WEBP", lossless=True, method=6)
    else:
        img.save(buf, "WEBP", quality=82, method=6, alpha_quality=90)
    return buf.getvalue()


def convert(src, dst):
    img = ImageOps.exif_transpose(Image.open(src))
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA" if "A" in img.getbands() or "transparency" in img.info else "RGB")
    lossy = encode(img, False)
    best = lossy
    if src.lower().endswith(".png"):
        lossless = encode(img, True)
        if len(lossless) <= len(lossy) * 1.5:
            best = lossless
    orig = os.path.getsize(src)
    if len(best) > orig * 0.9:
        return None
    with open(dst, "wb") as f:
        f.write(best)
    return orig, len(best)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="public")
    out = ap.parse_args().out
    texts = {}
    for root, _, files in os.walk(out):
        for fn in files:
            if fn.endswith((".html", ".css")):
                p = os.path.join(root, fn)
                texts[p] = open(p, encoding="utf-8").read()
    refs = sorted({m.group(0) for t in texts.values() for m in REF.finditer(t)})
    mapping, before, after = {}, 0, 0
    for ref in refs:
        if KEEP.search(ref):
            continue
        src = os.path.join(out, urllib.parse.unquote(ref).lstrip("/"))
        if not os.path.exists(src):
            print(f"  ! missing {src}")
            continue
        new_ref = re.sub(r"\.(png|jpe?g)$", ".webp", ref, flags=re.I)
        dst = os.path.join(out, urllib.parse.unquote(new_ref).lstrip("/"))
        res = convert(src, dst)
        if res:
            mapping[ref] = new_ref
            before += res[0]
            after += res[1]
    pattern = re.compile("|".join(re.escape(r) for r in sorted(mapping, key=len, reverse=True)))
    for p, t in texts.items():
        nt = pattern.sub(lambda m: mapping[m.group(0)], t) if mapping else t
        if nt != t:
            with open(p, "w", encoding="utf-8") as f:
                f.write(nt)
    # delete originals nobody references any more
    alltext = "".join(open(p, encoding="utf-8").read() for p in texts)
    removed = 0
    for root, _, files in os.walk(os.path.join(out, "assets")):
        for fn in files:
            if re.search(r"\.(png|jpe?g)$", fn, re.I):
                p = os.path.join(root, fn)
                web = "/" + os.path.relpath(p, out).replace(os.sep, "/")
                if web not in alltext and urllib.parse.quote(web) not in alltext and web.replace(" ", "%20") not in alltext:
                    os.remove(p)
                    removed += 1
    print(f"converted {len(mapping)} images: {before/1e6:.1f} MB -> {after/1e6:.1f} MB; removed {removed} unreferenced originals")


if __name__ == "__main__":
    main()
