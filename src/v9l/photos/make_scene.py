#!/usr/bin/env python3
"""Depth-of-field scene: real background (WebP) + real cut-out subject (WebP with alpha) for site/hero/.
Background: "Promenade des Premiers Ministres, Tree-lined promenade, Quebec City 01", Wilfredor, CC0.
Subject: "Man in denim jacket posing (Unsplash)", Brooke Cagle, CC0, shot outdoors under an overcast sky.
Cut-out: rembg 2.0.87, model birefnet-portrait (compared with u2net_human_seg and isnet-general-use: less halo).
Edge: colours of semi-transparent pixels taken from the inside (decontamination), 1 px erosion, 0.5 px feather;
the cap mesh where the grey sky showed through becomes transparent.
Light: slightly deeper blacks and a slightly cooler tone, to match the overcast avenue.
Needs Pillow, numpy and rembg (not used by the tests). Reads the raw files of fetch_scene.py."""
import os
import numpy as np
from PIL import Image, ImageFilter
from rembg import remove, new_session
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.abspath(os.environ.get("SENSORLENS_PHOTO_DIR") or os.path.join(REPO, ".build", "photos"))
G = os.path.join(REPO, "site", "hero")
bg = Image.open(os.path.join(WORK, "raw-scene-bg.jpg")).convert("RGB")
bg.resize((960, 640), Image.LANCZOS).save(os.path.join(G, "dof-scene-bg.webp"), "WEBP", quality=74, method=6)
src = Image.open(os.path.join(WORK, "raw-scene-subject.jpg")).convert("RGB")   # 3840 x 2560
im = src.crop((1040, 660, 2640, 1720))                 # half bust: cap, face, shoulders, chest
a = remove(im, session=new_session("birefnet-portrait"), only_mask=True, post_process_mask=False).convert("L")
A = np.asarray(a).astype(np.float32) / 255
A = np.asarray(Image.fromarray((A * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))
               .filter(ImageFilter.GaussianBlur(0.5))).astype(np.float32) / 255
A[A > 0.97] = 1.0; A[A < 0.02] = 0.0     # solid inside, clean outside
# cap opening (mesh above the strap): the grey sky showed through; it becomes transparent in proportion
# to how light and unsaturated the pixel is, so the avenue (not the original sky) shows through the mesh
X = np.asarray(im).astype(np.float32); bx = (slice(36, 104), slice(850, 980))
mn = X[bx].min(2); sat = X[bx].max(2) - mn
sky = np.clip((mn - 125) / 50, 0, 1) * np.clip((70 - sat) / 40, 0, 1)
A[bx] = A[bx] * (1 - 0.85 * sky)
# decontamination: pixels with alpha < 0.95 take the colour of nearby solid pixels (progressive dilation)
rgb = im.copy(); solid = Image.fromarray(((np.asarray(a) > 242) * 255).astype(np.uint8))
fill = Image.composite(rgb, Image.new("RGB", im.size), solid); cnt = solid
for _ in range(10):
    fill2 = fill.filter(ImageFilter.MaxFilter(3)); cnt2 = cnt.filter(ImageFilter.MaxFilter(3))
    fill = Image.composite(fill, fill2, cnt); cnt = cnt2
rgb = Image.composite(rgb, fill, solid)
# light matching: gentle contrast curve (faded blacks of the original get deeper) and a cooler tone
x = np.asarray(rgb).astype(np.float32) / 255
x = np.clip((x - 0.05) / 0.97, 0, 1) ** 1.06
x = x * np.array([0.965, 1.0, 0.985], np.float32)
out = Image.fromarray(np.dstack([np.clip(x * 255 + .5, 0, 255).astype(np.uint8), (A * 255 + .5).astype(np.uint8)]), "RGBA")
w = 640; out = out.resize((w, round(w * out.height / out.width)), Image.LANCZOS)
px = out.load()   # the bottom cut is the photo edge: full alpha down to the edge
for y in range(out.height - 3, out.height):
    for xx in range(out.width):
        r, g, b, al = px[xx, y]; px[xx, y] = (r, g, b, max(al, px[xx, out.height - 4][3]))
out.save(os.path.join(G, "dof-scene-subject.webp"), "WEBP", quality=86, method=6)
print(out.size, os.path.getsize(os.path.join(G, "dof-scene-subject.webp")), os.path.getsize(os.path.join(G, "dof-scene-bg.webp")))
