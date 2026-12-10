#!/usr/bin/env python3
"""Play TWA scaffolding (commit 1). No Android SDK and no network.

Commit 2, on the same branch, replaces the assetlinks placeholder with David's
two public SHA-256 strings and tightens the fingerprint assertion below.
A head that still allows the placeholder has not had that commit. QA reviews
this assertion before PASS.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OK, FAIL = [], []

PLACEHOLDER = "REPLACE_WITH_SHA256_FINGERPRINT_FROM_BUBBLEWRAP"
KEYSTORE_PLACEHOLDER = "/nonexistent/sensorlens-upload.keystore"
ICON = "https://www.sensorlens.it/icon-192.png"
SHORTCUTS = [
    ("Calcola", "Calcola", "https://www.sensorlens.it/?mobile=1&tab=calcola", ICON),
    ("Esplora", "Esplora", "https://www.sensorlens.it/?mobile=1&tab=esplora", ICON),
    ("Il mio corredo", "Corredo", "https://www.sensorlens.it/?mobile=1&tab=corredo", ICON),
    ("Guida", "Guida", "https://www.sensorlens.it/?mobile=1&tab=guida", ICON),
]
FROZEN = [
    "site/index.html",
    "site/sw.js",
    "site/privacy-cookie.html",
    "src/v2/logic.js",
    "src/v2/app.js",
]


def chk(name, cond, info=None):
    (OK if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  -> {str(info)[:700]}"))


def load_json(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as fh:
        return json.load(fh)


def git(*args):
    return subprocess.run(
        ["git", *args],
        cwd=REPO,
        capture_output=True,
        text=True,
    )


manifest = load_json("android/twa-manifest.json")
chk("appVersion is 2.3.0", manifest.get("appVersion") == "2.3.0", manifest.get("appVersion"))
chk(
    "appVersionCode is the number 1",
    type(manifest.get("appVersionCode")) is int and manifest.get("appVersionCode") == 1,
    manifest.get("appVersionCode"),
)
chk(
    "minSdkVersion is the number 24",
    type(manifest.get("minSdkVersion")) is int and manifest.get("minSdkVersion") == 24,
    manifest.get("minSdkVersion"),
)
chk("enableNotifications is false", manifest.get("enableNotifications") is False, manifest.get("enableNotifications"))
chk("fallbackType is customtabs", manifest.get("fallbackType") == "customtabs", manifest.get("fallbackType"))
chk("orientation is natural", manifest.get("orientation") == "natural", manifest.get("orientation"))
chk("host is www.sensorlens.it", manifest.get("host") == "www.sensorlens.it", manifest.get("host"))
chk("packageId is it.sensorlens.app", manifest.get("packageId") == "it.sensorlens.app", manifest.get("packageId"))
signing = manifest.get("signingKey") or {}
chk(
    "signingKey.path is the placeholder",
    signing.get("path") == KEYSTORE_PLACEHOLDER,
    signing.get("path"),
)
chk("signingKey.alias is sensorlens", signing.get("alias") == "sensorlens", signing.get("alias"))
chk("signingKey has no password field", set(signing) == {"path", "alias"}, sorted(signing))
chk(
    "splashScreenFadeOutDuration is 300",
    type(manifest.get("splashScreenFadeOutDuration")) is int
    and manifest.get("splashScreenFadeOutDuration") == 300,
    manifest.get("splashScreenFadeOutDuration"),
)
shortcuts = manifest.get("shortcuts")
got = [
    (s.get("name"), s.get("shortName"), s.get("url"), s.get("chosenIconUrl"))
    for s in shortcuts or []
]
chk("four shortcuts with chosenIconUrl", got == SHORTCUTS, got)
origins = manifest.get("additionalTrustedOrigins", [])
chk(
    "additionalTrustedOrigins absent or empty",
    origins == [] or origins is None,
    origins,
)
chk("fullScopeUrl unset", "fullScopeUrl" not in manifest)
chk("features unset", "features" not in manifest)
chk("serviceAccountJsonFile unset", "serviceAccountJsonFile" not in manifest)
chk("manifest fingerprints unset", "fingerprints" not in manifest)
chk("targetSdkVersion unset", "targetSdkVersion" not in manifest and "targetSdk" not in manifest)
chk("compileSdkVersion unset", "compileSdkVersion" not in manifest and "compileSdk" not in manifest)

asset = load_json("site/.well-known/assetlinks.json")
chk("assetlinks has one statement", isinstance(asset, list) and len(asset) == 1, asset)
stmt = asset[0] if isinstance(asset, list) and len(asset) == 1 else {}
chk(
    "relation is delegate_permission/common.handle_all_urls",
    stmt.get("relation") == ["delegate_permission/common.handle_all_urls"],
    stmt.get("relation"),
)
target = stmt.get("target") or {}
chk("namespace is android_app", target.get("namespace") == "android_app", target.get("namespace"))
chk(
    "package_name equals packageId",
    target.get("package_name") == manifest.get("packageId"),
    target.get("package_name"),
)
fps = target.get("sha256_cert_fingerprints")
# Commit 2 replaces this check with: exactly two values matching
# ^(?:[0-9A-F]{2}:){31}[0-9A-F]{2}$, and the placeholder string is absent.
chk(
    "commit 1 allows only the single placeholder fingerprint",
    fps == [PLACEHOLDER],
    fps,
)

tracked = git("ls-files").stdout.splitlines()
secret = [p for p in tracked if p.endswith((".jks", ".keystore", ".aab", ".apk"))]
android = [p for p in tracked if p == "android" or p.startswith("android/")]
twa = [p for p in tracked if p == "twa-build" or p.startswith("twa-build/")]
chk("git ls-files has no keystore or package", secret == [], secret)
chk(
    "git ls-files under android/ is only twa-manifest.json",
    android == ["android/twa-manifest.json"],
    android,
)
chk("git ls-files shows nothing under twa-build/", twa == [], twa)

diff = git(
    "diff",
    "--exit-code",
    "v2.3.0",
    "--",
    *FROZEN,
)
chk(
    "git diff --exit-code v2.3.0 -- frozen web files",
    diff.returncode == 0,
    (diff.stdout + diff.stderr)[:700],
)

gi = open(os.path.join(REPO, ".gitignore"), encoding="utf-8").read().splitlines()
for line in (
    "/android/*",
    "!/android/twa-manifest.json",
    "/twa-build/",
    "*.jks",
    "*.keystore",
    "*.aab",
    "*.apk",
):
    chk(f"gitignore contains {line}", line in gi)
chk(
    "manifest exception follows the android ignore",
    "/android/*" in gi
    and "!/android/twa-manifest.json" in gi
    and gi.index("/android/*") < gi.index("!/android/twa-manifest.json"),
)


def ignored(path):
    return git("check-ignore", "-q", "--", path).returncode == 0


chk("twa-build copy is ignored", ignored("twa-build/twa-manifest.json"))
chk("twa-build bundle is ignored", ignored("twa-build/app-release-bundle.aab"))
chk("android.keystore is ignored", ignored("android.keystore"))
chk("a .keystore file is ignored", ignored("sensorlens-upload.keystore"))
chk("a .jks file is ignored", ignored("upload.jks"))
chk("an .aab file is ignored", ignored("app-release.aab"))
chk("an .apk file is ignored", ignored("app-release.apk"))
chk("generated android/app is ignored", ignored("android/app/build.gradle"))
chk("tracked manifest is not ignored", not ignored("android/twa-manifest.json"))

def continued_command(text, start):
    """The command that begins at start, including backslash continuations."""
    idx = text.find(start)
    if idx < 0:
        return ""
    lines = text[idx:].splitlines()
    block = [lines[0]]
    if lines[0].rstrip().endswith("\\"):
        for line in lines[1:]:
            block.append(line)
            if not line.rstrip().endswith("\\"):
                break
    return "\n".join(block)


recipe = open(os.path.join(REPO, "docs", "play-store-twa.md"), encoding="utf-8").read()
list_cmd = continued_command(recipe, "keytool -list -v -alias sensorlens")
chk(
    "keytool -list carries -keystore on the same command",
    list_cmd.startswith("keytool -list -v -alias sensorlens")
    and "-keystore /absolute/path/outside/the/checkout/sensorlens-upload.keystore" in list_cmd
    and "-storepass" not in list_cmd
    and "-keypass" not in list_cmd,
    list_cmd,
)
for needle in (
    "command -v bubblewrap",
    "mkdir -p twa-build",
    "cp android/twa-manifest.json twa-build/twa-manifest.json",
    "npx --yes @bubblewrap/cli@1.28.1 update --skipVersionUpgrade",
    "npx --yes @bubblewrap/cli@1.28.1 build --signingKeyPath",
    "sha256sum app-release-bundle.aab",
    "keytool -genkeypair -alias sensorlens -keyalg RSA -keysize 2048 -validity 10000",
    "-keystore /absolute/path/outside/the/checkout/sensorlens-upload.keystore",
    "keytool -list -v -alias sensorlens",
    "The absolute path passed to `--signingKeyPath` may contain only letters, digits, `/`, `.`, `_`, and `-`.",
    "Answer Yes to the terms",
    "Quoting the path in the shell does not fix",
    "The default is No",
    "Terms and Conditions was not signed.",
    "first and last name",
    "Press Enter to keep Unknown",
    "A single dot is stored as a dot.",
    "Do not type a dot to leave a field empty.",
    "Type `yes` to create the key.",
    "JDK 17 does not ask for a key password.",
    "key associated with sensorlens not a private key",
    "Use a password made only of letters and digits.",
    "At least 16 characters is the length to use.",
    "Generate it in Vaultwarden with symbols turned off.",
    "a double quote, and a backslash are altered by the shell.",
    "Do not copy the `SHA256:` label.",
    "BUBBLEWRAP_KEYSTORE_PASSWORD",
    "BUBBLEWRAP_KEY_PASSWORD",
    "compileSdkVersion 36",
    "targetSdkVersion 36",
    'versionName "2.3.0"',
    "app/build/outputs/bundle/release/app-release.aab",
    "curl -fsSI https://www.sensorlens.it/.well-known/assetlinks.json",
    "https://digitalassetlinks.googleapis.com/v1/statements:list?source.web.site=https://www.sensorlens.it&relation=delegate_permission/common.handle_all_urls",
    "info@davidcoen.it",
    "https://www.sensorlens.it/privacy-cookie.html",
    "Photography",
    "PEGI 3",
    "12 testers",
    "14 days",
    "JDK 17",
    "IP, time, path, status, bytes, referer, and user agent",
    "Purpose: App functionality only.",
):
    chk(f"recipe contains {needle}", needle in recipe)
_ONE_PASSWORD = (
    "There is one password. At Bubblewrap's two prompts "
    "(the keystore password and the key password), and in "
    "`BUBBLEWRAP_KEYSTORE_PASSWORD` and `BUBBLEWRAP_KEY_PASSWORD`, "
    "enter the same store password."
)
chk(
    "recipe states the one store password in both places",
    recipe.count(_ONE_PASSWORD) >= 2,
    recipe.count(_ONE_PASSWORD),
)
# JDK 21 prints these. JDK 17, which this recipe requires, does not.
# The path rule is an allowlist, so the old blacklist sentence stays out.
for banned in (
    "to leave one of those fields empty",
    "reuse the store password",
    "must not contain spaces or shell characters",
):
    chk(f"recipe omits outdated signing claim: {banned}", banned not in recipe)
chk(
    "recipe does not tell David to collect no server data",
    "no data collected on a server" not in recipe.lower(),
)
chk("recipe does not edit SHARE_CTA", "add the URL to SHARE_CTA" not in recipe)

builds = open(os.path.join(REPO, "docs", "play-builds.md"), encoding="utf-8").read()
chk(
    "build note has the template columns",
    all(
        col in builds
        for col in (
            "Date",
            "CLI version",
            "Core version",
            "JDK version",
            "appVersion",
            "appVersionCode",
            "AAB sha256",
        )
    ),
)
chk("build note has no recorded sha256 yet", re.search(r"\b[0-9a-fA-F]{64}\b", builds) is None)
# The template warning is the only password sentence that is allowed.
# Every other "password" (any case) that is followed by a value is a hit:
# quoted, unquoted, a missing closing quote, or the next non-empty line.
_BUILD_NOTE_WARNING = (
    "Do not write the keystore path, the keystore password, or the key password in this file."
)
_PASSWORD_WORD = re.compile(r"(?i)\b(?:password|passwd|storepass|keypass)\b")


def _password_value(rest):
    i = 0
    while i < len(rest) and rest[i] in " \t":
        i += 1
    if i < len(rest) and rest[i] in ":=":
        i += 1
        while i < len(rest) and rest[i] in " \t":
            i += 1
    if i >= len(rest):
        return None
    if rest[i] in "\"'":
        quote = rest[i]
        i += 1
        end = i
        while end < len(rest) and rest[end] not in (quote, "\n"):
            end += 1
        value = rest[i:end].strip()
        return value or None
    line_end = rest.find("\n", i)
    if line_end == -1:
        line_end = len(rest)
    line = rest[i:line_end].strip()
    if line:
        return line
    for nxt in rest[line_end:].splitlines():
        nxt = nxt.strip()
        if not nxt:
            continue
        if nxt[0] in "\"'":
            body = nxt[1:]
            if body.endswith(nxt[0]):
                body = body[:-1]
            nxt = body.strip()
        return nxt or None
    return None


def build_note_secret_hits(text):
    hits = []
    scanned = text.replace(_BUILD_NOTE_WARNING, "\n")
    hits.extend(re.findall(r"\S+\.(?:keystore|jks)\b", scanned))
    hits.extend(re.findall(r"(?<![\w./])(/[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)+)", scanned))
    for match in _PASSWORD_WORD.finditer(scanned):
        value = _password_value(scanned[match.end():])
        if value:
            hits.append("password " + value)
    return hits


_secret_hits = build_note_secret_hits(builds)
chk(
    "build note excludes the keystore path and passwords",
    _BUILD_NOTE_WARNING in builds and not _secret_hits,
    _secret_hits,
)

deploy = open(os.path.join(REPO, "docs", "DEPLOY.md"), encoding="utf-8").read()
chk("DEPLOY points at the recipe", "docs/play-store-twa.md" in deploy)
chk(
    "DEPLOY copies assetlinks into the docroot",
    "<DOCROOT>/obiettivi/.well-known/assetlinks.json" in deploy,
)
chk("DEPLOY waits for David's OK", "David has\nsaid OK" in deploy or "David has said OK" in deploy)

print(f"{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)
