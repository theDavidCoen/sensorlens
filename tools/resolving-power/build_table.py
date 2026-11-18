#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Genera resolving-power.json (tabella versionata, solo fonti verificate).

Eseguire da questa cartella: python3 build_table.py
Non modifica la pagina SensorLens e non pubblica nulla.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

DIR = Path(__file__).resolve().parent
CONSULTED = "2026-11-13"
VERSION = "1.0.0"
SCHEMA_VERSION = "1.0"

# ---------------------------------------------------------------------------
# Fonti verificate (fetch HTTP 200 il 2026-11-13, estratto controllato).
# ---------------------------------------------------------------------------

SOURCES = [
    {
        "id": "fuji-xh2-40mp-list",
        "title": "FUJIFILM X-H2: XF Lenses Supporting 40MP Resolution",
        "publisher": "FUJIFILM Corporation",
        "url": "https://www.fujifilm-x.com/global/products/cameras/x-h2/",
        "source_date": None,
        "source_date_note": (
            "La pagina non indica una data di aggiornamento dell'elenco. "
            "La fotocamera e' stata annunciata nel settembre 2022; l'elenco visibile "
            "il 2026-11-13 include anche ottiche uscite dopo (XF8mmF3.5 R WR, "
            "XF30mmF2.8 R LM WR Macro), quindi e' stato aggiornato in seguito. "
            "La FAQ collegata risulta aggiornata il 2026-09-03 (JST)."
        ),
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "Use the following lenses to get the maximum benefit from X-H2's 40.2 megapixel sensor "
            "XF8mmF3.5 R WR / XF16mmF2.8 R WR / XF18mmF1.4 R LM WR / XF23mmF1.4 R LM WR / "
            "XF23mmF2 R WR / XF27mmF2.8 R WR / XF30mmF2.8 R LM WR Macro / XF33mmF1.4 R LM WR / "
            "XF35mmF2 R WR / XF50mmF1.0 R WR / XF50mmF2 R WR / XF56mmF1.2 R WR / "
            "XF80mmF2.8 R LM OIS MACRO / XF90mmF2 R LM WR / XF200mmF2 R LM OIS WR / "
            "XF8-16mmF2.8 R LM WR / XF16-55mmF2.8 R LM WR / XF18-120mmF4 LM PZ WR / "
            "XF50-140mmF2.8 R LM OIS WR / XF70-300mmF4-5.6 R LM OIS WR / "
            "XF100-400mmF4.5-5.6 R LM OIS WR / XF150-600mmF5.6-8 R LM OIS WR "
            "*The list specifies our selection of lenses that have high resolution performance "
            "from edge to edge at maximum aperture, allowing you to fully experience all that "
            "the 40MP sensor has to offer. Lenses not listed will also allow you to experience "
            "the improved resolution performance of the 40MP sensor."
        ),
        "kind": "fujifilm_official_40mp_list",
    },
    {
        "id": "fuji-faq-40mp",
        "title": '"XF Lenses with 40MP resolving power" Can I use lenses that are not on this list?',
        "publisher": "FUJIFILM Corporation (Digital Cameras FAQ)",
        "url": "https://digitalcamera-support-en.fujifilm.com/digitalcameraengpcdetail?aid=000008292&p=a065i00000975qpAAA&wd=",
        "source_date": "2026-09-03",
        "source_date_note": "Campo Updated della FAQ: 2026/09/03 11:38 (JST). Prodotti citati: FUJIFILM X-H2 e X-T5. URL di riferimento: pagina prodotto X-H2.",
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            'All X-mount lenses can be used with the following products. This list features XF lenses '
            "that are made for high resolution from wide open. This list describes lenses that have "
            "high resolution performance in both the center and periphery at maximum aperture, and "
            "that allow you to experience the performance of the 40M sensor over the entire screen. "
            "Even for lenses not listed, you can experience the improvement in resolution performance "
            "with 40MP. Reference URL: FUJIFILM X-H2 product page. Products: FUJIFILM X-H2, FUJIFILM X-T5."
        ),
        "kind": "fujifilm_official_faq",
    },
    {
        "id": "fuji-gfx100-lineup",
        "title": "FUJIFILM GFX 100 (speciale di prodotto)",
        "publisher": "FUJIFILM Corporation",
        "url": "https://www.fujifilm-x.com/en-us/special/gfx100/",
        "source_date": "2019",
        "source_date_note": (
            "Pagina speciale della GFX 100 (annuncio maggio 2019), ancora online il 2026-11-13. "
            "Il testo parla di «every lens in the GF lineup» e elenca 8 ottiche che coprono 23-250 mm: "
            "lo si usa come dichiarazione di linea per le GF allora in listino, e come supporto "
            "insieme alle altre dichiarazioni di linea (Photokina 2016, GFX Technologies #3, "
            "Masters of Lenses, pagina GF35-70)."
        ),
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "Every lens in the GF lineup has been designed by FUJIFILM to perform at resolutions "
            "higher than 100 megapixels, providing outstanding image quality now and into the future. "
            "8 high-quality FUJINON GF lenses covering 23-250mm."
        ),
        "kind": "manufacturer_design_claim",
    },
    {
        "id": "fuji-gfx-tech3",
        "title": "GFX Technologies #3",
        "publisher": "FUJIFILM Corporation",
        "url": "https://www.fujifilm-x.com/global/stories/gfx-technologies-3/",
        "source_date": "2017-03-07",
        "source_date_note": "Data in testa all'articolo: 03.07.2017. Autore: FUJIFILM.",
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "The GF Lenses can cope with a resolution up to 100MP. It means that the lens has a "
            "resolving power an image circle that is 4x larger than that of an APS lens. The MTF "
            "chart of GF Lenses comes with 40 lines per mm, which is higher frequency than 35mm "
            "format lenses, exactly our vision and goal for GF Lens performance."
        ),
        "kind": "manufacturer_design_claim",
    },
    {
        "id": "fuji-photokina-2016",
        "title": "Changing the game at Photokina 2016",
        "publisher": "FUJIFILM Corporation",
        "url": "https://www.fujifilm-x.com/global/stories/changing-the-game-at-photokina-2016/",
        "source_date": "2016-09-21",
        "source_date_note": "datePublished 2016-09-21T12:57:04+00:00; dateModified 2024-05-02T05:23:52+00:00 (metadati della pagina).",
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "The lenses should last many decades after launch. To ensure they are future proof they "
            "have been designed to confidently operate with sensors of up to 100 megapixels in the "
            "future. We set ourselves new standards that the lenses must meet. [...] the MTF of GF "
            "Lenses will be measured at 40 and 20 lines per mm. All GF Lenses will have to exceed "
            "this standard."
        ),
        "kind": "manufacturer_design_claim",
    },
    {
        "id": "fuji-masters-of-lenses",
        "title": "Masters of Lenses",
        "publisher": "FUJIFILM Corporation",
        "url": "https://www.fujifilm-x.com/en-gb/special/masters_of_microsite/masters_of_lenses.php",
        "source_date": None,
        "source_date_note": "Microsito ufficiale ancora online in forma presente («GF lenses are...») al 2026-11-13. Nessuna data di pubblicazione visibile.",
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "Our lenses project images into your camera with enough optical resolution to take full "
            "advantage of their high-resolution optical sensors. GF lenses are particularly capable, "
            "being able to resolve images to at least 100 megapixels, for a future-proof performance."
        ),
        "kind": "manufacturer_design_claim",
    },
    {
        "id": "fuji-gf35-70-all-gf",
        "title": "FUJINON GF35-70mmF4.5-5.6 WR (pagina di prodotto)",
        "publisher": "FUJIFILM Corporation",
        "url": "https://www.fujifilm-x.com/global/products/lenses/gf35-70mmf45-56-wr/",
        "source_date": None,
        "source_date_note": "Pagina di prodotto consultata il 2026-11-13 (l'ottica e' stata annunciata nel 2021). Contiene una dichiarazione di linea: «Like all other GF lenses».",
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "Like all other GF lenses, this compact zoom resolves sensors over 100MP, so you can "
            "record life in large format and enjoy all the outstanding optical benefits this brings."
        ),
        "kind": "manufacturer_design_claim",
    },
    {
        "id": "fuji-gf32-64",
        "title": "FUJINON GF32-64mmF4 R LM WR (pagina di prodotto)",
        "publisher": "FUJIFILM Corporation",
        "url": "https://www.fujifilm-x.com/global/products/lenses/gf32-64mmf4-r-lm-wr/",
        "source_date": None,
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "GF32-64mmF4 R LM WR is capable of resolving images of more than 100MP throughout its "
            "zoom range. [...] Combined with GFX100S, the result is an ultra-high resolution, "
            "102-megapixel setup."
        ),
        "kind": "manufacturer_design_claim",
    },
    {
        "id": "fuji-gf20-35",
        "title": "FUJINON GF20-35mmF4 R WR (pagina di prodotto)",
        "publisher": "FUJIFILM Corporation",
        "url": "https://www.fujifilm-x.com/global/products/lenses/gf20-35mmf4-r-wr/",
        "source_date": None,
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "Capable of producing outstanding 100-megapixel images packed with color and detail, "
            "it provides a dream focal range in a compact, light, and weather-resistant design."
        ),
        "kind": "manufacturer_design_claim",
    },
    {
        "id": "fuji-gf110-ts",
        "title": "FUJINON GF110mmF5.6 T/S Macro (pagina di prodotto)",
        "publisher": "FUJIFILM Corporation",
        "url": "https://www.fujifilm-x.com/global/products/lenses/gf110mmf56-ts-macro/",
        "source_date": None,
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "Make no mistake, GF110mmF5.6 T/S Macro is built with pure GFX DNA. It offers a "
            "resolving power of more than 100 megapixels without needing electronic correction "
            "for distortion or lateral chromatic aberration."
        ),
        "kind": "manufacturer_design_claim",
    },
    {
        "id": "fuji-gf30-ts",
        "title": "FUJINON GF30mmF5.6 T/S (pagina di prodotto)",
        "publisher": "FUJIFILM Corporation",
        "url": "https://www.fujifilm-x.com/global/products/lenses/gf30mmf56-ts/",
        "source_date": None,
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "Make no mistake, GF30mmF5.6 T/S is built with pure GFX System DNA, offering a "
            "resolving power of more than 100 megapixels without needing electronic correction "
            "for distortion or lateral chromatic aberration."
        ),
        "kind": "manufacturer_design_claim",
    },
    {
        "id": "nikon-z-24-70-28-s",
        "title": "Nikon releases the NIKKOR Z 24-70mm f/2.8 S",
        "publisher": "Nikon Corporation",
        "url": "https://www.nikon.com/company/news/2019/0214_lens_01/",
        "source_date": "2019-02-14",
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "The NIKKOR Z 24-70mm f/2.8 S demonstrates excellent resolving power that maximizes "
            "the potential of high-pixel-count digital cameras like the Z 7, which has an "
            "effective pixel count of 45.7 megapixels."
        ),
        "kind": "manufacturer_design_claim",
    },
    {
        "id": "dxo-protocol",
        "title": "DXOMARK lens testing protocol and scores",
        "publisher": "DXOMARK (DxO Labs)",
        "url": "https://www.dxomark.com/dxomark-lens-camera-sensor-testing-protocol/",
        "source_date": None,
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "These values are then averaged across all focal lengths to obtain the DxOMark "
            "resolution score that is reported in P-MPix (Perceptual Megapixels). It's worth "
            "noting that for lenses with a wide zoom range the differences between sharpness "
            "at different focal lengths can be quite significant. For most lenses, sharpness "
            "in P-Mpix is typically between 50% and 100% of the sensor pixel count, and "
            "differences smaller than 1 P-MPix are usually not noticeable."
        ),
        "kind": "methodology",
        "note": (
            "Fonte metodologica, non una misura su un obiettivo. In questa versione della "
            "tabella non ci sono voci P-MPix: non e' stato possibile verificare in modo "
            "sistematico e riproducibile i valori per combinazione obiettivo+corpo."
        ),
    },
    {
        "id": "cic-diffraction",
        "title": "Diffraction Limited Photography: Pixel Size, Aperture and Airy Disks",
        "publisher": "Cambridge in Colour",
        "url": "https://www.cambridgeincolour.com/tutorials/diffraction-photography.htm",
        "source_date": None,
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": (
            "For an ideal circular aperture, the 2-D diffraction pattern is called an \"airy disk,\" "
            "after its discoverer George Airy. The width of the airy disk is used to define the "
            "theoretical maximum resolution for an optical system (defined as the diameter of the "
            "first dark circle). [...] When the diameter of the airy disk's central peak becomes "
            "large relative to the pixel size in the camera (or maximum tolerable circle of confusion), "
            "it begins to have a visual impact on the image. Once two airy disks become any closer "
            "than half their width, they are also no longer resolvable (Rayleigh criterion). "
            "Diffraction thus sets a fundamental resolution limit that is independent of the number "
            "of megapixels, or the size of the film format. It depends only on the f-number of your "
            "lens, and on the wavelength of light being imaged."
        ),
        "kind": "methodology",
    },
]

