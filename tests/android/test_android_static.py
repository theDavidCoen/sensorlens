#!/usr/bin/env python3
"""Manifest, Gradle and cache-name rules for the Android shell. Plan 7.1."""
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ANDROID = os.path.join(REPO, "android")
NS = {"a": "http://schemas.android.com/apk/res/android"}
OK, FAIL = [], []

OLD_CACHE = "sensorlens-v2-" + "5"
CACHE_ALLOW = {
    "tests/v9j/test_v9j_pwa.py": (
        re.compile(r"caches\.open\('%s-core'\)" % OLD_CACHE),
        re.compile(r"caches\.open\('%s-runtime'\)" % OLD_CACHE),
        re.compile(r'"%s-core" not in keys' % OLD_CACHE),
        re.compile(r'"%s-runtime" not in keys' % OLD_CACHE),
    ),
    "docs/DEPLOY.md": (
        re.compile(
            r"^The service worker cache for 2\.5\.0 is `sensorlens-v2-6`\. "
            r"Older releases used `%s`" % OLD_CACHE
        ),
    ),
    "tests/deploy/fixtures/deploy_allowed_lines.txt": (
        re.compile(
            r"The service worker cache for 2\.5\.0 is `sensorlens-v2-6`\. "
            r"Older releases used `%s`" % OLD_CACHE
        ),
    ),
    "docs/COOKIE-AUDIT.md": (
        re.compile(r"^`sw\.js` keeps a versioned cache"),
    ),
}


def chk(name, cond, info=None):
    (OK if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(info)[:500]))


def android_attr(el, name):
    return el.get("{%s}%s" % (NS["a"], name))


def removed(el):
    return el.get("{http://schemas.android.com/tools}node") == "remove"


