import requests
from flask import Flask, jsonify
import logging
import threading
import time

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [frontend] %(message)s")

ORDER_URL   = "https://order:5001"
PAYMENT_URL = "https://payment:5002"
CA_CERT     = "/certs/ca.crt"
CERT_FILE   = "/certs/frontend.crt"
KEY_FILE    = "/certs/frontend.key"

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

@app.route("/")
def home():
    app.logger.info("Frontend request — my identity: %s — calling order", _spiffe_id)
    try:
        result = requests.get(f"{ORDER_URL}/order", verify=CA_CERT, timeout=5)
        result.raise_for_status()
        return jsonify({
            "service":   "frontend",
            "auth":      "tls",
            "spiffe_id": _spiffe_id,
            "order_response": result.json()
        })
    except requests.exceptions.SSLError as exc:
        return jsonify({"error": f"SSL error: {exc}"}), 502
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Cannot reach order service"}), 503

@app.route("/bypass")
def bypass():
    """
    Phase 5 bypass still works — TLS is encryped, but Payment has no identity check yet.
    Phase 7 will block this using SPIFFE-based authorization.
    """
    app.logger.warning("BYPASS: Frontend (%s) -> Payment directly — still no authz", _spiffe_id)
    try:
        result = requests.get(f"{PAYMENT_URL}/pay", verify=CA_CERT, timeout=5)
        result.raise_for_status()
        return jsonify({
            "service":   "frontend",
            "spiffe_id": _spiffe_id,
            "note":      "I know my identity (SPIFFE), but Payment isn't checking it yet. Phase 7 fixes this.",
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
    return jsonify({"status": "ok", "service": "frontend", "spiffe_id": _spiffe_id})

if __name__ == "__main__":
    app.logger.info("Starting frontend service with TLS. Fetching SPIFFE ID from SPIRE...")
    app.run(host="0.0.0.0", port=5000, ssl_context=(CERT_FILE, KEY_FILE))