# Hasselblad: una fonte per ogni pagina ufficiale con citazione esplicita a 100 MP.
HASSELBLAD_PAGES = [
    {
        "id": "hb-xcd-55v",
        "title": "XCD 2,5/55V",
        "url": "https://www.hasselblad.com/x-system/lenses/xcd-55v/",
        "canonical": "Hasselblad XCD 2,5/55V",
        "rce_aliases": [
            "Hasselblad XCD 55mm f/2.5 V",
            "XCD 55mm f/2.5 V",
            "XCD 2,5/55V",
            "XCD 2.5/55V",
        ],
        "mount": "Hasselblad XCD",
        "excerpt": (
            "Starting with the selection of high-quality glass, Hasselblad engineers carefully "
            "grind each lens to perfect its optical quality and meet the resolution requirements "
            "of 100 million pixels."
        ),
        "claim_scope": "progettato per soddisfare i requisiti di risoluzione di 100 milioni di pixel (sensore 44x33, X2D 100C e analoghi)",
    },
    {
        "id": "hb-xcd-38v",
        "title": "XCD 2,5/38V",
        "url": "https://www.hasselblad.com/x-system/lenses/xcd-38v/",
        "canonical": "Hasselblad XCD 2,5/38V",
        "rce_aliases": [
            "Hasselblad XCD 38mm f/2.5 V",
            "XCD 38mm f/2.5 V",
            "XCD 2,5/38V",
            "XCD 2.5/38V",
        ],
        "mount": "Hasselblad XCD",
        "excerpt": (
            "Starting with the selection of high-quality glass, Hasselblad engineers carefully "
            "grind each lens to perfect its optical quality and meet the resolution requirements "
            "of 100 million pixels."
        ),
        "claim_scope": "progettato per soddisfare i requisiti di risoluzione di 100 milioni di pixel (sensore 44x33, X2D 100C e analoghi)",
    },
    {
        "id": "hb-xcd-90v",
        "title": "XCD 2,5/90V",
        "url": "https://www.hasselblad.com/x-system/lenses/xcd-90v/",
        "canonical": "Hasselblad XCD 2,5/90V",
        "rce_aliases": [
            "Hasselblad XCD 90mm f/2.5 V",
            "XCD 90mm f/2.5 V",
            "XCD 2,5/90V",
            "XCD 2.5/90V",
        ],
        "mount": "Hasselblad XCD",
        "excerpt": (
            "Starting with the selection of high-quality glass, Hasselblad engineers carefully "
            "grind each lens to perfect its optical quality and meet the resolution requirements "
            "of 100 million pixels."
        ),
        "claim_scope": "progettato per soddisfare i requisiti di risoluzione di 100 milioni di pixel (sensore 44x33, X2D 100C e analoghi)",
    },
    {
        "id": "hb-xcd-28p",
        "title": "XCD 4/28P",
        "url": "https://www.hasselblad.com/x-system/lenses/xcd-28p/",
        "canonical": "Hasselblad XCD 4/28P",
        "rce_aliases": [
            "Hasselblad XCD 28mm f/4 P",
            "XCD 28mm f/4 P",
            "XCD 4/28P",
        ],
        "mount": "Hasselblad XCD",
        "excerpt": (
            "With a thoughtfully crafted arrangement, the lens has a compact size and a powerful "
            "performance, meeting the resolution requirements of 100 million pixels."
        ),
        "claim_scope": "progettato per soddisfare i requisiti di risoluzione di 100 milioni di pixel (sensore 44x33)",
    },
    {
        "id": "hb-xcd-35-100e",
        "title": "XCD 2,8-4/35-100E",
        "url": "https://www.hasselblad.com/x-system/lenses/xcd-35-100e/",
        "canonical": "Hasselblad XCD 2,8-4/35-100E",
        "rce_aliases": [
            "Hasselblad XCD 35-100mm f/2.8-4 E",
            "XCD 35-100mm f/2.8-4 E",
            "XCD 2,8-4/35-100E",
            "XCD 2.8-4/35-100E",
        ],
        "mount": "Hasselblad XCD",
        "excerpt": (
            "Its sophisticated optical structure of 16 elements in 13 groups, incorporating 3 "
            "aspherical elements and 5 ED elements, delivers exceptional resolution that meets "
            "the demands of the 100-megapixel sensor."
        ),
        "claim_scope": "risoluzione dichiarata all'altezza del sensore da 100 megapixel (44x33)",
    },
    {
        "id": "hb-xcd-20-35e",
        "title": "XCD 3,2-4,5/20-35E",
        "url": "https://www.hasselblad.com/x-system/lenses/xcd-20-35e/",
        "canonical": "Hasselblad XCD 3,2-4,5/20-35E",
        "rce_aliases": [
            "Hasselblad XCD 20-35mm f/3.2-4.5 E",
            "XCD 20-35mm f/3.2-4.5 E",
            "XCD 3,2-4,5/20-35E",
            "XCD 3.2-4.5/20-35E",
        ],
        "mount": "Hasselblad XCD",
        "excerpt": (
            "It effectively suppresses aberrations and meets the high-resolution demands of the "
            "100-megapixel sensor, delivering high-quality imaging at each focal length, and "
            "achieves stunning clarity from the centre to the edges."
        ),
        "claim_scope": "risoluzione dichiarata all'altezza del sensore da 100 megapixel (44x33)",
    },
    {
        "id": "hb-xcd-25v",
        "title": "XCD 2,5/25V",
        "url": "https://www.hasselblad.com/x-system/lenses/xcd-25v/",
        "canonical": "Hasselblad XCD 2,5/25V",
        "rce_aliases": [
            "Hasselblad XCD 25mm f/2.5 V",
            "XCD 25mm f/2.5 V",
            "XCD 2,5/25V",
            "XCD 2.5/25V",
        ],
        "mount": "Hasselblad XCD",
        "excerpt": (
            "meeting the high-resolution requirements of 100-megapixel sensors. This ensures "
            "images are sharp and crisp from the centre to the edges while effectively "
            "suppressing chromatic dispersion."
        ),
        "claim_scope": "progettato per i requisiti di alta risoluzione dei sensori da 100 megapixel (44x33)",
    },
    {
        "id": "hb-xcd-75p",
        "title": "XCD 3,4/75P",
        "url": "https://www.hasselblad.com/x-system/lenses/xcd-75p/",
        "canonical": "Hasselblad XCD 3,4/75P",
        "rce_aliases": [
            "Hasselblad XCD 75mm f/3.4 P",
            "XCD 75mm f/3.4 P",
            "XCD 3,4/75P",
            "XCD 3.4/75P",
        ],
        "mount": "Hasselblad XCD",
        "excerpt": (
            "delivers powerful optical performance that meets the resolution demands of a "
            "100-megapixel sensor. Whether at the centre or the edges of the frame, it provides "
            "sharp, clear images and vibrant, lifelike colours."
        ),
        "claim_scope": "prestazioni ottiche dichiarate all'altezza di un sensore da 100 megapixel (44x33)",
    },
]

