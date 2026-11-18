#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Controllo settimanale delle fonti della tabella del potere risolvente.

Pensato per un server Linux, Python 3 della libreria standard, senza dipendenze
esterne. Da eseguire ogni settimana (cron o timer systemd).

Non scrive mai valori in resolving-power.json senza verifica umana, tranne il
caso meccanico e certo dell'elenco ufficiale Fujifilm 40 MP, e solo con
--apply-safe.

Uso:
  python3 check_sources.py                  # dry-run (predefinito): scrive pending-updates.json
  python3 check_sources.py --dry-run        # idem
  python3 check_sources.py --apply-safe     # applica solo aggiunte certe dall'elenco Fujifilm
  python3 check_sources.py --uncovered uncovered.json

Codici di uscita:
  0  fonti raggiungibili, struttura riconosciuta (eventuali candidati stanno in pending-updates.json)
  2  una fonte e' raggiungibile ma la struttura della pagina e' cambiata (serve un avviso)
  3  una fonte non risponde o risponde con un errore HTTP (serve un avviso)
  1  errore di uso o di file locali
Se sia 2 sia 3 si verificano, il codice e' 3 (mancata risposta ha priorita' operativa)
e i messaggi di entrambi restano su stderr e in pending-updates.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html import unescape
from pathlib import Path

DIR = Path(__file__).resolve().parent
DEFAULT_TABLE = DIR / "resolving-power.json"
DEFAULT_PENDING = DIR / "pending-updates.json"
DEFAULT_BASELINE = DIR / "source-baseline.json"
DEFAULT_UNCOVERED = DIR / "uncovered.json"
DEFAULT_UNCOVERED_SNAP = DIR / "uncovered-snapshot.json"

USER_AGENT = (
    "SensorLens-source-check/1.0 "
    "(weekly source monitor for the SensorLens resolving-power table; "
    "Python 3 urllib; no scraping of personal data; "
    "https://github.com/ - contact via site operator)"
)
TIMEOUT_SEC = 30
RATE_LIMIT_SEC = 2.0

# Pagina canonica dell'elenco ufficiale XF 40 MP (stessa usata in v1.0.0).
FUJI_40MP_URL = "https://www.fujifilm-x.com/global/products/cameras/x-h2/"
FUJI_LIST_HEAD = "Use the following lenses to get the maximum benefit"
FUJI_LIST_FOOT = "The list specifies our selection of lenses"
# Nome ufficiale: XF8mmF3.5 R WR, XF70-300mmF4-5.6 R LM OIS WR, XF18-120mmF4 LM PZ WR
FUJI_NAME_RE = re.compile(
    r"^XF\d+(?:-\d+)?mmF\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?(?:\s+[A-Za-z0-9./]+)*$"
)

# Parole usate per estrarre il «contenuto rilevante» dalle pagine produttore / DxO.
RELEVANT_NEEDLES = (
    "40mp", "40 mp", "40.2", "100 megapixel", "100-megapixel", "100 million",
    "102 megapixel", "102mp", "100mp", "higher than 100", "over 100",
    "at least 100", "up to 100", "45.7", "p-mpix", "perceptual megapixel",
    "resolving power", "xf lenses supporting", "use the following lenses",
)


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def today() -> str:
    return datetime.now().astimezone().date().isoformat()


def html_to_text(html: str) -> str:
    html = re.sub(r"(?is)<script[^>]*>.*?</script>", " ", html)
    html = re.sub(r"(?is)<style[^>]*>.*?</style>", " ", html)
    html = re.sub(r"(?is)<noscript[^>]*>.*?</noscript>", " ", html)
    html = re.sub(r"(?is)<[^>]+>", " ", html)
    html = unescape(html).replace("\u00a0", " ").replace("\u2019", "'")
    html = html.replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", html).strip()


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


