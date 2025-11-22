FROM ollama/ollama:latest

# Install curl and wget for health checks
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    wget \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Expose port
EXPOSE 11434

# Health check using curl
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=5 \
    CMD curl -f http://localhost:11434/api/tags || exit 1