for hb in HASSELBLAD_PAGES:
    SOURCES.append({
        "id": hb["id"],
        "title": hb["title"] + " (pagina ufficiale Hasselblad)",
        "publisher": "Hasselblad (Victor Hasselblad AB)",
        "url": hb["url"],
        "source_date": None,
        "consulted": CONSULTED,
        "verified_http": 200,
        "excerpt": hb["excerpt"],
        "kind": "manufacturer_design_claim",
    })


# Elenco ufficiale Fujifilm, esatto, dalla pagina X-H2 del 2026-11-13 (22 ottiche).
FUJI_40MP_LISTED = [
    "XF8mmF3.5 R WR",
    "XF16mmF2.8 R WR",
    "XF18mmF1.4 R LM WR",
    "XF23mmF1.4 R LM WR",
    "XF23mmF2 R WR",
    "XF27mmF2.8 R WR",
    "XF30mmF2.8 R LM WR Macro",
    "XF33mmF1.4 R LM WR",
    "XF35mmF2 R WR",
    "XF50mmF1.0 R WR",
    "XF50mmF2 R WR",
    "XF56mmF1.2 R WR",
    "XF80mmF2.8 R LM OIS MACRO",
    "XF90mmF2 R LM WR",
    "XF200mmF2 R LM OIS WR",
    "XF8-16mmF2.8 R LM WR",
    "XF16-55mmF2.8 R LM WR",
    "XF18-120mmF4 LM PZ WR",
    "XF50-140mmF2.8 R LM OIS WR",
    "XF70-300mmF4-5.6 R LM OIS WR",
    "XF100-400mmF4.5-5.6 R LM OIS WR",
    "XF150-600mmF5.6-8 R LM OIS WR",
]

