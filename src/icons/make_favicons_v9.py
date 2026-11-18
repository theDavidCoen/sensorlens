#!/usr/bin/env python3
"""Favicon e logo SensorLens: pittogramma del diaframma (6 lamelle) su disco viola."""
import os, io, math
from PIL import Image
from playwright.sync_api import sync_playwright

H = os.path.dirname(os.path.abspath(__file__))
O = os.path.join(H, "favicon_v9")
os.makedirs(O, exist_ok=True)

def iris_path(cx, cy, R, r, n=6, rot=None, swirl=0.22):
    """6 lamelle bianche, apertura esagonale. Una sola path evenodd: disco esterno meno apertura,
    con i bordi delle lamelle a spiraletta."""
    if rot is None:
        rot = -math.pi / 2
    # opening: regular n-gon, slightly rounded via mid-edge inset
    hv = []
    for i in range(n):
        a = rot + (i + 0.5) * 2 * math.pi / n   # vertices halfway so a flat is on top
        hv.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    def P(pts, close=True):
        d = f"M{pts[0][0]:.3f},{pts[0][1]:.3f}" + "".join(f"L{x:.3f},{y:.3f}" for x, y in pts[1:])
        return d + ("Z" if close else "")
    # outer circle as polygon (smooth enough at 48 segs)
    outer = [(cx + R * math.cos(a), cy + R * math.sin(a))
             for a in [i * 2 * math.pi / 64 - math.pi/2 for i in range(64)]]
    # blades: for each sector, a curved divider from outer to a hex vertex.
    # We build each blade as a closed shape: outer arc + to inner vertex i+1 + inner edge + back.
    blades = []
    sector = 2 * math.pi / n
    for i in range(n):
        a0 = rot + i * sector
        a1 = rot + (i + 1) * sector
        am = (a0 + a1) / 2
        # outer arc points
        arc = []
        for k in range(9):
            t = k / 8
            a = a0 + t * sector
            arc.append((cx + R * math.cos(a), cy + R * math.sin(a)))
        # inner: two hex vertices, with a slight swirl (the 'leading' vertex is rotated)
        i0 = (cx + r * math.cos(a0 + sector * 0.15 + swirl),
              cy + r * math.sin(a0 + sector * 0.15 + swirl))
        i1 = (cx + r * math.cos(a1 + sector * 0.15 + swirl),
              cy + r * math.sin(a1 + sector * 0.15 + swirl))
        # quadratic bulge on the leading edge
        pts = arc + [i1, i0]
        blades.append(P(pts))
    # Simpler iconic construction: evenodd = outer disc minus hex opening, PLUS stroke lines
    # Return both.
    hexp = P(hv)
    outp = P(outer)
    return outp, hexp, blades, hv

