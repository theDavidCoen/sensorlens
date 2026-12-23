#!/system/bin/sh
# Called from the instrumented tests. UiAutomation.executeShellCommand does not
# start a shell, so a pipeline has to live in this script. The control port is
# reached as the shell uid, through adb reverse.
set -eu
path=${1:-}
case "$path" in
  /status) ;;
  /control\?*) ;;
  *)
    echo "bad control path" >&2
    exit 2
    ;;
esac
req=$(printf 'GET %s HTTP/1.0\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n' "$path")
if command -v toybox >/dev/null 2>&1; then
  printf '%s' "$req" | toybox nc -w 5 127.0.0.1 8444
else
  printf '%s' "$req" | nc -w 5 127.0.0.1 8444
fi