# Ottiche XF ufficiali presenti nel catalogo RCE (2026-11-10) e NON nell'elenco 40 MP.
# L'assenza e' un fatto verificato sull'elenco completo, non un «non adatto».
FUJI_40MP_NOT_LISTED = [
    "XF10-24mmF4 R OIS",
    "XF10-24mmF4 R OIS WR",
    "XF14mmF2.8 R",
    "XF16-50mmF2.8-4.8 R LM WR",
    "XF16-55mmF2.8 R LM WR II",
    "XF16-80mmF4 R OIS WR",
    "XF16mmF1.4 R WR",
    "XF18-55mmF2.8-4 R LM OIS",
    "XF18mmF2 R",
    "XF23mmF1.4 R",
    "XF23mmF2.8 R WR",
    "XF27mmF2.8",
    "XF35mmF1.4 R",
    "XF400mmF4.5 R LM OIS WR",
    "XF55-200mmF3.5-4.8 R LM OIS",
    "XF56mmF1.2 R",
    "XF56mmF1.2 R APD",
    "XF60mmF2.4 R Macro",
]

# Alias extra solo dove il nome ufficiale e il nome RCE differiscono in modo noto
# e documentato (stesso prodotto, non due modelli).
EXTRA_ALIASES = {
    "XF80mmF2.8 R LM OIS MACRO": [
        # L'unica XF 80mm f/2.8 macro Fujifilm e' la versione WR; l'elenco ufficiale
        # omette «WR» nel nome compatto, il catalogo RCE e la scheda di prodotto lo includono.
        "Fujifilm XF 80mm f/2.8 R LM OIS WR Macro",
        "FUJINON XF80mmF2.8 R LM OIS WR Macro",
        "XF80mmF2.8 R LM OIS WR MACRO",
        "XF80mmF2.8 R LM OIS WR Macro",
    ],
    "XF18-120mmF4 LM PZ WR": [
        "Fujifilm XF 18-120mm f/4.0 LM PZ WR",
        "Fujifilm XF 18-120mm f/4 LM PZ WR",
    ],
    "XF30mmF2.8 R LM WR Macro": [
        "Fujifilm XF 30mm f/2.8 R LM WR Macro",
        "XF30mmF2.8 R LM WR MACRO",
    ],
    "XF50mmF1.0 R WR": [
        "Fujifilm XF 50mm f/1.0 R WR",
        "Fujifilm XF 50mm f/1 R WR",
        "XF50mmF1 R WR",
    ],
}