class Fetcher:
    def __init__(self, rate_limit=RATE_LIMIT_SEC, timeout=TIMEOUT_SEC, user_agent=USER_AGENT):
        self.rate_limit = rate_limit
        self.timeout = timeout
        self.user_agent = user_agent
        self._last = 0.0

    def get(self, url: str) -> tuple[int | None, str | None, str | None]:
        """Restituisce (http_status, body, error_message). body e' None se fallisce."""
        wait = self.rate_limit - (time.monotonic() - self._last)
        if self._last and wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(url, headers={
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en,it;q=0.8",
        })
        self._last = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                status = getattr(resp, "status", None) or resp.getcode()
                raw = resp.read()
                charset = resp.headers.get_content_charset() or "utf-8"
                try:
                    body = raw.decode(charset, errors="replace")
                except LookupError:
                    body = raw.decode("utf-8", errors="replace")
                if status >= 400:
                    return status, body, f"HTTP {status} da {url}"
                return status, body, None
        except urllib.error.HTTPError as e:
            return e.code, None, f"HTTP {e.code} da {url}: {e.reason}"
        except urllib.error.URLError as e:
            return None, None, f"nessuna risposta da {url}: {e.reason}"
        except TimeoutError:
            return None, None, f"timeout ({self.timeout}s) su {url}"
        except Exception as e:  # noqa: BLE001 - vogliamo un messaggio chiaro, non un traceback in cron
            return None, None, f"errore nel fetch di {url}: {type(e).__name__}: {e}"


def parse_fuji_40mp_list(html: str) -> tuple[list[str] | None, str]:
    """Estrae l'elenco ufficiale. (None, motivo) se la struttura non e' riconosciuta."""
    text = html_to_text(html)
    # Normalizza apostrofi tipografici gia' fatti in html_to_text.
    start = text.find(FUJI_LIST_HEAD)
    if start < 0:
        # Variante eventuale con apostrofo diverso in "X-H2's"
        start = text.lower().find("use the following lenses to get the maximum benefit")
        if start < 0:
            return None, (
                "nella pagina X-H2 non trovo la frase «Use the following lenses to get "
                "the maximum benefit». La struttura della pagina e' cambiata, oppure "
                "l'elenco e' stato spostato."
            )
    foot = text.find(FUJI_LIST_FOOT, start)
    if foot < 0:
        foot = text.lower().find("the list specifies our selection of lenses", start)
    # La nota inizia spesso con un asterisco attaccato all'ultimo nome («WR *The list»).
    if foot > 0 and text[foot-1] == "*":
        foot -= 1
    if foot < 0 or foot - start > 8000:
        return None, (
            "ho trovato l'intestazione dell'elenco 40 MP ma non la nota a pie' di elenco "
            "(«The list specifies our selection of lenses»). Struttura cambiata."
        )
    block = text[start:foot]
    # Dopo «40.2 megapixel sensor» arrivano i nomi separati da « / »
    # Togli l'intestazione fino a «sensor».
    m = re.search(r"40\.2 megapixel sensor\s*", block, re.I)
    names_part = block[m.end():] if m else block
    parts = [p.strip(" \t/|,;") for p in names_part.split(" / ")]
    names = []
    for p in parts:
        p = re.sub(r"\s+", " ", p).strip()
        p = p.strip(" *")
        if not p:
            continue
        if FUJI_NAME_RE.match(p):
            names.append(p)
        else:
            # Se in mezzo c'e' testo spurio, e' un cambio di struttura.
            return None, (
                f"nell'elenco 40 MP compare un segmento che non ha la forma di un nome "
                f"ufficiale XF: «{p[:80]}». Struttura cambiata o parsing da rivedere."
            )
    if len(names) < 10:
        return None, (
            f"l'elenco 40 MP estratto ha solo {len(names)} nomi (soglia minima 10). "
            "Struttura cambiata o pagina incompleta."
        )
    # Duplicati sarebbero un segnale di parsing rotto.
    if len(names) != len(set(names)):
        return None, "l'elenco 40 MP estratto contiene nomi duplicati; parsing da rivedere."
    return names, block