# Build the logo used on the page (no rounded-square, just the disc) and the favicon (disc on rounded square)
def svg_logo(size_vb=32, with_sq=True, rx=15, apple=False):
    cx = cy = 16
    # scale everything in 0..32
    outp, hexp, blades, hv = iris_path(16, 16, 11.4, 3.7, 6)
    G = ('<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
         '<stop offset="0" stop-color="#6D5CFF"/>'
         '<stop offset="1" stop-color="#3B2FE0"/></linearGradient>'
         '<linearGradient id="g2" x1="0" y1="1" x2="1" y2="0">'
         '<stop offset="0" stop-color="#fff" stop-opacity=".18"/>'
         '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>')
    bg = ""
    if with_sq:
        if apple:
            bg = '<rect width="32" height="32" fill="url(#g)"/>'
            # the disc is implicit — iris sits on the square
            disc_fill = "none"
            # actually fill the square and draw iris in white; no inner disc needed
            inner = (
                f'<circle cx="16" cy="16" r="11.6" fill="#1a1460" fill-opacity=".18"/>'
                f'<circle cx="16" cy="16" r="11.6" fill="none" stroke="#fff" stroke-width="1.5" opacity=".95"/>'
            )
        else:
            bg = f'<rect width="32" height="32" rx="{rx}" fill="url(#g)"/>'
            inner = (
                f'<circle cx="16" cy="16" r="11.6" fill="#1a1460" fill-opacity=".18"/>'
                f'<circle cx="16" cy="16" r="11.6" fill="none" stroke="#fff" stroke-width="1.5" opacity=".95"/>'
            )
    else:
        bg = '<circle cx="16" cy="16" r="16" fill="url(#g)"/>'
        inner = ('<circle cx="16" cy="16" r="11.6" fill="#1a1460" fill-opacity=".15"/>'
                 '<circle cx="16" cy="16" r="11.6" fill="none" stroke="#fff" stroke-width="1.55"/>')
    # blades
    bp = ""
    for i, b in enumerate(blades):
        bp += f'<path d="{b}" fill="#fff" fill-opacity=".94"/>'
    # punch the hex opening so we see the purple (or dark) through
    opening = f'<polygon points="{" ".join(f"{x:.3f},{y:.3f}" for x,y in hv)}" fill="url(#g)"/>'
    if with_sq:
        opening = f'<polygon points="{" ".join(f"{x:.3f},{y:.3f}" for x,y in hv)}" fill="#2A1F9A"/>'
        # a tiny highlight in the opening
        opening += '<circle cx="16" cy="16" r="2.1" fill="#1A1460"/>'
    else:
        opening = f'<polygon points="{" ".join(f"{x:.3f},{y:.3f}" for x,y in hv)}" fill="#2A1F9A"/>'
        opening += '<circle cx="16" cy="16" r="2.1" fill="#1A1460"/>'
    # blade separator lines (thin, to articulate)
    # already in blade shapes if they don't overlap perfectly; add a thin dark gap via stroke
    bp2 = ""
    for b in blades:
        bp2 += f'<path d="{b}" fill="#fff" stroke="#5B4AE0" stroke-width=".35" stroke-linejoin="round"/>'
    body = G + bg + inner + bp2 + opening
    # sheen
    body += '<circle cx="16" cy="16" r="16" fill="url(#g2)" pointer-events="none"/>' if not with_sq else \
            f'<rect width="32" height="32" rx="{0 if apple else rx}" fill="url(#g2)" pointer-events="none"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">{body}</svg>'

# Page logo (disc only) — slightly different: no sheen rect
LOGO_PAGE = svg_logo(with_sq=False)
# For the page we want a clean disc; write it
open(os.path.join(O, "logo.svg"), "w").write(LOGO_PAGE)

BIG = svg_logo(with_sq=True, rx=7.5)
# viewBox is 32; for 64-style we just scale via width
SMALL = svg_logo(with_sq=True, rx=7.5)
# thicker strokes for 16px — rebuild with fatter lines
APPLE = svg_logo(with_sq=True, rx=0, apple=True)
open(os.path.join(O, "favicon.svg"), "w").write(BIG)

def render(svg, px):
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
        pg = b.new_page(viewport={"width": px, "height": px}, device_scale_factor=1)
        pg.set_content(
            '<html><body style="margin:0;background:transparent">'
            + svg.replace("<svg ", f'<svg width="{px}" height="{px}" ', 1)
            + "</body></html>"
        )
        png = pg.screenshot(omit_background=True, clip={"x": 0, "y": 0, "width": px, "height": px})
        b.close()
        return png

out = {}
for name, svg, px in [
    ("favicon-16.png", SMALL, 16),
    ("favicon-32.png", SMALL, 32),
    ("favicon-48.png", BIG, 48),
    ("apple-touch-icon.png", APPLE, 180),
    ("icon-192.png", BIG, 192),
    ("icon-512.png", BIG, 512),
    ("logo-preview.png", LOGO_PAGE, 256),
]:
    data = render(svg, px)
    im = Image.open(io.BytesIO(data)).convert("RGBA")
    if name == "apple-touch-icon.png":
        im = im.convert("RGB")
    bio = io.BytesIO()
    im.save(bio, "PNG", optimize=True)
    open(os.path.join(O, name), "wb").write(bio.getvalue())
    out[name] = len(bio.getvalue())
    print(name, out[name])

ims = [Image.open(os.path.join(O, f)) for f in ("favicon-16.png", "favicon-32.png", "favicon-48.png")]
ims[2].save(os.path.join(O, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)], append_images=ims[:2])
print("ico", os.path.getsize(os.path.join(O, "favicon.ico")))
print("logo svg", len(LOGO_PAGE))
