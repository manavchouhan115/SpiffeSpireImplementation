import requests
from flask import Flask, jsonify
import logging
import threading
import time

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [order] %(message)s")

PAYMENT_URL = "https://payment:5002"
CA_CERT     = "/certs/ca.crt"
CERT_FILE   = "/certs/order.crt"
KEY_FILE    = "/certs/order.key"

# ── SPIFFE Identity State ────────────────────────────────────────────────────
_spiffe_id  = "pending"
_svid_error = None

def _fetch_svid_with_retry():
    global _spiffe_id, _svid_error
    from spiffe import WorkloadApiClient

    for attempt in range(1, 11):
        try:
            with WorkloadApiClient() as client:
                ctx       = client.fetch_x509_context()
                svid      = ctx.default_svid
                _spiffe_id = str(svid.spiffe_id)
                _svid_error = None
                app.logger.info("=" * 60)
                app.logger.info("🔐 SPIFFE Identity: %s", _spiffe_id)
                app.logger.info("   Issued automatically by SPIRE — no openssl needed.")
                app.logger.info("=" * 60)
                return
        except Exception as exc:
            _svid_error = str(exc)
            app.logger.warning("[attempt %d/10] SVID not ready: %s", attempt, exc)
            time.sleep(3)

    app.logger.error("Could not fetch SVID after 10 attempts.")

threading.Thread(target=_fetch_svid_with_retry, daemon=True, name="svid-fetch").start()


# ── Routes ───────────────────────────────────────────────────────────────────

@app.route("/order")
def order():
    app.logger.info("Order request — my identity: %s — calling payment", _spiffe_id)
    try:
        result = requests.get(
            f"{PAYMENT_URL}/pay",
            verify=CA_CERT,
            timeout=5
        )
        result.raise_for_status()
        return jsonify({
            "service":   "order",
            "auth":      "tls",
            "spiffe_id": _spiffe_id,
            "payment_response": result.json()
        })
    except requests.exceptions.SSLError as exc:
        return jsonify({"error": f"SSL error: {exc}"}), 502
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Cannot reach payment service"}), 503

@app.route("/identity")
def identity():
    """Phase 5: return this service's live SPIFFE identity."""
    try:
        from spiffe import WorkloadApiClient
        with WorkloadApiClient() as client:
            ctx  = client.fetch_x509_context()
            svid = ctx.default_svid
            return jsonify({
                "spiffe_id":    str(svid.spiffe_id),
                "trust_domain": str(svid.spiffe_id.trust_domain),
                "issued_by":    "SPIRE (automatic)"
            })
    except Exception as exc:
        return jsonify({"error": str(exc)}), 503

@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "order", "spiffe_id": _spiffe_id})

if __name__ == "__main__":
    app.logger.info("Starting order service with TLS. Fetching SPIFFE ID from SPIRE...")
    app.run(host="0.0.0.0", port=5001, ssl_context=(CERT_FILE, KEY_FILE))