def relevant_excerpt(text: str, max_len: int = 1200) -> str:
    low = text.lower()
    hits = []
    for n in RELEVANT_NEEDLES:
        i = 0
        while True:
            j = low.find(n, i)
            if j < 0:
                break
            hits.append(j)
            i = j + len(n)
            if len(hits) > 20:
                break
    if not hits:
        # Fallback: hash di un campione stabile della pagina (titolo + primi caratteri)
        return text[:max_len]
    # Unisci finestre intorno ai colpi, in ordine.
    windows = []
    for j in hits[:12]:
        a, b = max(0, j - 80), min(len(text), j + 220)
        windows.append((a, b))
    merged = []
    for a, b in windows:
        if merged and a <= merged[-1][1] + 20:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    parts = [text[a:b] for a, b in merged]
    out = " […] ".join(parts)
    return out[:max_len]


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def official_names_in_table(table: dict) -> dict:
    """Mappa nome ufficiale XF (senza prefisso FUJINON) -> (entry, claim_value)."""
    out = {}
    for e in table.get("entries") or []:
        for c in e.get("claims") or []:
            if c.get("type") != "fujifilm_xf_40mp_list":
                continue
            # canonical_name e' «FUJINON XF...»
            canon = e.get("canonical_name") or ""
            official = canon[len("FUJINON "):] if canon.startswith("FUJINON ") else canon
            # anche il primo alias che combacia col pattern
            names = [official, *e.get("aliases", [])]
            for n in names:
                n2 = n[len("FUJINON "):] if n.startswith("FUJINON ") else n
                n2 = n2.strip()
                if FUJI_NAME_RE.match(n2):
                    out[n2] = (e, c.get("value"))
                    break
            else:
                out[official] = (e, c.get("value"))
    return out


def make_fuji_entry(official: str, consulted: str) -> dict:
    """Voce meccanica per un nuovo nome ufficiale, con alias standard."""
    try:
        from build_table import fuji_aliases, slug, fuji_list_claim, entry_base
        aliases = fuji_aliases(official)
        claim = fuji_list_claim(True)
        claim["consulted"] = consulted
        return entry_base(
            eid="fuji-" + slug(official),
            canonical="FUJINON " + official,
            aliases=aliases,
            brand="Fujifilm",
            mount="Fujifilm X",
            claims=[claim],
            notes=(
                f"Aggiunta meccanica da check_sources.py --apply-safe il {consulted}, "
                "direttamente dall'elenco ufficiale Fujifilm sulla pagina X-H2."
            ),
        )
    except Exception:
        # Fallback minimo se build_table non e' importabile.
        aliases = [official, "Fujifilm " + official, "FUJINON " + official]
        m = re.match(r"XF(\d+(?:-\d+)?)mmF(\S+)\s*(.*)$", official)
        if m:
            aliases.append(f"Fujifilm XF {m.group(1)}mm f/{m.group(2)} {m.group(3)}".strip())
        return {
            "id": "fuji-" + official.lower().replace(" ", "-").replace("/", "-"),
            "canonical_name": "FUJINON " + official,
            "aliases": aliases,
            "brand": "Fujifilm",
            "mount": "Fujifilm X",
            "claims": [{
                "type": "fujifilm_xf_40mp_list",
                "value": "listed",
                "scope": (
                    "consigliato per il sensore APS-C da 40,2 MP di X-H2 e X-T5, "
                    "con alta risoluzione da bordo a bordo alla massima apertura "
                    "(elenco ufficiale, aggiunta meccanica)"
                ),
                "source_ids": ["fuji-xh2-40mp-list", "fuji-faq-40mp"],
                "consulted": consulted,
            }],
            "notes": f"Aggiunta meccanica da check_sources.py --apply-safe il {consulted}.",
        }


