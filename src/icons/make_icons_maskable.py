from PIL import Image
import math
src = Image.open("../icon-512.png").convert("RGBA")
BG = (0x0B,0x12,0x26,255)
def make(size, frac=0.62):
    c = Image.new("RGBA",(size,size),BG)
    s = round(size*frac)
    ic = src.resize((s,s), Image.LANCZOS)
    off = (size-s)//2
    c.alpha_composite(ic,(off,off))
    # verify safe zone: all pixels of ic with alpha>8 within radius 0.4*size
    a = ic.getchannel("A").load(); mx=0
    for y in range(s):
        for x in range(s):
            if a[x,y]>8:
                d=math.hypot(off+x+0.5-size/2, off+y+0.5-size/2); mx=max(mx,d)
    print(size, "content max radius", round(mx/size,4), "limit 0.40")
    assert mx <= 0.40*size
    c.convert("RGB").save(f"icon-maskable-{size}.png", optimize=True)
for sz in (192,512): make(sz)
