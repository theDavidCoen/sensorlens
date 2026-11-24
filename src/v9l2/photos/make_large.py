#!/usr/bin/env python3
"""0.13.0: builds the large photos of the zoom dialogs in site/hero/ (new file names: files in hero/ are served as
immutable). Same crops as the small versions on the page:
- genre photos: full width, centred 16:10 crop (as the 900 x 562 data URIs), 2400 x 1500, hf-<id>-2400.webp;
- Mitakon series and Dof blocks: whole frame, 1920 x 1280, dof-<series>-f<N>-1920.webp;
- depth-of-field scene: background 1920 x 1280 (dof-scene-bg-1920.webp) and the cut-out subject at 1120 px wide
  (dof-scene-person-1120.webp), made exactly as src/v9l/photos/make_scene.py makes the 560 px one (same crop, edge
  clean-up and light), so it is the same CC BY-SA 4.0 derivative at twice the size.
Reads the raw files of fetch_large.py and src/v9l/photos/fetch_scene.py ($SENSORLENS_PHOTO_DIR). Needs Pillow and numpy."""
import os
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.abspath(os.environ.get("SENSORLENS_PHOTO_DIR") or os.path.join(REPO, ".build", "photos"))
G = os.path.join(REPO, "site", "hero")
def save(im, name, q):
    p = os.path.join(G, name); im.save(p, "WEBP", quality=q, method=6); print(name, im.size, os.path.getsize(p))
for k in ("street", "ritratto", "paesaggio", "animali", "architettura"):
    im = Image.open(os.path.join(WORK, f"large-g-{k}.jpg")).convert("RGB")
    w, h = im.size; ch = round(w / 1.6); y = (h - ch) // 2
    save(im.crop((0, y, w, y + ch)).resize((2400, 1500), Image.LANCZOS), f"hf-{k}-2400.webp", 64)
for s, aps in (("m", ("0.95", "1.4", "2.0", "2.8", "4.0", "5.6", "8.0", "16")), ("b", ("1.4", "4.0", "22"))):
    for ap in aps:
        im = Image.open(os.path.join(WORK, f"large-{s}-f{ap}.jpg")).convert("RGB")
        save(im.resize((1920, 1280), Image.LANCZOS), f"dof-{s}-f{ap.replace('.', '-')}-1920.webp", 78)
bg = Image.open(os.path.join(WORK, "raw-scene-bg.jpg")).convert("RGB")
save(bg.resize((1920, 1280), Image.LANCZOS), "dof-scene-bg-1920.webp", 74)
# subject: same steps as src/v9l/photos/make_scene.py, output width 1120 (feather scaled with the size)
src = Image.open(os.path.join(WORK, "raw-scene-subject.png")).convert("RGBA")
im = src.crop((0, 0, 2779, 3000))
rgb, a = im.convert("RGB"), im.getchannel("A")
solid = a.point(lambda v: 255 if v > 242 else 0)
fill = Image.composite(rgb, Image.new("RGB", im.size), solid); cnt = solid
for _ in range(12):
    fill2 = fill.filter(ImageFilter.MaxFilter(3)); cnt2 = cnt.filter(ImageFilter.MaxFilter(3))
    fill = Image.composite(fill, fill2, cnt); cnt = cnt2
rgb = Image.composite(rgb, fill, solid)
rgb = ImageEnhance.Color(rgb).enhance(0.72)
x = np.asarray(rgb).astype(np.float32) / 255
x = np.clip((x - 0.03) / 0.98, 0, 1) ** 1.08 * 0.90
x = x * np.array([0.955, 1.0, 0.985], np.float32)
rgb = Image.fromarray(np.clip(x * 255 + .5, 0, 255).astype(np.uint8))
w = 1120; h = round(w * im.height / im.width)
rgb = rgb.resize((w, h), Image.LANCZOS)
a = a.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))
A = np.asarray(a).astype(np.float32); A[A > 247] = 255; A[A < 5] = 0
A[-5:, :] = np.maximum(A[-5:, :], A[-6:-5, :])
save(Image.fromarray(np.dstack([np.asarray(rgb), A.astype(np.uint8)]), "RGBA"), "dof-scene-person-1120.webp", 86)
