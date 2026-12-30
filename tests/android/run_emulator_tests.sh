#!/bin/bash
# Runs on the booted emulator. Debug tests use the catalogue server through
# adb reverse. Smoke tests run afterwards, in airplane mode, and take no socket sample.
set -uo pipefail
cd "${GITHUB_WORKSPACE:-$(pwd)}"
if [ -n "${ANDROID_HOME:-}" ] && [ -x "$ANDROID_HOME/platform-tools/adb" ]; then
  export PATH="$ANDROID_HOME/platform-tools:$PATH"
fi
EVIDENCE="${EVIDENCE_DIR:-$RUNNER_TEMP/emulator-evidence}"
mkdir -p "$EVIDENCE"
STATUS=0

adb wait-for-device
adb reverse tcp:8443 tcp:8443
adb reverse tcp:8444 tcp:8444
# executeShellCommand runs the first word directly. The control helper is a script.
# The client is HttpURLConnection, started by app_process as the shell uid.
SDK="${ANDROID_HOME:-/usr/local/lib/android/sdk}"
D8="$SDK/build-tools/36.0.0/d8"
if [ ! -x "$D8" ]; then
  echo "d8 is missing at $D8"
  exit 1
fi
CONTROL_BUILD=$(mktemp -d)
if ! javac --release 8 -d "$CONTROL_BUILD/classes" tests/android/ControlHttp.java; then
  echo "control client compile failed"
  exit 1
fi
mkdir -p "$CONTROL_BUILD/dex"
if ! "$D8" --min-api 24 --output "$CONTROL_BUILD/dex" "$CONTROL_BUILD/classes/ControlHttp.class"; then
  echo "control client dex failed"
  exit 1
fi
if ! (cd "$CONTROL_BUILD/dex" && jar cf "$CONTROL_BUILD/sensorlens-control.jar" classes.dex); then
  echo "control client jar failed"
  exit 1
fi
if ! adb push "$CONTROL_BUILD/sensorlens-control.jar" /data/local/tmp/sensorlens-control.jar; then
  echo "control client push failed"
  exit 1
fi
rm -rf "$CONTROL_BUILD"
adb push tests/android/catalogue_control.sh /data/local/tmp/sensorlens-catalogue-control.sh
adb shell chmod 755 /data/local/tmp/sensorlens-catalogue-control.sh
adb push tests/android/export_sample_backup.sh /data/local/tmp/sensorlens-export-sample-backup.sh
adb shell chmod 755 /data/local/tmp/sensorlens-export-sample-backup.sh
adb shell rm -f /data/local/tmp/sample-backup.json
adb shell rm -f /data/local/tmp/sensorlens-control.log
adb reverse --list || true
# The host probe and the reverse list show the server and the forward. The
# instrumented test calls the same port through the helper. Do not gate Gradle
# on a device shell probe.
python3 - <<'PY' > "$EVIDENCE/control-host.txt" 2>&1 || true
import urllib.request
print(urllib.request.urlopen("http://127.0.0.1:8444/status", timeout=2).read().decode())
PY
echo "host status:"
cat "$EVIDENCE/control-host.txt" || true
if ! grep -q '"listening"' "$EVIDENCE/control-host.txt"; then
  echo "catalogue control host probe failed"
  exit 1
fi
adb shell settings put secure show_ime_with_hard_keyboard 1 || true
# The API 34 image is userdebug, so WebView reads this file at startup.
# Chromium's autofill server request is made by the WebView itself, bypasses
# shouldInterceptRequest, and shows up as the app uid. The socket sample stays
# limited to port 8443. The first token is ignored.
adb shell "echo '_ --disable-features=AutofillServerCommunication' > /data/local/tmp/webview-command-line"
adb shell chmod 644 /data/local/tmp/webview-command-line
adb shell cat /data/local/tmp/webview-command-line

# A cold API 34 image often restarts Play services shortly after boot.
# If that restart lands while the app is bound to FontsProvider, Android
# kills the app and instrumentation stops on the first test. Wait until
# that restart has happened and the persistent Play services process is back.
wait_for_play_services() {
  local deadline=$((SECONDS + 180))
  local saw=0
  echo "waiting for the post-boot Play services restart"
  while [ "$SECONDS" -lt "$deadline" ]; do
    if adb logcat -d 2>/dev/null | grep -q "ChimeraModuleLdr: Module config changed, forcing restart"; then
      saw=1
      break
    fi
    sleep 2
  done
  if [ "$saw" -eq 0 ]; then
    echo "Play services did not restart within 180s; continuing"
    return 0
  fi
  echo "Play services restarted; waiting for com.google.android.gms.persistent"
  local stable=0
  local ready_deadline=$((SECONDS + 60))
  while [ "$SECONDS" -lt "$ready_deadline" ]; do
    if adb shell pidof com.google.android.gms.persistent >/dev/null 2>&1; then
      stable=$((stable + 1))
      if [ "$stable" -ge 4 ]; then
        echo "Play services persistent process is up"
        return 0
      fi
    else
      stable=0
    fi
    sleep 2
  done
  echo "Play services persistent process did not stay up; continuing"
  return 0
}
wait_for_play_services | tee "$EVIDENCE/gms-wait.txt"

