#!/bin/sh
# server-init.sh
# Runs once after the SPIRE Server is healthy.
# Generates a one-time join token and writes it to a shared volume
# so that spire-agent can use it for its first attestation.

set -e

SOCKET="/tmp/spire-server/private/api.sock"
TOKEN_FILE="/tmp/join-token/token"

echo "==> [server-init] SPIRE Server is healthy. Generating join token..."

# Generate a join token tied to the agent's expected SPIFFE ID.
# The token is one-time-use — consumed on first agent attestation.
TOKEN=$(/opt/spire/bin/spire-server token generate \
  -spiffeID spiffe://demo.local/spire-agent \
  -socketPath "$SOCKET" \
  | awk '/^Token:/ {print $2}')

if [ -z "$TOKEN" ]; then
  echo "ERROR: Failed to generate join token" >&2
  exit 1
fi

echo "$TOKEN" > "$TOKEN_FILE"
echo "==> [server-init] Join token written to $TOKEN_FILE"
echo "==> [server-init] Agent can now start and attest."
