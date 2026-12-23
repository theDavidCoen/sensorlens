#!/system/bin/sh
# Called from the instrumented tests. UiAutomation.executeShellCommand does not
# start a shell, so a pipeline has to live in this script. The control port is
# reached as the shell uid, through adb reverse.
# stderr is merged into stdout so a failed call is visible to the test.
set -eu
exec 2>&1
path=${1:-}
printf '%s\n' "$path" >> /data/local/tmp/sensorlens-control.log
case "$path" in
  /status) ;;
  /control\?*) ;;
  *)
    echo "bad control path: $path"
    exit 2
    ;;
esac
req=$(printf 'GET %s HTTP/1.0\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n' "$path")
if command -v toybox >/dev/null 2>&1; then
  printf '%s' "$req" | toybox nc -w 5 127.0.0.1 8444
else
  printf '%s' "$req" | nc -w 5 127.0.0.1 8444
fi