# Linea GF ufficiale (G Mount), tutte le ottiche Fujifilm GF del catalogo RCE
# piu' la GF30mmF5.6 T/S (dichiarazione individuale, puo' non essere nel catalogo).
GF_LENSES = [
    ("GF23mmF4 R LM WR", []),
    ("GF30mmF3.5 R WR", []),
    ("GF30mmF5.6 T/S", ["Fujifilm GF 30mm f/5.6 T/S", "GF30mmF5.6 TS"]),
    ("GF32-64mmF4 R LM WR", []),
    ("GF35-70mmF4.5-5.6 WR", []),
    ("GF45mmF2.8 R WR", []),
    ("GF45-100mmF4 R LM OIS WR", ["Fujifilm GF 45-100mm F/4 R LM OIS WR"]),
    ("GF50mmF3.5 R LM WR", []),
    ("GF55mmF1.7 R WR", []),
    ("GF63mmF2.8 R WR", []),
    ("GF80mmF1.7 R WR", []),
    ("GF110mmF2 R LM WR", []),
    ("GF110mmF5.6 T/S Macro", ["Fujifilm GF 110mm f/5.6 T/S Macro", "GF110mmF5.6 TS Macro"]),
    ("GF120mmF4 R LM OIS WR Macro", []),
    ("GF20-35mmF4 R WR", []),
    ("GF100-200mmF5.6 R LM OIS WR", []),
    ("GF250mmF4 R LM OIS WR", []),
    ("GF500mmF5.6 R LM OIS WR", []),
]

# Fonti individuali aggiuntive (oltre alla dichiarazione di linea).
GF_INDIVIDUAL_SOURCES = {
    "GF32-64mmF4 R LM WR": ["fuji-gf32-64"],
    "GF20-35mmF4 R WR": ["fuji-gf20-35"],
    "GF110mmF5.6 T/S Macro": ["fuji-gf110-ts"],
    "GF30mmF5.6 T/S": ["fuji-gf30-ts"],
    "GF35-70mmF4.5-5.6 WR": ["fuji-gf35-70-all-gf"],
}

