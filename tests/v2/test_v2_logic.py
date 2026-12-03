#!/usr/bin/env python3
"""2.0.0: crop, coverage, EXIF matching and kit persistence (no browser)."""
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NODE = os.environ.get("NODE") or "node"
OK, FAIL = [], []


def chk(name, cond, info=None):
    (OK if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  -> {str(info)[:500]}"))


LOGIC = os.path.join(REPO, "src", "v2", "logic.js")
lenses = json.load(open(os.path.join(REPO, "site", "lenses.json"), encoding="utf-8"))["lenses"]
cams = json.load(open(os.path.join(REPO, "site", "fotocamere.json"), encoding="utf-8"))["cameras"]
a6700 = next(c for c in cams if c["id"] == "sony-a6700")
mounts = json.load(open(os.path.join(REPO, "src", "v9l", "mountdb.json"), encoding="utf-8"))
fe = mounts["systems"][mounts["cameras"]["sony-a6700"]]["m"]

script = r"""
const fs = require("fs");
const SL2 = require(process.argv[2]);
const payload = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const L = payload.lenses;
const fe = payload.fe;
const sw = payload.sw, sh = payload.sh;
const crop = SL2.cropFactor(sw, sh);
const out = {};
out.crop = crop;
out.crop3 = Math.round(crop * 1000) / 1000;
out.ff = SL2.cropFactor(36, 24);
out.eq85 = SL2.equivFocal(85, crop);
out.ap = SL2.equivAperture(1.4, crop);
out.mm = SL2.formatMm(SL2.equivFocal(85, crop));
out.f = SL2.formatF(SL2.equivAperture(1.4, crop));
out.it = SL2.formatInt(4280);
out.bad = SL2.cropFactor(0, 0);
const owned = [[37, 37], [54, 54], [131, 131]];
const wish = [[24.7, 24.7], [108, 309]];
out.gaps = SL2.coverageGaps(owned).map(g => g.id);
out.fill = SL2.wishFillsGaps(owned, wish);
out.none = SL2.coverageGaps([[16, 40], [140, 200]]).map(g => g.id);
out.log = [SL2.logPos(16), SL2.logPos(200)];
const byU = {};
L.forEach(l => { byU[l.u] = l; });
function one(name) {
  const hit = SL2.matchLens(name, L, fe);
  return { step: hit.step, u: hit.lens ? hit.lens.u : null, n: hit.candidates.length };
}
out.exact = one("Sony FE 85mm f/1.4 GM II");
out.loose = one("FE 85mm F1.4 GM II");
out.miss = one("Totally Unknown Glass 13mm");
out.gibberish = one("zzqq no lens here");
out.norm = SL2.normalizeName("Sony FE 85mm f/1.4 GM II");
out.spec = SL2.parseLensModel("24-70mm f/2.8");
const good = {
  version: 1, shots: 4280, camera: "ILCE-6700",
  lenses: [
    { lensModel: "Sony FE 24mm f/1.4 GM", focalLength: 24, focalLength35mm: 37, fNumber: 1.4, count: 171 },
    { lensModel: "Sony FE 35mm f/1.4 GM", focalLength: 35, focalLength35mm: 54, fNumber: 1.4, count: 1455 },
    { lensModel: "Sony FE 85mm f/1.4 GM II", focalLength: 85, focalLength35mm: 131, fNumber: 1.8, count: 2654 }
  ]
};
out.exifOk = SL2.validateExif(good).ok;
out.pii = SL2.validateExif(Object.assign({}, good, { filename: "DSC.JPG" })).ok;
out.gps = SL2.validateExif(Object.assign({}, good, { lenses: good.lenses.concat([{ lensModel: "x", focalLength: 50, fNumber: 2, count: 1, gps: { latitude: 1 } }]) })).ok;
out.path = SL2.validateExif({ version: 1, shots: 1, camera: "/tmp/a.jpg", lenses: good.lenses }).ok;
out.extra = SL2.validateExif(Object.assign({ preview: "x" }, good)).ok;
const ex = SL2.validateExif(good).data;
ex.lenses[0].matchU = "/scheda-prodotto/sony-fe-24mm-f1-4-gm/";
ex.lenses[1].matchU = "/scheda-prodotto/sony-fe-35mm-f1-4-gm/";
ex.lenses[2].matchU = "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/";
const prof = SL2.photographerProfile(ex, crop);
out.title = prof.title;
out.pref = prof.preferred;
out.apLabel = prof.aperture;
out.rare = prof.rare.map(r => r.pct);
out.shots = prof.shots;
out.impulse = SL2.impulseNotice(prof, wish);
const kit = SL2.parseKit({
  v: 1, bodyId: "sony-a6700",
  owned: [{ u: "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/" }],
  wish: [{ u: "/scheda-prodotto/viltrox-af-16mm-f1-8/" }],
  manual: [{ id: "m-abc123", name: "30 mm f/2", f1: 30, f2: 30, a1: 2, mount: "Sony FE" }],
  lastCalc: { f1: 85, f2: 85, a1: 1.4, lensU: "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/", bodyId: "sony-a6700" },
  guideRead: ["crop"], exif: ex, example: false, showWish: true, filename: "nope.jpg"
});
out.kitRejected = kit === null;
const kit2 = SL2.parseKit({
  v: 1, bodyId: "sony-a6700",
  owned: [{ u: "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/" }, { id: "m-abc123" }],
  wish: [], manual: [{ id: "m-abc123", name: "30 mm f/2", f1: 30, f2: 30, a1: 2, mount: "Sony FE" }],
  lastCalc: null, guideRead: ["crop"], exif: ex, example: true, showWish: false
});
out.round = JSON.parse(SL2.serializeKit(kit2));
out.empty = SL2.emptyKit().owned.length;
out.genre = SL2.genreOf(L.find(l => l.u === "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/"), crop);
out.mounts = SL2.mountsFor("sony-a6700", payload.mounts);
out.slug = SL2.slugOf("/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/");
out.price = SL2.priceLabel("1.600€ - 1.720€");
out.url = SL2.rceUrl("/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/");
out.sell = SL2.SELL_URL;
out.fillers = SL2.gapFillers(SL2.coverageGaps(owned)[0], L, crop, fe, []).length;
out.prompt = SL2.EXIF_PROMPT.indexOf("LensModel") >= 0 && SL2.EXIF_PROMPT.indexOf("GPS") >= 0;
process.stdout.write(JSON.stringify(out));
"""

fd, path = tempfile.mkstemp(suffix=".json")
os.close(fd)
json.dump({"lenses": lenses, "fe": fe, "sw": a6700["sw"], "sh": a6700["sh"], "mounts": mounts}, open(path, "w", encoding="utf-8"))
js = tempfile.NamedTemporaryFile("w", suffix=".js", delete=False)
js.write(script)
js.close()
proc = subprocess.run([NODE, js.name, LOGIC, path], capture_output=True, text=True)
os.unlink(path)
os.unlink(js.name)
chk("node runs the logic", proc.returncode == 0, proc.stderr[-400:])
if proc.returncode != 0:
    print(f"{len(OK)} PASS, {len(FAIL)} FAIL")
    sys.exit(1)
R = json.loads(proc.stdout)
expected = math.hypot(36, 24) / math.hypot(a6700["sw"], a6700["sh"])
chk("A6700 crop is the diagonal ratio, 1.546 to 3 decimals", abs(R["crop"] - expected) < 1e-12 and R["crop3"] == 1.546, R["crop"])
chk("full frame crop is 1", abs(R["ff"] - 1) < 1e-12, R["ff"])
chk("zero sensor has no crop", R["bad"] is None, R["bad"])
chk("85 mm equivalent focal uses that crop", abs(R["eq85"] - 85 * expected) < 1e-9, R["eq85"])
chk("f/1.4 equivalent aperture uses that crop", abs(R["ap"] - 1.4 * expected) < 1e-9, R["ap"])
chk("Italian millimetres and aperture", R["mm"].endswith(" mm") and R["f"].startswith("f/") and "," in R["f"], (R["mm"], R["f"]))
chk("Italian thousands separator", R["it"] == "4.280", R["it"])
chk("portrait kit has wide and tele gaps", R["gaps"] == ["wide", "tele"], R["gaps"])
chk("wishlist covers both gaps", R["fill"]["open"] == [] and len(R["fill"]["filled"]) == 2, R["fill"])
chk("a wide-to-tele kit has no end gaps", R["none"] == [], R["none"])
chk("log scale starts at 16 mm", R["log"][0] == 0 and R["log"][1] > 90, R["log"])
chk("exact LensModel is step 1", R["exact"]["step"] == 1 and R["exact"]["u"].endswith("sony-fe-85mm-f1-4-gm-ii/"), R["exact"])
chk("focal plus aperture plus mount is step 2", R["loose"]["step"] == 2 and R["loose"]["u"].endswith("sony-fe-85mm-f1-4-gm-ii/"), R["loose"])
chk("unknown model is not auto assigned", R["miss"]["u"] is None and R["gibberish"]["step"] == 0 and R["gibberish"]["u"] is None, (R["miss"], R["gibberish"]))
chk("name normalization", R["norm"] == "sony fe 85 f1.4 gm ii", R["norm"])
chk("zoom parse", R["spec"]["f1"] == 24 and R["spec"]["f2"] == 70 and R["spec"]["a1"] == 2.8, R["spec"])
chk("EXIF aggregate accepted", R["exifOk"] is True)
chk("filename, GPS, path and extra fields rejected", R["pii"] is False and R["gps"] is False and R["path"] is False and R["extra"] is False, R)
chk("unexpected kit key rejected", R["kitRejected"] is True)
chk("kit round trip keeps body, manual lens and exif match",
    R["round"]["bodyId"] == "sony-a6700" and R["round"]["manual"][0]["id"] == "m-abc123" and R["round"]["exif"]["lenses"][2]["matchU"].endswith("gm-ii/") and R["round"]["example"] is True,
    R["round"])
chk("empty kit has no owned lenses", R["empty"] == 0)
chk("profile title, preferred focal, aperture and rare lens",
    R["title"] == "Ritrattista a grande apertura" and R["pref"] == "85-131 mm" and R["apLabel"] == "f/1,8" and R["rare"] == [4] and R["shots"] == 4280,
    R)
chk("anti impulse notice names the rare wide lens", "24 mm" in (R["impulse"] or "") and "4%" in (R["impulse"] or ""), R["impulse"])
chk("85 mm GM II is a portrait prime on A6700", R["genre"] == "ritratto", R["genre"])
chk("A6700 mount list is Sony E", R["mounts"] == fe, R["mounts"])
chk("slug, price and RCE url", R["slug"] == "sony-fe-85mm-f1-4-gm-ii" and R["price"].startswith("RCE oggi") and R["url"] == "https://www.rcefoto.com/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/", R)
chk("sell url is the RCE trade-in page", R["sell"] == "https://www.rcefoto.com/vendi-o-scambia-il-tuo-usato-fotografico")
chk("gap fillers come from the real catalogue", R["fillers"] > 0, R["fillers"])
chk("EXIF prompt names the six fields and refuses GPS", R["prompt"] is True)
print(f"{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)
