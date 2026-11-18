#!/usr/bin/env bash
# Optional DDNS updater for the public host of a SensorLens instance.
# Calls a DDNS webcall URL (for example from a cPanel-style hosting panel)
# only when the public IPv4 has changed. Never logs, echoes, or prints the
# URL (or any token).
#
# Two public-IP sources must agree, and a state file avoids calling the
# webcall when the address is unchanged. Meant to be driven by
# sensorlens-ddns.timer (RandomizedDelaySec), not cron.
set -euo pipefail

ENV_FILE="${SENSORLENS_DDNS_ENV:-${HOME}/.config/sensorlens-ddns/env}"
STATE_FILE="${SENSORLENS_DDNS_STATE:-${HOME}/.cache/sensorlens-ddns/last-ipv4}"

log() { printf '%s\n' "$*"; }

is_ipv4() {
  local ip="$1" o IFS=.
  [[ "$ip" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] || return 1
  # shellcheck disable=SC2086
  set -- $ip
  for o in "$1" "$2" "$3" "$4"; do
    [ "$o" -ge 0 ] && [ "$o" -le 255 ] || return 1
  done
  return 0
}

fetch_ip() {
  # $1 = label, remaining args = curl URL (+ optional). Prints the IPv4
  # or nothing on failure. Never prints the webcall URL.
  local label="$1"
  shift
  local raw
  raw="$(curl -fsS --max-time 8 --retry 0 "$@" || true)"
  raw="$(printf '%s' "$raw" | tr -d '\r' | awk 'NR==1{gsub(/^[ \t]+|[ \t]+$/,""); print; exit}')"
  if is_ipv4 "$raw"; then
    printf '%s' "$raw"
    return 0
  fi
  log "sensorlens-ddns: $label did not return a usable IPv4"
  return 1
}

fetch_ip_cloudflare() {
  local raw ip
  raw="$(curl -fsS --max-time 8 --retry 0 https://1.1.1.1/cdn-cgi/trace || true)"
  ip="$(printf '%s\n' "$raw" | awk -F= '/^ip=/{print $2; exit}')"
  if is_ipv4 "$ip"; then
    printf '%s' "$ip"
    return 0
  fi
  log "sensorlens-ddns: cloudflare did not return a usable IPv4"
  return 1
}

if [ ! -r "$ENV_FILE" ]; then
  log "sensorlens-ddns: env file missing or unreadable: $ENV_FILE"
  exit 1
fi
# shellcheck disable=SC1090
set -a
# Source only assignments; the file must be mode 0600 and owned by this user.
if [ -O "$ENV_FILE" ]; then
  mode="$(stat -c '%a' "$ENV_FILE" 2>/dev/null || stat -f '%OLp' "$ENV_FILE")"
  case "$mode" in
    600|400) ;;
    *)
      log "sensorlens-ddns: env file mode is $mode, expected 0600 (or 0400)"
      exit 1
      ;;
  esac
else
  log "sensorlens-ddns: env file is not owned by $(id -un)"
  exit 1
fi
# shellcheck disable=SC1090
. "$ENV_FILE"
set +a

if [ -z "${SENSORLENS_DDNS_URL:-}" ]; then
  log "sensorlens-ddns: SENSORLENS_DDNS_URL is empty"
  exit 1
fi

ip1="$(fetch_ip_cloudflare || true)"
ip2="$(fetch_ip ipify https://api.ipify.org || true)"

if [ -z "$ip1" ] && [ -z "$ip2" ]; then
  log "sensorlens-ddns: both public-IPv4 sources failed"
  exit 1
fi
if [ -n "$ip1" ] && [ -n "$ip2" ] && [ "$ip1" != "$ip2" ]; then
  log "sensorlens-ddns: public IPv4 sources disagree ($ip1 vs $ip2); not updating"
  exit 1
fi
ip="${ip1:-$ip2}"

mkdir -p "$(dirname "$STATE_FILE")"
prev=""
if [ -r "$STATE_FILE" ]; then
  prev="$(tr -d '[:space:]' < "$STATE_FILE" || true)"
fi

if [ "$prev" = "$ip" ]; then
  log "sensorlens-ddns: public IPv4 unchanged ($ip)"
  exit 0
fi

# Call the webcall only on change (or first run). Never log the URL,
# the HTTP body, or curl's error text (it can echo the URL).
tmp_body="$(mktemp)"
# shellcheck disable=SC2064
trap 'rm -f "$tmp_body"' EXIT
set +e
http_code="$(curl -fsS --max-time 30 --max-redirs 3 \
  -o "$tmp_body" -w '%{http_code}' "$SENSORLENS_DDNS_URL" 2>/dev/null)"
curl_rc=$?
set -e
rm -f "$tmp_body"
trap - EXIT

if [ "$curl_rc" -ne 0 ] || [ "$http_code" != "200" ]; then
  log "sensorlens-ddns: webcall failed (curl_rc=$curl_rc http=${http_code:-none}); state not updated"
  exit 1
fi

tmp_state="${STATE_FILE}.tmp.$$"
printf '%s\n' "$ip" > "$tmp_state"
chmod 600 "$tmp_state"
mv -f "$tmp_state" "$STATE_FILE"

if [ -z "$prev" ]; then
  log "sensorlens-ddns: first run, published public IPv4 $ip"
else
  log "sensorlens-ddns: public IPv4 changed ($prev -> $ip), webcall ok"
fi
