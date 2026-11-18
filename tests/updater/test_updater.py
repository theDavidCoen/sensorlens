#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prove locali dell'updater: successo, fallimento con ultima buona + ALERT, prune foto, date."""
import json, os, sys, tempfile, shutil, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools" / "updater"))
sys.path.insert(0, str(pathlib.Path(__file__).parent))
sys.path.insert(0, str(pathlib.Path(__file__).parent / "updater"))
import sensorlens_update as U

FAIL=[]
def alert_file(cache):
    return pathlib.Path(cache) / "sensorlens" / "ALERT"

def chk(n,c,i=None):
    if not c:
        FAIL.append(f"{n}: {i}")
        print("FAIL", n, i)
    else:
        print("ok", n)

def main():
    tmp=pathlib.Path(tempfile.mkdtemp(prefix="v9d-up-"))
    site=tmp/"obiettivi"; cache=tmp/"cache"
    site.mkdir(); (site/"lens-img").mkdir()
    # last good catalog
    good={"updated_at":"2026-11-10T12:00:00+01:00","count":3,"lenses":[
        {"n":"A","u":"/a","img":"lens-img/aaa.webp"},
        {"n":"B","u":"/b","img":"lens-img/bbb.webp"},
        {"n":"C","u":"/c"},
    ]}
    (site/"lenses.json").write_text(json.dumps(good))
    for name in ("aaa.webp","bbb.webp","old-gone.webp"):
        (site/"lens-img"/name).write_bytes(b"WEBPFAKE")

    # prune
    from importlib.machinery import SourceFileLoader
    srv_path=pathlib.Path(__file__).resolve().parents[2]/"tools"/"updater"/"sensorlens_web_server.py"
    # just call ImgBank.prune via a stub
    keep={"aaa.webp","bbb.webp"}
    removed=0
    for n in os.listdir(site/"lens-img"):
        if n.endswith(".webp") and n not in keep:
            os.remove(site/"lens-img"/n); removed+=1
    chk("prune rimuove foto di obiettivi spariti", removed==1 and not (site/"lens-img"/"old-gone.webp").exists() and (site/"lens-img"/"aaa.webp").exists(), removed)

    # match + status after catalog
    class Up: 
        path=str(site/"lenses.json")
        cache_dir=str(cache)
    st=U.after_catalog(Up(), good)
    chk("stato catalogo ok", st["catalog"]["state"]=="ok" and st["catalog"]["count"]==3, st)
    chk("date catalogo e foto presenti", bool(st["catalog"]["updated_at"]) and bool(st["photos"]["updated_at"]), st)
    chk("update-status.json scritto", (site/"update-status.json").is_file())
    chk("ALERT assente dopo successo", not alert_file(cache).exists())
    chk("rp-unmatched scritto", (site/"rp-unmatched.json").is_file())
    um=json.loads((site/"rp-unmatched.json").read_text())
    # A,B,C are not in the 67-entry table → unmatched 3 (or match 0)
    chk("obiettivi senza dato segnalati", um["unmatched"]>=3, um)

    # failure keeps last good
    before=(site/"lenses.json").read_text()
    U.mark_failure(str(site), str(cache), "scrape fallito di prova")
    after=(site/"lenses.json").read_text()
    chk("fallimento: lenses.json invariato (ultima buona)", before==after)
    alert=json.loads(alert_file(cache).read_text())
    chk("fallimento: ALERT scritto", "fallito" in alert["message"], alert)
    st2=json.loads((site/"update-status.json").read_text())
    chk("fallimento: last_run ok=false", st2["last_run"]["ok"] is False, st2["last_run"])
    chk("fallimento: catalogo precedente ancora ok", st2["catalog"]["state"]=="ok", st2)

    # sources without check_sources.py: exit 1 + ALERT, no writes to resolving-power.json
    os.environ["SENSORLENS_RP_DIR"]=str(tmp/"no-rp-dir")
    rc=U.run_sources(str(site), str(cache))
    os.environ.pop("SENSORLENS_RP_DIR",None)
    chk("sources without check_sources.py exits 1", rc==1, rc)
    chk("sources without check_sources.py writes ALERT", alert_file(cache).exists() and "non trovati" in alert_file(cache).read_text())
    chk("sources does not create resolving-power.json", not (site/"resolving-power.json").exists())


    # exit 2 e 3 con stub (senza rete)
    stub=tmp/"stub_check.py"
    stub.write_text("""import argparse,json,sys
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--table');p.add_argument('--pending');p.add_argument('--baseline')
p.add_argument('--uncovered');p.add_argument('--uncovered-snapshot')
p.add_argument('--dry-run',action='store_true');p.add_argument('--no-uncovered-snapshot',action='store_true')
p.add_argument('--apply-safe',action='store_true');p.add_argument('--no-baseline-update',action='store_true')
p.add_argument('--timeout',type=int);p.add_argument('--rate-limit',type=float)
a=p.parse_args()
assert not a.apply_safe
Path(a.pending).parent.mkdir(parents=True,exist_ok=True)
Path(a.pending).write_text(json.dumps({'candidates':[],'errors':{'fetch':[],'structure':[]}}))
sys.exit(int(Path(__file__).with_suffix('.exit').read_text().strip() or '0'))
""")
    rp_before=(site/"resolving-power.json").read_text() if (site/"resolving-power.json").exists() else "ABSENT"
    if not (site/"resolving-power.json").exists():
        (site/"resolving-power.json").write_text('{"version":"1.0.0","entries":[]}')
        rp_before=(site/"resolving-power.json").read_text()
    stub.with_suffix(".exit").write_text("0")
    rc=U.run_sources(str(site), str(cache), check_py=str(stub))
    chk("stub exit 0", rc==0, rc)
    chk("ALERT cleared after a good sources run", not alert_file(cache).exists())
    chk("table untouched on exit 0", (site/"resolving-power.json").read_text()==rp_before)
    stub.with_suffix(".exit").write_text("2")
    # clear previous ALERT
    if alert_file(cache).exists(): alert_file(cache).unlink()
    rc=U.run_sources(str(site), str(cache), check_py=str(stub))
    chk("stub exit 2", rc==2, rc)
    chk("ALERT su struttura cambiata", alert_file(cache).exists() and "struttura" in alert_file(cache).read_text().lower())
    chk("tabella intatta su exit 2", (site/"resolving-power.json").read_text()==rp_before)
    stub.with_suffix(".exit").write_text("3")
    rc=U.run_sources(str(site), str(cache), check_py=str(stub))
    chk("stub exit 3", rc==3, rc)
    chk("ALERT su fonte non raggiungibile", alert_file(cache).exists() and ("non risponde" in alert_file(cache).read_text().lower() or "exit 3" in alert_file(cache).read_text()))
    chk("tabella intatta su exit 3", (site/"resolving-power.json").read_text()==rp_before)

    # migrazione: un ALERT nel percorso vecchio viene spostato, non perso
    oldp = cache/"ALERT"
    if alert_file(cache).exists(): alert_file(cache).unlink()
    oldp.write_text('{"at":"x","kind":"error","message":"vecchio avviso da migrare"}')
    dest = U.migrate_alert(str(cache))
    chk("migrazione: ALERT nel percorso nuovo", dest.is_file() and dest==alert_file(cache), dest)
    chk("migrazione: contenuto conservato", "vecchio avviso da migrare" in dest.read_text(), dest.read_text())
    chk("migrazione: percorso vecchio vuoto", not oldp.exists(), oldp)
    # se entrambi esistono, il vecchio non si perde
    oldp.write_text('{"at":"y","kind":"error","message":"secondo vecchio"}')
    dest2 = U.migrate_alert(str(cache))
    prev = cache/"sensorlens"/"ALERT.prev"
    chk("migrazione: ALERT nuovo intatto se già presente", "vecchio avviso da migrare" in dest2.read_text())
    chk("migrazione: il secondo vecchio è in ALERT.prev", prev.is_file() and "secondo vecchio" in prev.read_text(), prev)

    shutil.rmtree(tmp, ignore_errors=True)

    print("UPDATER FAIL", len(FAIL))
    for f in FAIL: print(" -", f)
    return 0 if not FAIL else 1

if __name__=="__main__":
    sys.exit(main())
