#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Abbinamento riproducibile tra la tabella del potere risolvente e il catalogo RCE.

Regola: nessun match fuzzy debole. In dubbio, nessun abbinamento.
Uso:
  python3 match.py
  python3 match.py --catalog /percorso/lenses.json --table resolving-power.json
  python3 match.py --uncovered-out uncovered.json

Scrive coverage.json, coverage.md e, se richiesto, uncovered.json
(lista degli obiettivi RCE senza dato, usata da check_sources.py).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from common import (
    extract_features,
    extract_focal_aperture,
    normalize_name,
    series_tag,
)

DIR = Path(__file__).resolve().parent
DEFAULT_CATALOG = Path(os.environ.get("SENSORLENS_CATALOG", str(DIR.parent.parent / "site" / "lenses.json")))
DEFAULT_TABLE = DIR / "resolving-power.json"

# Feature che, se presenti da un lato e assenti dall'altro, impediscono il match
# strutturale (modelli distinti, non varianti di scrittura).
HARD_FEATURES = frozenset({
    "ii", "iii", "apd", "lm", "wr", "macro", "pz", "ts", "plena", "noct",
    "se", "v", "p", "e", "gm", "s",
})
# Feature che possono differire solo se dichiarate come alias esplicito
# (es. WR omesso nel nome compatto ufficiale della XF 80mm macro).
# Il match strutturale le richiede uguali; l'alias esatto copre l'eccezione.


