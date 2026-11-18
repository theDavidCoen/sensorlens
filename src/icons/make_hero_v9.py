#!/usr/bin/env python3
"""Procedural hero: obiettivo fotografico su fondo blu notte, luci viola/blu.
Nessuna foto di terze parti; WebP locale, libero da diritti."""
import math, os
import numpy as np
from PIL import Image, ImageFilter

Hdir = os.path.dirname(os.path.abspath(__file__))
OUT_W, OUT_H = 1200, 720
RW, RH = OUT_W * 2, OUT_H * 2

ys, xs = np.mgrid[0:RH, 0:RW].astype(np.float64)
CX, CY = RW * 0.57, RH * 0.51
R0 = RH * 0.44
X = (xs - CX) / R0
Y = (ys - CY) / R0
R = np.hypot(X, Y)
ANG = np.arctan2(Y, X)

def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    if np.ndim(t) == 2:
        t = t[..., None]
    return a * (1 - t) + b * t

def col(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], dtype=np.float64)

img = np.zeros((RH, RW, 3), dtype=np.float64)
img[:] = col("#060914")

def add_glow(ix, iy, color, sigma, strength):
    g = np.exp(-(((xs - ix) ** 2 + (ys - iy) ** 2) / (2 * sigma ** 2)))
    img[:] += g[..., None] * (np.array(color, dtype=np.float64) * strength)

add_glow(RW * 0.16, RH * 0.18, (110, 60, 230), RH * 0.42, 0.62)
add_glow(RW * 0.05, RH * 0.80, (50, 25, 150), RH * 0.48, 0.40)
add_glow(RW * 0.92, RH * 0.14, (40, 90, 230), RH * 0.36, 0.50)
add_glow(RW * 0.82, RH * 0.90, (130, 40, 200), RH * 0.40, 0.38)
add_glow(CX, CY, (20, 30, 80), R0 * 1.7, 0.40)

# abstract light streaks (left)
for ang, thick, y0, x0, strength, color in [
    (-0.58, 0.050, 0.12, 0.08, 0.62, (140, 90, 255)),
    (-0.50, 0.022, 0.30, 0.04, 0.38, (90, 70, 230)),
    (-0.66, 0.016, 0.58, 0.10, 0.30, (170, 100, 255)),
    ( 0.18, 0.028, 0.08, 0.14, 0.22, (70, 100, 240)),
    (-0.40, 0.012, 0.42, 0.00, 0.20, (200, 150, 255)),
]:
    ca, sa = math.cos(ang), math.sin(ang)
    px, py = RW * x0, RH * y0
    dist = ((xs - px) * (-sa) + (ys - py) * ca) / RH
    band = np.exp(-(dist ** 2) / (2 * thick ** 2))
    fade = smooth((0.50 * RW - xs) / (0.32 * RW))
    # taper along the streak
    along = ((xs - px) * ca + (ys - py) * sa) / RH
    taper = smooth((along + 0.15) / 0.2) * smooth((1.1 - along) / 0.5)
    img[:] += (band * fade * taper * strength)[..., None] * np.array(color, dtype=np.float64)

# bokeh discs (polygonal-ish via slightly rounded)
rng = np.random.default_rng(11)
for i in range(36):
    bx = rng.uniform(0.02, 0.98) * RW
    by = rng.uniform(0.04, 0.96) * RH
    # fewer over the lens centre
    distc = math.hypot(bx - CX, by - CY)
    if distc < R0 * 0.95 and rng.random() < 0.7:
        continue
    br = rng.uniform(10, 70)
    hue = rng.choice([
        np.array([170, 130, 255.]), np.array([80, 120, 255.]),
        np.array([210, 100, 255.]), np.array([70, 90, 210.]),
        np.array([180, 160, 255.]), np.array([110, 180, 255.]),
        np.array([90, 60, 200.])
    ])
    st = rng.uniform(0.08, 0.42)
    d = np.sqrt((xs - bx) ** 2 + (ys - by) ** 2)
    # soft disc with brighter rim (cat-eye-ish)
    disc = smooth((br - d) / (br * 0.28))
    rim = np.exp(-((d - br * 0.78) ** 2) / (2 * (br * 0.12) ** 2))
    img[:] += ((disc * 0.55 + rim * 0.45) * st)[..., None] * hue

