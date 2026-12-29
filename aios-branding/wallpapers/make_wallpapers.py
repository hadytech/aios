#!/usr/bin/env python3
"""Build the AIOS photo wallpapers on the build machine.

Reads sources.tsv, downloads each original from Wikimedia Commons, checks its SHA-1
against the value recorded when the photo was chosen, crops a 16:9 box that keeps
people out of frame, and writes 1920x1080 (and 3840x2160 where the original is big
enough) JPEGs into ./out/.  Needs python3 and python3-pil; uses curl for downloads.

Usage:  python3 make_wallpapers.py [--src DIR_WITH_ORIGINALS] [--out out]
If --src is given, originals already downloaded there (named <id>.jpg) are used
and nothing is fetched.
"""
import csv, hashlib, os, subprocess, sys, argparse
from PIL import Image, ImageOps

UA = "AIOS-branding-build/1.0 (open-source OS build; wallpaper fetch)"
HERE = os.path.dirname(os.path.abspath(__file__))

def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def crop_box(W, H, cx, cy, hf):
    h = hf * H; w = h * 16 / 9
    if w > W:
        w = W; h = w * 9 / 16
    x0 = min(max(cx * W - w / 2, 0), W - w)
    y0 = min(max(cy * H - h / 2, 0), H - h)
    return tuple(int(round(v)) for v in (x0, y0, x0 + w, y0 + h))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=os.path.join(HERE, "originals"))
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--offline", action="store_true", help="never download")
    a = ap.parse_args()
    os.makedirs(a.src, exist_ok=True); os.makedirs(a.out, exist_ok=True)
    rows = list(csv.DictReader(open(os.path.join(HERE, "sources.tsv"), encoding="utf-8"), delimiter="\t"))
    bad = 0
    for r in rows:
        orig = os.path.join(a.src, r["id"] + ".jpg")
        if not os.path.exists(orig):
            if a.offline:
                print(f"[{r['id']}] missing {orig}"); bad += 1; continue
            print(f"[{r['id']}] downloading {r['commons_page']}")
            subprocess.run(["curl", "-fL", "--retry", "3", "-A", UA, "-o", orig + ".part", r["original_url"]], check=True)
            os.replace(orig + ".part", orig)
        got = sha1(orig)
        if got != r["sha1"]:
            print(f"[{r['id']}] SHA-1 mismatch: file on Commons changed since it was checked ({got}). Skipping; re-check it for people and licence first.")
            bad += 1; continue
        im = ImageOps.exif_transpose(Image.open(orig)).convert("RGB")
        box = crop_box(im.width, im.height, float(r["crop_cx"]), float(r["crop_cy"]), float(r["crop_h"]))
        c = im.crop(box)
        for (w, h, suffix) in ((1920, 1080, ""), (3840, 2160, "-4k")):
            if c.width < w:
                continue
            outp = os.path.join(a.out, r["out_name"].replace(".jpg", suffix + ".jpg"))
            c.resize((w, h), Image.LANCZOS).save(outp, "JPEG", quality=92, optimize=True, progressive=True)
            print(f"[{r['id']}] wrote {outp}")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
