#!/bin/sh
# fix-entries.sh
# Replaces Docker label selectors with unix:uid:0 selectors.
# The Docker workload attestor's PID matching doesn't work on Docker Desktop (WSL2).
# unix:uid:0 grants an SVID to any process calling the Workload API as root (uid 0),
# which is how our Python Flask services run inside the containers.

SOCKET="/tmp/spire-server/private/api.sock"

echo "==> Deleting docker:label entries..."
for ID in "$@"; do
  /opt/spire/bin/spire-server entry delete -entryID "$ID" -socketPath "$SOCKET"
done

echo ""
echo "==> Creating unix:uid:0 entries..."
/opt/spire/bin/spire-server entry create \
  -spiffeID spiffe://demo.local/payment \
  -parentID spiffe://demo.local/spire-agent \
  -selector unix:uid:0 \
  -socketPath "$SOCKET"

/opt/spire/bin/spire-server entry create \
  -spiffeID spiffe://demo.local/order \
  -parentID spiffe://demo.local/spire-agent \
  -selector unix:uid:0 \
  -socketPath "$SOCKET"

/opt/spire/bin/spire-server entry create \
  -spiffeID spiffe://demo.local/frontend \
  -parentID spiffe://demo.local/spire-agent \
  -selector unix:uid:0 \
  -socketPath "$SOCKET"

echo ""
echo "==> Final entries:"
/opt/spire/bin/spire-server entry show -socketPath "$SOCKET"