# =====================================================================
# LENS
# =====================================================================
def annulus(r_in, r_out, feather=0.0035):
    return smooth((R - r_in) / feather) * smooth((r_out - R) / feather)

def metal(r_in, r_out, base, hi, lo, light_ang=-0.75, grooves=380, rim_col=(70, 50, 200)):
    m = annulus(r_in, r_out, 0.003)
    span = max(r_out - r_in, 1e-6)
    mid = (R - r_in) / span
    edge = np.minimum(mid, 1 - mid)
    bevel = 1 - smooth(edge / 0.22)
    az = np.cos(ANG - light_ang)
    spec = np.clip(az, 0, 1) ** 22
    specb = np.clip(np.cos(ANG - light_ang + 0.4), 0, 1) ** 50
    gr = 0.5 + 0.5 * np.sin((R - r_in) * grooves * math.pi)
    # micro azimuthal brush
    br = 0.5 + 0.5 * np.sin(ANG * 80)
    shade = 0.38 + 0.48 * np.clip(az, -0.25, 1)
    shade = shade * (0.90 + 0.10 * gr) * (0.97 + 0.03 * br)
    # bevel darkens one edge, lights the other
    shade = shade + bevel * 0.22 * np.cos(ANG - light_ang + math.pi / 2)
    rgb = np.array(base, dtype=np.float64) * np.clip(shade, 0.08, 1.6)[..., None]
    rgb = rgb + np.array(hi, dtype=np.float64) * (spec * 0.70)[..., None]
    rgb = rgb + np.array(lo, dtype=np.float64) * ((1 - np.clip(az, 0, 1)) * 0.22)[..., None]
    rim = np.clip(np.cos(ANG - 2.45), 0, 1) ** 2.4
    rgb = rgb + np.array(rim_col, dtype=np.float64) * (rim * 0.38)[..., None]
    rgb = rgb + np.array([50, 100, 230], dtype=np.float64) * (specb * 0.35)[..., None]
    return m, np.clip(rgb, 0, 255)

rings = [
    (1.015, 1.095, (24, 24, 30), (200, 210, 230), (6, 6, 10),  280),
    (0.968, 1.015, (14, 14, 18), (130, 140, 160), (4, 4, 8),   200),
    (0.918, 0.968, (34, 32, 38), (210, 205, 220), (8, 8, 12),  520),
    (0.888, 0.918, (16, 16, 20), (150, 155, 170), (5, 5, 8),   160),
    (0.838, 0.888, (48, 40, 34), (200, 175, 140), (16, 10, 8), 340),  # lettering ring
    (0.808, 0.838, (20, 18, 22), (140, 130, 150), (6, 5, 8),   140),
]
for rin, rout, base, hi, lo, gr in rings:
    m, rgb = metal(rin, rout, base, hi, lo, grooves=gr)
    img = np.where(m[..., None] > 0.015, lerp(img, rgb, np.clip(m, 0, 1)), img)

# =====================================================================
# CONVEX GLASS (sphere shade + environment reflections)
# Glass sits from r=0 to r=RGLASS, but iris/gold will overpaint the centre.
# =====================================================================
RGLASS = 0.808
gmask = smooth((RGLASS - R) / 0.005)

# sphere z (unit sphere of radius RGLASS)
z = np.sqrt(np.clip(RGLASS ** 2 - R ** 2, 0, None))
# normals
nx, ny, nz = X / RGLASS, Y / RGLASS, z / RGLASS
# view = (0, 0, 1)
# reflect = v - 2 n (n·v) ; n·v = nz
ndotv = nz
rx = -2 * nx * ndotv
ry = -2 * ny * ndotv
rz = 1 - 2 * nz * ndotv