# Fonti di linea applicate a tutte le FUJINON GF (non a terze parti G-mount).
GF_LINE_SOURCES = [
    "fuji-photokina-2016",
    "fuji-gfx-tech3",
    "fuji-gfx100-lineup",
    "fuji-masters-of-lenses",
    "fuji-gf35-70-all-gf",
]


def slug(official: str) -> str:
    s = official.lower()
    s = s.replace(" ", "-").replace("/", "-")
    s = re.sub(r"[^a-z0-9.-]+", "-", s)
    s = re.sub(r"-{2,}", "-", s).strip("-")
    return s


def parse_fuji_official(official: str):
    m = re.match(
        r"^(XF|XC|GF)(\d+(?:-\d+)?)mmF(\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?)(?:\s+(.*))?$",
        official,
    )
    if not m:
        # T/S forms: GF110mmF5.6 T/S Macro
        m = re.match(
            r"^(XF|XC|GF)(\d+(?:-\d+)?)mmF(\d+(?:\.\d+)?)(?:\s+(.*))?$",
            official,
        )
    if not m:
        raise ValueError("cannot parse " + official)
    series, focal, aperture, rest = m.group(1), m.group(2), m.group(3), m.group(4) or ""
    return series, focal, aperture, rest


def fuji_aliases(official: str, extra=None) -> list:
    series, focal, aperture, rest = parse_fuji_official(official)
    rest_sp = (" " + rest) if rest else ""
    rest_low = rest_sp
    variants = []

    def add(x):
        x = re.sub(r"\s+", " ", x).strip()
        if x and x not in variants:
            variants.append(x)

    add(official)
    add(f"{series}{focal}mmF{aperture}{rest_sp}")
    add(f"{series} {focal}mm F{aperture}{rest_sp}")
    add(f"{series} {focal}mm f/{aperture}{rest_sp}")
    add(f"{series} {focal}mm f/{aperture}{rest_sp}".replace("MACRO", "Macro"))
    for brand in ("Fujifilm", "Fujinon", "FUJINON", "FUJIFILM"):
        add(f"{brand} {series} {focal}mm f/{aperture}{rest_sp}")
        add(f"{brand} {series}{focal}mmF{aperture}{rest_sp}")
        add(f"{brand} {series} {focal}mm F/{aperture}{rest_sp}")
        add(f"{brand} {series} {focal}mm f/{aperture}{rest_sp}".replace("MACRO", "Macro"))
    # f/4.0 variant for integer apertures
    if re.fullmatch(r"\d+", aperture) or re.fullmatch(r"\d+-\d+", aperture):
        ap_dot = re.sub(r"(\d+)(?!\.)", lambda m: m.group(1) + ".0" if True else m.group(1), aperture)
        # only add .0 on single integer like 4, not 4-5.6
        if re.fullmatch(r"\d+", aperture):
            add(f"Fujifilm {series} {focal}mm f/{aperture}.0{rest_sp}")
    for e in extra or []:
        add(e)
    for e in EXTRA_ALIASES.get(official, []):
        add(e)
    return variants


def entry_base(eid, canonical, aliases, brand, mount, claims, notes=None):
    e = {
        "id": eid,
        "canonical_name": canonical,
        "aliases": aliases,
        "brand": brand,
        "mount": mount,
        "claims": claims,
    }
    if notes:
        e["notes"] = notes
    return e


def fuji_list_claim(listed: bool) -> dict:
    if listed:
        scope = (
            "consigliato per il sensore APS-C da 40,2 MP di X-H2 e X-T5, con alta risoluzione "
            "da bordo a bordo alla massima apertura (elenco ufficiale «XF Lenses Supporting "
            "40MP Resolution» / «XF Lenses with 40MP resolving power»)"
        )
        value = "listed"
    else:
        scope = (
            "non figura nell'elenco ufficiale delle ottiche XF con potere risolvente da 40 MP "
            "da bordo a bordo alla massima apertura, consultato il 2026-11-13 sulla pagina X-H2. "
            "Fujifilm precisa che anche le ottiche non elencate permettono di sperimentare "
            "il miglioramento di risoluzione del sensore da 40 MP, e che tutti gli obiettivi "
            "X-mount si possono usare su X-H2 e X-T5. L'assenza dall'elenco non e' una "
            "dichiarazione di inidoneita'."
        )
        value = "not_listed"
    return {
        "type": "fujifilm_xf_40mp_list",
        "value": value,
        "scope": scope,
        "source_ids": ["fuji-xh2-40mp-list", "fuji-faq-40mp"],
        "consulted": CONSULTED,
    }


def gf_line_claim() -> dict:
    return {
        "type": "manufacturer_design_resolution",
        "value": "designed_for_over_100mp",
        "scope": (
            "dichiarazione di linea FUJINON GF: progettate per lavorare con sensori da oltre "
            "100 megapixel (GFX 43,8 x 32,9 mm), fino almeno alla GFX 100 / 100S / 100 II da 102 MP. "
            "Non si estende a un eventuale sensore GFX oltre 102 MP, per il quale manca una fonte."
        ),
        "source_ids": list(GF_LINE_SOURCES),
        "consulted": CONSULTED,
    }


