#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Costanti e normalizzazione condivise per la tabella del potere risolvente.

Sensor sizes: the same as the equivalence engine (array F in src/v9e/script_v8.js,
checked 2026-11-13).
"""

from __future__ import annotations

import math
import re
import unicodedata

# Formati del motore SensorLens v9c (larghezza e altezza in millimetri).
SENSOR_FORMATS = {
    "1in": {
        "id": "1in",
        "name": "1 pollice",
        "short": '1"',
        "w_mm": 13.2,
        "h_mm": 8.8,
    },
    "m43": {
        "id": "m43",
        "name": "Micro 4/3",
        "short": "M4/3",
        "w_mm": 17.3,
        "h_mm": 13.0,
    },
    "apsc-canon": {
        "id": "apsc-canon",
        "name": "APS-C Canon",
        "short": "APS-C Canon",
        "w_mm": 22.3,
        "h_mm": 14.9,
        "family": "apsc",
    },
    "apsc-fuji": {
        "id": "apsc-fuji",
        "name": "APS-C Fuji",
        "short": "APS-C Fuji",
        "w_mm": 23.5,
        "h_mm": 15.6,
        "family": "apsc",
    },
    "ff": {
        "id": "ff",
        "name": "Full frame 35 mm",
        "short": "Full frame",
        "w_mm": 36.0,
        "h_mm": 24.0,
    },
    "gfx": {
        "id": "gfx",
        "name": "Medio formato 44x33",
        "short": "Fuji GFX",
        "w_mm": 43.8,
        "h_mm": 32.9,
    },
    "h6d": {
        "id": "h6d",
        "name": "Hasselblad 53x40",
        "short": "Hasselblad H6D",
        "w_mm": 53.4,
        "h_mm": 40.0,
    },
    "6x6": {
        "id": "6x6",
        "name": "Pellicola 6x6",
        "short": "6x6",
        "w_mm": 56.0,
        "h_mm": 56.0,
    },
}

# Famiglie di formato usate dalla logica dei livelli.
APSC_IDS = frozenset({"apsc-fuji", "apsc-canon"})
GFX_IDS = frozenset({"gfx"})
FF_IDS = frozenset({"ff"})

# Pixel pitch di riferimento: 40,2 MP su APS-C Fuji (23,5 x 15,6 mm) ≈ 3,02 µm.
# Calcolo: sqrt((w_mm * h_mm) / MP).
def pixel_pitch_um(format_id: str, megapixels: float) -> float:
    """Passo dei pixel in micrometri, assumendo pixel quadrati sul fotogramma intero."""
    if megapixels <= 0:
        raise ValueError("megapixels deve essere positivo")
    fmt = SENSOR_FORMATS[format_id]
    area_mm2 = fmt["w_mm"] * fmt["h_mm"]
    # pitch_um = sqrt(area_mm2 / MP)  perché 1000 * sqrt(x / 1e6) = sqrt(x)
    return math.sqrt(area_mm2 / megapixels)


def nyquist_lp_per_mm(format_id: str, megapixels: float) -> float:
    """Frequenza di Nyquist del sensore, in coppie di linee per millimetro."""
    pitch_mm = pixel_pitch_um(format_id, megapixels) / 1000.0
    return 1.0 / (2.0 * pitch_mm)


# Formula di Airy, diametro del primo anello scuro: d = 2.44 * lambda * N.
# lambda di riferimento: 550 nm (verde, centro dello spettro visibile).
# Fonte della formula: ottica ondulatoria standard (criterio di Rayleigh);
# Cambridge in Colour descrive lo stesso diametro come «diameter of the first dark circle»
# e il calcolatore della pagina, a f/16, dà 21,3 µm, coerente con 2.44*546 nm*16
# (riga e del mercurio, 546 nm) oppure circa 2.44*550 nm*16 = 21,5 µm.
AIRY_FACTOR = 2.44
WAVELENGTH_UM = 0.550  # 550 nm


def airy_diameter_um(f_number: float, wavelength_um: float = WAVELENGTH_UM) -> float:
    return AIRY_FACTOR * wavelength_um * f_number


def indicative_diffraction_f_number(pixel_pitch_um_value: float, wavelength_um: float = WAVELENGTH_UM) -> float:
    """Diaframma indicativo oltre il quale il disco di Airy ha diametro pari a 2 pixel.

    È una regola di lettura, non un dato di laboratorio. Criterio: d_Airy = 2 * pitch,
    cioè 2.44 * lambda * N = 2 * p, quindi N = 2p / (2.44 * lambda).
    Per lambda = 550 nm, N ≈ 1,49 * p(µm).
    """
    return (2.0 * pixel_pitch_um_value) / (AIRY_FACTOR * wavelength_um)


# Suffissi distintivi: la presenza o assenza deve combaciare esattamente.
# Ordinati dal più lungo al più corto per il riconoscimento.
FEATURE_TOKENS = [
    "lm wr",
    "ois wr",
    "lm ois wr",
    "lm ois",
    "lm pz wr",
    "lm pz",
    "pz wr",
    "ois pz",
    "r wr",
    "r lm wr",
    "r lm ois wr",
    "r lm ois",
    "r lm",
    "r ois wr",
    "r ois",
    "apd",
    "macro",
    "t/s",
    "ts",
    "plena",
    "noct",
    "wr",
    "lm",
    "ois",
    "pz",
    "oss",
    "vr",
    "se",
    "ii",
    "iii",
    "iia",
    "mc",
    "dc",
    "dn",
    "dg",
    "os",
    "hsm",
    "ex",
]

# Normalizzazione dei nomi per il match (nessuna fuzzy debole).
_BRAND_ALIASES = {
    "fujinon": "fujifilm",
    "fuji": "fujifilm",
    "nikkor": "nikon",
    "carl zeiss": "zeiss",
    "voigtlander": "voigtländer",
    "voigtländer": "voigtländer",
    "olympus": "olympus",
    "om system": "om system",
    "om-system": "om system",
    "panasonic": "panasonic",
    "lumix": "panasonic",
    "hasselblad": "hasselblad",
}


def normalize_name(name: str) -> str:
    """Normalizza un nome obiettivo per confronti esatti, senza fuzzy."""
    if not name:
        return ""
    s = unicodedata.normalize("NFKC", name)
    s = s.replace("\u00d7", "x").replace("\u2013", "-").replace("\u2014", "-")
    s = s.replace("\u2212", "-").replace("\u00a0", " ")
    s = s.replace("®", "").replace("™", "").replace("©", "")
    s = s.lower().strip()
    # virgola decimale italiana: f/1,4 o 4,5-5,6
    s = re.sub(r"(\d),(\d)", r"\1.\2", s)
    s = s.replace("fujinon", "fujifilm")
    s = s.replace("nikkor z", "nikon z")
    s = s.replace("nikkor", "nikon")
    # Forma compatta ufficiale: XF23mmF1.4, XF16-55mmF2.8-4.8, GF35-70mmF4.5-5.6
    s = re.sub(r"mm\s*f\s*/\s*", "mm f/", s)
    s = re.sub(r"mm\s*f(?=\d)", "mm f/", s)
    s = re.sub(r"mm\s*t\s*/\s*", "mm t/", s)
    s = re.sub(r"mm\s*t(?=\d)", "mm t/", s)
    # f/ 1.4, f 1.4, F1.4, f1.4 → f/1.4 (dopo aver staccato "mmF")
    s = re.sub(r"\bf\s*/\s*", "f/", s)
    s = re.sub(r"\bf\s+(?=\d)", "f/", s)
    s = re.sub(r"\bf(?=\d)", "f/", s)
    # T/1.05 (cine)
    s = re.sub(r"\bt\s*/\s*", "t/", s)
    s = re.sub(r"\bt(?=\d)", "t/", s)
    # spazi intorno a trattini del range
    s = re.sub(r"(\d)\s*-\s*(\d)", r"\1-\2", s)
    # "23 mm" → "23mm"
    s = re.sub(r"(\d+(?:\.\d+)?)\s*mm\b", r"\1mm", s)
    # "f/4.0" → "f/4" (ma non f/1.0, che è un'apertura reale distinta da f/1)
    s = re.sub(r"f/(\d+)\.0\b", r"f/\1", s)
    s = re.sub(r"t/(\d+)\.0\b", r"t/\1", s)
    # compact "xf 23mm" → "xf 23mm" (uno spazio dopo la serie è accettato;
    # anche "xf23mm" viene unificato a "xf 23mm")
    s = re.sub(r"\b(xf|xc|gf|xcd|hc|hcd|fe|rf|ef|z)\s*(\d)", r"\1 \2", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


# Token di feature usati per il confronto strutturale (insieme, non bag of words libero).
STRUCTURAL_FEATURES = frozenset({
    "r", "lm", "wr", "ois", "macro", "apd", "pz", "ii", "iii", "ts",
    "oss", "vr", "se", "plena", "noct", "mc", "asph", "apo", "dg", "dn",
    "dc", "os", "hsm", "ex", "g", "gm", "ss", "l", "is", "usm", "stm",
    "rf", "ef", "s",  # Nikon S-Line "S" is distinctive vs non-S
    "v", "p", "e",  # Hasselblad series
    "wr-l",
})


def extract_focal_aperture(normalized: str):
    """Estrae (focale, apertura) da un nome già normalizzato. None se manca."""
    # range o singolo, poi apertura f/ o t/
    m = re.search(
        r"(\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?)mm\s*(?:f/|t/)(\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?)",
        normalized,
    )
    if m:
        return m.group(1), m.group(2)
    # a volte "23mm f1.4" già normalizzato in f/
    return None, None


def extract_features(normalized: str) -> frozenset:
    """Insieme di suffissi distintivi. Confronto esatto dell'insieme, non sottoinsieme."""
    s = " " + normalized + " "
    feats = set()
    # serie hasselblad alla fine: " v", " p", " e"
    # II, III, APD, Macro, T/S, LM, WR, OIS, PZ, R come token isolati
    token_map = [
        (r"\blm\b", "lm"),
        (r"\bwr\b", "wr"),
        (r"\bois\b", "ois"),
        (r"\bmacro\b", "macro"),
        (r"\bapd\b", "apd"),
        (r"\bpz\b", "pz"),
        (r"\biii\b", "iii"),
        (r"\bii\b", "ii"),
        (r"\bt/s\b|\bts\b|\bt\s+s\b", "ts"),
        (r"\boss\b", "oss"),
        (r"\bvr\b", "vr"),
        (r"\bse\b", "se"),
        (r"\bplena\b", "plena"),
        (r"\bnoct\b", "noct"),
        (r"\basph\b", "asph"),
        (r"\bapo\b", "apo"),
        (r"\bgm\b", "gm"),
        # Hasselblad V/P/E come lettera isolata dopo focale/apertura
        (r"\bv\b", "v"),
        (r"\bp\b", "p"),
        (r"\be\b", "e"),
        (r"\br\b", "r"),
        (r"\bs\b", "s"),  # Nikon S-Line; anche "SE" già preso
    ]
    for pat, feat in token_map:
        if re.search(pat, s):
            feats.add(feat)
    return frozenset(feats)


def series_tag(normalized: str, original: str = "") -> str:
    """Serie ottica distintiva (xf, xc, gf, xcd, ...). Vuota se non riconoscibile."""
    s = normalized
    for tag in ("xcd", "hcd", "xf", "xc", "gf", "fe ", "fe", "rf-s", "rf ", "rf"):
        if re.search(r"\b" + tag.strip() + r"\b", s) or s.startswith(tag):
            return tag.strip()
    # "fujifilm xf 23mm" già coperto
    comb = (original or "") + " " + s
    cl = comb.lower()
    if re.search(r"\bxf\b", cl):
        return "xf"
    if re.search(r"\bgf\b", cl):
        return "gf"
    if re.search(r"\bxc\b", cl):
        return "xc"
    if re.search(r"\bxcd\b", cl):
        return "xcd"
    return ""