SAMPLE="$EVIDENCE/socket-sample.txt"
UID_FILE="$EVIDENCE/app-uid.txt"
: > "$SAMPLE"
: > "$UID_FILE"
(
  while true; do
    # Gradle uninstalls the debug package when the test task ends. Record the
    # uid while the package is still installed.
    if [ ! -s "$UID_FILE" ]; then
      UID_LINE=$(adb shell pm list packages -U it.sensorlens.app | tr -d '\r')
      APP_UID_NOW=$(printf '%s\n' "$UID_LINE" | sed -n 's/^package:it\.sensorlens\.app uid:\([0-9][0-9]*\)$/\1/p')
      if [ -n "$APP_UID_NOW" ]; then
        printf '%s\n' "$APP_UID_NOW" > "$UID_FILE"
      fi
    fi
    adb shell cat /proc/net/tcp /proc/net/tcp6 >> "$SAMPLE" 2>/dev/null || true
    sleep 0.2
  done
) &
SAMPLER=$!

set +e
(cd android && ./gradlew --no-daemon --warning-mode=fail connectedDebugAndroidTest)
DEBUG_RC=$?
set -e
kill "$SAMPLER" 2>/dev/null || true
wait "$SAMPLER" 2>/dev/null || true

adb pull /data/local/tmp/sensorlens-control.log "$EVIDENCE/control-argv.log" >/dev/null 2>&1 || true
APP_UID=$(tr -d '\r\n' < "$UID_FILE")
if [ -z "$APP_UID" ]; then
  echo "missing uid for it.sensorlens.app" | tee "$EVIDENCE/socket-filtered.txt"
  STATUS=1
else
  set +e
  python3 tests/android/filter_sockets.py --uid "$APP_UID" --sample "$SAMPLE" --out "$EVIDENCE/socket-filtered.txt"
  FILTER_RC=$?
  set -e
  if [ "$FILTER_RC" -ne 0 ]; then
    STATUS=$FILTER_RC
  fi
fi
if [ "$DEBUG_RC" -ne 0 ]; then
  STATUS=$DEBUG_RC
fi

DEBUG_RESULTS=android/app/build/outputs/androidTest-results/connected
if [ ! -d "$DEBUG_RESULTS" ]; then
  echo "debug results were not under $DEBUG_RESULTS"
  find android/app/build/outputs/androidTest-results -name '*.xml' -print 2>/dev/null || true
  STATUS=1
fi
python3 tests/android/check_instrument_results.py debug \
  android/app/src/androidTest/java/it/sensorlens/app/full \
  "$DEBUG_RESULTS" || STATUS=$?
if [ -d "$DEBUG_RESULTS" ]; then
  rm -rf "$EVIDENCE/debug-results"
  mv "$DEBUG_RESULTS" "$EVIDENCE/debug-results"
fi

# Pull the backup while it still sits in /data/local/tmp. Gradle has already
# uninstalled it.sensorlens.app, so run-as cannot read the app files copy.
collect_sample_backup() {
  tmp_backup=$(mktemp)
  if adb pull /data/local/tmp/sample-backup.json "$tmp_backup" >/dev/null 2>&1 && [ -s "$tmp_backup" ]; then
    mv -f "$tmp_backup" "$EVIDENCE/sample-backup.json"
    return 0
  fi
  rm -f "$tmp_backup"
  extra=$(find android/app/build/outputs -name sample-backup.json -print 2>/dev/null | head -n 1 || true)
  if [ -n "$extra" ] && [ -s "$extra" ]; then
    cp -f "$extra" "$EVIDENCE/sample-backup.json"
    return 0
  fi
  # Keep a copy collected after the debug tests if the later pull finds nothing.
  if [ -s "$EVIDENCE/sample-backup.json" ]; then
    return 0
  fi
  rm -f "$EVIDENCE/sample-backup.json"
}
collect_sample_backup

if [ "$DEBUG_RC" -ne 0 ]; then
  echo "debug instrumentation failed; smoke is not started"
  adb logcat -d > "$EVIDENCE/logcat.txt" || true
  exit "$STATUS"
fi

if adb shell cmd connectivity airplane-mode enable; then
  :
elif adb shell settings put global airplane_mode_on 1; then
  adb shell am broadcast -a android.intent.action.AIRPLANE_MODE --ez state true >/dev/null || true
else
  echo "airplane mode did not turn on"
  exit 1
fi
set +e
(cd android && ./gradlew --no-daemon --warning-mode=fail -Psl.testBuildType=releaseSmoke connectedReleaseSmokeAndroidTest)
SMOKE_RC=$?
set -e
if [ "$SMOKE_RC" -ne 0 ]; then
  STATUS=$SMOKE_RC
fi
SMOKE_RESULTS=android/app/build/outputs/androidTest-results/connected
if [ ! -d "$SMOKE_RESULTS" ]; then
  echo "smoke results were not under $SMOKE_RESULTS"
  find android/app/build/outputs/androidTest-results -name '*.xml' -print 2>/dev/null || true
  STATUS=1
fi
python3 tests/android/check_instrument_results.py smoke \
  android/app/src/androidTest/java/it/sensorlens/app/smoke \
  "$SMOKE_RESULTS" || STATUS=$?

collect_sample_backup
if ! python3 tests/android/check_sample_backup.py "$EVIDENCE/sample-backup.json"; then
  echo "emulator sample-backup.json is missing or is not a SensorLens backup"
  STATUS=1
fi
adb logcat -d > "$EVIDENCE/logcat.txt" || true
if [ -n "${CATALOGUE_LOG:-}" ] && [ -f "$CATALOGUE_LOG" ]; then
  cp -f "$CATALOGUE_LOG" "$EVIDENCE/catalogue-requests.log"
fi
exit "$STATUS"
