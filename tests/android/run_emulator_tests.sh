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
adb push tests/android/catalogue_control.sh /data/local/tmp/sensorlens-catalogue-control.sh
adb shell chmod 755 /data/local/tmp/sensorlens-catalogue-control.sh
adb shell rm -f /data/local/tmp/sensorlens-control.log
adb reverse --list || true
# Prove the shell uid can reach the control port before the long Gradle run.
PROBE=$(adb shell /system/bin/sh /data/local/tmp/sensorlens-catalogue-control.sh /status || true)
printf '%s\n' "$PROBE" | tee "$EVIDENCE/control-probe.txt"
if ! printf '%s\n' "$PROBE" | grep -q '"listening"'; then
  echo "catalogue control probe failed"
  exit 1
fi
adb shell settings put secure show_ime_with_hard_keyboard 1 || true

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
      APP_UID_NOW=$(printf '%s\n' "$UID_LINE" | sed -n 's/.*uid:\([0-9][0-9]*\).*/\1/p')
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

rm -f "$EVIDENCE/sample-backup.json"
adb exec-out run-as it.sensorlens.app cat files/sample-backup.json > "$EVIDENCE/sample-backup.json" 2>/dev/null || true
if [ ! -s "$EVIDENCE/sample-backup.json" ]; then
  adb exec-out run-as it.sensorlens.app cat cache/shared/sample-backup.json > "$EVIDENCE/sample-backup.json" 2>/dev/null || true
fi
if [ ! -s "$EVIDENCE/sample-backup.json" ]; then
  rm -f "$EVIDENCE/sample-backup.json"
fi
adb logcat -d > "$EVIDENCE/logcat.txt" || true
if [ -n "${CATALOGUE_LOG:-}" ] && [ -f "$CATALOGUE_LOG" ]; then
  cp -f "$CATALOGUE_LOG" "$EVIDENCE/catalogue-requests.log"
fi
exit "$STATUS"
