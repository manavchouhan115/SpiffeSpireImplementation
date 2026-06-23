#!/bin/sh
# register-entries.sh — Phase 4
# Creates SPIFFE ID registration entries for each service.
# Run this AFTER the SPIRE Agent is healthy:
#   docker exec spire-server sh /opt/spire/register-entries.sh

set -e

SOCKET="/tmp/spire-server/private/api.sock"

# The parent SPIFFE ID is the SPIRE Agent's identity.
# All workload entries hang off the agent that attested them.
PARENT_ID="spiffe://demo.local/spire-agent"

echo "==> [Phase 4] Registering SPIFFE IDs..."
echo ""

# ── Frontend ─────────────────────────────────────────────────────────────────
# Selector: Docker Compose label automatically added to every container.
# The SPIRE Agent queries Docker to verify the caller matches this label.
echo "==> Registering frontend: spiffe://demo.local/frontend"
/opt/spire/bin/spire-server entry create \
  -spiffeID   spiffe://demo.local/frontend \
  -parentID   "$PARENT_ID" \
  -selector   "unix:uid:1003" \
  -socketPath "$SOCKET"

# ── Order ─────────────────────────────────────────────────────────────────────
echo ""
echo "==> Registering order: spiffe://demo.local/order"
/opt/spire/bin/spire-server entry create \
  -spiffeID   spiffe://demo.local/order \
  -parentID   "$PARENT_ID" \
  -selector   "unix:uid:1002" \
  -socketPath "$SOCKET"

# ── Payment ───────────────────────────────────────────────────────────────────
echo ""
echo "==> Registering payment: spiffe://demo.local/payment"
/opt/spire/bin/spire-server entry create \
  -spiffeID   spiffe://demo.local/payment \
  -parentID   "$PARENT_ID" \
  -selector   "unix:uid:1001" \
  -socketPath "$SOCKET"

echo ""
echo "==> All entries registered. Verifying..."
echo ""
/opt/spire/bin/spire-server entry show -socketPath "$SOCKET"
echo ""
echo "==> Done! Each service now has a SPIFFE ID."
echo "    Frontend : spiffe://demo.local/frontend"
echo "    Order    : spiffe://demo.local/order"
echo "    Payment  : spiffe://demo.local/payment"