def apply_safe_updates(table: dict, candidates: list, consulted: str) -> tuple[dict, list]:
    """Applica solo candidati safe_to_apply di tipo elenco Fujifilm. Restituisce (tabella, azioni)."""
    actions = []
    entries = list(table.get("entries") or [])
    by_id = {e["id"]: i for i, e in enumerate(entries)}
    official_map = official_names_in_table(table)

    for cand in candidates:
        if not cand.get("safe_to_apply"):
            continue
        kind = cand.get("kind")
        official = cand.get("official_name")
        if not official or not FUJI_NAME_RE.match(official):
            continue
        if kind == "fuji_40mp_list_new":
            # Non aggiungere se esiste gia' come listed.
            existing = official_map.get(official)
            if existing and existing[1] == "listed":
                continue
            if existing and existing[1] == "not_listed":
                # Trattato sotto come flip, se arriva anche quel kind.
                continue
            new_e = make_fuji_entry(official, consulted)
            if new_e["id"] in by_id:
                actions.append({"action": "skip_duplicate_id", "id": new_e["id"], "official_name": official})
                continue
            entries.append(new_e)
            by_id[new_e["id"]] = len(entries) - 1
            official_map[official] = (new_e, "listed")
            actions.append({
                "action": "added",
                "id": new_e["id"],
                "official_name": official,
                "source_url": FUJI_40MP_URL,
                "consulted": consulted,
            })
        elif kind == "fuji_40mp_list_now_listed":
            existing = official_map.get(official)
            if not existing:
                new_e = make_fuji_entry(official, consulted)
                entries.append(new_e)
                actions.append({
                    "action": "added_was_missing",
                    "id": new_e["id"],
                    "official_name": official,
                    "source_url": FUJI_40MP_URL,
                    "consulted": consulted,
                })
                continue
            entry, val = existing
            if val == "listed":
                continue
            for c in entry.get("claims") or []:
                if c.get("type") == "fujifilm_xf_40mp_list":
                    c["value"] = "listed"
                    c["consulted"] = consulted
                    c["scope"] = (
                        "consigliato per il sensore APS-C da 40,2 MP di X-H2 e X-T5, "
                        "con alta risoluzione da bordo a bordo alla massima apertura "
                        "(elenco ufficiale; aggiornato meccanicamente da not_listed a listed "
                        f"il {consulted})"
                    )
            entry.setdefault("notes", "")
            entry["notes"] = (
                (entry.get("notes") or "") + " "
                f"Passata da not_listed a listed da check_sources.py --apply-safe il {consulted}."
            ).strip()
            actions.append({
                "action": "flipped_to_listed",
                "id": entry["id"],
                "official_name": official,
                "source_url": FUJI_40MP_URL,
                "consulted": consulted,
            })
    if actions:
        # bump patch version
        ver = str(table.get("version") or "1.0.0")
        parts = ver.split(".")
        try:
            parts[-1] = str(int(parts[-1]) + 1)
            table["version"] = ".".join(parts)
        except ValueError:
            table["version"] = ver + "+apply-safe"
        table["updated_at"] = consulted
        table.setdefault("changelog", []).append({
            "version": table["version"],
            "date": consulted,
            "text": "check_sources.py --apply-safe: " + ", ".join(
                f"{a['action']} {a['official_name']}" for a in actions
            ),
        })
        table["entries"] = entries
        table["entry_count"] = len(entries)
    return table, actions


def compare_uncovered(current_path: Path, snapshot_path: Path, detected_at: str) -> list:
    """Candidati «obiettivi nuovi senza dato» rispetto allo snapshot precedente."""
    current = load_json(current_path, None)
    if not current:
        return []
    curr_items = current.get("uncovered") or []

    def key(item):
        return (
            item.get("url")
            or f"{item.get('brand')}|{item.get('name')}|{item.get('mount')}"
        )

    curr_keys = {key(i): i for i in curr_items}
    prev = load_json(snapshot_path, None)
    if not prev:
        # Prima esecuzione: non segnalare tutto il catalogo come «nuovo».
        # Lo snapshot viene scritto a fine corsa.
        return []
    prev_keys = {key(i) for i in (prev.get("uncovered") or [])}
    prev_count = prev.get("catalog_count")
    # Se un obiettivo era coperto e ora non lo e', o e' comparso nel catalogo:
    new = []
    for k, item in curr_keys.items():
        if k not in prev_keys:
            new.append({
                "kind": "new_lens_without_data",
                "safe_to_apply": False,
                "detected_at": detected_at,
                "url": item.get("url"),
                "rce": item,
                "excerpt": (
                    f"Obiettivo nuovo o non piu' coperto, senza dato in tabella: "
                    f"{item.get('brand')} {item.get('name')} [{item.get('mount')}]"
                ),
                "note": (
                    "Prodotto da match.py (uncovered.json) confrontato con lo snapshot "
                    "della corsa precedente. Non si aggiunge alla tabella senza una fonte."
                ),
            })
    return new