def build_entries():
    entries = []

    for official in FUJI_40MP_LISTED:
        aliases = fuji_aliases(official)
        notes = None
        if official == "XF80mmF2.8 R LM OIS MACRO":
            notes = (
                "Nell'elenco ufficiale il nome compatto e' «XF80mmF2.8 R LM OIS MACRO» (senza WR). "
                "Il prodotto Fujifilm corrispondente, e il nome nel catalogo RCE, e' "
                "«XF 80mm f/2.8 R LM OIS WR Macro». E' lo stesso modello, non due ottiche distinte; "
                "gli alias includono esplicitamente la forma con WR."
            )
        if official == "XF23mmF1.4 R LM WR":
            notes = (
                "Esempio richiesto: questa e' la XF 23mm f/1.4 nuova (LM WR), presente nell'elenco "
                "ufficiale 40 MP. La precedente XF23mmF1.4 R (senza LM WR) e' una voce distinta, "
                "assente dall'elenco."
            )
        entries.append(entry_base(
            eid="fuji-" + slug(official),
            canonical="FUJINON " + official,
            aliases=aliases,
            brand="Fujifilm",
            mount="Fujifilm X",
            claims=[fuji_list_claim(True)],
            notes=notes,
        ))

    for official in FUJI_40MP_NOT_LISTED:
        notes = None
        if official == "XF23mmF1.4 R":
            notes = (
                "Esempio richiesto: e' la XF 23mm f/1.4 precedente, distinta dalla XF23mmF1.4 R LM WR. "
                "Non figura nell'elenco ufficiale 40 MP. Fujifilm non la dichiara inidonea: la FAQ "
                "dice che anche le ottiche non elencate beneficiano del sensore da 40 MP. Il livello "
                "in pagina e' «non in elenco ufficiale», non «non adatto»."
            )
        if official == "XF16-55mmF2.8 R LM WR II":
            notes = (
                "Successore della XF16-55mmF2.8 R LM WR (questa seconda e' nell'elenco). "
                "La presenza del marchio II non si eredita: al 2026-11-13 la II non e' nell'elenco "
                "ufficiale. check_sources.py segnalera' un'eventuale aggiunta futura."
            )
        entries.append(entry_base(
            eid="fuji-" + slug(official),
            canonical="FUJINON " + official,
            aliases=fuji_aliases(official),
            brand="Fujifilm",
            mount="Fujifilm X",
            claims=[fuji_list_claim(False)],
            notes=notes,
        ))

    for official, extra in GF_LENSES:
        claims = [gf_line_claim()]
        extra_src = GF_INDIVIDUAL_SOURCES.get(official, [])
        if extra_src:
            claims.append({
                "type": "manufacturer_design_resolution",
                "value": "designed_for_over_100mp_individual",
                "scope": "dichiarazione esplicita sulla pagina di prodotto di questa ottica (oltre 100 MP)",
                "source_ids": extra_src,
                "consulted": CONSULTED,
            })
        aliases = fuji_aliases(official, extra=extra)
        entries.append(entry_base(
            eid="fuji-" + slug(official),
            canonical="FUJINON " + official,
            aliases=aliases,
            brand="Fujifilm",
            mount="Fujifilm G (GFX)",
            claims=claims,
        ))

    for hb in HASSELBLAD_PAGES:
        entries.append(entry_base(
            eid=hb["id"],
            canonical=hb["canonical"],
            aliases=hb["rce_aliases"],
            brand="Hasselblad",
            mount=hb["mount"],
            claims=[{
                "type": "manufacturer_design_resolution",
                "value": "designed_for_100mp",
                "scope": hb["claim_scope"],
                "source_ids": [hb["id"]],
                "consulted": CONSULTED,
            }],
        ))

    entries.append(entry_base(
        eid="nikon-z-24-70-28-s",
        canonical="NIKKOR Z 24-70mm f/2.8 S",
        aliases=[
            "Nikon Z 24-70mm f/2.8 S",
            "Nikkor Z 24-70mm f/2.8 S",
            "NIKKOR Z 24-70mm f/2.8 S",
            "Nikon Z 24-70mm F/2.8 S",
        ],
        brand="Nikon",
        mount="Nikon Z",
        claims=[{
            "type": "manufacturer_design_resolution",
            "value": "resolving_power_for_45_7mp",
            "scope": (
                "comunicato ufficiale Nikon: potere risolvente che sfrutta il potenziale di "
                "fotocamere ad alto numero di pixel come la Z 7 da 45,7 MP effettivi. "
                "Vale per questa ottica (non per la versione II, che e' un modello distinto) "
                "su full frame fino a 45,7 MP. Non si estende a 61 MP o oltre."
            ),
            "source_ids": ["nikon-z-24-70-28-s"],
            "consulted": CONSULTED,
        }],
        notes=(
            "Non si applica a «Nikon Z 24-70mm f/2.8 S II»: e' un'ottica diversa e il comunicato "
            "del 2019 riguarda solo il modello originale."
        ),
    ))

    return entries


