FROM python:3.9-slim

# Install system dependencies including tini for signal handling
RUN apt-get update && apt-get install -y \
    curl \
    git \
    tini \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download the sentence-transformers model to avoid runtime downloads
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Copy application code
COPY . .

# Create logs directory
RUN mkdir -p logs

# Expose port 8080
EXPOSE 8080

# Use tini as entrypoint for proper signal handling
ENTRYPOINT ["/usr/bin/tini", "--"]

# Health check endpoint (to be implemented in the server)
HEALTHCHECK --interval=15s --timeout=10s --start-period=45s --retries=5 \
    CMD curl -f http://localhost:8080/health || exit 1

# Run the MCP server
CMD ["python", "px4_mcp_server.py"]