#!/bin/sh
# agent-start.sh
# Starts the SPIRE Agent.
#
# The SPIRE Agent stores two important things in /opt/spire/data/agent/:
#   - agent_svid.der  : the node SVID (the agent's own identity)
#   - bundle.der      : the SPIRE Server's CA trust bundle
#
# Problem: if the SPIRE Server is recreated (new CA), the agent's cached
# trust bundle is stale. Attempting to reconnect fails with:
#   "x509: certificate signed by unknown authority"
#
# Solution: if a fresh join token exists in /tmp/join-token/token, it means
# the server-init ran again (= server was restarted). Wipe the stale cache
# and re-attest with the new token.

set -e

TOKEN_FILE="/tmp/join-token/token"
DATA_DIR="/opt/spire/data/agent"

# If a fresh join token exists, always start clean.
# This handles:
#   (a) First boot — data dir is empty, token is fresh
#   (b) Server restart — old cache is stale, new token provided
if [ -s "$TOKEN_FILE" ]; then
    TOKEN=$(cat "$TOKEN_FILE")

    if [ -d "$DATA_DIR" ] && [ "$(ls -A $DATA_DIR 2>/dev/null)" ]; then
        echo "==> [agent] Fresh join token found — wiping stale SVID cache (server was restarted)..."
        rm -rf "${DATA_DIR:?}"/*
    fi

    echo "==> [agent] Attesting to SPIRE Server with join token..."
    exec /opt/spire/bin/spire-agent run \
        -config /opt/spire/conf/agent/agent.conf \
        -joinToken "$TOKEN"
else
    # No token in the volume — agent is restarting without a server restart.
    # Use the cached node SVID (still valid).
    echo "==> [agent] No join token found — using cached node SVID for restart..."
    exec /opt/spire/bin/spire-agent run \
        -config /opt/spire/conf/agent/agent.conf
fi