def build():
    entries = build_entries()
    ids = [e["id"] for e in entries]
    if len(ids) != len(set(ids)):
        dup = [i for i in ids if ids.count(i) > 1]
        raise SystemExit("duplicate ids: " + str(sorted(set(dup))))

    doc = {
        "version": VERSION,
        "schema_version": SCHEMA_VERSION,
        "updated_at": CONSULTED,
        "consultation_date": CONSULTED,
        "title": "SensorLens: tabella del potere risolvente degli obiettivi",
        "rule": (
            "Niente dati inventati e niente stime travestite da dati. Ogni giudizio in pagina "
            "deve citare una voce di questa tabella e la sua fonte. Se manca la voce, il livello "
            "e' «Dato non disponibile»."
        ),
        "catalog_source": {
            "path": "lenses.json",
            "updated_at": "2026-11-10",
            "count": 1823,
            "note": (
                "Istantanea di lenses.json del 2026-11-10 (1823 obiettivi). Il «circa 1828» della "
                "richiesta e' quindi approssimativo: il match e la copertura si riferiscono a 1823."
            ),
        },
        "sensor_formats": {
            k: {"w_mm": v["w_mm"], "h_mm": v["h_mm"], "name": v["name"]}
            for k, v in __import__(
                "importlib.machinery", fromlist=["SourceFileLoader"]
            ).SourceFileLoader(
                "common", str(DIR / "common.py")
            ).load_module().SENSOR_FORMATS.items()
        },
        "pixel_pitch_formula": {
            "formula": "pitch_um = sqrt((w_mm * h_mm) / MP)",
            "example": "APS-C Fuji 23,5 x 15,6 mm a 40,2 MP: 3,02 µm",
            "note": "Assunzione: pixel quadrati che coprono l'intera superficie nominale del formato usata dal motore.",
        },
        "levels": {
            "adatto": "Fonte ufficiale che raccomanda o dichiara l'ottica adeguata a quella classe di sensore (formato + MP).",
            "al_limite": "Solo regola di lettura su P-MPix DxOMark (vedi logic.py). In v1.0.0 non ci sono voci P-MPix.",
            "non_adatto": "Solo se una fonte citata dichiara esplicitamente che l'ottica non e' adatta o non e' progettata per quella risoluzione. In v1.0.0 non ci sono voci di questo tipo: Fujifilm non dichiara inidonee le XF assenti dall'elenco 40 MP.",
            "non_in_elenco_ufficiale": "Fatto verificato: l'ottica XF non e' nell'elenco ufficiale 40 MP. Non equivale a «non adatto». In pagina va mostrata la nota Fujifilm sulle ottiche non elencate.",
            "dato_non_disponibile": "Nessuna fonte ammissibile per quell'ottica, o la fonte non copre il formato/MP scelti.",
        },
        "mtf_policy": (
            "Le curve MTF dei produttori sono escluse come fonte di giudizio. Consentono di "
            "leggere il contrasto a una certa frequenza (lp/mm) in un punto del fotogramma e a "
            "un certo diaframma, ma trasformarle in «adatto a N megapixel» richiede di scegliere "
            "una soglia di contrasto, una posizione, un diaframma e una frequenza di Nyquist: "
            "e' un'interpretazione, non un dato. Fujifilm stessa, in GFX Technologies #3, invita "
            "a guardare il grafico MTF e avverte che le ottiche «can resolve beyond what is on "
            "the chart». L'esclusione e' documentata, non una mancanza di ricerca."
        ),
        "dxomark_policy": (
            "I P-MPix DxOMark sono una fonte ammissibile, ma solo per la combinazione "
            "obiettivo+corpo misurata, e solo se il formato del corpo e' compatibile con quello "
            "scelto dall'utente. In v1.0.0 non sono state inserite voci P-MPix perche' non e' "
            "stato possibile verificare in modo sistematico e riproducibile i valori numerici "
            "sulle schede DxOMark (ogni coppia richiede un fetch e una lettura della pagina). "
            "La metodologia e' citata (fonte dxo-protocol). Le soglie di lettura sono in logic.py "
            "e nel README, dichiarate come regola di lettura, non come dato. check_sources.py "
            "potra' segnalare pagine candidate; i valori andranno verificati prima di entrare in tabella."
        ),
        "sources": SOURCES,
        "entries": entries,
        "entry_count": len(entries),
        "changelog": [
            {
                "version": VERSION,
                "date": CONSULTED,
                "text": "Prima versione: elenco ufficiale Fujifilm XF 40 MP (22 in elenco, 18 XF assenti verificati nel catalogo), dichiarazione di linea GF oltre 100 MP, 8 XCD Hasselblad con citazione esplicita a 100 MP, 1 ottica Nikon Z con citazione a 45,7 MP. Nessun P-MPix. Nessun «non adatto» da fonte ufficiale.",
            }
        ],
    }
    out = DIR / "resolving-power.json"
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return doc


if __name__ == "__main__":
    doc = build()
    by_type = {}
    for e in doc["entries"]:
        for c in e["claims"]:
            by_type[c["type"] + ":" + str(c["value"])] = by_type.get(c["type"] + ":" + str(c["value"]), 0) + 1
    print("wrote", DIR / "resolving-power.json")
    print("entries", doc["entry_count"], "sources", len(doc["sources"]))
    for k, v in sorted(by_type.items()):
        print(f"  {v:3d}  {k}")
