FROM python:3.12-slim

LABEL maintainer="NexusMind Team"
LABEL description="NexusMind - AI Agent Orchestration Platform"

WORKDIR /app

# Copy application
COPY . .

# Install dependencies
RUN pip install --no-cache-dir pyyaml>=6.0

# Create data directories
RUN mkdir -p /root/.nexusmind/data/{sessions,memory,skills,workspace}

# Environment
ENV PYTHONUNBUFFERED=1
ENV NEXUSMIND_HOST=0.0.0.0
ENV NEXUSMIND_PORT=8420

EXPOSE 8420

# Health check
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8420/api/health')" || exit 1

CMD ["python", "server.py", "--host", "0.0.0.0", "--port", "8420"]
