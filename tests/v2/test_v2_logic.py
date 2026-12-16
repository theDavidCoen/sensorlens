#!/usr/bin/env python3
"""2.1.0: crop, coverage, EXIF matching and kit persistence (no browser)."""
import json
import math
import os
import re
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
out.kitBody = kit && kit.bodyId;
out.kitFile = !!(kit && Object.prototype.hasOwnProperty.call(JSON.parse(SL2.serializeKit(kit)), "filename"));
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
const proto = SL2.parseKit({ v: 1, bodyId: "__proto__", owned: [], wish: [], manual: [] });
out.protoOk = !!proto && proto.bodyId === null;
out.ctorBody = SL2.parseKit({ v: 1, bodyId: "constructor", owned: [], wish: [], manual: [] }).bodyId;
out.toStringBody = SL2.parseKit({ v: 1, bodyId: "toString", owned: [], wish: [], manual: [] }).bodyId;
out.exifObj = SL2.parseKit({ v: 1, bodyId: "sony-a6700", owned: [], wish: [], manual: [], exif: { version: 1, shots: 1, camera: "X", lenses: {} } });
out.exifNull = SL2.parseKit({ v: 1, bodyId: "sony-a6700", owned: [], wish: [], manual: [], exif: { version: 1, shots: 1, camera: "X", lenses: [null] } });
const gpsUpper = JSON.parse(JSON.stringify(good));
gpsUpper.GPS = { latitude: 1 };
out.gpsUpper = SL2.validateExif(gpsUpper).ok;
const gpsNest = JSON.parse(JSON.stringify(good));
gpsNest.lenses[0].Meta = { GPS: "n" };
out.gpsNest = SL2.validateExif(gpsNest).ok;
const huge = JSON.parse(JSON.stringify(good));
huge.lenses = [];
for (let i = 0; i < 3000; i++) huge.lenses.push({ lensModel: "X".repeat(2048), focalLength: 50, fNumber: 1.4, count: 1 });
let t0 = Date.now();
out.hugeOk = SL2.validateExif(huge).ok;
out.hugeMs = Date.now() - t0;
let deep = { version: 1, shots: 1, camera: "X", lenses: good.lenses };
let cursor = deep;
for (let i = 0; i < 20000; i++) { cursor.nest = {}; cursor = cursor.nest; }
t0 = Date.now();
const deepRes = SL2.validateExif(deep);
out.deepOk = deepRes.ok;
out.deepMs = Date.now() - t0;
out.deepMsg = (deepRes.errors || []).join(" ");
const longName = JSON.parse(JSON.stringify(good));
longName.lenses[0].lensModel = "A".repeat(121);
out.longName = SL2.validateExif(longName).ok;
const bigCount = JSON.parse(JSON.stringify(good));
bigCount.shots = 10000001;
out.bigShots = SL2.validateExif(bigCount).ok;
bigCount.shots = 10;
bigCount.lenses[0].count = 10000001;
out.bigCount = SL2.validateExif(bigCount).ok;
out.mountCtor = SL2.mountsFor("constructor", payload.mounts);
const v1 = SL2.parseKit({ v: 1, bodyId: "sony-a6700", owned: [{ u: "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/" }], wish: [], manual: [] });
out.v1theme = v1 && v1.theme;
out.v1v = v1 && v1.v;
out.v1kit = v1 && v1.kits && v1.kits[0] && v1.kits[0].id;
const dark = SL2.parseKit({ v: 2, bodyId: "sony-a6700", owned: [], wish: [], manual: [], kits: [{ id: "k-a", bodyId: "sony-a6700", sys: "sony-e" }], activeKitId: "k-a", theme: "dark" });
out.dark = dark && dark.theme;
const badTheme = SL2.parseKit({ v: 1, bodyId: "sony-a6700", owned: [], wish: [], manual: [], theme: "system" });
out.badTheme = badTheme && badTheme.theme;
out.badBody = badTheme && badTheme.bodyId;
const blue = SL2.parseKit({ v: 2, bodyId: null, owned: [], wish: [], manual: [{ id: "m-abc123", name: "30 mm f/2", f1: 30, f2: 30, a1: 2, mount: "Sony FE" }], theme: "blue", kits: [], activeKitId: null });
out.blue = blue && blue.theme;
out.blueManual = blue && blue.manual[0] && blue.manual[0].id;
const poisonTheme = SL2.parseKit({ v: 2, bodyId: "sony-a6700", owned: [], wish: [], manual: [{ id: "m-keep99", name: "30 mm f/2", f1: 30, f2: 30, a1: 2, mount: "Sony FE" }], theme: "dark;}<style>", kits: [{ id: "k-a", bodyId: "sony-a6700", sys: "sony-e" }], activeKitId: "k-a" });
out.poisonTheme = poisonTheme && poisonTheme.theme;
out.poisonManual = poisonTheme && poisonTheme.manual[0] && poisonTheme.manual[0].id;
out.poisonSer = poisonTheme && JSON.parse(SL2.serializeKit(poisonTheme)).theme;
const v1kits = SL2.parseKit({
  v: 1, bodyId: "sony-a6700", owned: [], wish: [], manual: [],
  kits: [{ id: "k-evil", bodyId: "sony-a7-iv", sys: "sony-e" }],
  activeKitId: "k-evil", extra: 1
});
out.v1evil = v1kits ? v1kits.kits.map(k => k.id) : null;
out.v1evilBody = v1kits ? v1kits.bodyId : null;
out.version = SL2.VERSION;
function lastOf(sensorId, bodyId) {
  const k = SL2.parseKit({ v: 2, bodyId: null, owned: [], wish: [], manual: [], lastCalc: { f1: 85, f2: 85, a1: 1.4, lensU: null, bodyId: bodyId, sensorId: sensorId } });
  return k && k.lastCalc;
}
out.sensorOk = lastOf("apsc", null) && lastOf("apsc", null).sensorId;
out.sensorBad = lastOf("mf", null) && lastOf("mf", null).sensorId;
out.sensorMissing = lastOf(undefined, null) && lastOf(undefined, null).sensorId;
const both = lastOf("apsc", "sony-a6700");
out.sensorBodyWins = both && both.sensorId;
out.sensorBodyId = both && both.bodyId;
out.protoTop = SL2.parseKit(JSON.parse('{"v":1,"bodyId":"sony-a6700","owned":[],"wish":[],"manual":[],"prototype":1}'));
out.ctorKey = SL2.parseKit(JSON.parse('{"v":1,"bodyId":null,"owned":[],"wish":[],"manual":[],"constructor":1}'));
out.protoKey = SL2.parseKit(JSON.parse('{"v":1,"bodyId":null,"owned":[],"wish":[],"manual":[],"__proto__":{"x":1}}'));
out.gap30 = SL2.coverageGaps([[30, 30]]).map(g => g.id + ":" + g.label);
out.gap27 = SL2.coverageGaps([[27, 27]]).map(g => g.id);
out.gap28 = SL2.coverageGaps([[28, 40]]).map(g => g.id);
out.gap134 = SL2.coverageGaps([[20, 134]]).map(g => g.id);
out.gap135 = SL2.coverageGaps([[20, 135]]).map(g => g.id);
out.cover27 = SL2.rangeCoversGap([27, 27], { id: "wide", from: 16, to: 28 });
out.cover28 = SL2.rangeCoversGap([28, 40], { id: "wide", from: 16, to: 28 });
out.cover135 = SL2.rangeCoversGap([100, 135], { id: "tele", from: 135, to: 220 });
out.cover134 = SL2.rangeCoversGap([100, 134], { id: "tele", from: 135, to: 220 });
const dup = SL2.parseKit({ v: 2, bodyId: "sony-a6700", owned: [], wish: [], manual: [], kits: [{ id: "k-a", bodyId: "sony-a6700", sys: "sony-e" }, { id: "k-a", bodyId: "sony-a7-iv", sys: "sony-e" }], activeKitId: "k-a", theme: "light" });
out.dupKits = dup && dup.kits.map(k => k.id);
const protoKit = SL2.parseKit({ v: 2, bodyId: "sony-a6700", owned: [{ u: "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/", kitId: "k-__proto__" }], wish: [], manual: [], kits: [{ id: "k-__proto__", bodyId: "sony-a6700", sys: "sony-e" }, { id: "k-ok", bodyId: "sony-a6700", sys: "sony-e" }], activeKitId: "k-ok", theme: "light" });
out.protoKit = protoKit && protoKit.kits.map(k => k.id);
out.absent = SL2.parseKit({ v: 1, bodyId: null, owned: [], wish: [], manual: [] }).theme;
out.serializedTheme = JSON.parse(SL2.serializeKit(dark)).theme;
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
chk("an unknown kit key is dropped and the kit is kept", R["kitRejected"] is False and R["kitBody"] == "sony-a6700" and R["kitFile"] is False, R)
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
chk("backup bodyId __proto__, constructor and toString are dropped", R["protoOk"] is True and R["ctorBody"] is None and R["toStringBody"] is None, R)
chk("malformed exif.lenses does not throw and rejects the backup", R["exifObj"] is None and R["exifNull"] is None, R)
chk("GPS, nested GPS and uppercase GPS are rejected", R["gpsUpper"] is False and R["gpsNest"] is False, R)
chk("3000 long lens names are rejected quickly", R["hugeOk"] is False and R["hugeMs"] < 500, R)
chk("deep EXIF JSON is rejected without a stack overflow", R["deepOk"] is False and R["deepMs"] < 1000 and "profondo" in R["deepMsg"], R)
chk("lensModel length and shot count are capped", R["longName"] is False and R["bigShots"] is False and R["bigCount"] is False, R)
chk("constructor is not a mount id", R["mountCtor"] is None, R["mountCtor"])
chk("v1 kit migrates to v2 with theme light", R["v1theme"] == "light" and R["v1v"] == 2 and R["v1kit"] == "k-migrated" and R["absent"] == "light", R)
chk("theme dark survives and an invalid theme is dropped", R["dark"] == "dark" and R["serializedTheme"] == "dark" and R["badTheme"] == "light" and R["badBody"] == "sony-a6700" and R["blue"] == "light" and R["blueManual"] == "m-abc123" and R["poisonTheme"] == "light" and R["poisonManual"] == "m-keep99" and R["poisonSer"] == "light", R)
chk("backup keys __proto__ and constructor are rejected", R["ctorKey"] is None and R["protoKey"] is None, R)
chk("a top-level prototype key rejects the document", R["protoTop"] is None, R.get("protoTop"))
chk("wide gap is sotto 28 mm eq. and 30 mm does not close it", R["gap30"] == ["wide:sotto 28 mm eq.", "tele:oltre 135 mm eq."] and R["gap27"] == ["tele"] and "wide" in R["gap28"] and R["cover27"] is True and R["cover28"] is False, R)
chk("tele gap starts at 135 mm eq.", R["gap134"] == ["tele"] and R["gap135"] == [] and R["cover135"] is True and R["cover134"] is False, R)
chk("a duplicate kit id is kept once", R["dupKits"] == ["k-a"], R["dupKits"])
chk("a kit id of k-__proto__ is dropped", R["protoKit"] == ["k-ok"], R["protoKit"])
chk("a v1 document does not keep a kits list", R["v1evil"] == ["k-migrated"] and R["v1evilBody"] == "sony-a6700", R)
logic_src = open(LOGIC, encoding="utf-8").read()
sw_src = open(os.path.join(REPO, "site", "sw.js"), encoding="utf-8").read()
cl_src = open(os.path.join(REPO, "CHANGELOG.md"), encoding="utf-8").read()
logic_ver = re.search(r'var APP_VERSION = "([0-9]+\.[0-9]+\.[0-9]+)"', logic_src)
sw_ver = re.search(r'const APP_VERSION = "([0-9]+\.[0-9]+\.[0-9]+)"', sw_src)
cl_ver = re.search(r"## \[([0-9]+\.[0-9]+\.[0-9]+)\]", cl_src)
app_src = open(os.path.join(REPO, "src", "v2", "app.js"), encoding="utf-8").read()
readme = open(os.path.join(REPO, "README.md"), encoding="utf-8").read()
chk("used-price targets stay behind a single off flag", "var FEATURES = { priceTargets: false };" in app_src and "data-price-target" in app_src)
ver = None if not logic_ver else logic_ver.group(1)
chk("lastCalc keeps a format id and drops it when a body is set",
    R["sensorOk"] == "apsc" and R["sensorBad"] is None and R["sensorMissing"] is None
    and R["sensorBodyWins"] is None and R["sensorBodyId"] == "sony-a6700", R)
