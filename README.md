# AI Questionnaire Assistant

Compeletely AI-Generated (Manus AI) and AI-powered questionnaire answering tool with multi-product knowledge base support. 

**Key Capabilities:**

**Intelligent RAG-Powered Q&A:** Upload your knowledge base (PDFs, Excel, Word docs) and get instant, accurate answers to single questions, grounded in your own documents.


**Automated Questionnaire Processing:** Upload entire security questionnaires and watch the AI intelligently fill them out based on your knowledge base.


**Dynamic Knowledge Base:** Easily manage multiple products, upload bulk documents, and select exactly which knowledge base sets the AI should use for each task.


**Privacy First:** Everything runs locally in Docker containers. Your data stays on your machine.


<img width="1843" height="946" alt="image" src="https://github.com/user-attachments/assets/3f65aeb0-0468-4e3b-b5b4-ea6921128f25" />

<img width="1758" height="932" alt="Preview" src="https://github.com/user-attachments/assets/ae0b2abf-0c48-44b5-8631-2d2a9c51d8aa" />


## 📋 Prerequisites

- AWS EC2 instance with 24 GB VRAM GPU (g5.xlarge works fine)
- Ubuntu 22.04 LTS (Deep Learning OSS Nvidia Driver AMI GPU TensorFlow 2.18 works fine)
- Docker installed
- NVIDIA drivers and nvidia-docker installed (for GPU support)
- At least 32GB RAM, 60GB disk space

## 🚀 Quick Start

### Option 1: HTTP Deployment

```bash
# Clone the repo to your EC2 then run the deployment script
./deploy-aws.sh

# Configure EC2 security
sudo ./configure-ec2-security.sh

# Update Security Group:
# - Allow port 3000 from YOUR_IP/32
# - Allow port 22 from YOUR_IP/32
```

Access at: `http://<your-ec2-public-ip>:3000`

### Option 2: HTTPS Deployment

```bash
# Generate SSL certificates
./generate-ssl-cert.sh

# Deploy with HTTPS
docker compose -f docker-compose-https.yml up -d --build

# Configure EC2 security
sudo ./configure-ec2-security.sh

# Update Security Group:
# - Allow port 443 from 0.0.0.0/0
# - Allow port 80 from 0.0.0.0/0 (for redirect)
# - Allow port 22 from YOUR_IP/32

# Pull llama: 
docker exec questionnaire-ollama ollama pull llama3.1:8b-instruct-fp16

```
Access at: `https://<your-ec2-public-ip>` or `https://<your-domain>`

## 📁 Project Structure

```
questionnaire-ai-production/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── routes/         # API endpoints
│   │   ├── services/       # Business logic
│   │   ├── config.py       # Configuration
│   │   └── main.py         # Application entry
│   ├── Dockerfile          # Secure backend container
│   └── requirements.txt    # Python dependencies
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   └── services/       # API client
│   ├── nginx.conf          # HTTP nginx config
│   ├── nginx-https.conf    # HTTPS nginx config
│   └── Dockerfile          # Secure frontend container
├── ollama/                 # Ollama LLM service
│   └── Dockerfile          # Ollama container
├── docker-compose.yml      # HTTP deployment
├── docker-compose-https.yml # HTTPS deployment
├── deploy-aws.sh           # Deployment script (IMDSv2)
├── generate-ssl-cert.sh    # SSL certificate generator
└── configure-ec2-security.sh # EC2 hardening script
```

### 🔒 Security Features

There is no authenticaion layer implemented for now. Feel free to implement it if you need it!

This application has been hardened with these security measures using additional prompts:

- **IMDSv2** - EC2 metadata access using token-based authentication
- **Network Isolation** - Backend and Ollama are internal-only; only frontend exposed
- **HTTPS Support** - Full TLS 1.2/1.3 encryption with certificate generation
- **Non-root Containers** - All containers run as unprivileged users
- **Input Validation** - Path traversal prevention, filename sanitization
- **Rate Limiting** - 100 requests/minute per IP
- **Security Headers** - HSTS, CSP, X-Frame-Options, etc.
- **Resource Limits** - CPU/memory constraints to prevent exhaustion
- **CORS Configuration** - Configurable allowed origins
- **Read-only Containers** - Where possible, with tmpfs for runtime needs

## 🔧 Configuration

### Environment Variables

Edit `docker-compose.yml` or `docker-compose-https.yml`:

