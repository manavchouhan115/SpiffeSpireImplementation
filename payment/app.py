from flask import Flask, jsonify
import logging
import threading
import time

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [payment] %(message)s")

CERT_FILE = "/certs/payment.crt"
KEY_FILE  = "/certs/payment.key"

# ── SPIFFE Identity State ────────────────────────────────────────────────────
# Populated by the background thread on startup.
# SPIFFE_ENDPOINT_SOCKET env var is set in docker-compose.yml → WorkloadApiClient reads it.
_spiffe_id  = "pending"
_svid_error = None

def _fetch_svid_with_retry():
    """
    Phase 5: connect to the SPIRE Agent Workload API and fetch our X.509-SVID.
    The Workload API socket lives at /tmp/spire-agent/public/api.sock.
    We retry until SPIRE is ready — it may take a few seconds after container start.
    """
    global _spiffe_id, _svid_error
    from spiffe import WorkloadApiClient

    for attempt in range(1, 11):
        try:
            # WorkloadApiClient() with no args reads SPIFFE_ENDPOINT_SOCKET from the env.
            with WorkloadApiClient() as client:
                ctx = client.fetch_x509_context()      # fetch the full X.509 context
                svid = ctx.default_svid                 # the SVID for this workload
                _spiffe_id = str(svid.spiffe_id)        # e.g. spiffe://demo.local/payment
                _svid_error = None
                app.logger.info("=" * 60)
                app.logger.info("🔐 SPIFFE Identity: %s", _spiffe_id)
                app.logger.info("   This identity was issued automatically by SPIRE.")
                app.logger.info("   No manual cert management needed.")
                app.logger.info("=" * 60)
                return
        except Exception as exc:
            _svid_error = str(exc)
            app.logger.warning("[attempt %d/10] SVID not ready: %s", attempt, exc)
            time.sleep(3)

    app.logger.error("Could not fetch SVID after 10 attempts: %s", _svid_error)

# Start the background SVID fetch immediately when the module loads.
threading.Thread(target=_fetch_svid_with_retry, daemon=True, name="svid-fetch").start()


# ── Routes ───────────────────────────────────────────────────────────────────

@app.route("/pay")
def pay():
    app.logger.info("Payment request — my identity: %s", _spiffe_id)
    return jsonify({
        "status":    "payment success",
        "service":   "payment",
        "auth":      "tls",
        "spiffe_id": _spiffe_id     # NEW: now includes our SPIRE-issued identity
    })

@app.route("/identity")
def identity():
    """
    Phase 5 demo endpoint: fetch a fresh SVID on demand and return it.
    This is the 'aha moment' — the service knows its own cryptographic identity.
    """
    try:
        from spiffe import WorkloadApiClient
        with WorkloadApiClient() as client:
            ctx = client.fetch_x509_context()
            svid = ctx.default_svid
            # Trust bundle: the CA certs SPIRE told us to trust
            bundle_ids = [str(e) for e in ctx.x509_bundle_set.bundle_for_trust_domain("demo.local").x509_authorities]
            return jsonify({
                "spiffe_id":    str(svid.spiffe_id),
                "trust_domain": str(svid.spiffe_id.trust_domain),
                "ca_certs":     f"{len(bundle_ids)} CA cert(s) in trust bundle",
                "issued_by":    "SPIRE (automatic — no manual openssl needed)"
            })
    except Exception as exc:
        return jsonify({"error": str(exc), "hint": "Is SPIRE agent running?"}), 503

@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "payment", "spiffe_id": _spiffe_id})

if __name__ == "__main__":
    app.logger.info("Starting payment service with TLS. Fetching SPIFFE ID from SPIRE...")
    app.run(host="0.0.0.0", port=5002, ssl_context=(CERT_FILE, KEY_FILE))
