#!/bin/bash

###############################################################################
# SSL Certificate Generation Script
# Generates self-signed certificates for HTTPS (development/testing)
# For production, use Let's Encrypt or proper CA-signed certificates
###############################################################################

set -e

echo "=========================================="
echo "SSL Certificate Generation"
echo "=========================================="
echo ""

# Create SSL directory
SSL_DIR="./ssl"
mkdir -p "$SSL_DIR"

# Get EC2 public IP for certificate
echo "Getting EC2 instance public IP..."
TOKEN=$(curl -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" -s 2>/dev/null || echo "")
if [ -n "$TOKEN" ]; then
    PUBLIC_IP=$(curl -H "X-aws-ec2-metadata-token: $TOKEN" -s http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || echo "")
else
    PUBLIC_IP=$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || echo "localhost")
fi

echo "Public IP: $PUBLIC_IP"
echo ""

# Prompt for certificate details
read -p "Enter domain name (or press Enter to use IP: $PUBLIC_IP): " DOMAIN
if [ -z "$DOMAIN" ]; then
    DOMAIN="$PUBLIC_IP"
fi

echo ""
echo "Generating self-signed certificate for: $DOMAIN"
echo ""

# Generate private key
openssl genrsa -out "$SSL_DIR/key.pem" 2048

# Generate certificate signing request
openssl req -new -key "$SSL_DIR/key.pem" -out "$SSL_DIR/cert.csr" \
    -subj "/C=US/ST=State/L=City/O=Organization/OU=IT/CN=$DOMAIN"

# Generate self-signed certificate (valid for 365 days)
openssl x509 -req -days 365 -in "$SSL_DIR/cert.csr" \
    -signkey "$SSL_DIR/key.pem" -out "$SSL_DIR/cert.pem" \
    -extfile <(printf "subjectAltName=DNS:$DOMAIN,IP:$PUBLIC_IP")

# Set proper permissions
chmod 600 "$SSL_DIR/key.pem"
chmod 644 "$SSL_DIR/cert.pem"

# Clean up CSR
rm "$SSL_DIR/cert.csr"

echo ""
echo "=========================================="
echo "Certificate Generated Successfully!"
echo "=========================================="
echo ""
echo "Certificate files:"
echo "  Private key: $SSL_DIR/key.pem"
echo "  Certificate: $SSL_DIR/cert.pem"
echo ""
echo "Certificate details:"
openssl x509 -in "$SSL_DIR/cert.pem" -noout -subject -dates
echo ""
echo "NOTE: This is a self-signed certificate."
echo "Browsers will show a security warning."
echo ""
echo "For production, use Let's Encrypt:"
echo "  1. Install certbot: sudo apt-get install certbot"
echo "  2. Get certificate: sudo certbot certonly --standalone -d $DOMAIN"
echo "  3. Copy certificates to ./ssl/ directory"
echo ""
echo "To enable HTTPS:"
echo "  1. Update docker-compose.yml to use nginx-https.conf"
echo "  2. Mount SSL certificates as volumes"
echo "  3. Expose port 443 instead of 80"
echo ""
echo "=========================================="
