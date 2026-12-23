#!/bin/sh
# Test CA and leaf for the emulator catalogue. Generated at test time, never committed.
# The leaf SAN is DNS:localhost (host-side checks) and IP:127.0.0.1 (the debug origin).
set -eu
OUT="${1:?usage: make_test_certs.sh OUT_DIR}"
mkdir -p "$OUT"
openssl req -x509 -newkey rsa:2048 -nodes \
  -keyout "$OUT/ca.key" -out "$OUT/ca.pem" -days 30 \
  -subj "/CN=SensorLens Test CA" >/dev/null 2>&1
openssl req -newkey rsa:2048 -nodes \
  -keyout "$OUT/key.pem" -out "$OUT/leaf.csr" \
  -subj "/CN=127.0.0.1" >/dev/null 2>&1
cat > "$OUT/san.cnf" <<'EOF'
[ext]
subjectAltName=DNS:localhost,IP:127.0.0.1
extendedKeyUsage=serverAuth
basicConstraints=CA:FALSE
EOF
openssl x509 -req -in "$OUT/leaf.csr" \
  -CA "$OUT/ca.pem" -CAkey "$OUT/ca.key" -CAcreateserial \
  -out "$OUT/cert.pem" -days 30 \
  -extfile "$OUT/san.cnf" -extensions ext >/dev/null 2>&1
chmod 600 "$OUT/ca.key" "$OUT/key.pem"
rm -f "$OUT/leaf.csr" "$OUT/ca.srl"
printf '%s\n' "$OUT/ca.pem" "$OUT/cert.pem" "$OUT/key.pem"
