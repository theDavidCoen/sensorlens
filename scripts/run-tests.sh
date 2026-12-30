#!/usr/bin/env bash
# Runs every test against the files in site/ (no external network, no server access).
# Requirements: python3, Pillow, Playwright for Python with Chromium (`python3 -m playwright install chromium`)
# or a Chrome/Chromium binary in $CHROME, openssl.
# Usage: scripts/run-tests.sh    (ports: PORT=8765, TLS_PORT=8443; output in .test-output/)
set -uo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${PORT:-8765}"; TLS_PORT="${TLS_PORT:-8443}"
export OUT="${OUT:-$REPO/.test-output}"; mkdir -p "$OUT"
TMP="$(mktemp -d)"; PIDS=()
cleanup(){ for p in "${PIDS[@]:-}"; do kill "$p" 2>/dev/null; done; rm -rf "$TMP"; }
trap cleanup EXIT
RC=0
run(){ local name="$1"; shift; echo "== $name"; if "$@" > "$OUT/$name.log" 2>&1; then echo "   OK   ($(tail -n 1 "$OUT/$name.log"))"; else echo "   FAIL (see $OUT/$name.log)"; tail -5 "$OUT/$name.log"; RC=1; fi; }

# 1) static site, as in development
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$REPO/site" >/dev/null 2>&1 & PIDS+=($!)
sleep 1
export URL="http://127.0.0.1:$PORT/index.html?mobile=0"
run test_deploy_text_rule python3 "$REPO/tests/deploy/test_deploy_text_rule.py"
run test_deploy_safety    python3 "$REPO/tests/deploy/test_deploy_safety.py"
run test_deploy_recovery_facts python3 "$REPO/tests/deploy/test_deploy_recovery_facts.py"
run test_v9g          python3 "$REPO/tests/v9g/test_v9g.py"
run test_v9g_ui       python3 "$REPO/tests/v9g/test_v9g_ui.py"
run test_v9i_frames   python3 "$REPO/tests/v9i/test_v9i_frames.py"
run test_v9j_cameras  python3 "$REPO/tests/v9j/test_v9j_cameras.py"
run test_v9j1_fixes   python3 "$REPO/tests/v9j/test_v9j1_fixes.py"
run test_v9j2_text    python3 "$REPO/tests/v9j/test_v9j2_text.py"
run test_v9j4_formats python3 "$REPO/tests/v9j4/test_v9j4_formats.py"   # needs git history (0.9.0 page)
run test_v9j4_review  python3 "$REPO/tests/v9j4/test_v9j4_review.py"    # H3DII-39, mf48 migration, strict strip with DejaVu Sans, photo host, privacy
run test_v9l          python3 "$REPO/tests/v9l/test_v9l.py"            # 0.12.0: mount filter, zoom ring, real photos, "Modifica", DoF scene; engine and build vs v0.11.0
run test_v9l2         python3 "$REPO/tests/v9l2/test_v9l2.py"          # 0.13.0: lens card without slider, zoom dialog (example photo, real photos, DoF scene); engine and build
run test_v9m_install  python3 "$REPO/tests/v9m/test_v9m_install.py"    # 0.14.1: install invitation (when to show, dismissal, standalone, iOS Safari)
run test_v9m_favicon  python3 "$REPO/tests/v9m/test_v9m_favicon.py"    # 0.14.2: favicon.ico at site root
run test_v9m_canonical python3 "$REPO/tests/v9m/test_v9m_canonical.py"   # 0.15.0: canonical https://www.sensorlens.it/
run test_v9n          python3 "$REPO/tests/v9n/test_v9n.py"             # 0.16.0: OpticalLimits judgement on the lens card
run test_v9o          python3 "$REPO/tests/v9o/test_v9o.py"             # 0.17.0: judgement in the quick result, APS-C logos by mount
run test_v2_logic     python3 "$REPO/tests/v2/test_v2_logic.py"         # 2.5.0: crop, coverage, EXIF match, kit persistence
run test_v2_bodies_store python3 "$REPO/tests/v2/test_v2_bodies_store.py"
run test_v2_bodies_ui python3 "$REPO/tests/v2/test_v2_bodies_ui.py"
run test_v2_mobile    python3 "$REPO/tests/v2/test_v2_mobile.py"        # 2.5.0: mobile PWA at 390x844, desktop regression
run test_tester_card  python3 "$REPO/tests/v2/test_tester_card.py"
run test_v2_live_catalogue python3 "$REPO/tests/v2/test_v2_live_catalogue.py" # 2.5.0: phone UI observes the classic catalogue fetches
run test_v2_backup_file python3 "$REPO/tests/v2/test_v2_backup_file.py" # 2.5.0: Salva file writes the backup text
run test_android_static python3 "$REPO/tests/android/test_android_static.py" # 2.5.0: manifest, versions, cache gate
run test_android_assets python3 "$REPO/tests/android/test_android_assets.py" # 2.5.0: Android bundle allowlist
run test_android_web    python3 "$REPO/tests/android/test_android_web.py"    # 2.5.0: page under the shell conditions

# 2) PWA behind the simulated nginx vhost (allowlist + headers from deploy/nginx) on local HTTPS.
#    The public host comes from site/manifest.webmanifest "id" (or SITE_ORIGIN).
SITE_HOST="$(python3 -c 'import json,os,sys,urllib.parse as u
m=json.load(open(sys.argv[1]))
mid=m.get("id","")
if os.environ.get("SITE_ORIGIN"):
    o=os.environ["SITE_ORIGIN"]
elif isinstance(mid,str) and mid.startswith("https://"):
    o=mid
else:
    o="https://www.sensorlens.it/"
print(u.urlparse(o).hostname)' "$REPO/site/manifest.webmanifest")"
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj "/CN=$SITE_HOST" \
  -addext "subjectAltName=DNS:$SITE_HOST" -keyout "$TMP/key.pem" -out "$TMP/cert.pem" >/dev/null 2>&1
openssl x509 -in "$TMP/cert.pem" -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64 > "$TMP/spki"
CERT="$TMP/cert.pem" KEY="$TMP/key.pem" python3 "$REPO/tests/v9i/sim_nginx.py" "$TLS_PORT" >"$OUT/sim_nginx.log" 2>&1 & PIDS+=($!)
sleep 1
export TLS_PORT
SPKI_FILE="$TMP/spki" run test_v9j_pwa python3 "$REPO/tests/v9j/test_v9j_pwa.py"

# 3) origin server, lens and camera updaters, resolving-power tools (offline)
run test_web_server   python3 "$REPO/tests/updater/test_web_server.py"
run test_v9j_updater  python3 "$REPO/tests/v9j/test_v9j_updater.py"
run test_potere_risolvente python3 "$REPO/tests/resolving-power/test_potere_risolvente.py"
exit $RC
