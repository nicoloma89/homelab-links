#!/bin/sh
# Runs when the web container starts and creates a self-signed certificate once.
# It lives in the volume and survives updates. Your own certificate (cert.pem and key.pem) is never touched.
set -eu
folder=/etc/nginx/https
if [ -s "$folder/cert.pem" ] && [ -s "$folder/key.pem" ]; then exit 0; fi

umask 077
mkdir -p "$folder"
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -sha256 -days 3650 \
  -subj "/CN=home.lab" -addext "subjectAltName=DNS:home.lab,DNS:localhost" -addext "extendedKeyUsage=serverAuth" \
  -keyout "$folder/key.tmp" -out "$folder/cert.tmp" 2>/dev/null
mv "$folder/key.tmp" "$folder/key.pem"
mv "$folder/cert.tmp" "$folder/cert.pem"
echo "Created a self-signed HTTPS certificate."