glass = np.zeros_like(img)
# base coating: deep indigo, slightly green-magenta variation with angle
fres = np.clip(1 - ndotv, 0, 1) ** 1.4   # more reflection at glancing angles
# coating interference: hue shifts with angle
coat_t = fres
coat = np.stack([
    18 + 90 * coat_t + 40 * np.clip(nx + 0.3, 0, 1),
    12 + 40 * coat_t + 30 * np.clip(-nx, 0, 1),
    28 + 80 * coat_t + 50 * np.clip(-ny, 0, 1)
], axis=-1)
glass[:] = coat

# environment: a bright 'window' in the upper-left of reflection space
# reflection direction (rx, ry) ~ -1..1
win = smooth(((-0.15) - rx) / 0.55) * smooth((rx - (-0.95)) / 0.2) \
    * smooth(((-0.05) - ry) / 0.50) * smooth((ry - (-0.75)) / 0.18)
# window bars (mullions) for a photographic feel
bars_x = 0.55 + 0.45 * (1 - np.exp(-((np.mod((rx + 0.95) * 3.2, 1) - 0.5) ** 2) / 0.008))
bars_y = 0.55 + 0.45 * (1 - np.exp(-((np.mod((ry + 0.80) * 2.4, 1) - 0.5) ** 2) / 0.010))
window = win * bars_x * bars_y
glass += window[..., None] * np.array([210, 225, 255], dtype=np.float64) * 0.95

# a second warmer interior bounce, lower right
room = smooth((rx - 0.05) / 0.5) * smooth((0.95 - rx) / 0.2) \
     * smooth((ry - 0.00) / 0.45) * smooth((0.85 - ry) / 0.2)
glass += room[..., None] * np.array([90, 50, 130], dtype=np.float64) * 0.40

# tight specular (sun / lamp)
# reflect close to a light direction
ld = np.array([-0.35, -0.55, 0.75]); ld = ld / np.linalg.norm(ld)
specv = np.clip(rx * ld[0] + ry * ld[1] + rz * ld[2], 0, 1)
spec1 = specv ** 80
spec2 = specv ** 18
glass += spec1[..., None] * np.array([255, 252, 255], dtype=np.float64) * 1.15
glass += spec2[..., None] * np.array([160, 190, 255], dtype=np.float64) * 0.45

# second smaller specular (fill)
ld2 = np.array([0.45, -0.20, 0.85]); ld2 = ld2 / np.linalg.norm(ld2)
specv2 = np.clip(rx * ld2[0] + ry * ld2[1] + rz * ld2[2], 0, 1)
glass += (specv2 ** 90)[..., None] * np.array([180, 200, 255], dtype=np.float64) * 0.55

# magenta/cyan coating flare at the rim
rimf = smooth((R - 0.68) / 0.13) * smooth((RGLASS - R) / 0.008)
glass += (rimf * (0.3 + 0.7 * np.clip(np.cos(ANG + 0.8), 0, 1)))[..., None] * np.array([80, 130, 255], dtype=np.float64) * 0.7
glass += (rimf * np.clip(np.cos(ANG - 2.2), 0, 1))[..., None] * np.array([200, 70, 255], dtype=np.float64) * 0.45
# thin coating ring
cring = np.exp(-((R - (RGLASS - 0.010)) ** 2) / (2 * 0.0035 ** 2))
glass += cring[..., None] * np.array([190, 90, 255], dtype=np.float64) * 0.6

# slight chromatic at rim
chroma = smooth((R - 0.74) / 0.06) * gmask
glass[..., 0] += chroma * 8
glass[..., 2] += chroma * 6

img = np.where(gmask[..., None] > 0, lerp(img, np.clip(glass, 0, 255), gmask), img)

