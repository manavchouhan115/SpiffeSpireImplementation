#!/bin/sh
# Phase 2 - Manual TLS Certificate Generation
# Generates: CA, and a cert/key pair for each service.
# SANs are set to the Docker service name so TLS hostname verification passes inside the network.
set -e

CERTS_DIR=/certs

echo "==> [1/4] Generating CA key and self-signed certificate..."
openssl genrsa -out $CERTS_DIR/ca.key 4096
openssl req -new -x509 -days 365 \
  -key $CERTS_DIR/ca.key \
  -out $CERTS_DIR/ca.crt \
  -subj "/CN=demo.local CA/O=SPIFFE Demo"

echo "CA certificate:"
openssl x509 -in $CERTS_DIR/ca.crt -noout -subject -issuer

for svc in payment order frontend; do
  echo ""
  echo "==> Generating cert for service: $svc ..."

  # Service private key
  openssl genrsa -out $CERTS_DIR/${svc}.key 2048

  # OpenSSL config with SAN extension (required by modern TLS)
  cat > /tmp/${svc}.cnf <<EOF
[req]
req_extensions     = v3_req
distinguished_name = req_distinguished_name
prompt             = no

[req_distinguished_name]
CN = ${svc}

[v3_req]
subjectAltName = DNS:${svc},DNS:localhost
keyUsage       = digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth, clientAuth
EOF

  # Generate CSR
  openssl req -new \
    -key $CERTS_DIR/${svc}.key \
    -out /tmp/${svc}.csr \
    -config /tmp/${svc}.cnf

  # Sign with CA, embedding the SAN extension
  openssl x509 -req -days 365 \
    -in /tmp/${svc}.csr \
    -CA $CERTS_DIR/ca.crt \
    -CAkey $CERTS_DIR/ca.key \
    -CAcreateserial \
    -out $CERTS_DIR/${svc}.crt \
    -extensions v3_req \
    -extfile /tmp/${svc}.cnf

  echo "  Subject: $(openssl x509 -in $CERTS_DIR/${svc}.crt -noout -subject)"
  echo "  SAN:     $(openssl x509 -in $CERTS_DIR/${svc}.crt -noout -ext subjectAltName)"
done

# Make keys world-readable so non-root service users (uid 1001/1002/1003) can read them.
# In production you'd use Secrets management instead of mounted files.
chmod 644 $CERTS_DIR/*.key

echo ""
echo "==> All certificates generated:"
ls -la $CERTS_DIR/*.crt $CERTS_DIR/*.key
echo ""
echo "Pain point: you just manually managed certs for 3 services."
echo "Imagine doing this for 300 services, rotating every 90 days."
echo "THIS is why SPIFFE exists."
