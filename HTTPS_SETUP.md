# HTTPS Setup Guide

This guide explains how to enable HTTPS for the AI Questionnaire Assistant.

## Overview

HTTPS encrypts all traffic between the client and server, protecting against man-in-the-middle attacks and ensuring data confidentiality. This is **critical** for production deployments.

## Option 1: Self-Signed Certificate (Development/Testing)

Self-signed certificates are suitable for development and testing but will show browser warnings.

### Steps:

1. **Generate self-signed certificate:**
   ```bash
   cd /path/to/questionnaire-ai-production
   ./generate-ssl-cert.sh
   ```
   
   This creates:
   - `ssl/cert.pem` - Certificate file
   - `ssl/key.pem` - Private key file

2. **Deploy with HTTPS:**
   ```bash
   docker compose -f docker-compose-https.yml up -d --build
   ```

3. **Access the application:**
   - HTTPS: `https://<public-ip>` (port 443)
   - HTTP: `http://<public-ip>` (port 80, redirects to HTTPS)

4. **Accept browser warning:**
   - Click "Advanced" or "Details"
   - Click "Proceed to site" or "Accept Risk"

### Security Group Configuration:

Update your EC2 security group to allow:
- Port 443 (HTTPS) from 0.0.0.0/0
- Port 80 (HTTP) from 0.0.0.0/0 (for redirect)
- Port 22 (SSH) from your IP only

## Option 2: Let's Encrypt Certificate (Production - Recommended)

Let's Encrypt provides free, trusted SSL certificates that don't show browser warnings.

### Prerequisites:

- A registered domain name (e.g., `example.com`)
- Domain DNS pointing to your EC2 instance public IP
- Ports 80 and 443 open in security group

### Steps:

1. **Install Certbot:**
   ```bash
   sudo apt-get update
   sudo apt-get install -y certbot
   ```

2. **Stop any running containers:**
   ```bash
   cd /path/to/questionnaire-ai-production
   docker compose down
   ```

3. **Obtain certificate:**
   ```bash
   sudo certbot certonly --standalone -d your-domain.com
   ```
   
   Follow the prompts to enter your email and agree to terms.

4. **Copy certificates to project:**
   ```bash
   sudo mkdir -p ./ssl
   sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem ./ssl/cert.pem
   sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem ./ssl/key.pem
   sudo chown $USER:$USER ./ssl/*.pem
   chmod 600 ./ssl/key.pem
   chmod 644 ./ssl/cert.pem
   ```

5. **Update nginx configuration:**
   
   Edit `frontend/nginx-https.conf` and replace `server_name _;` with:
   ```nginx
   server_name your-domain.com;
   ```

6. **Deploy with HTTPS:**
   ```bash
   docker compose -f docker-compose-https.yml up -d --build
   ```

7. **Set up automatic renewal:**
   ```bash
   # Test renewal
   sudo certbot renew --dry-run
   
   # Add cron job for automatic renewal
   echo "0 0,12 * * * root certbot renew --quiet && cp /etc/letsencrypt/live/your-domain.com/fullchain.pem /path/to/questionnaire-ai-production/ssl/cert.pem && cp /etc/letsencrypt/live/your-domain.com/privkey.pem /path/to/questionnaire-ai-production/ssl/key.pem && docker compose -f /path/to/questionnaire-ai-production/docker-compose-https.yml restart frontend" | sudo tee -a /etc/crontab
   ```

## Option 3: AWS Certificate Manager (ACM) with Load Balancer

For enterprise deployments, use AWS Application Load Balancer with ACM.

### Architecture:

```
Internet → ALB (HTTPS:443) → Target Group (HTTP:3000) → EC2 Instance
```

### Steps:

1. **Request certificate in ACM:**
   - Go to AWS Certificate Manager
   - Request a public certificate
   - Add your domain name
   - Validate via DNS or email

2. **Create Application Load Balancer:**
   - Create ALB in same VPC as EC2
   - Add HTTPS listener (port 443) with ACM certificate
   - Add HTTP listener (port 80) with redirect to HTTPS

3. **Create Target Group:**
   - Target type: Instance
   - Protocol: HTTP
   - Port: 3000
   - Health check path: `/`

4. **Register EC2 instance:**
   - Add your EC2 instance to target group

5. **Update security groups:**
   - ALB security group: Allow 80, 443 from 0.0.0.0/0
   - EC2 security group: Allow 3000 from ALB security group only

6. **Update frontend environment:**
   ```bash
   # Use ALB DNS name or domain
   cat > frontend/.env << EOF
   REACT_APP_API_URL=https://your-alb-domain.com
   EOF
   ```

7. **Deploy (use standard docker-compose.yml):**
   ```bash
   docker compose up -d --build
   ```

## Verification

### Test HTTPS:
```bash
# Check certificate
openssl s_client -connect your-domain.com:443 -servername your-domain.com

# Test HTTPS endpoint
curl -I https://your-domain.com

# Test HTTP redirect
curl -I http://your-domain.com
```

### Test Security Headers:
```bash
curl -I https://your-domain.com | grep -E "Strict-Transport-Security|X-Frame-Options|X-Content-Type-Options"
```

### Expected Headers:
- `Strict-Transport-Security: max-age=31536000; includeSubDomains; preload`
- `X-Frame-Options: SAMEORIGIN`
- `X-Content-Type-Options: nosniff`
- `X-XSS-Protection: 1; mode=block`

## Troubleshooting

### Certificate not found:
```bash
# Check if certificate files exist
ls -la ./ssl/

# Check file permissions
ls -l ./ssl/*.pem
```

### Browser shows "Not Secure":
- Self-signed certificates will always show warnings
- For production, use Let's Encrypt or ACM
- Ensure certificate matches domain name

### HTTPS not working:
```bash
# Check if port 443 is exposed
docker ps | grep frontend

# Check nginx logs
docker logs questionnaire-frontend

# Test from inside container
docker exec questionnaire-frontend curl -k https://localhost:8443
```

### Certificate expired:
```bash
# Check certificate expiration
openssl x509 -in ./ssl/cert.pem -noout -dates

# Renew Let's Encrypt certificate
sudo certbot renew
```

## Security Best Practices

1. **Always use HTTPS in production**
2. **Enable HSTS** (Strict-Transport-Security header)
3. **Use strong cipher suites** (TLSv1.2+ only)
4. **Keep certificates up to date** (automate renewal)
5. **Protect private keys** (chmod 600, never commit to git)
6. **Use proper domain names** (not IP addresses)
7. **Enable OCSP stapling** (already configured)
8. **Test with SSL Labs** (https://www.ssllabs.com/ssltest/)

## Additional Resources

- [Let's Encrypt Documentation](https://letsencrypt.org/docs/)
- [Mozilla SSL Configuration Generator](https://ssl-config.mozilla.org/)
- [AWS Certificate Manager](https://aws.amazon.com/certificate-manager/)
- [OWASP Transport Layer Protection](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Protection_Cheat_Sheet.html)
