#!/system/bin/sh
# Called from the instrumented tests. UiAutomation.executeShellCommand does not
# start a shell, so the request has to live in this script. The control port is
# reached as the shell uid, through adb reverse.
# stderr is merged into stdout so a failed call is visible to the test.
set -eu
exec 2>&1
TRACE=/data/local/tmp/sensorlens-control-trace.txt
OUT=/data/local/tmp/sensorlens-control-out.txt
ERR=/data/local/tmp/sensorlens-control-err.txt
DONE=/data/local/tmp/sensorlens-control-done.txt
FIFO=/data/local/tmp/sensorlens-control-fifo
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

have_reply() {
  case "$(cat "$OUT" 2>/dev/null)" in
    *\}*) return 0 ;;
  esac
  return 1
}

attempt=1
while [ "$attempt" -le 2 ]; do
  printf 'calling nc attempt %s\n' "$attempt" >> "$TRACE"
  rm -f "$OUT" "$ERR" "$DONE" "$FIFO"
  : > "$OUT"
  mkfifo "$FIFO"
  # Command substitution strips the final newline. The control server then waits
  # for the blank line that ends the headers. Write the request directly, and
  # keep the fifo open until the reply is in OUT. Android toybox nc exits as
  # soon as stdin reaches EOF, before that reply can be read.
  (
    printf 'GET %s HTTP/1.0\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n' "$path"
    n=0
    while [ ! -f "$DONE" ] && [ "$n" -lt 40 ]; do
      sleep 0.1
      n=$((n+1))
    done
  ) > "$FIFO" &
  writer=$!
  set +e
  if command -v toybox >/dev/null 2>&1; then
    toybox nc -w 5 127.0.0.1 8444 < "$FIFO" > "$OUT" 2> "$ERR" &
  else
    nc -w 5 127.0.0.1 8444 < "$FIFO" > "$OUT" 2> "$ERR" &
  fi
  nc_pid=$!
  n=0
  while [ "$n" -lt 40 ]; do
    if have_reply; then
      break
    fi
    if ! kill -0 "$nc_pid" 2>/dev/null; then
      break
    fi
    sleep 0.1
    n=$((n+1))
  done
  touch "$DONE"
  wait "$nc_pid"
  rc=$?
  wait "$writer"
  set -e
  rm -f "$FIFO"
  if [ -s "$ERR" ]; then
    cat "$ERR" >> "$TRACE"
  fi
  bytes=$(wc -c < "$OUT" | tr -d ' \r')
  printf 'nc exit %s bytes %s\n' "$rc" "$bytes" >> "$TRACE"
  if have_reply; then
    cat "$OUT"
    exit 0
  fi
  attempt=$((attempt+1))
done
cat "$OUT"
if [ -s "$ERR" ]; then
  cat "$ERR"
fi
exit 1
