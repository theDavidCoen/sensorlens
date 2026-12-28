#!/system/bin/sh
# Copy the debug app backup out of the app sandbox while the package is still
# installed. Gradle uninstalls it.sensorlens.app when connectedDebugAndroidTest
# ends, so a later run-as cannot read files/sample-backup.json.
set -eu
exec 2>&1
DEST=/data/local/tmp/sample-backup.json
rm -f "$DEST"
if ! run-as it.sensorlens.app cat files/sample-backup.json > "$DEST"; then
  echo "export failed: run-as could not read files/sample-backup.json"
  rm -f "$DEST"
  exit 1
fi
if [ ! -s "$DEST" ]; then
  echo "export failed: sample-backup.json is empty"
  rm -f "$DEST"
  exit 1
fi
# A failed run-as writes this error on stdout. Do not keep that text.
if grep -q "unknown package" "$DEST"; then
  echo "export failed: run-as reported an unknown package"
  rm -f "$DEST"
  exit 1
fi
chmod 644 "$DEST"
echo ok
