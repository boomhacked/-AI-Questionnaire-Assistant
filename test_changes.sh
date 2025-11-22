#!/bin/bash

echo "=========================================="
echo "Testing Security and Configuration Changes"
echo "=========================================="
echo ""

cd /home/ubuntu/questionnaire-ai-production

# Test 1: Check Dockerfile security
echo "Test 1: Checking Dockerfile security..."
echo "  - Backend Dockerfile:"
if grep -q "USER appuser" backend/Dockerfile; then
    echo "    ✓ Non-root user configured"
else
    echo "    ✗ Missing non-root user"
fi

echo "  - Frontend Dockerfile:"
if grep -q "USER appuser" frontend/Dockerfile; then
    echo "    ✓ Non-root user configured"
else
    echo "    ✗ Missing non-root user"
fi
echo ""

# Test 2: Check docker-compose security
echo "Test 2: Checking docker-compose.yml security..."
if grep -q "expose:" docker-compose.yml && ! grep -q '"8000:8000"' docker-compose.yml; then
    echo "  ✓ Backend port not exposed to host"
else
    echo "  ✗ Backend port exposed to host"
fi

if grep -q "expose:" docker-compose.yml && ! grep -q '"11434:11434"' docker-compose.yml; then
    echo "  ✓ Ollama port not exposed to host"
else
    echo "  ✗ Ollama port exposed to host"
fi

if grep -q "no-new-privileges:true" docker-compose.yml; then
    echo "  ✓ no-new-privileges security option set"
else
    echo "  ✗ Missing no-new-privileges"
fi

if grep -q "backend-network:" docker-compose.yml; then
    echo "  ✓ Network segmentation configured"
else
    echo "  ✗ Missing network segmentation"
fi
echo ""

# Test 3: Check IMDSv2 implementation
echo "Test 3: Checking IMDSv2 implementation..."
if grep -q "X-aws-ec2-metadata-token" deploy-aws.sh; then
    echo "  ✓ IMDSv2 token-based authentication implemented"
else
    echo "  ✗ Still using IMDSv1"
fi
echo ""

# Test 4: Check CORS configuration
echo "Test 4: Checking CORS configuration..."
if grep -q 'ALLOWED_ORIGINS' backend/app/config.py; then
    echo "  ✓ CORS configuration is configurable"
else
    echo "  ✗ CORS still using wildcard"
fi
echo ""

# Test 5: Check input validation
echo "Test 5: Checking input validation..."
if grep -q "sanitize_filename" backend/app/routes/document_review.py; then
    echo "  ✓ Filename sanitization implemented"
else
    echo "  ✗ Missing filename sanitization"
fi

if grep -q "uuid" backend/app/routes/document_review.py; then
    echo "  ✓ UUID-based file naming implemented"
else
    echo "  ✗ Missing UUID-based naming"
fi
echo ""

# Test 6: Check HTTPS configuration
echo "Test 6: Checking HTTPS configuration..."
if [ -f "frontend/nginx-https.conf" ]; then
    echo "  ✓ HTTPS nginx configuration exists"
else
    echo "  ✗ Missing HTTPS configuration"
fi

if [ -f "docker-compose-https.yml" ]; then
    echo "  ✓ HTTPS docker-compose exists"
else
    echo "  ✗ Missing HTTPS docker-compose"
fi

if [ -f "generate-ssl-cert.sh" ]; then
    echo "  ✓ SSL certificate generation script exists"
else
    echo "  ✗ Missing SSL cert script"
fi
echo ""

# Test 7: Check security headers
echo "Test 7: Checking security headers..."
if grep -q "Strict-Transport-Security" frontend/nginx-https.conf; then
    echo "  ✓ HSTS header configured"
else
    echo "  ✗ Missing HSTS header"
fi

if grep -q "Content-Security-Policy" frontend/nginx-https.conf; then
    echo "  ✓ CSP header configured"
else
    echo "  ✗ Missing CSP header"
fi
echo ""

# Test 8: Check document redliner improvements
echo "Test 8: Checking document redliner improvements..."
if grep -q "enable_track_changes" backend/app/services/document_redliner.py; then
    echo "  ✓ Track Changes functionality implemented"
else
    echo "  ✗ Missing Track Changes"
fi

if grep -q "create_comment" backend/app/services/document_redliner.py; then
    echo "  ✓ Comment functionality implemented"
else
    echo "  ✗ Missing comment functionality"
fi

if grep -q "add_tracked_deletion" backend/app/services/document_redliner.py; then
    echo "  ✓ Tracked deletion implemented"
else
    echo "  ✗ Missing tracked deletion"
fi

if grep -q "add_tracked_insertion" backend/app/services/document_redliner.py; then
    echo "  ✓ Tracked insertion implemented"
else
    echo "  ✗ Missing tracked insertion"
fi
echo ""

# Test 9: Check rate limiting
echo "Test 9: Checking rate limiting..."
if grep -q "slowapi" backend/requirements.txt; then
    echo "  ✓ Rate limiting library added"
else
    echo "  ✗ Missing rate limiting"
fi

if grep -q "Limiter" backend/app/main.py; then
    echo "  ✓ Rate limiting configured in main.py"
else
    echo "  ✗ Rate limiting not configured"
fi
echo ""

# Test 10: Check resource limits
echo "Test 10: Checking resource limits..."
if grep -q "limits:" docker-compose.yml; then
    echo "  ✓ Resource limits configured"
else
    echo "  ✗ Missing resource limits"
fi
echo ""

echo "=========================================="
echo "Test Summary Complete"
echo "=========================================="
echo ""
echo "Next Steps:"
echo "1. Review any failed tests above"
echo "2. Build and test Docker containers"
echo "3. Deploy to EC2 and verify security"
echo ""
