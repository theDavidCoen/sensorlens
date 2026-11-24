#!/usr/bin/env python3
"""Native lens mount of each body of the RCE camera catalogue (by id), by product family.
Only families whose name identifies the system without ambiguity; the rest gets no mount (the page then does not
filter and says so). Each system lists the mounts of the lens catalogue (field "m" of lenses.json) that fit
WITHOUT an adapter. Labels and notes are page text (Italian)."""
import re
# system -> (label, native lens mounts, compatibility note shown on the page)
SYS = {
 "canon-ef":   ("Canon EF", ["Canon EF"], "gli obiettivi EF-S non si montano su questi corpi"),
 "canon-efs":  ("Canon EF-S", ["Canon EF", "Canon EF-S"], "il corpo EF-S monta EF ed EF-S"),
 "canon-ef10": ("Canon EF", ["Canon EF"], "l'EOS 10D precede l'EF-S: solo EF"),
 "canon-rf":   ("Canon RF", ["Canon RF", "Canon RF-S"], "RF-S sui corpi full frame lavora con il ritaglio APS-C"),
 "canon-efm":  ("Canon EF-M", ["Canon EF-M"], ""),
 "fuji-x":     ("Fujifilm X", ["Fujifilm X"], ""),
 "fuji-g":     ("Fujifilm G (GFX)", ["Fujifilm G (GFX)"], ""),
 "nikon-f":    ("Nikon F", ["Nikon F", "Nikon F (DX)"], "obiettivi DX sui corpi FX: ritaglio DX"),
 "nikon-z":    ("Nikon Z", ["Nikon Z", "Nikon Z (DX)"], "obiettivi DX sui corpi FX: ritaglio DX"),
 "nikon-1":    ("Nikon 1", [], ""),
 "sony-e":     ("Sony E", ["Sony FE", "Sony E (APS-C)"], "obiettivi APS-C sui corpi full frame: ritaglio APS-C"),
 "sony-a":     ("Sony A", ["Sony A", "Sony A (APS-C)"], ""),
 "m43":        ("Micro 4/3", ["Micro 4/3"], "gli obiettivi Quattro Terzi richiedono un adattatore"),
 "43":         ("Quattro Terzi", ["Quattro Terzi"], ""),
 "leica-m":    ("Leica M", ["Leica M"], ""),
 "l-mount":    ("L-Mount", ["L-Mount", "L-Mount (APS-C)"], "obiettivi APS-C sui corpi full frame: ritaglio APS-C"),
 "pentax-k":   ("Pentax K", ["Pentax K", "Pentax K (APS-C)"], "obiettivi APS-C sui corpi full frame: ritaglio APS-C"),
 "pentax-q":   ("Pentax Q", [], ""),
 "hb-xcd":     ("Hasselblad XCD", ["Hasselblad XCD"], ""),
 "hb-h":       ("Hasselblad H", ["Hasselblad H"], ""),
 "sigma-sa":   ("Sigma SA", ["Sigma SA", "Sigma SA (APS-C)"], ""),
}
def rule(cid, name, kind):
    n = name
    if cid.startswith("canon-"):
        if re.search(r"EOS C(50|70)\b", n): return "canon-rf"
        if re.search(r"EOS R\d*\b|EOS R[P]\b|EOS R\d+ ?(Mark|V\b)|EOS R5C|EOS R50 V|EOS R6 V", n): return "canon-rf"
        if re.search(r"EOS M\d", n): return "canon-efm"
        if re.search(r"EOS 10D\b", n): return "canon-ef10"
        if re.search(r"EOS 1D|EOS 1Ds|EOS 1DX|EOS 5D|EOS 6D|EOS 5Ds", n): return "canon-ef"
        if kind == "reflex": return "canon-efs"     # every APS-C DSLR of the catalogue from the 300D/20D on
        return None
    if cid.startswith("fujifilm-"):
        if "GFX" in n: return "fuji-g"
        if re.search(r"Fujifilm X-(A|E|H|M|PRO|Pro|S|T)\d", n): return "fuji-x"
        if "S2 Pro" in n: return "nikon-f"
        return None
    if cid.startswith("nikon-"):
        if re.match(r"Nikon Z", n): return "nikon-z"
        if re.match(r"Nikon D\d|Nikon Df", n): return "nikon-f"
        if re.match(r"Nikon 1 ", n): return "nikon-1"
    if cid.startswith("sony-"):
        if re.match(r"Sony A(7|9|1)\b|Sony A7|Sony A9|Sony A1\b|Sony A1 |Sony A6\d{3}|Sony ZV-E10|Sony FX(2|3|30)\b|Sony FX30|Sony QX1", n): return "sony-e"
        if re.match(r"Sony A(100|230)\b", n): return "sony-a"
    if cid.startswith(("olympus-", "om-system")):
        if re.search(r"OM-D|OM System OM-|PEN|Pen E-", n): return "m43"
        if re.search(r"Olympus E-\d\b", n): return "43"
    if cid.startswith("panasonic-"):
        if "DMC-L1" in n: return "43"
        if re.search(r"Panasonic S\d|Panasonic S1|Panasonic S5|Panasonic S9", n): return "l-mount"
        if re.search(r"\bG(F|H|X)?\d|\bG9|\bG90|\bG97|GH5|GX8|GX80|GX9|GX800", n): return "m43"
    if cid.startswith("leica-"):
        if re.match(r"Leica M", n): return "leica-m"
        if re.match(r"Leica (SL|CL)", n): return "l-mount"
    if cid.startswith("pentax-"):
        if re.match(r"Pentax K", n): return "pentax-k"
        if re.match(r"Pentax Q", n): return "pentax-q"
    if cid.startswith("hasselblad-"):
        if re.search(r"X1D|X2D", n): return "hb-xcd"
        if re.search(r"H3D|H4D", n): return "hb-h"
    if cid.startswith("sigma-"):
        if re.search(r"Sigma (fp|FP|BF)\b|Sigma FP L", n): return "l-mount"
        if "SD Quattro" in n: return "sigma-sa"
    if cid == "pixii-plus": return "leica-m"
    return None
# words that, in the official spec lines, identify each system
SIGN = {"canon-ef": r"\bEF\b", "canon-efs": r"EF-S|\bEF\b", "canon-ef10": r"\bEF\b", "canon-rf": r"\bRF\b", "canon-efm": r"EF-M",
        "fuji-x": r"X\s*mount|Xマウント|X-mount|FUJIFILM X", "fuji-g": r"G\s*mount|Gマウント|G-mount", "nikon-f": r"F\s*mount|Fマウント|F-mount|Nikon F",
        "nikon-z": r"Z\s*mount|Zマウント|Z-mount|Nikon Z", "nikon-1": r"1\s*mount|1マウント|Nikon 1", "sony-e": r"E[- ]?mount|Eマウント",
        "sony-a": r"A[- ]?mount|Aマウント|α", "m43": r"Micro\s*Four\s*Thirds|マイクロフォーサーズ|Micro 4/3|M4/3", "43": r"Four\s*Thirds|フォーサーズ",
        "leica-m": r"Leica M|M[- ]bayonet|M bayonet|M-Bajonett", "l-mount": r"L[- ]?Mount|Lマウント|L bayonet|L-Bajonett", "pentax-k": r"\bK\s*mount|Kマウント|KAF|K-mount",
        "pentax-q": r"Q\s*mount|Qマウント", "hb-xcd": r"XCD", "hb-h": r"\bH\b|HC|HCD", "sigma-sa": r"SA\s*mount|SAマウント|SA-mount|SIGMA SA"}
