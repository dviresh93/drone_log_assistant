# Use an official Python runtime as a parent image
FROM python:3.11-slim

# Install tini for proper signal handling and curl for health checks
RUN apt-get update && apt-get install -y \
    curl \
    tini \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy only requirements first
COPY requirements.txt .
RUN pip3 install -r requirements.txt
# Then copy the rest of the code
COPY . .

# Make port 5000 available to the world outside this container
EXPOSE 5000

# Define environment variable
ENV FLASK_APP=ulog_api_gateway.py
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV LLM_PROVIDER=ollama
ENV OLLAMA_BASE_URL=http://ollama:11434
ENV OLLAMA_MODEL=llama3.2:3b

# Use tini as entrypoint for proper signal handling
ENTRYPOINT ["/usr/bin/tini", "--"]

# Run app.py when the container launches
CMD ["python", "ulog_api_gateway.py"]