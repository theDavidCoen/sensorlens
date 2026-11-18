from PIL import Image
import numpy as np, potrace
for f,sc in [('samyang.png',8),('viltrox.png',3),('7artisans.png',2)]:
    im=Image.open(f).convert('RGBA'); w,h=im.size
    im=im.resize((w*sc,h*sc),Image.LANCZOS)
    a=np.array(im).astype(float); alpha=a[...,3]/255
    ink = alpha>.5
    bm=potrace.Bitmap(~ink); pl=bm.trace(turdsize=4,alphamax=1.0,opticurve=True,opttolerance=0.3)
    d=[]
    for c in pl:
        s=c.start_point; d.append(f"M{s.x:.1f} {s.y:.1f}")
        for seg in c.segments:
            if seg.is_corner: d.append(f"L{seg.c.x:.1f} {seg.c.y:.1f}L{seg.end_point.x:.1f} {seg.end_point.y:.1f}")
            else: d.append(f"C{seg.c1.x:.1f} {seg.c1.y:.1f} {seg.c2.x:.1f} {seg.c2.y:.1f} {seg.end_point.x:.1f} {seg.end_point.y:.1f}")
        d.append("Z")
    ys,xs=np.where(ink); H,W=ink.shape
    vb=f"{xs.min()-1} {ys.min()-1} {xs.max()-xs.min()+2} {ys.max()-ys.min()+2}"
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}"><path fill="#000" fill-rule="evenodd" d="{"".join(d)}"/></svg>'
    open(f.replace('.png','_traced.svg'),'w').write(svg); print(f,len(svg),vb)
