#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Giri di aggiornamento SensorLens: catalogo, foto, abbinamento potere risolvente, fonti.

Cartella del sito: --site, oppure $SENSORLENS_SITE (= <DOCROOT>/<SITE_DIR>).
Cache predefinita: --cache, oppure $SENSORLENS_CACHE, altrimenti ~/.cache/sensorlens.
ALERT: <cache>/sensorlens/ALERT (un ALERT nel vecchio percorso <cache>/ALERT viene spostato).
Tabella e strumenti del potere risolvente: $SENSORLENS_RP_DIR, altrimenti
<site>/../potere-risolvente o accanto a questo script.

Regole ferme:
- Nessun valore di potere risolvente viene scritto automaticamente se non è
  una aggiunta meccanica dall'elenco ufficiale Fujifilm (URL ufficiale).
  Tutto il resto finisce in pending/ per approvazione, con fonte e data.
- Se un giro fallisce, l'ultima versione buona resta al suo posto
  (atomic_write già nel server) e si scrive ALERT + stato error.
"""
from __future__ import annotations
import json, os, sys, traceback
from datetime import datetime, timezone
from pathlib import Path

def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")

def default_cache_dir():
    """$SENSORLENS_CACHE, altrimenti ~/.cache/sensorlens."""
    v = os.environ.get("SENSORLENS_CACHE")
    if v:
        return v
    return str(Path(os.path.expanduser("~")) / ".cache" / "sensorlens")

def default_site_dir():
    """Cartella del sito (<DOCROOT>/<SITE_DIR>): $SENSORLENS_SITE, obbligatoria se manca --site."""
    v = os.environ.get("SENSORLENS_SITE")
    if v:
        return v
    raise SystemExit("cartella del sito non indicata: usare --site o SENSORLENS_SITE")

def default_rp_dir():
    """Cartella con resolving-power.json, match.py e check_sources.py ($SENSORLENS_RP_DIR)."""
    v = os.environ.get("SENSORLENS_RP_DIR")
    return Path(v) if v else None

def atomic_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)

def load_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return default if default is not None else {}

def alert_path(cache_dir):
    """Percorso dedicato: <cache>/sensorlens/ALERT (default ~/.cache/sensorlens/sensorlens/ALERT)."""
    return Path(cache_dir) / "sensorlens" / "ALERT"

def _move_alert(src, dest, dest_prev):
    """Sposta src in dest (o dest_prev se dest c'è già), senza perderlo."""
    if not src.is_file():
        return
    try:
        if src.resolve() == dest.resolve():
            return
    except OSError:
        pass
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        os.replace(src, dest)
    else:
        if not dest_prev.exists():
            os.replace(src, dest_prev)

def migrate_alert(cache_dir):
    """Sposta un eventuale ALERT vecchio nel percorso nuovo, senza perderlo.

    Origine considerata: <cache>/ALERT (percorso pre-v9e, stessa cache).
    Destinazione: <cache>/sensorlens/ALERT. Se il nuovo esiste già, l'eventuale
    vecchio va in ALERT.prev.
    """
    cache = Path(cache_dir)
    new = alert_path(cache_dir)
    prev = new.parent / "ALERT.prev"
    _move_alert(cache / "ALERT", new, prev)
    return new

def write_alert(cache_dir, message, kind="error"):
    dest = migrate_alert(cache_dir)
    dest.parent.mkdir(parents=True, exist_ok=True)
    body = {"at": now_iso(), "kind": kind, "message": message}
    dest.write_text(json.dumps(body, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ALERT:", message, file=sys.stderr)
    return body

def clear_alert(cache_dir):
    migrate_alert(cache_dir)
    p = alert_path(cache_dir)
    if p.exists():
        try: p.unlink()
        except OSError: pass

def status_path(site_dir):
    return Path(site_dir) / "update-status.json"

def load_status(site_dir):
    return load_json(status_path(site_dir), {})

def save_status(site_dir, st):
    atomic_json(status_path(site_dir), st)

def _norm(s):
    import re, unicodedata
    s = unicodedata.normalize("NFKD", (s or "")).encode("ascii", "ignore").decode()
    s = s.lower()
    s = s.replace("×", "x").replace("\u2013", "-").replace("\u2014", "-")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())

def default_match(lenses, entries):
    """Abbinamento conservativo per nome o URL. Nessun giudizio inventato."""
    by_u = {}
    by_n = {}
    for e in entries or []:
        u = (e.get("u") or e.get("url") or "").strip()
        n = _norm(e.get("name") or e.get("n") or e.get("model") or "")
        if u: by_u[u] = e
        if n: by_n.setdefault(n, e)
    matched, unmatched = [], []
    for L in lenses or []:
        u = L.get("u") or ""
        n = _norm(L.get("n") or "")
        e = by_u.get(u) or by_n.get(n)
        if e:
            matched.append({"u": u, "n": L.get("n"), "entry": e.get("id") or e.get("name") or n})
        else:
            unmatched.append({"u": u, "n": L.get("n")})
    return matched, unmatched


def run_match(site_dir, lenses, cache_dir=None):
    """Abbina il catalogo alla tabella chiamando match.py della ricerca (subprocess,
    output solo in site_dir, mai nella cartella di ricerca). In assenza, default_match.
    Non chiama mai main() senza argomenti.
    """
    rp_dir = default_rp_dir() or Path(site_dir).parent / "potere-risolvente"
    # copia di consegna accanto al sito o al server
    for c in (
        rp_dir,
        Path(site_dir).parent / "potere-risolvente",
        Path(__file__).resolve().parent / "potere-risolvente",
        Path(__file__).resolve().parent.parent / "potere-risolvente",
    ):
        if (c / "resolving-power.json").is_file():
            rp_dir = c
            break
    rp = load_json(rp_dir / "resolving-power.json", {})
    entries = rp.get("entries") or []
    match_py = rp_dir / "match.py"
    catalog = Path(site_dir) / "lenses.json"
    out = None
    if match_py.is_file() and catalog.is_file():
        import subprocess, sys
        cov = Path(site_dir) / "rp-coverage.json"
        md = Path(site_dir) / "rp-coverage.md"
        unc = Path(site_dir) / "uncovered.json"
        try:
            r = subprocess.run(
                [sys.executable, str(match_py),
                 "--catalog", str(catalog),
                 "--table", str(rp_dir / "resolving-power.json"),
                 "--out-json", str(cov),
                 "--out-md", str(md),
                 "--uncovered-out", str(unc)],
                cwd=str(rp_dir),
                capture_output=True, text=True, timeout=60,
            )
            if r.returncode == 0 and cov.is_file():
                C = load_json(cov, {})
                sm = C.get("summary") or {}
                unmatched = C.get("uncovered") or []
                out = {
                    "at": now_iso(),
                    "rp_version": rp.get("version") or C.get("table_version"),
                    "catalog_count": sm.get("catalog_total", len(lenses or [])),
                    "matched": sm.get("covered", 0),
                    "unmatched": sm.get("uncovered", len(unmatched)),
                    "unmatched_lenses": unmatched,
                    "via": "match.py",
                }
            else:
                print(r.stdout, r.stderr, file=sys.stderr)
        except Exception:
            traceback.print_exc()
    if out is None:
        matched, unmatched = default_match(lenses, entries)
        out = {
            "at": now_iso(),
            "rp_version": rp.get("version"),
            "catalog_count": len(lenses or []),
            "matched": len(matched),
            "unmatched": len(unmatched),
            "unmatched_lenses": unmatched,
            "via": "default_match",
        }
    atomic_json(Path(site_dir) / "rp-unmatched.json", out)
    return out


def after_catalog(updater, data):
    """Chiamato dal server dopo un giro catalogo riuscito (import opzionale)."""
    site = os.path.dirname(updater.path)
    cache = getattr(updater, "cache_dir", None) or default_cache_dir()
    lenses = (data or {}).get("lenses") or []
    try:
        m = run_match(site, lenses, cache)
    except Exception as e:
        traceback.print_exc()
        try:
            m_ok = default_match(lenses, [])
            m = {"at": now_iso(), "error": str(e), "matched": len(m_ok[0]), "unmatched": len(m_ok[1]),
                 "unmatched_lenses": m_ok[1]}
            atomic_json(Path(site)/"rp-unmatched.json", m)
        except Exception:
            m = {"error": str(e)}
    st = load_status(site)
    st["catalog"] = {"updated_at": (data or {}).get("updated_at"), "count": (data or {}).get("count"), "state": "ok"}
    st["photos"] = {"updated_at": now_iso(), "count": sum(1 for L in lenses if L.get("img")), "state": "ok"}
    if "resolving_power" not in st:
        st["resolving_power"] = {"updated_at": None, "version": None, "matched": None, "state": "awaiting"}
    st["resolving_power"]["last_match"] = {
        "at": now_iso(),
        "matched": (m or {}).get("matched"),
        "unmatched": (m or {}).get("unmatched"),
        "rp_version": (m or {}).get("rp_version"),
    }
    st["last_run"] = {"at": now_iso(), "ok": True, "error": None, "kind": "catalog"}
    save_status(site, st)
    clear_alert(cache)
    return st


def run_sources(site_dir, cache_dir, check_py=None):
    """Giro settimanale: esegue check_sources.py in dry-run (mai --apply-safe).

    Codici di uscita della ricerca, che diventano un ALERT se diversi da 0:
      0  fonti raggiungibili, struttura ok (candidati in pending-updates.json)
      2  una fonte risponde ma la struttura della pagina è cambiata
      3  una fonte non risponde o dà un errore HTTP
      1  errore locale
    La tabella resolving-power.json non viene scritta (niente valori non verificati).
    """
    import subprocess, sys
    site, cache = Path(site_dir), Path(cache_dir)
    pending = site / "pending"
    pending.mkdir(parents=True, exist_ok=True)
    rp_dir = default_rp_dir() or Path(site_dir).parent / "potere-risolvente"
    cands = [
        Path(check_py) if check_py else None,
        Path(site_dir).parent / "potere-risolvente" / "check_sources.py",
        Path(__file__).resolve().parent / "potere-risolvente" / "check_sources.py",
        Path(__file__).resolve().parent.parent / "potere-risolvente" / "check_sources.py",
        rp_dir / "check_sources.py",
    ]
    check = next((c for c in cands if c and c.is_file()), None)
    table = None
    for t in (site / "resolving-power.json",
              (check.parent / "resolving-power.json") if check else None,
              rp_dir / "resolving-power.json"):
        if t and t.is_file():
            table = t
            break
    if not check or not table:
        write_alert(cache, "check_sources.py o resolving-power.json non trovati (giro fonti non eseguito)")
        st = load_status(site)
        st["last_run"] = {"at": now_iso(), "ok": False, "error": "file mancanti", "kind": "sources"}
        save_status(site, st)
        return 1
    uncovered = site / "uncovered.json"
    cmd = [
        sys.executable, str(check),
        "--table", str(table),
        "--pending", str(pending / "pending-updates.json"),
        "--baseline", str(pending / "source-baseline.json"),
        "--dry-run",
    ]
    if uncovered.is_file():
        cmd += ["--uncovered", str(uncovered),
                "--uncovered-snapshot", str(pending / "uncovered-snapshot.json")]
    else:
        cmd += ["--no-uncovered-snapshot"]
    try:
        r = subprocess.run(cmd, cwd=str(check.parent), capture_output=True, text=True, timeout=600)
        rc = r.returncode
        pend = load_json(pending / "pending-updates.json", {})
        n_cand = len(pend.get("candidates") or [])
        n_safe = len([c for c in (pend.get("candidates") or []) if c.get("safe_to_apply")])
        st = load_status(site)
        st["resolving_power"] = st.get("resolving_power") or {}
        st["resolving_power"]["last_source_check"] = now_iso()
        st["resolving_power"]["pending_candidates"] = n_cand
        st["resolving_power"]["pending_safe_fuji"] = n_safe
        st["resolving_power"]["check_exit"] = rc
        if rc == 0:
            st["last_run"] = {"at": now_iso(), "ok": True, "error": None, "kind": "sources"}
            # non cancellare una tabella buona; solo l'ALERT del giro fonti
            clear_alert(cache)
            save_status(site, st)
            print(json.dumps({"at": now_iso(), "exit": 0, "n_candidates": n_cand, "n_safe_fuji": n_safe}, ensure_ascii=False, indent=1))
            return 0
        msgs = {
            2: "giro fonti: una fonte risponde ma la struttura della pagina è cambiata (exit 2). I candidati sono in pending/; la tabella in vigore non è stata modificata.",
            3: "giro fonti: una fonte non risponde o dà un errore HTTP (exit 3). Resta valida l'ultima tabella buona.",
            1: "giro fonti: errore locale (exit 1). Resta valida l'ultima tabella buona.",
        }
        msg = msgs.get(rc, "giro fonti fallito (exit %s). Resta valida l'ultima tabella buona." % rc)
        if r.stderr:
            msg = msg + " " + r.stderr.strip()[:500]
        write_alert(cache, msg, kind="sources")
        st["last_run"] = {"at": now_iso(), "ok": False, "error": msg, "kind": "sources", "exit": rc}
        save_status(site, st)
        print(r.stdout)
        print(r.stderr, file=sys.stderr)
        return rc if rc in (1, 2, 3) else 1
    except Exception as e:
        write_alert(cache, "giro fonti potere risolvente fallito: %s" % e)
        st = load_status(site)
        st["last_run"] = {"at": now_iso(), "ok": False, "error": str(e), "kind": "sources"}
        save_status(site, st)
        traceback.print_exc()
        return 1


def mark_failure(site_dir, cache_dir, message, kind="catalog"):
    write_alert(cache_dir, message)
    st = load_status(site_dir)
    st["last_run"] = {"at": now_iso(), "ok": False, "error": message, "kind": kind}
    save_status(site_dir, st)

def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="SensorLens updater (catalogo/foto/fonti)")
    ap.add_argument("--site", default=None, help="cartella del sito <DOCROOT>/<SITE_DIR> (default: $SENSORLENS_SITE)")
    ap.add_argument("--cache", default=None, help="cache (default: $SENSORLENS_CACHE o ~/.cache/sensorlens)")
    ap.add_argument("--match-only", action="store_true")
    ap.add_argument("--sources", action="store_true")
    ap.add_argument("--mark-failure", metavar="MSG", help="scrive ALERT (uso test/OnFailure)")
    a = ap.parse_args(argv)
    if not a.site:
        a.site = default_site_dir()
    if not a.cache:
        a.cache = default_cache_dir()
    if a.mark_failure:
        mark_failure(a.site, a.cache, a.mark_failure)
        return 0
    if a.sources:
        return run_sources(a.site, a.cache)
    if a.match_only:
        lenses = load_json(Path(a.site) / "lenses.json", {}).get("lenses") or []
        print(json.dumps(run_match(a.site, lenses, a.cache), ensure_ascii=False, indent=1))
        return 0
    ap.print_help(); return 2

if __name__ == "__main__":
    sys.exit(main())