chk("APP_VERSION matches the changelog top, the service worker and the readme",
    logic_ver and sw_ver and cl_ver and ver == sw_ver.group(1) == cl_ver.group(1) == R["version"]
    and ("Current version: **%s**" % ver) in readme,
    (ver, None if not sw_ver else sw_ver.group(1), None if not cl_ver else cl_ver.group(1), R.get("version")))
priv = open(os.path.join(REPO, "site", "privacy-cookie.html"), encoding="utf-8").read()
chk("privacy page states no account, on-device stores, hosting and the repo",
    "Non c’è un account" in priv and "sensorlens.v2.unreadable" in priv and "IndexedDB" in priv
    and "nginx" in priv and "https://github.com/theDavidCoen/sensorlens" in priv
    and "Non ci sono cookie di analisi" in priv and "https://www.sensorlens.it/" in priv
    and "giorni consecutivi" in priv and "nomi dei modelli di obiettivo" in priv
    and "focali" in priv and "diaframmi" in priv
    and "contatore di visite" in priv and "Non viene salvato nessun contatore di visite" not in priv
    and "La condivisione parte solo se la tocchi tu" in priv
    and "user agent" in priv and "server di origine" in priv
    and "formato combined" in priv and "Cloudflare" in priv and "non lo user agent" in priv
    and "sensorlens.v2.bodies" in priv and "15 dicembre 2026" in priv
    and "le fotocamere che possiedi o desideri, solo gli identificativi, sul telefono" in priv)
print(f"{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)