# =====================================================================
# GOLD + INNER RINGS (around the iris, sitting 'under' the glass slightly)
# =====================================================================
for rin, rout, base, hi, lo, gr in [
    (0.548, 0.615, (38, 30, 24), (190, 160, 120), (10, 8, 6),  200),
    (0.458, 0.548, (168, 118, 48), (255, 230, 165), (70, 36, 12), 90),
    (0.418, 0.458, (118, 82, 34), (240, 205, 130), (40, 20, 8), 70),
]:
    m, rgb = metal(rin, rout, base, hi, lo, light_ang=-0.88, grooves=gr, rim_col=(120, 80, 40))
    # a hint of glass reflection over the gold (it's behind the front element)
    rgb = rgb * 0.88 + np.array([30, 25, 50]) * 0.12
    img = np.where(m[..., None] > 0.015, lerp(img, np.clip(rgb, 0, 255), np.clip(m, 0, 1)), img)

# =====================================================================
# IRIS — overlapping curved blades with a gentle swirl
# =====================================================================
NBL = 9
OPEN = 0.195
BLADE_OUT = 0.422
rot = 0.18
sector = 2 * math.pi / NBL
SWIRL = 0.95   # radians of rotation from opening to outer

t_blade = np.clip((R - OPEN) / (BLADE_OUT - OPEN), 0, 1)
phi = ANG + rot + SWIRL * t_blade
phi = np.mod(phi, 2 * math.pi)
off = np.mod(phi + sector / 2, sector) - sector / 2
# rounded-polygon opening (in unswirled space, for a crisp nonagon)
a0 = np.mod(ANG - rot + 2 * math.pi, 2 * math.pi)
off0 = np.mod(a0 + sector / 2, sector) - sector / 2
pr = OPEN / np.clip(np.cos(off0), 0.18, 1.0)
# slightly round the vertices
pr = pr * (1.0 + 0.03 * np.cos(off0 * NBL))   # no, that makes it worse
# keep clean polygon
inside = R < pr

blade_m = smooth((R - pr) / 0.0045) * smooth((BLADE_OUT - R) / 0.005)

which = np.floor(np.mod(phi, 2 * math.pi) / sector).astype(np.int32)
# distance to leading edge (one side of the sector) — thin highlight
# only the 'cut' edge, not both
lead = np.mod(off + sector / 2, sector)          # 0 at leading, sector at trailing
lead_w = 0.035 + 0.02 * t_blade
leading = np.exp(-(lead ** 2) / (2 * lead_w ** 2))
# trailing soft shadow (overlap)
trail = np.exp(-((lead - sector) ** 2) / (2 * (0.08) ** 2))

# body: dark graphite, very slight per-blade variation, radial brush
bvar = 1.0 + 0.06 * np.sin(which * 1.9 + 0.4)
brush = 0.90 + 0.10 * np.sin((R - OPEN) * 240 * math.pi)
# shade as a gentle cylinder across each blade (perpendicular to radius, along blade)
across = np.cos(off / (sector / 2) * 1.1)
shade = 0.42 + 0.28 * across
shade = shade * brush * bvar
# a little ambient from the gold ring (warm near outer)
shade = shade + 0.08 * smooth((R - 0.34) / 0.08)

rgb_b = np.array([26, 26, 32], dtype=np.float64) * shade[..., None]
# leading lip: thin cool highlight, NOT a full spoke
lip = leading * smooth((R - pr) / 0.02) * (0.35 + 0.65 * (1 - t_blade * 0.4))
rgb_b = rgb_b + np.array([190, 195, 210], dtype=np.float64) * (lip * 0.38)[..., None]
# trailing overlap shadow
rgb_b = rgb_b * (1 - 0.32 * trail * blade_m)[..., None]
# warm bounce from gold, outer
goldb = smooth((R - 0.34) / 0.07) * smooth((BLADE_OUT - R) / 0.01)
rgb_b = rgb_b + np.array([90, 60, 25], dtype=np.float64) * (goldb * 0.22)[..., None]
# cool bounce inner
rgb_b = rgb_b + np.array([40, 50, 90], dtype=np.float64) * ((1 - t_blade) * 0.12)[..., None]
# inner bevel (thickness of the blade at the opening)
ib = np.exp(-((R - pr) ** 2) / (2 * 0.008 ** 2)) * (~inside)
rgb_b = rgb_b + np.array([120, 125, 145], dtype=np.float64) * (ib * 0.28)[..., None]