```yaml
backend:
  environment:
    - OLLAMA_BASE_URL=http://ollama:11434
    - OLLAMA_MODEL=llama3.1:8b-instruct-fp16
    - ALLOWED_ORIGINS=*  # Change for production
    - MAX_UPLOAD_SIZE=52428800  # 50MB
```

### Resource Limits

Adjust based on your instance size:

```yaml
ollama:
  deploy:
    resources:
      limits:
        cpus: '4'
        memory: 16G

backend:
  deploy:
    resources:
      limits:
        cpus: '2'
        memory: 4G
```

## 📖 Usage

### 1. Knowledge Base Management

Upload documents to create product-specific knowledge bases:
- Supported formats: PDF, DOCX, TXT, MD
- Multiple documents per product
- Automatic text extraction and vectorization

### 2. Single Question Answering

Ask questions against one or more knowledge bases:
- Select products to search
- Get AI-generated answers with sources
- Optional custom prompts for specific answer formats

### 3. Questionnaire Processing

Bulk process Excel questionnaires:
- Upload XLSX file with questions
- AI answers all questions automatically
- Download completed questionnaire
- Re-prompt individual answers if needed

## 🔐 Security Best Practices

### EC2 Security Group

**Minimum required rules:**
```
Inbound:
- Port 443 (HTTPS): YOUR_IP/32
- Port 80 (HTTP redirect): YOUR_IP/32
- Port 22 (SSH): YOUR_IP/32

Outbound:
- All traffic: 0.0.0.0/0 (for model downloads), after download is completed, outbound traffic can be cut off completely.
```

### IMDSv2 Configuration

The deployment script automatically configures IMDSv2:
```bash
aws ec2 modify-instance-metadata-options \
    --instance-id $INSTANCE_ID \
    --http-tokens required \
    --http-put-response-hop-limit 1
```

### SSL Certificates

**For production, use Let's Encrypt:**
```bash
# Install certbot
sudo apt-get install certbot

# Get certificate
sudo certbot certonly --standalone -d your-domain.com

# Copy certificates
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem ./ssl/cert.pem
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem ./ssl/key.pem
```

## 🛠️ Maintenance

### View Logs

```bash
# All services
docker compose logs -f

# Specific service
docker logs -f questionnaire-backend
docker logs -f questionnaire-ollama
docker logs -f questionnaire-frontend
```

### Restart Services

```bash
# All services
docker compose restart

# Specific service
docker compose restart backend
```

### Update Application

```bash
# Pull latest changes
git pull

# Rebuild and restart
docker compose down
docker compose up -d --build
```

### Backup Data

```bash
# Backup volumes
docker run --rm -v questionnaire-ai-production_backend_data:/data \
  -v $(pwd):/backup ubuntu tar czf /backup/backend-data-backup.tar.gz /data

docker run --rm -v questionnaire-ai-production_ollama_data:/data \
  -v $(pwd):/backup ubuntu tar czf /backup/ollama-data-backup.tar.gz /data
```

## 🐛 Troubleshooting

### Backend can't connect to Ollama

```bash
# Check network connectivity
docker exec questionnaire-backend curl http://ollama:11434/api/tags

# Check Ollama logs
docker logs questionnaire-ollama
```

### Frontend shows "Network Error"

- Check nginx proxy configuration
- Verify CSP headers allow backend connection
- Check browser console for specific errors


### Expected Response Times

- Single question: 5-30 seconds
- Questionnaire (50 questions): 5-15 minutes
- Document upload: 1-5 seconds per MB

## 🎯 Architecture

```
Internet
    ↓
[Frontend:443] ← HTTPS with TLS 1.2/1.3
    ↓ (nginx proxy /api/)
[Backend:8000] ← Internal only
    ↓ (backend-network)
[Ollama:11434] ← Internal only
    ↓
[GPU] ← NVIDIA A10G
```

### Changing LLM Model

Currently, llama3.1:8b-instruct-fp16 is being used. If you want to use different models, you have to change .env.example files and files where this model is hardcoded.
```
deploy-aws.sh

docker-compose.yml

docker-compose-https.yml

backend/app/config.py
```


## 🤝 Support

For issues or questions:
1. Check logs: `docker compose logs -f`
2. Review troubleshooting section
3. Check security group and firewall rules
4. Verify GPU is available: `nvidia-smi`
