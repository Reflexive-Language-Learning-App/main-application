#!/usr/bin/env bash
# Stands up the real cross-site split locally so cross-site-auth.spec.ts
# means what it claims: two genuinely different registrable domains
# (app.reflexive.local / api.reflexive.local), not two localhost ports,
# which share a registrable domain and never exercise SameSite=None
# cookie-blocking at all. The e2e-cross-site CI job (.github/workflows/)
# does the same thing, step for step, inside GitHub Actions.
#
# One-time setup this script assumes you've done:
#   echo "127.0.0.1 app.reflexive.local api.reflexive.local" | sudo tee -a /etc/hosts
#   pip install -e Source-code/Backend[dev]   # into an activated venv —
#                                              # this script shells out via
#                                              # `python3 -m uvicorn`, so
#                                              # activate that venv first
#
# Usage:
#   Source-code/Tests/E2E/scripts/run-cross-site-dev.sh
#   # in another shell, once you see both "ready" lines:
#   cd Source-code/Tests/E2E && npm test:e2e
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
CERT_DIR="$(mktemp -d)"
trap 'kill 0' EXIT

echo "== generating a self-signed cert for app.reflexive.local + api.reflexive.local =="
openssl req -x509 -newkey rsa:2048 -keyout "$CERT_DIR/key.pem" -out "$CERT_DIR/cert.pem" \
  -days 7 -nodes -subj "/CN=reflexive.local" \
  -addext "subjectAltName=DNS:app.reflexive.local,DNS:api.reflexive.local"

echo "== starting backend (api.reflexive.local:8443) =="
export CORS_ALLOWED_ORIGINS='["https://app.reflexive.local:4443"]'
export DATABASE_URL="${TEST_DATABASE_URL:-postgresql+asyncpg://postgres:postgres@localhost:5433/reflexive}"
(cd "$ROOT/Source-code/Backend" && \
  python3 -m uvicorn debug_app:app --app-dir "$ROOT/Source-code/Tests/E2E/server" \
    --host api.reflexive.local --port 8443 \
    --ssl-certfile "$CERT_DIR/cert.pem" --ssl-keyfile "$CERT_DIR/key.pem") &

echo "== building + serving frontend (app.reflexive.local:4443) =="
export VITE_API_BASE_URL="https://api.reflexive.local:8443"
export VITE_HTTPS_CERT_FILE="$CERT_DIR/cert.pem"
export VITE_HTTPS_KEY_FILE="$CERT_DIR/key.pem"
(cd "$ROOT/Source-code/Frontend" && npm run build && \
  npx vite preview --host app.reflexive.local --port 4443) &

echo "== waiting for both to come up =="
for url in https://api.reflexive.local:8443/health https://app.reflexive.local:4443/; do
  until curl -sk -o /dev/null "$url"; do sleep 0.5; done
  echo "ready: $url"
done

echo "== both origins are up — leave this running, then in another shell: =="
echo "   cd Source-code/Tests/E2E && npm run test:e2e"
wait