def read(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as fh:
        return fh.read()


def gradle_text():
    parts = []
    for root, dirs, files in os.walk(ANDROID):
        dirs[:] = [d for d in dirs if d not in (".gradle", "build")]
        for name in files:
            if name.endswith(".gradle.kts") or name.endswith(".properties") or name.endswith(".toml"):
                parts.append(open(os.path.join(root, name), encoding="utf-8").read())
    return "\n".join(parts)


def main():
    manifest = ET.parse(os.path.join(ANDROID, "app/src/main/AndroidManifest.xml")).getroot()
    perms = [android_attr(el, "name") for el in manifest.findall("uses-permission") if not removed(el)]
    chk("only INTERNET permission", perms == ["android.permission.INTERNET"], perms)
    chk("no queries element", manifest.find("queries") is None and "QUERY_ALL_PACKAGES" not in ET.tostring(manifest, encoding="unicode"))
    app = manifest.find("application")
    chk("backup disabled", android_attr(app, "allowBackup") == "false")
    chk("cleartext denied", android_attr(app, "usesCleartextTraffic") == "false")
    chk("manifest is not debuggable", android_attr(app, "debuggable") is None)
    safe = [
        el for el in app.findall("meta-data")
        if android_attr(el, "name") == "android.webkit.WebView.EnableSafeBrowsing"
    ]
    chk("Safe Browsing meta-data is false", len(safe) == 1 and android_attr(safe[0], "value") == "false", safe)
    activities = [el for el in app.findall("activity") if not removed(el)]
    exported = [el for el in list(app) if android_attr(el, "exported") == "true" and not removed(el)]
    chk("one exported component and it is MainActivity",
        len(exported) == 1 and exported[0].tag == "activity" and android_attr(exported[0], "name") == ".MainActivity")
    filters = []
    for act in activities:
        for filt in act.findall("intent-filter"):
            actions = [android_attr(el, "name") for el in filt.findall("action")]
            cats = [android_attr(el, "name") for el in filt.findall("category")]
            filters.append((actions, cats))
    chk("only the launcher filter",
        filters == [(["android.intent.action.MAIN"], ["android.intent.category.LAUNCHER"])], filters)
    names = [
        android_attr(el, "name") for el in list(app)
        if el.tag in ("activity", "receiver", "provider", "service") and not removed(el)
    ]
    chk("components are the activity, the receiver and the provider",
        names == [".MainActivity", ".ShareResultReceiver", "androidx.core.content.FileProvider"], names)
    recv = next(el for el in app.findall("receiver") if not removed(el))
    chk("share receiver is not exported", android_attr(recv, "exported") == "false" and android_attr(recv, "name") == ".ShareResultReceiver")
    prov = app.find("provider")
    chk("provider is not exported and grants uri permissions",
        android_attr(prov, "exported") == "false" and android_attr(prov, "grantUriPermissions") == "true")
    paths = ET.parse(os.path.join(ANDROID, "app/src/main/res/xml/file_paths.xml")).getroot()
    cache = paths.find("cache-path")
    chk("provider path is cache shared only",
        cache is not None and cache.get("path") == "shared/" and len(list(paths)) == 1, ET.tostring(paths, encoding="unicode"))

    shortcuts = ET.parse(os.path.join(ANDROID, "app/src/main/res/xml/shortcuts.xml")).getroot()
    strings = ET.parse(os.path.join(ANDROID, "app/src/main/res/values/strings.xml")).getroot()
    labels = {el.get("name"): el.text for el in strings.findall("string")}
    tabs = []
    for sc in shortcuts.findall("shortcut"):
        short = android_attr(sc, "shortcutShortLabel")
        extra = sc.find("intent/extra")
        tabs.append((android_attr(sc, "shortcutId"), labels.get(short[8:] if short and short.startswith("@string/") else "", short), android_attr(extra, "value") if extra is not None else None))
    chk("four shortcut tabs",
        tabs == [("calcola", "Calcola", "calcola"), ("esplora", "Esplora", "esplora"), ("corredo", "Corredo", "corredo"), ("guida", "Guida", "guida")],
        tabs)
    chk("corredo long label", labels.get("tab_corredo_long") == "Il mio corredo")

    logic = read("src/v2/logic.js")
    ver = re.search(r'var APP_VERSION = "([^"]+)";', logic)
    gradle = read("android/app/build.gradle.kts")
    app_id = re.search(r'applicationId = "([^"]+)"', gradle)
    version_name = re.search(r'versionName = "([^"]+)"', gradle)
    version_code = re.search(r"versionCode = (\d+)", gradle)
    runbook = read("docs/play-android-app.md")
    runbook_code = re.search(r"versionCode\s+(\d+)", runbook)
    chk("application id", app_id and app_id.group(1) == "it.sensorlens.app")
    chk("versionName matches APP_VERSION", ver and version_name and ver.group(1) == version_name.group(1) == "2.5.0", (ver, version_name))
    chk("versionCode matches the runbook and is at least 2",
        version_code and runbook_code and int(version_code.group(1)) >= 2 and version_code.group(1) == runbook_code.group(1),
        (version_code.group(1) if version_code else None, runbook_code.group(1) if runbook_code else None))
    chk("sdk levels", "minSdk = 24" in gradle and "targetSdk = 36" in gradle and "compileSdk = 36" in gradle)

    chk("release has no signingConfig", "signingConfig" not in gradle.split('create("releaseSmoke")')[0].split("release {", 1)[1])
    chk("releaseSmoke uses only the debug signing config name",
        'signingConfig = signingConfigs.getByName("debug")' in gradle)
    forbidden_signing = re.findall(r"storeFile|storePassword|keyAlias|keyPassword", gradle_text())
    chk("no keystore fields in Gradle files", forbidden_signing == [], forbidden_signing)
    chk("release WebView debugging is off", 'buildConfigField("boolean", "WEBVIEW_DEBUGGING", "false")' in gradle)
    smoke = gradle.split('create("releaseSmoke")', 1)[1].split("}", 1)[0]
    chk("releaseSmoke is debuggable, minified, suffixed and not debugging the WebView",
        "isDebuggable = true" in smoke and "isMinifyEnabled = true" in smoke
        and 'applicationIdSuffix = ".smoke"' in smoke and "WEBVIEW_DEBUGGING" in smoke and "false" in smoke)
    rel = gradle.split("release {", 1)[1].split('create("releaseSmoke")', 1)[0]
    chk("release is minified and not debuggable", "isMinifyEnabled = true" in rel and "isDebuggable = true" not in rel)
    chk("debug origin is the loopback literal", 'https://127.0.0.1:8443' in gradle)
    forbidden_deps = [w for w in ("okhttp", "retrofit", "glide", "firebase", "play-services", "ads") if w in gradle_text().lower()]
    chk("no forbidden dependency names", forbidden_deps == [], forbidden_deps)
    sources = []
    for root, dirs, files in os.walk(os.path.join(ANDROID, "app/src")):
        for name in files:
            if name.endswith(".kt"):
                sources.append(open(os.path.join(root, name), encoding="utf-8").read())
    chk("no addJavascriptInterface", all("addJavascriptInterface" not in text for text in sources))
    activity = read("android/app/src/main/java/it/sensorlens/app/MainActivity.kt")
    chk("WebView file and content access stay off",
        "settings.allowFileAccess = false" in activity and "settings.allowContentAccess = false" in activity)
    reader = read("android/app/src/main/java/it/sensorlens/app/BackupReader.kt")
    chk("native backup read uses the content resolver and a 256 KiB cap",
        "contentResolver.openInputStream" in activity
        and "readExecutor" in activity
        and "BackupReader.fromPicker" in activity
        and "const val CAP = 256 * 1024" in reader
        and 'arrayOf("application/json", "text/plain", "application/octet-stream")' in activity)
    chk("bridge accepts the read action", '"read"' in read("android/app/src/main/java/it/sensorlens/app/BridgeValidator.kt"))
    chk("document-start shim exposes the native file read",
        "SensorLensReadFile" in read("android/app/src/main/assets/shell/bridge-shim.js"))

    ignore = read(".gitignore")
    for line in ("*.jks", "*.keystore", "*.aab", "*.apk", "/android/.gradle/", "/android/**/build/", "/android/local.properties"):
        chk("gitignore has %s" % line, line in ignore)
    chk("PR 17 android ignore pattern is absent", "\n/android/*\n" not in "\n" + ignore + "\n")
    for rel in ("android/app/build.gradle.kts", "android/gradle/wrapper/gradle-wrapper.jar", "android/gradle/verification-metadata.xml"):
        proc = subprocess.run(["git", "check-ignore", "-q", rel], cwd=REPO)
        chk("not ignored: %s" % rel, proc.returncode != 0, proc.returncode)

    main_net = read("android/app/src/main/res/xml/network_security_config.xml")
    debug_net = read("android/app/src/debug/res/xml/network_security_config.xml")
    chk("debug overrides are not in the main network config", "debug-overrides" not in main_net and "debug-overrides" in debug_net)
    main_base = re.search(r"<base-config[\s\S]*?</base-config>", main_net)
    debug_base = re.search(r"<base-config[\s\S]*?</base-config>", debug_net)
    chk("debug and main base-config match", main_base and debug_base and main_base.group(0) == debug_base.group(0))
    chk("cleartext stays off in both network configs", main_net.count('cleartextTrafficPermitted="false"') == 1 and debug_net.count('cleartextTrafficPermitted="false"') == 1)

    deploy = read("docs/DEPLOY.md")
    chk("deploy doc has no unguarded site tree copy", "cp -a site/." not in deploy)

    bad_cache = []
    roots = ["tests", "scripts", "site", "docs", "README.md"]
    for rel_root in roots:
        path = os.path.join(REPO, rel_root)
        files = [path] if os.path.isfile(path) else []
        if os.path.isdir(path):
            for dirpath, dirnames, filenames in os.walk(path):
                dirnames[:] = [d for d in dirnames if d != "__pycache__"]
                for name in filenames:
                    files.append(os.path.join(dirpath, name))
        for full in files:
            rel = os.path.relpath(full, REPO).replace(os.sep, "/")
            if rel.startswith("docs/plans/"):
                continue
            try:
                text = open(full, encoding="utf-8").read()
            except (UnicodeDecodeError, OSError):
                continue
            patterns = CACHE_ALLOW.get(rel, ())
            for lineno, line in enumerate(text.splitlines(), 1):
                if OLD_CACHE not in line:
                    continue
                if "historical" in line.lower():
                    continue
                if any(pat.search(line) for pat in patterns):
                    continue
                bad_cache.append("%s:%s" % (rel, lineno))
    chk(OLD_CACHE + " only on the allowlisted lines", bad_cache == [], bad_cache)

    quoted = subprocess.run(
        ["grep", "-rn", '"2.' + '4.0"', "tests", "scripts", "site", "src"],
        cwd=REPO, capture_output=True, text=True,
    )
    quoted_hits = [ln for ln in quoted.stdout.splitlines() if ln.strip()]
    chk("no quoted 2.4.0 in tests, scripts, site or src", quoted_hits == [], quoted_hits[:8])

    privacy = read("site/privacy-cookie.html")
    for phrase in ("nginx", "user agent", "server di origine", "formato combined", "Cloudflare", "non lo user agent"):
        chk("privacy still says %s" % phrase, phrase in privacy)
    chk("privacy has the Android paragraph", "App Android" in privacy and "circa 15 giorni" in privacy and "SensorLensApp/2.5.0" in privacy)
    chk("privacy date sentence stays", "Ultimo aggiornamento: 25 novembre 2026." in privacy)

    smoke_dir = os.path.join(ANDROID, "app/src/androidTest/java/it/sensorlens/app/smoke")
    full_dir = os.path.join(ANDROID, "app/src/androidTest/java/it/sensorlens/app/full")
    smoke_files = []
    full_files = []
    for base, bucket in ((smoke_dir, smoke_files), (full_dir, full_files)):
        for dirpath, _, filenames in os.walk(base):
            for name in filenames:
                if name.endswith(".kt"):
                    bucket.append(os.path.join(dirpath, name))
    chk("smoke and full androidTest packages exist", bool(smoke_files) and bool(full_files), (smoke_files, full_files))
    import_re = re.compile(r"^\s*import\s+it\.sensorlens\.app\.(\S+)")
    bad_imports = []
    for path in smoke_files:
        for lineno, line in enumerate(open(path, encoding="utf-8"), 1):
            match = import_re.match(line)
            if not match:
                continue
            top = match.group(1).split(".")[0]
            if top not in ("R", "BuildConfig"):
                bad_imports.append("%s:%s %s" % (os.path.basename(path), lineno, line.strip()))
    chk("smoke imports only R or BuildConfig from the app", bad_imports == [], bad_imports)
    declared = []
    for path in full_files:
        if re.search(r"package\s+it\.sensorlens\.app\.smoke\b", open(path, encoding="utf-8").read()):
            declared.append(path)
    chk("full does not declare the smoke package", declared == [], declared)
    chk("runner argument selects the smoke package", 'testInstrumentationRunnerArguments["package"] = "it.sensorlens.app.smoke"' in gradle)
    chk("runner argument excludes the smoke package", 'testInstrumentationRunnerArguments["notPackage"] = "it.sensorlens.app.smoke"' in gradle)
    origin = "https://127.0.0.1:" + "8443"
    origin_hits = []
    android_test = os.path.join(ANDROID, "app/src/androidTest")
    for dirpath, _, filenames in os.walk(android_test):
        for name in filenames:
            full = os.path.join(dirpath, name)
            try:
                text = open(full, encoding="utf-8").read()
            except (UnicodeDecodeError, OSError):
                continue
            if origin in text and (os.sep + "full" + os.sep) not in full:
                origin_hits.append(os.path.relpath(full, REPO))
    chk("loopback origin literal stays inside the full androidTest package", origin_hits == [], origin_hits)

    cert_proc = subprocess.run([sys.executable, os.path.join(HERE, "filter_sockets.py"), "--self-test"], cwd=REPO)
    chk("socket filter self-test", cert_proc.returncode == 0, cert_proc.returncode)
    server_proc = subprocess.run([sys.executable, os.path.join(HERE, "catalogue_test_server.py"), "--self-test"], cwd=REPO)
    chk("catalogue server self-test", server_proc.returncode == 0, server_proc.returncode)
    backup_proc = subprocess.run([sys.executable, os.path.join(HERE, "check_sample_backup.py"), "--self-test"], cwd=REPO)
    chk("sample backup validator self-test", backup_proc.returncode == 0, backup_proc.returncode)
    runner = read("tests/android/run_emulator_tests.sh")
    chk("emulator runner exports the sample backup before uninstall",
        "sensorlens-export-sample-backup.sh" in runner and "/data/local/tmp/sample-backup.json" in runner)
    chk("emulator runner validates sample-backup.json", "check_sample_backup.py" in runner)
    chk("emulator runner does not pull the backup with run-as after uninstall",
        "run-as it.sensorlens.app cat files/sample-backup.json" not in runner)
    ci = read(".github/workflows/ci.yml")
    chk("android-build and android-emulator jobs", "\n  android-build:" in ci and "\n  android-emulator:" in ci)
    chk("unsigned bundle artifact name", "sensorlens-2.5.0-unsigned-aab" in ci)
    for action in (
        "actions/setup-java@",
        "gradle/actions/wrapper-validation@",
        "gradle/actions/setup-gradle@",
        "reactivecircus/android-emulator-runner@",
        "actions/upload-artifact@",
    ):
        pins = re.findall(re.escape(action) + r"([0-9a-f]{40})", ci)
        chk("sha pin %s" % action, bool(pins), action)

    print("\n%d PASS, %d FAIL" % (len(OK), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
