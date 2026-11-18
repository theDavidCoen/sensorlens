#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Logica dei livelli adatto / al limite / non adatto / non in elenco / dato non disponibile.

Le soglie su P-MPix sono una regola di lettura, non un dato di laboratorio.
Il motore di equivalenza ottica (focale e apertura equivalenti) non viene toccato.
"""

from __future__ import annotations

from typing import Any, Optional

from common import (
    APSC_IDS,
    FF_IDS,
    GFX_IDS,
    SENSOR_FORMATS,
    indicative_diffraction_f_number,
    pixel_pitch_um,
)

# Soglie P-MPix, dichiarazione esplicita: regola di lettura, non un dato DxOMark.
# Motivazione (vedi anche README e guida):
# DxOMark scrive che per la maggior parte delle ottiche il P-MPix e' tipicamente
# tra il 50% e il 100% dei pixel del sensore del corpo di prova, e che differenze
# sotto 1 P-MPix di solito non si notano.
# - >= 85% dei MP del corpo di prova: l'ottica non e' il collo di bottiglia evidente
#   su quel corpo → «adatto» (solo per quel corpo / stessa classe).
# - 60-85%: l'accoppiata rende una frazione visibilmente inferiore ai MP del sensore
#   → «al limite».
# - < 60%: resa percepita nettamente sotto il conteggio del sensore → «non adatto»
#   come sola lettura di quel test, mai come verdetto del produttore.
# Si applica solo se il formato del corpo di prova e' compatibile con quello scelto
# e i MP dell'utente coincidono (tolleranza 5%) con quelli del corpo di prova.
PMPIX_ADATTO = 0.85
PMPIX_AL_LIMITE = 0.60
PMPIX_MP_TOLERANCE = 0.05

# Classe APS-C «40 MP» coperta dall'elenco Fujifilm: 40-45 MP (X-H2/X-T5 e successive
# da 40,2 MP). Oltre 45 MP su APS-C Fujifilm non ha fatto una dichiarazione.
# Sotto 40 MP, un'ottica gia' raccomandata per 40,2 MP si considera adatta a fortiori
# (regola di lettura dichiarata: il caso piu' esigente e' gia' coperto).
FUJI_40MP_CLASS_MIN = 40.0
FUJI_40MP_CLASS_MAX = 45.0

# Dichiarazioni GF: «higher than 100», «over 100MP», «at least 100», e in un caso
# esplicito «102-megapixel setup» (GF32-64 + GFX100S). Tetto: 102 MP, il massimo
# attuale della linea GFX.
GF_MP_MAX = 102.0

# Hasselblad: le pagine citano «100 million pixels» / «100-megapixel sensor».
# Non si estende a 102 MP.
HB_MP_MAX = 100.0

# Nikon Z 24-70 f/2.8 S: 45,7 MP della Z 7.
NIKON_2470_MP_MAX = 45.7


LEVELS = (
    "adatto",
    "al_limite",
    "non_adatto",
    "non_in_elenco_ufficiale",
    "dato_non_disponibile",
)


def is_apsc(format_id: str) -> bool:
    return format_id in APSC_IDS


def evaluate(entry: Optional[dict], format_id: str, megapixels: Optional[float]) -> dict:
    """Restituisce il giudizio per una voce della tabella, un formato e un MP.

    Se megapixels e' None, la card in pagina non dovrebbe comparire (la risoluzione
    e' facoltativa). Qui si restituisce comunque dato_non_disponibile con spiegazione.
    Se entry e' None, non c'e' una voce in tabella.
    """
    if format_id not in SENSOR_FORMATS:
        return _result(
            "dato_non_disponibile",
            "Formato del sensore non riconosciuto dal motore.",
            [],
            format_id,
            megapixels,
        )
    if megapixels is None or megapixels <= 0:
        return _result(
            "dato_non_disponibile",
            "La risoluzione del sensore non e' stata impostata. Senza MP non si esprime un giudizio.",
            [],
            format_id,
            megapixels,
        )

    pitch = pixel_pitch_um(format_id, megapixels)
    n_diff = indicative_diffraction_f_number(pitch)
    context = {
        "format_id": format_id,
        "format_name": SENSOR_FORMATS[format_id]["name"],
        "megapixels": megapixels,
        "pixel_pitch_um": round(pitch, 3),
        "indicative_diffraction_f_number": round(n_diff, 1),
        "indicative_diffraction_note": (
            "Diaframma indicativo (regola di lettura): disco di Airy con diametro pari a "
            "2 pixel, lambda 550 nm, formula N = 2p / (2.44 * lambda). Non e' una misura "
            "sull'obiettivo."
        ),
    }

    if entry is None:
        r = _result(
            "dato_non_disponibile",
            (
                "Per questo obiettivo non c'e' una voce nella tabella del potere risolvente. "
                "Non esistono, tra le fonti ammesse e verificate, dichiarazioni utilizzabili. "
                "Nessuna stima viene proposta al posto del dato."
            ),
            [],
            format_id,
            megapixels,
        )
        r["sensor"] = context
        return r

    claims = entry.get("claims") or []
    sources_used = []

    # 1) Elenco ufficiale Fujifilm 40 MP, solo su APS-C.
    list_claims = [c for c in claims if c.get("type") == "fujifilm_xf_40mp_list"]
    if list_claims and is_apsc(format_id):
        c = list_claims[0]
        sources_used.extend(c.get("source_ids") or [])
        if c.get("value") == "listed":
            if megapixels <= FUJI_40MP_CLASS_MAX:
                # include sia >=40 sia <40 (a fortiori)
                if megapixels >= FUJI_40MP_CLASS_MIN:
                    msg = (
                        "L'ottica figura nell'elenco ufficiale Fujifilm delle XF con potere "
                        "risolvente da 40 MP da bordo a bordo alla massima apertura "
                        "(sensori X-H2 / X-T5 da 40,2 MP). Il formato scelto e' APS-C e la "
                        "risoluzione rientra nella classe 40-45 MP coperta da quell'elenco."
                    )
                else:
                    msg = (
                        "L'ottica figura nell'elenco ufficiale Fujifilm per i sensori APS-C "
                        "da 40,2 MP. La risoluzione scelta e' inferiore a 40 MP: si considera "
                        "adatta a fortiori (regola di lettura dichiarata: il caso piu' esigente "
                        "e' gia' coperto dalla fonte). Non e' una misura aggiuntiva."
                    )
                r = _result("adatto", msg, sources_used, format_id, megapixels, claims_used=[c])
                r["sensor"] = context
                return r
            # Oltre 45 MP APS-C: Fujifilm non ha dichiarato questa classe.
            r = _result(
                "dato_non_disponibile",
                (
                    "L'ottica e' nell'elenco ufficiale per i 40,2 MP (X-H2/X-T5), ma Fujifilm "
                    "non ha dichiarato la stessa prestazione per un APS-C oltre 45 MP. "
                    "Il fatto dell'elenco 40 MP resta visibile; il giudizio su questa "
                    "risoluzione piu' alta non viene esteso."
                ),
                sources_used,
                format_id,
                megapixels,
                claims_used=[c],
            )
            r["sensor"] = context
            r["related_fact"] = "listed_for_40mp_only"
            return r
        if c.get("value") == "not_listed":
            msg = (
                "L'ottica non figura nell'elenco ufficiale Fujifilm delle XF con potere "
                "risolvente da 40 MP da bordo a bordo alla massima apertura. "
                "Fujifilm precisa che tutti gli obiettivi X-mount si possono usare su "
                "X-H2 e X-T5, e che anche le ottiche non elencate permettono di "
                "sperimentare il miglioramento di risoluzione del sensore da 40 MP. "
                "L'assenza dall'elenco non equivale a «non adatto»."
            )
            # Il fatto e' significativo soprattutto a >= 40 MP; sotto 40 MP lo si
            # mostra comunque, perche' e' un dato verificato sull'ottica.
            r = _result(
                "non_in_elenco_ufficiale",
                msg,
                sources_used,
                format_id,
                megapixels,
                claims_used=[c],
            )
            r["sensor"] = context
            return r

    # 2) Dichiarazioni di progetto del produttore (GF, Hasselblad, Nikon, ecc.).
    design = [c for c in claims if c.get("type") == "manufacturer_design_resolution"]
    if design:
        # GF over 100 MP
        gf = [c for c in design if str(c.get("value", "")).startswith("designed_for_over_100mp")]
        if gf and format_id in GFX_IDS:
            sources_used = []
            for c in gf:
                sources_used.extend(c.get("source_ids") or [])
            if megapixels <= GF_MP_MAX:
                r = _result(
                    "adatto",
                    (
                        "Fujifilm dichiara che le ottiche della linea GF sono progettate per "
                        "risoluzioni superiori a 100 megapixel (e, in una pagina di prodotto, "
                        "«resolves sensors over 100MP»; su GF32-64 e' citato un insieme da "
                        "102 MP con GFX100S). Il formato scelto e' il medio formato 44x33 e "
                        f"la risoluzione ({megapixels:g} MP) non supera i 102 MP coperti da queste fonti."
                    ),
                    sources_used,
                    format_id,
                    megapixels,
                    claims_used=gf,
                )
                r["sensor"] = context
                return r
            r = _result(
                "dato_non_disponibile",
                (
                    "Le dichiarazioni Fujifilm sulla linea GF coprono risoluzioni superiori "
                    "a 100 MP e il sistema da 102 MP. Non c'e' una fonte per un sensore GFX "
                    f"da {megapixels:g} MP, oltre quel tetto."
                ),
                sources_used,
                format_id,
                megapixels,
                claims_used=gf,
            )
            r["sensor"] = context
            return r

        hb = [c for c in design if c.get("value") == "designed_for_100mp"]
        if hb and format_id in GFX_IDS:
            sources_used = []
            for c in hb:
                sources_used.extend(c.get("source_ids") or [])
            if megapixels <= HB_MP_MAX:
                r = _result(
                    "adatto",
                    (
                        "Hasselblad, sulla pagina ufficiale di questa ottica XCD, dichiara "
                        "che soddisfa i requisiti di risoluzione di un sensore da 100 milioni "
                        "di pixel (formato 44x33, come X2D 100C). La risoluzione scelta non "
                        "supera i 100 MP."
                    ),
                    sources_used,
                    format_id,
                    megapixels,
                    claims_used=hb,
                )
                r["sensor"] = context
                return r
            r = _result(
                "dato_non_disponibile",
                (
                    "La dichiarazione Hasselblad e' riferita a un sensore da 100 megapixel. "
                    f"Non viene estesa a {megapixels:g} MP."
                ),
                sources_used,
                format_id,
                megapixels,
                claims_used=hb,
            )
            r["sensor"] = context
            return r

        nk = [c for c in design if c.get("value") == "resolving_power_for_45_7mp"]
        if nk and format_id in FF_IDS:
            sources_used = []
            for c in nk:
                sources_used.extend(c.get("source_ids") or [])
            if megapixels <= NIKON_2470_MP_MAX + 0.3:  # 45.7, margine di arrotondamento
                r = _result(
                    "adatto",
                    (
                        "Il comunicato ufficiale Nikon del 14 febbraio 2019 attribuisce a questa "
                        "ottica (NIKKOR Z 24-70mm f/2.8 S, non la versione II) un potere "
                        "risolvente che sfrutta il potenziale di fotocamere come la Z 7 da "
                        "45,7 MP effettivi. Il formato e' full frame e la risoluzione scelta "
                        "non supera quel valore."
                    ),
                    sources_used,
                    format_id,
                    megapixels,
                    claims_used=nk,
                )
                r["sensor"] = context
                return r
            r = _result(
                "dato_non_disponibile",
                (
                    "La dichiarazione Nikon e' riferita a 45,7 MP (Z 7). Non viene estesa "
                    f"a {megapixels:g} MP."
                ),
                sources_used,
                format_id,
                megapixels,
                claims_used=nk,
            )
            r["sensor"] = context
            return r

    # 3) P-MPix, solo con corpo compatibile (in v1.0.0 non ci sono voci; la branca e' pronta).
    pm = [c for c in claims if c.get("type") == "dxomark_pmix"]
    if pm:
        r = _evaluate_pmix(pm, format_id, megapixels, context)
        if r is not None:
            return r

    # 4) Eventuali claim presenti ma fuori ambito (es. elenco XF 40 MP con formato GFX).
    if claims:
        types = ", ".join(sorted({c.get("type", "?") for c in claims}))
        r = _result(
            "dato_non_disponibile",
            (
                "Esiste almeno una fonte su questa ottica, ma non si applica al formato o "
                f"alla risoluzione scelti (tipi di affermazione: {types}). Il dato non viene "
                "trasferito a un sensore diverso da quello della fonte."
            ),
            [],
            format_id,
            megapixels,
            claims_used=claims,
        )
        r["sensor"] = context
        return r

    r = _result(
        "dato_non_disponibile",
        "Nessuna fonte ammissibile per questo obiettivo.",
        [],
        format_id,
        megapixels,
    )
    r["sensor"] = context
    return r


def _evaluate_pmix(claims, format_id, megapixels, context):
    usable = []
    for c in claims:
        body = c.get("tested_body") or {}
        body_fmt = body.get("format_id")
        body_mp = body.get("megapixels")
        pmix = c.get("value")
        if body_fmt is None or body_mp is None or pmix is None:
            continue
        if body_fmt != format_id:
            continue
        if abs(float(body_mp) - float(megapixels)) / float(body_mp) > PMPIX_MP_TOLERANCE:
            continue
        usable.append(c)
    if not usable:
        return None
    # Se ci sono piu' misure sullo stesso formato e MP, si prende la più recente
    # e si dichiarano tutte. Non si media in silenzio.
    usable.sort(key=lambda c: c.get("consulted") or c.get("source_date") or "", reverse=True)
    c = usable[0]
    body = c["tested_body"]
    pmix = float(c["value"])
    ratio = pmix / float(body["megapixels"])
    sources = []
    for u in usable:
        sources.extend(u.get("source_ids") or [])
    if ratio >= PMPIX_ADATTO:
        level = "adatto"
        band = f"P-MPix {pmix:g} su {body.get('name', 'corpo di prova')} da {body['megapixels']:g} MP (rapporto {ratio:.0%} >= {PMPIX_ADATTO:.0%})"
    elif ratio >= PMPIX_AL_LIMITE:
        level = "al_limite"
        band = f"P-MPix {pmix:g} su {body.get('name', 'corpo di prova')} da {body['megapixels']:g} MP (rapporto {ratio:.0%}, fascia {PMPIX_AL_LIMITE:.0%}-{PMPIX_ADATTO:.0%})"
    else:
        level = "non_adatto"
        band = f"P-MPix {pmix:g} su {body.get('name', 'corpo di prova')} da {body['megapixels']:g} MP (rapporto {ratio:.0%} < {PMPIX_AL_LIMITE:.0%})"
    msg = (
        f"{band}. Questa soglia e' una regola di lettura di SensorLens, non un dato DxOMark. "
        "Il P-MPix vale solo per la combinazione obiettivo+corpo misurata e non si confronta "
        "tra corpi diversi. Differenze sotto 1 P-MPix, scrive DxOMark, di solito non si notano."
    )
    r = _result(level, msg, sources, format_id, megapixels, claims_used=usable)
    r["sensor"] = context
    r["reading_rule"] = {
        "adatto_min_ratio": PMPIX_ADATTO,
        "al_limite_min_ratio": PMPIX_AL_LIMITE,
        "ratio": round(ratio, 3),
        "declared_as": "reading_rule_not_a_measurement",
    }
    return r


def _result(level, explanation, source_ids, format_id, megapixels, claims_used=None):
    return {
        "level": level,
        "explanation": explanation,
        "source_ids": list(dict.fromkeys(source_ids)),
        "format_id": format_id,
        "megapixels": megapixels,
        "claims_used": claims_used or [],
    }


def card_copy_it(result: dict, lens_name: str = "") -> dict:
    """Testi in italiano pronti per la card, con il livello e la spiegazione."""
    titles = {
        "adatto": "Adatto",
        "al_limite": "Al limite",
        "non_adatto": "Non adatto",
        "non_in_elenco_ufficiale": "Non figura nell'elenco ufficiale",
        "dato_non_disponibile": "Dato non disponibile",
    }
    level = result["level"]
    return {
        "title": titles.get(level, level),
        "level": level,
        "body": result["explanation"],
        "lens_name": lens_name,
        "sources_to_cite": result.get("source_ids") or [],
    }
