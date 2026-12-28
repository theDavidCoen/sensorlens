#!/system/bin/sh
# Called from the instrumented tests. UiAutomation.executeShellCommand does not
# start a shell, so the request has to live in this script. The control port is
# reached as the shell uid, through adb reverse. HttpURLConnection reads the
# reply and prints the failure if the port does not answer.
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
JAR=/data/local/tmp/sensorlens-control.jar
if [ ! -f "$JAR" ]; then
  echo "missing control client $JAR"
  exit 1
fi
export CLASSPATH="$JAR"
exec /system/bin/app_process /data/local/tmp ControlHttp "$path"