def load_table(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_catalog(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "lenses" not in data:
        raise SystemExit(f"catalogo non riconosciuto: {path}")
    return data


def rce_key(lens: dict, index: int) -> str:
    url = lens.get("u") or ""
    return f"{index}:{lens.get('b','')}|{lens.get('n','')}|{lens.get('m','')}|{url}"


def rce_label(lens: dict) -> str:
    return f"{lens.get('b','')} {lens.get('n','')} [{lens.get('m','')}]"


def entry_normalized_names(entry: dict) -> set:
    names = [entry["canonical_name"], *entry.get("aliases", [])]
    return {normalize_name(n) for n in names if n}


def structured_signature(normalized: str, original: str = "") -> tuple | None:
    focal, aperture = extract_focal_aperture(normalized)
    if not focal or not aperture:
        return None
    series = series_tag(normalized, original)
    feats = extract_features(normalized)
    # Per il confronto strutturale usiamo solo le feature «dure» piu' r/ois
    # (r distingue XF 27mm f/2.8 da XF 27mm f/2.8 R WR; ois e' parte del nome
    # di molti zoom). Tutte devono coincidere.
    return series, focal, aperture, feats


def brand_compatible(entry_brand: str, rce_brand: str) -> bool:
    a = (entry_brand or "").lower().strip()
    b = (rce_brand or "").lower().strip()
    if not a or not b:
        return True
    aliases = {
        "fujifilm": {"fujifilm", "fujinon", "fuji"},
        "nikon": {"nikon", "nikkor"},
        "hasselblad": {"hasselblad"},
        "sony": {"sony"},
        "canon": {"canon"},
        "sigma": {"sigma"},
        "panasonic": {"panasonic", "lumix"},
    }
    for canon, group in aliases.items():
        if a in group and b in group:
            return True
        if a == canon and b in group:
            return True
    # Nessun confronto a sottostringa: troppo debole («ha» in «hasselblad»).
    return a == b


def match_one(entry: dict, lens: dict) -> tuple[str, str]:
    """Restituisce ('exact'|'structured'|'', motivo). Nessun fuzzy."""
    rce_name = lens.get("n") or ""
    rce_norm = normalize_name(rce_name)
    # a volte il brand e' gia' nel nome; altre volte va premesso
    rce_full = normalize_name((lens.get("b") or "") + " " + rce_name)

    names = entry_normalized_names(entry)
    if rce_norm in names or rce_full in names:
        return "exact", "nome normalizzato uguale a canonico o a un alias esplicito"

    # Match strutturale: stessa serie, stessa focale, stessa apertura, stesso
    # insieme di feature, brand compatibile. Serve la serie (xf/gf/xcd/...)
    # per non accoppiare un 23mm f/1.4 XF con un omonimo di un'altra baionetta.
    e_sigs = []
    for n in [entry["canonical_name"], *entry.get("aliases", [])]:
        sig = structured_signature(normalize_name(n), n)
        if sig and sig[0]:  # serie obbligatoria
            e_sigs.append(sig)
    if not e_sigs:
        return "", "niente match esatto e firma strutturale non calcolabile sulla voce"

    l_sig = structured_signature(rce_full, rce_name) or structured_signature(rce_norm, rce_name)
    if not l_sig or not l_sig[0]:
        return "", "niente match esatto e firma strutturale non calcolabile sul catalogo"

    # La voce deve avere UNA firma strutturale coerente che coincida.
    # Se le alias della stessa voce hanno firme diverse (errore di redazione),
    # non si fa match strutturale: si segnalera' in verifica interna.
    unique_sigs = set(e_sigs)
    if l_sig in unique_sigs and brand_compatible(entry.get("brand", ""), lens.get("b", "")):
        # Protezione extra: feature dure identiche (gia' nell'insieme feats)
        return "structured", (
            f"stessa serie, focale, apertura e insieme di suffissi "
            f"({l_sig[0]} {l_sig[1]}mm f/{l_sig[2]} {sorted(l_sig[3])})"
        )
    return "", "firme strutturali diverse o brand non compatibile"


def run(catalog_path: Path, table_path: Path, uncovered_out: Path | None, coverage_json: Path, coverage_md: Path):
    table = load_table(table_path)
    catalog = load_catalog(catalog_path)
    lenses = catalog["lenses"]
    entries = table["entries"]
    consulted = table.get("consultation_date") or table.get("updated_at")

    # Precalcolo delle firme: altrimenti ogni coppia ricalcola tutti gli alias (~85 s).
    prepared = []
    for entry in entries:
        names = entry_normalized_names(entry)
        e_sigs = set()
        for n in [entry["canonical_name"], *entry.get("aliases", [])]:
            sig = structured_signature(normalize_name(n), n)
            if sig and sig[0]:
                e_sigs.add(sig)
        prepared.append((entry, names, e_sigs))

    # Indice: per ogni obiettivo RCE, elenco di (entry, kind, reason)
    hits = defaultdict(list)
    # per ogni entry, elenco di indici RCE
    entry_hits = defaultdict(list)

    for i, lens in enumerate(lenses):
        rce_name = lens.get("n") or ""
        rce_norm = normalize_name(rce_name)
        rce_full = normalize_name((lens.get("b") or "") + " " + rce_name)
        l_sig = structured_signature(rce_full, rce_name) or structured_signature(rce_norm, rce_name)
        for entry, names, e_sigs in prepared:
            kind, reason = "", ""
            if rce_norm in names or rce_full in names:
                kind, reason = "exact", "nome normalizzato uguale a canonico o a un alias esplicito"
            elif l_sig and l_sig[0] and l_sig in e_sigs and brand_compatible(entry.get("brand", ""), lens.get("b", "")):
                kind, reason = "structured", (
                    f"stessa serie, focale, apertura e insieme di suffissi "
                    f"({l_sig[0]} {l_sig[1]}mm f/{l_sig[2]} {sorted(l_sig[3])})"
                )
            if kind:
                hits[i].append((entry, kind, reason))
                entry_hits[entry["id"]].append(i)

    # Conflitti: un obiettivo RCE abbinato a due voci, o una voce che cattura
    # due obiettivi che dovrebbero restare distinti (segnalati, match escluso).
    doubtful = []
    confirmed = []  # (rce_index, entry, kind, reason)

    for i, pair_list in hits.items():
        if len(pair_list) == 1:
            entry, kind, reason = pair_list[0]
            confirmed.append((i, entry, kind, reason))
        else:
            doubtful.append({
                "reason": "un obiettivo del catalogo coincide con piu' voci della tabella; match escluso",
                "rce": _rce_rec(lenses[i], i),
                "entries": [
                    {"id": e["id"], "canonical_name": e["canonical_name"], "kind": k, "detail": r}
                    for e, k, r in pair_list
                ],
            })

    # Ri-filtra: se una voce e' rimasta solo in un conflitto, ok; se una voce
    # conferma due RCE, e' lecito (due esemplari usati dello stesso modello,
    # attacco/prezzo diversi). Lo si conta come copertura multipla dello stesso modello.
    confirmed_by_entry = defaultdict(list)
    for i, entry, kind, reason in confirmed:
        confirmed_by_entry[entry["id"]].append((i, kind, reason))

    # Copertura: obiettivi RCE distinti con almeno un match confermato.
    covered_indices = {i for i, _, _, _ in confirmed}
    n_total = len(lenses)
    n_covered = len(covered_indices)

    # Per marca e per tipo di fonte
    by_brand = Counter()
    by_brand_covered = Counter()
    by_claim = Counter()
    for i, lens in enumerate(lenses):
        by_brand[lens.get("b") or "(sconosciuta)"] += 1
        if i in covered_indices:
            by_brand_covered[lens.get("b") or "(sconosciuta)"] += 1
    for i, entry, kind, reason in confirmed:
        for c in entry.get("claims") or []:
            key = f"{c.get('type')}:{c.get('value')}"
            by_claim[key] += 1

    # Voci della tabella senza match RCE (es. XF33mm, GF30 T/S, XCD 20-35E)
    unmatched_entries = []
    for entry in entries:
        if entry["id"] not in confirmed_by_entry:
            unmatched_entries.append({
                "id": entry["id"],
                "canonical_name": entry["canonical_name"],
                "brand": entry.get("brand"),
                "note": "voce in tabella senza un obiettivo corrispondente nel catalogo RCE usato",
            })

    uncovered = []
    for i, lens in enumerate(lenses):
        if i not in covered_indices and not any(d["rce"]["index"] == i for d in doubtful):
            uncovered.append(_rce_rec(lens, i))

    matches = []
    for i, entry, kind, reason in sorted(confirmed, key=lambda t: t[0]):
        matches.append({
            "rce": _rce_rec(lenses[i], i),
            "entry_id": entry["id"],
            "canonical_name": entry["canonical_name"],
            "match_kind": kind,
            "reason": reason,
            "claims": [
                {"type": c.get("type"), "value": c.get("value"), "source_ids": c.get("source_ids")}
                for c in entry.get("claims") or []
            ],
        })

    coverage = {
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "table_version": table.get("version"),
        "table_consultation_date": consulted,
        "catalog": {
            "path": str(catalog_path),
            "updated_at": catalog.get("updated_at"),
            "count": n_total,
            "count_field": catalog.get("count"),
        },
        "summary": {
            "catalog_total": n_total,
            "covered": n_covered,
            "coverage_ratio": round(n_covered / n_total, 4) if n_total else 0,
            "uncovered": len(uncovered),
            "doubtful_excluded": len(doubtful),
            "table_entries": len(entries),
            "table_entries_with_rce_match": len(confirmed_by_entry),
            "table_entries_without_rce_match": len(unmatched_entries),
        },
        "by_brand": [
            {
                "brand": b,
                "catalog": by_brand[b],
                "covered": by_brand_covered.get(b, 0),
            }
            for b in sorted(by_brand, key=lambda x: (-by_brand[x], x))
        ],
        "by_claim_type_on_matched_rce_rows": [
            {"claim": k, "rce_rows": v} for k, v in sorted(by_claim.items())
        ],
        "matches": matches,
        "unmatched_table_entries": unmatched_entries,
        "doubtful_excluded": doubtful,
        "uncovered": uncovered,
    }

    coverage_json.write_text(json.dumps(coverage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    coverage_md.write_text(_render_md(coverage), encoding="utf-8")

    if uncovered_out:
        payload = {
            "generated_at": coverage["generated_at"],
            "catalog_updated_at": catalog.get("updated_at"),
            "catalog_path": str(catalog_path),
            "catalog_count": n_total,
            "uncovered_count": len(uncovered),
            "uncovered": uncovered,
            "note": (
                "Obiettivi del catalogo RCE senza una voce abbinata nella tabella del "
                "potere risolvente. Input per check_sources.py («obiettivi nuovi senza dato»)."
            ),
        }
        uncovered_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"copertura {n_covered}/{n_total} "
        f"({100.0 * n_covered / n_total:.2f}%), "
        f"dubbi esclusi {len(doubtful)}, "
        f"voci tabella senza RCE {len(unmatched_entries)}"
    )
    print("scritto", coverage_json)
    print("scritto", coverage_md)
    if uncovered_out:
        print("scritto", uncovered_out)
    return coverage


def _rce_rec(lens, index):
    return {
        "index": index,
        "brand": lens.get("b"),
        "name": lens.get("n"),
        "mount": lens.get("m"),
        "fmt": lens.get("fmt"),
        "url": lens.get("u"),
        "condition": lens.get("c"),
        "price": lens.get("p"),
    }


def _render_md(cov: dict) -> str:
    s = cov["summary"]
    cat = cov["catalog"]
    lines = []
    a = lines.append
    a("# Copertura della tabella del potere risolvente")
    a("")
    a(f"Generato: {cov['generated_at']} (orario locale della macchina).")
    a(f"Tabella: versione {cov['table_version']}, fonti consultate il {cov['table_consultation_date']}.")
    a(f"Catalogo: `{cat['path']}`, aggiornato il {cat['updated_at']}, {cat['count']} obiettivi.")
    a("")
    a("## Sintesi")
    a("")
    a(
        f"- Obiettivi coperti: **{s['covered']}/{s['catalog_total']}** "
        f"({100 * s['coverage_ratio']:.2f}%)."
    )
    a(f"- Obiettivi senza dato: {s['uncovered']}.")
    a(f"- Match dubbi esclusi: {s['doubtful_excluded']} (in dubbio, nessun abbinamento).")
    a(
        f"- Voci della tabella: {s['table_entries']}, "
        f"di cui {s['table_entries_with_rce_match']} con almeno un match RCE e "
        f"{s['table_entries_without_rce_match']} senza corrispondenza nel catalogo usato."
    )
    a("")
    a("Un obiettivo e' «coperto» se esiste un abbinamento confermato (nome normalizzato "
      "uguale a un alias, oppure stessa serie, focale, apertura e insieme di suffissi, "
      "con brand compatibile). Non si usano somiglianze approssimate.")
    a("")
    a("## Per marca")
    a("")
    a("| Marca | In catalogo | Coperti |")
    a("| --- | ---: | ---: |")
    for row in cov["by_brand"]:
        if row["covered"] or row["catalog"] >= 10:
            a(f"| {row['brand']} | {row['catalog']} | {row['covered']} |")
    a("")
    a("_Nelle sole marche con almeno un coperto, o con almeno 10 obiettivi in catalogo._")
    a("")
    a("## Per tipo di affermazione (righe RCE abbinate)")
    a("")
    a("| Tipo | Righe RCE |")
    a("| --- | ---: |")
    for row in cov["by_claim_type_on_matched_rce_rows"]:
        a(f"| `{row['claim']}` | {row['rce_rows']} |")
    a("")
    a("## Esempi verificati: XF 23mm f/1.4 nuova e precedente")
    a("")
    ex_new = [m for m in cov["matches"] if "xf-23mmf1.4-r-lm-wr" in m["entry_id"]]
    ex_old = [m for m in cov["matches"] if m["entry_id"] == "fuji-xf23mmf1.4-r"]
    if ex_new:
        for m in ex_new:
            a(f"- Nuova (in elenco 40 MP): catalogo «{m['rce']['name']}» → `{m['entry_id']}` ({m['match_kind']}).")
    else:
        a("- Nuova XF23mmF1.4 R LM WR: nessun match nel catalogo (inaspettato se il catalogo la contiene).")
    if ex_old:
        for m in ex_old:
            a(f"- Precedente (non in elenco): catalogo «{m['rce']['name']}» → `{m['entry_id']}` ({m['match_kind']}).")
    else:
        a("- Precedente XF23mmF1.4 R: nessun match nel catalogo (inaspettato se il catalogo la contiene).")
    a("")
    a("## Voci della tabella senza un obiettivo RCE")
    a("")
    if cov["unmatched_table_entries"]:
        for u in cov["unmatched_table_entries"]:
            a(f"- `{u['id']}`: {u['canonical_name']}")
    else:
        a("Nessuna.")
    a("")
    a("## Match dubbi esclusi")
    a("")
    if cov["doubtful_excluded"]:
        for d in cov["doubtful_excluded"]:
            a(f"- {d['reason']}: {d['rce']['name']} ({d['rce']['brand']}, {d['rce']['mount']})")
            for e in d["entries"]:
                a(f"  - `{e['id']}` ({e['kind']}): {e['detail']}")
    else:
        a("Nessuno. I casi potenzialmente ambigui (XF 23mm nuova/vecchia, 16-55 e 16-55 II, "
          "56mm R / R WR / R APD, 27mm e 27mm R WR) risultano distinti.")
    a("")
    a("## Limite")
    a("")
    a("La copertura e' bassa in valore assoluto perche' la regola e' ferma: solo fonti "
      "ufficiali esplicite, niente stime. La maggior parte del catalogo usato RCE "
      "(Sigma, Canon, Sony, Tamron, ottiche a fuoco manuale, ecc.) non ha una dichiarazione "
      "numerata di progetto verificata in questa versione. Per quelli la card deve scrivere "
      "«Dato non disponibile».")
    a("")
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    p.add_argument("--table", type=Path, default=DEFAULT_TABLE)
    p.add_argument("--out-json", type=Path, default=DIR / "coverage.json")
    p.add_argument("--out-md", type=Path, default=DIR / "coverage.md")
    p.add_argument("--uncovered-out", type=Path, default=DIR / "uncovered.json")
    args = p.parse_args(argv)
    run(args.catalog, args.table, args.uncovered_out, args.out_json, args.out_md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
