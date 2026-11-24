#!/usr/bin/env python3
"""Depth-of-field scene for site/hero/: real background (WebP) + real cut-out subject (WebP with alpha).
Background: "Promenade des Premiers Ministres, Tree-lined promenade, Quebec City 01", Wilfredor, CC0 (unchanged since v9l).
Subject (since v9l.1): "Blond woman from behind", Alex Neman, CC BY-SA 4.0, a person seen from behind (face not
visible), PNG already cut out by its author (alpha channel). Changes (derivative shared under the same CC BY-SA 4.0):
- cropped from the head to mid back, resized to 560 px wide;
- edge: colours of semi-transparent pixels taken from nearby solid pixels (no halo of the original background), alpha
  feathered by 0.6 px;
- light matched to the overcast avenue: saturation -28%, exposure -10%, slightly cooler and greener, light contrast.
The new subject has a new file name (dof-scene-person.webp): files in hero/ are served as immutable.
Needs Pillow and numpy (not used by the tests). Reads the raw files of fetch_scene.py."""
import os
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.abspath(os.environ.get("SENSORLENS_PHOTO_DIR") or os.path.join(REPO, ".build", "photos"))
G = os.path.join(REPO, "site", "hero")
bg = Image.open(os.path.join(WORK, "raw-scene-bg.jpg")).convert("RGB")
bg.resize((960, 640), Image.LANCZOS).save(os.path.join(G, "dof-scene-bg.webp"), "WEBP", quality=74, method=6)
src = Image.open(os.path.join(WORK, "raw-scene-subject.png")).convert("RGBA")      # 2779 x 3838
im = src.crop((0, 0, 2779, 3000))
rgb, a = im.convert("RGB"), im.getchannel("A")
# edge decontamination: pixels with alpha < 0.95 take the colour of nearby solid pixels (progressive dilation)
solid = a.point(lambda v: 255 if v > 242 else 0)
fill = Image.composite(rgb, Image.new("RGB", im.size), solid); cnt = solid
for _ in range(12):
    fill2 = fill.filter(ImageFilter.MaxFilter(3)); cnt2 = cnt.filter(ImageFilter.MaxFilter(3))
    fill = Image.composite(fill, fill2, cnt); cnt = cnt2
rgb = Image.composite(rgb, fill, solid)
# light: from a sunny shot (very saturated red) to the overcast avenue
rgb = ImageEnhance.Color(rgb).enhance(0.72)
x = np.asarray(rgb).astype(np.float32) / 255
x = np.clip((x - 0.03) / 0.98, 0, 1) ** 1.08 * 0.90
x = x * np.array([0.955, 1.0, 0.985], np.float32)
rgb = Image.fromarray(np.clip(x * 255 + .5, 0, 255).astype(np.uint8))
w = 560; h = round(w * im.height / im.width)
rgb = rgb.resize((w, h), Image.LANCZOS)
a = a.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
A = np.asarray(a).astype(np.float32); A[A > 247] = 255; A[A < 5] = 0
A[-3:, :] = np.maximum(A[-3:, :], A[-4:-3, :])     # the bottom cut is the photo edge: solid alpha down to the edge
out = Image.fromarray(np.dstack([np.asarray(rgb), A.astype(np.uint8)]), "RGBA")
out.save(os.path.join(G, "dof-scene-person.webp"), "WEBP", quality=86, method=6)
print(out.size, os.path.getsize(os.path.join(G, "dof-scene-person.webp")))
