#!/bin/bash

###############################################################################
# AWS EC2 Deployment Script for AI Questionnaire Assistant
# Optimized for Llama 3.3 70B Instruct (requires 24GB+ GPU)
# Ubuntu 22.04 Compatible
# SECURITY: Uses IMDSv2 for enhanced security
###############################################################################

set -e  # Exit on error

echo "=========================================="
echo "AI Questionnaire Assistant - AWS Deployment"
echo "=========================================="
echo ""

# Get EC2 instance public IP using IMDSv2
echo "Detecting EC2 instance public IP (using IMDSv2)..."
# Get IMDSv2 token (valid for 21600 seconds = 6 hours)
TOKEN=$(curl -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" -s)
if [ -z "$TOKEN" ]; then
    echo "WARNING: Failed to get IMDSv2 token. Attempting IMDSv1 fallback..."
    PUBLIC_IP=$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4 || echo "")
else
    # Use token to get metadata
    PUBLIC_IP=$(curl -H "X-aws-ec2-metadata-token: $TOKEN" -s http://169.254.169.254/latest/meta-data/public-ipv4)
fi

if [ -z "$PUBLIC_IP" ]; then
    echo "ERROR: Failed to retrieve public IP from EC2 metadata service"
    echo "This script must be run on an EC2 instance"
    exit 1
fi

echo "Public IP: $PUBLIC_IP"
echo ""

# Update frontend environment with EC2 IP
echo "Configuring frontend to use EC2 IP..."
cat > frontend/.env << EOF
REACT_APP_API_URL=http://${PUBLIC_IP}:8000
EOF
echo "Frontend configured to use: http://${PUBLIC_IP}:8000"
echo ""

# Check if Docker is running
echo "Checking Docker..."
if ! docker info > /dev/null 2>&1; then
    echo "ERROR: Docker is not running!"
    echo "Please start Docker and try again."
    exit 1
fi
echo "Docker is running ✓"
echo ""

# Check Docker Compose version
echo "Checking Docker Compose..."
if docker compose version > /dev/null 2>&1; then
    DOCKER_COMPOSE="docker compose"
    echo "Using: docker compose (v2) ✓"
elif docker-compose --version > /dev/null 2>&1; then
    DOCKER_COMPOSE="docker-compose"
    echo "Using: docker-compose (v1) ✓"
else
    echo "ERROR: Docker Compose not found!"
    exit 1
fi
echo ""

# Check if NVIDIA GPU is available
echo "Checking NVIDIA GPU..."
if nvidia-smi > /dev/null 2>&1; then
    echo "NVIDIA GPU detected ✓"
    GPU_INFO=$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader)
    echo "$GPU_INFO"
    
    # Check GPU memory
    GPU_MEM=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1)
    if [ "$GPU_MEM" -lt 20000 ]; then
        echo ""
        echo "WARNING: GPU has less than 24GB VRAM!"
        echo "Llama 3.3 70B requires 24GB+ VRAM."
        echo "Consider using a smaller model:"
        echo "  - llama3.1:8b-instruct-q8_0 (for 16GB VRAM)"
        echo "  - llama3:8b (for 8GB VRAM)"
        echo ""
        read -p "Continue anyway? (y/n) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
else
    echo "WARNING: NVIDIA GPU not detected!"
    echo "The application will run on CPU (very slow for 70B model)"
    echo "Strongly recommend using a smaller model for CPU."
fi
echo ""

# Stop any existing containers
echo "Stopping existing containers..."
$DOCKER_COMPOSE down > /dev/null 2>&1 || true
echo ""

# Clean up old images (optional but recommended)
echo "Cleaning up old Docker images..."
docker system prune -f > /dev/null 2>&1 || true
echo ""

# Build and start containers
echo "Building and starting Docker containers..."
echo "This may take 5-10 minutes on first run..."
$DOCKER_COMPOSE up -d --build

if [ $? -ne 0 ]; then
    echo ""
    echo "ERROR: Failed to start containers!"
    echo "Checking logs..."
    $DOCKER_COMPOSE logs
    exit 1
fi
echo ""

# Wait for services to be ready
echo "Waiting for services to initialize..."
sleep 45

# Check if Ollama is running
echo "Checking Ollama service..."
if docker ps | grep -q questionnaire-ollama; then
    echo "Ollama container is running ✓"
else
    echo "ERROR: Ollama container is not running!"
    echo "Checking logs..."
    docker logs questionnaire-ollama
    exit 1
fi
echo ""

# Wait for Ollama to be healthy
echo "Waiting for Ollama to become healthy..."
for i in {1..30}; do
    if docker inspect questionnaire-ollama | grep -q '"Status": "healthy"'; then
        echo "Ollama is healthy ✓"
        break
    fi
    echo "Attempt $i/30: Waiting..."
    sleep 5
done
echo ""

# Pull Llama llama3.1:8b-instruct-fp16 model
echo "Downloading Llama model (this may take several minutes)..."
docker exec questionnaire-ollama ollama pull llama3.1:8b-instruct-fp16

if [ $? -ne 0 ]; then
    echo ""
    echo "WARNING: Model download failed!"
    echo "You can try again later with:"
    echo "  docker exec questionnaire-ollama ollama pull llama3.1:8b-instruct-fp16"
    echo ""
    echo "Or use a smaller model:"
    echo "  docker exec questionnaire-ollama ollama pull llama3.1:8b-instruct-fp16"
    echo "  (then update OLLAMA_MODEL in docker-compose.yml)"
else
    echo ""
    echo "Model downloaded successfully ✓"
fi
echo ""

# Verify model is available
echo "Verifying model..."
docker exec questionnaire-ollama ollama list
echo ""

# Check container status
echo "Container status:"
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
echo ""

# Check health status
echo "Health status:"
docker inspect --format='{{.Name}}: {{.State.Health.Status}}' questionnaire-ollama questionnaire-backend questionnaire-frontend 2>/dev/null || echo "Health checks in progress..."
echo ""

# Final information
echo "=========================================="
echo "Deployment Complete! 🚀"
echo "=========================================="
echo ""
echo "Access URLs:"
echo "  Frontend:    http://${PUBLIC_IP}:3000"
echo "  Backend API: http://${PUBLIC_IP}:8000 (INTERNAL USE ONLY)"
echo "  Ollama API:  http://${PUBLIC_IP}:11434 (INTERNAL USE ONLY)"
echo ""
echo "SECURITY WARNING:"
echo "  Backend and Ollama ports are currently exposed!"
echo "  Configure your Security Group to:"
echo "  - ALLOW port 3000 from 0.0.0.0/0 (Frontend)"
echo "  - ALLOW port 22 from your IP only (SSH)"
echo "  - DENY ports 8000 and 11434 from internet"
echo ""
echo "Test Backend (from EC2 instance only):"
echo "  curl http://localhost:8000/health"
echo ""
echo "Test Ollama (from EC2 instance only):"
echo "  curl http://localhost:11434/api/tags"
echo ""
echo "Useful Commands:"
echo "  View logs:        $DOCKER_COMPOSE logs -f"
echo "  Stop app:         $DOCKER_COMPOSE down"
echo "  Restart app:      $DOCKER_COMPOSE restart"
echo "  Check status:     docker ps"
echo "  Check GPU usage:  nvidia-smi"
echo ""
echo "Model Information:"
echo "  Current model: llama3.1:8b-instruct-fp16"
echo "  To use different model, edit docker-compose.yml and change OLLAMA_MODEL"
echo ""
echo "=========================================="
