#!/system/bin/sh
# Called from the instrumented tests. UiAutomation.executeShellCommand does not
# start a shell, so the request has to live in this script. The control port is
# reached as the shell uid, through adb reverse.
# stderr is merged into stdout so a failed call is visible to the test.
set -eu
exec 2>&1
TRACE=/data/local/tmp/sensorlens-control-trace.txt
OUT=/data/local/tmp/sensorlens-control-out.txt
path=${1:-}
printf 'start path=%s\n' "$path" >> "$TRACE"
printf '%s\n' "$path" >> /data/local/tmp/sensorlens-control.log
case "$path" in
  /status) ;;
  /control\?*) ;;
  *)
    echo "bad control path: $path"
    printf 'bad path\n' >> "$TRACE"
    exit 2
    ;;
esac
req=$(printf 'GET %s HTTP/1.0\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n' "$path")
printf 'calling nc\n' >> "$TRACE"
rm -f "$OUT"
set +e
# A pipe reaches EOF as soon as the request is written. On the API 34 emulator
# toybox nc then exited 0 with an empty body, while the host server had already
# answered the same request. -q keeps the socket open after stdin EOF so the
# reply can still arrive through adb reverse.
if command -v toybox >/dev/null 2>&1; then
  printf '%s' "$req" | toybox nc -w 5 -q 2 127.0.0.1 8444 > "$OUT"
else
  printf '%s' "$req" | nc -w 5 -q 2 127.0.0.1 8444 > "$OUT"
fi
rc=$?
set -e
bytes=$(wc -c < "$OUT" | tr -d ' \r')
printf 'nc exit %s bytes %s\n' "$rc" "$bytes" >> "$TRACE"
cat "$OUT"
exit "$rc"