img = np.where(blade_m[..., None] > 0.015, lerp(img, np.clip(rgb_b, 0, 255), np.clip(blade_m, 0, 1)), img)

# =====================================================================
# THROAT / opening
# =====================================================================
throat = smooth((pr - R) / 0.0035)
# a hole, not a sphere: almost black, polygonal edge, a dim distant rear-element
deep = np.zeros_like(img)
fall = np.clip(R / (OPEN + 1e-6), 0, 1)
deep[:] = np.array([1, 2, 6], dtype=np.float64) + np.array([8, 10, 20], dtype=np.float64) * (fall ** 2.2)[..., None]
# tiny off-centre glint (rear element), small and dim so it does not read as a ball
he = np.exp(-(((X + 0.04) / 0.022) ** 2 + ((Y + 0.03) / 0.016) ** 2))
deep += he[..., None] * np.array([40, 55, 90], dtype=np.float64) * 0.45
# light wrap on the inner rim of the blades only (already in ib); a faint navy ring
iring = np.exp(-((R - pr * 0.97) ** 2) / (2 * 0.010 ** 2)) * (R < pr)
deep += iring[..., None] * np.array([18, 24, 50], dtype=np.float64) * 0.35
img = np.where(throat[..., None] > 0, lerp(img, np.clip(deep, 0, 255), throat), img)

# glass reflection OVER the iris and gold (front element sits in front)
# a faint copy of the window specular, masked to glass, reduced over the dark opening
over = gmask * (0.18 + 0.22 * window) * (0.35 + 0.65 * (1 - throat))
# only add the highlight, not a veil
img = img + (spec1 * gmask * 0.45 * (1 - throat * 0.7))[..., None] * np.array([220, 230, 255], dtype=np.float64)
img = img + (window * gmask * 0.16 * (1 - throat * 0.8))[..., None] * np.array([160, 180, 230], dtype=np.float64)

# contact shadow just outside the barrel
shadow = smooth((1.20 - R) / 0.20) * smooth((R - 1.05) / 0.01)
img = img * (1 - 0.50 * shadow)[..., None]

# very fine dust / micro-contrast on the glass (photographic)
rng2 = np.random.default_rng(3)
# low-res noise, then we'll just add a tiny amount (computed on a coarser grid for speed)
# skip heavy noise; a slight film grain at the end is enough

# vignette
vx = (xs / RW - 0.52) / 0.64
vy = (ys / RH - 0.50) / 0.64
vig = np.clip(1 - 0.30 * (vx ** 2 + vy ** 2), 0.52, 1)
img *= vig[..., None]

# fade left into navy so text sits cleanly
left_fade = smooth((xs - RW * 0.06) / (RW * 0.20))
navy = col("#090E1E")
img = lerp(np.broadcast_to(navy, img.shape), img, left_fade)

img = np.clip(img, 0, 255).astype(np.uint8)
im = Image.fromarray(img, "RGB").resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)
im = im.filter(ImageFilter.UnsharpMask(radius=0.9, percent=32, threshold=3))
# mild film grain
g = np.array(im, dtype=np.float64)
grain = np.random.default_rng(5).normal(0, 2.2, g.shape)
# less grain in deep shadows
lum = g.mean(axis=2, keepdims=True) / 255
g = np.clip(g + grain * (0.4 + 0.6 * lum), 0, 255).astype(np.uint8)
im = Image.fromarray(g, "RGB")

png_path = os.path.join(Hdir, "hero_v9.png")
webp_path = os.path.join(Hdir, "hero_v9.webp")
im.save(png_path, "PNG", optimize=True)
for q in (82, 76, 70, 64, 58):
    im.save(webp_path, "WEBP", quality=q, method=6)
    sz = os.path.getsize(webp_path)
    print(f"q={q} {sz} bytes")
    if sz <= 80000:
        break
print("png", os.path.getsize(png_path), "webp", os.path.getsize(webp_path), im.size)