def run(args) -> int:
    detected_at = now_iso()
    consulted = today()
    table_path = args.table
    if not table_path.exists():
        print(f"ERRORE: tabella non trovata: {table_path}", file=sys.stderr)
        return 1
    table = load_json(table_path)
    baseline = load_json(args.baseline, default={}) or {}
    first_baseline = not baseline.get("sources")

    fetcher = Fetcher(rate_limit=args.rate_limit, timeout=args.timeout)
    candidates = []
    errors = []
    structure_errors = []
    fetch_errors = []
    new_baseline_sources = {}
    fuji_names = None

    # --- 1) Elenco ufficiale Fujifilm 40 MP ---
    status, body, err = fetcher.get(FUJI_40MP_URL)
    if err or not body:
        fetch_errors.append({
            "url": FUJI_40MP_URL,
            "message": err or "risposta vuota",
            "http_status": status,
        })
        print(f"ERRORE: elenco ufficiale Fujifilm 40 MP non raggiungibile. {err}", file=sys.stderr)
    else:
        names, info = parse_fuji_40mp_list(body)
        if names is None:
            structure_errors.append({
                "url": FUJI_40MP_URL,
                "message": info,
            })
            print(f"ERRORE: struttura dell'elenco Fujifilm 40 MP cambiata. {info}", file=sys.stderr)
        else:
            fuji_names = names
            extract_hash = sha256_text("\n".join(names))
            new_baseline_sources["fuji-xh2-40mp-list"] = {
                "url": FUJI_40MP_URL,
                "kind": "fuji_40mp_list",
                "hash": extract_hash,
                "names": names,
                "checked_at": detected_at,
            }
            prev = (baseline.get("sources") or {}).get("fuji-xh2-40mp-list") or {}
            official_map = official_names_in_table(table)
            listed_in_table = {n for n, (_, v) in official_map.items() if v == "listed"}
            not_listed_in_table = {n for n, (_, v) in official_map.items() if v == "not_listed"}

            for n in names:
                if n in listed_in_table:
                    continue
                if n in not_listed_in_table:
                    candidates.append({
                        "kind": "fuji_40mp_list_now_listed",
                        "safe_to_apply": True,
                        "official_name": n,
                        "entry_id": official_map[n][0]["id"],
                        "url": FUJI_40MP_URL,
                        "excerpt": n,
                        "detected_at": detected_at,
                        "note": (
                            "Questa ottica era registrata come assente dall'elenco ufficiale "
                            "ed ora compare nell'elenco X-H2. Aggiornamento meccanico e certo: "
                            "si puo' applicare con --apply-safe."
                        ),
                    })
                else:
                    candidates.append({
                        "kind": "fuji_40mp_list_new",
                        "safe_to_apply": True,
                        "official_name": n,
                        "url": FUJI_40MP_URL,
                        "excerpt": n,
                        "detected_at": detected_at,
                        "note": (
                            "Nuovo nome nell'elenco ufficiale Fujifilm 40 MP, non presente in "
                            "tabella. Aggiunta meccanica e certa: si puo' applicare con --apply-safe, "
                            "con fonte e data."
                        ),
                    })
            # Rimozioni: non si applicano in automatico.
            for n in sorted(listed_in_table):
                if n not in names:
                    entry, _ = official_map[n]
                    candidates.append({
                        "kind": "fuji_40mp_list_removed",
                        "safe_to_apply": False,
                        "official_name": n,
                        "entry_id": entry["id"],
                        "url": FUJI_40MP_URL,
                        "excerpt": n,
                        "detected_at": detected_at,
                        "note": (
                            "Questa ottica e' in tabella come «listed» ma non compare piu' "
                            "nell'elenco ufficiale. Non si applica in automatico: va verificato "
                            "se l'elenco e' stato ridotto o se il parser e' incompleto."
                        ),
                    })
            if prev.get("hash") and prev["hash"] != extract_hash:
                old = prev.get("names") or []
                added = [n for n in names if n not in old]
                removed = [n for n in old if n not in names]
                candidates.append({
                    "kind": "source_content_changed",
                    "safe_to_apply": False,
                    "source_id": "fuji-xh2-40mp-list",
                    "url": FUJI_40MP_URL,
                    "excerpt": (
                        f"elenco attuale ({len(names)} ottiche). "
                        f"Aggiunte rispetto al baseline: {added or 'nessuna'}. "
                        f"Uscite: {removed or 'nessuna'}."
                    ),
                    "detected_at": detected_at,
                    "previous_hash": prev["hash"],
                    "current_hash": extract_hash,
                    "note": "Cambio dell'elenco ufficiale rispetto al baseline. I singoli nomi nuovi sono anche candidati fuji_40mp_list_new.",
                })

    # --- 2) Altre fonti citate in tabella (produttori, FAQ, DxO, metodologia) ---
    # Deduplica per URL.
    seen_urls = {FUJI_40MP_URL}
    for src in table.get("sources") or []:
        url = src.get("url")
        sid = src.get("id")
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        # Pagine metodologiche si controllano per raggiungibilita' e cambio struttura/hash,
        # senza mai applicare valori.
        status, body, err = fetcher.get(url)
        if err or not body:
            fetch_errors.append({"url": url, "source_id": sid, "message": err or "risposta vuota", "http_status": status})
            print(f"ERRORE: fonte non raggiungibile: {sid or url}. {err}", file=sys.stderr)
            continue
        text = html_to_text(body)
        excerpt = relevant_excerpt(text)
        # Se la fonte aveva un estratto noto, deve ancora trovarsi (o un nucleo).
        stored = (src.get("excerpt") or "").strip()
        structure_ok = True
        structure_msg = ""
        if stored:
            # Confronto per un nucleo significativo (prime 80 caratteri «parlanti»).
            nucleus = re.sub(r"\s+", " ", stored)[:120]
            # Togli punti di sospensione e artefatti.
            # Cerchiamo almeno 8 parole consecutive dell'estratto originale.
            words = [w for w in re.split(r"\s+", stored) if len(w) > 3][:12]
            missing = 0
            for w in words:
                if w.lower() not in text.lower():
                    missing += 1
            if words and missing / len(words) > 0.5:
                structure_ok = False
                structure_msg = (
                    f"l'estratto conservato per «{sid}» non si ritrova piu' nella pagina "
                    f"({missing}/{len(words)} parole caratteristiche assenti). "
                    "Struttura o contenuto rilevante cambiati: va verificato a mano, "
                    "nessun valore viene scritto in tabella."
                )
        if not structure_ok:
            structure_errors.append({"url": url, "source_id": sid, "message": structure_msg})
            print(f"ERRORE: struttura o contenuto rilevante cambiati: {sid}. {structure_msg}", file=sys.stderr)
        h = sha256_text(excerpt)
        new_baseline_sources[sid or url] = {
            "url": url,
            "kind": src.get("kind") or "source",
            "hash": h,
            "excerpt": excerpt[:800],
            "checked_at": detected_at,
            "http_status": status,
        }
        prev = (baseline.get("sources") or {}).get(sid or url) or {}
        if prev.get("hash") and prev["hash"] != h and structure_ok:
            candidates.append({
                "kind": "source_content_changed",
                "safe_to_apply": False,
                "source_id": sid,
                "url": url,
                "excerpt": excerpt[:800],
                "detected_at": detected_at,
                "previous_hash": prev["hash"],
                "current_hash": h,
                "note": (
                    "Il contenuto rilevante della fonte e' cambiato rispetto al baseline. "
                    "Puo' essere un aggiornamento della pagina o un cambio minore. "
                    "Non si applica in automatico: va letto e, se necessario, aggiornata "
                    "la tabella a mano con fonte e data."
                ),
            })

    # --- 3) Obiettivi nuovi senza dato (output di match.py) ---
    if args.uncovered and args.uncovered.exists():
        new_unc = compare_uncovered(args.uncovered, args.uncovered_snapshot, detected_at)
        candidates.extend(new_unc)

    # --- 4) --apply-safe ---
    applied = []
    apply_mode = bool(args.apply_safe)
    if apply_mode:
        safe = [c for c in candidates if c.get("safe_to_apply")]
        if safe:
            backup = table_path.with_suffix(table_path.suffix + f".bak-{consulted}")
            backup.write_text(table_path.read_text(encoding="utf-8"), encoding="utf-8")
            new_table, applied = apply_safe_updates(table, safe, consulted)
            if applied:
                table_path.write_text(
                    json.dumps(new_table, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                print(f"apply-safe: {len(applied)} modifiche, backup in {backup}")
                for a in applied:
                    print(f"  {a['action']}: {a['official_name']}")
            else:
                print("apply-safe: nessun candidato applicabile.")
        else:
            print("apply-safe: nessun candidato safe_to_apply.")
    else:
        print("dry-run: nessuna scrittura su resolving-power.json.")

    # --- 5) Aggiorna baseline (anche in dry-run: serve al giro successivo).
    # La baseline e' un hash del contenuto osservato, non un giudizio.
    if not args.no_baseline_update and (new_baseline_sources or first_baseline):
        merged = dict(baseline.get("sources") or {})
        merged.update(new_baseline_sources)
        out_b = {
            "updated_at": detected_at,
            "sources": merged,
            "note": (
                "Baseline dei contenuti rilevanti, scritta da check_sources.py. "
                "Non costituisce un giudizio e non entra in resolving-power.json."
            ),
        }
        args.baseline.write_text(json.dumps(out_b, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if first_baseline:
            print(f"baseline inizializzata in {args.baseline}")
        else:
            print(f"baseline aggiornata in {args.baseline}")

    # Snapshot uncovered (dopo il confronto).
    if args.uncovered and args.uncovered.exists() and not args.no_uncovered_snapshot:
        args.uncovered_snapshot.write_text(
            args.uncovered.read_text(encoding="utf-8"), encoding="utf-8"
        )

    pending = {
        "checked_at": detected_at,
        "mode": "apply-safe" if apply_mode else "dry-run",
        "table_version": (load_json(table_path) or {}).get("version"),
        "fuji_40mp_list": fuji_names,
        "fuji_40mp_count": len(fuji_names) if fuji_names else None,
        "candidates": candidates,
        "applied": applied,
        "errors": {
            "fetch": fetch_errors,
            "structure": structure_errors,
        },
        "note": (
            "Questo file contiene solo candidati. I valori non vanno copiati in "
            "resolving-power.json senza verifica, salvo le aggiunte meccaniche "
            "dall'elenco ufficiale Fujifilm applicate con --apply-safe."
        ),
    }
    args.pending.write_text(json.dumps(pending, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"scritto {args.pending} ({len(candidates)} candidati, {len(fetch_errors)} fetch error, {len(structure_errors)} structure error)")

    if fetch_errors:
        print(
            f"USCITA 3: {len(fetch_errors)} fonte/i non rispondono. "
            "Resta valida l'ultima tabella buona; serve un avviso.",
            file=sys.stderr,
        )
        return 3
    if structure_errors:
        print(
            f"USCITA 2: {len(structure_errors)} fonte/i hanno cambiato struttura. "
            "Resta valida l'ultima tabella buona; serve un avviso.",
            file=sys.stderr,
        )
        return 2
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--table", type=Path, default=DEFAULT_TABLE)
    p.add_argument("--pending", type=Path, default=DEFAULT_PENDING)
    p.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    p.add_argument("--uncovered", type=Path, default=DEFAULT_UNCOVERED,
                   help="Output di match.py con gli obiettivi senza dato")
    p.add_argument("--uncovered-snapshot", type=Path, default=DEFAULT_UNCOVERED_SNAP)
    p.add_argument("--dry-run", action="store_true", default=True,
                   help="Non scrivere resolving-power.json (predefinito)")
    p.add_argument("--apply-safe", action="store_true",
                   help="Applica solo aggiunte certe dall'elenco ufficiale Fujifilm 40 MP")
    p.add_argument("--timeout", type=int, default=TIMEOUT_SEC)
    p.add_argument("--rate-limit", type=float, default=RATE_LIMIT_SEC)
    p.add_argument("--no-baseline-update", action="store_true")
    p.add_argument("--no-uncovered-snapshot", action="store_true")
    args = p.parse_args(argv)
    if args.apply_safe:
        args.dry_run = False
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
