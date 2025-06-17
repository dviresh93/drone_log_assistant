import os

# LLM Provider Configuration
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "openai")  # "openai" or "ollama"

# OpenAI Configuration
DEFAULT_OPENAI_MODEL = "gpt-3.5-turbo"

# Ollama Configuration
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://ollama:11434")
DEFAULT_OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:1b")

# Common Configuration
DEFAULT_MAX_TOKENS = 4000
DEFAULT_TEMPERATURE = 0.1
MAX_RETRIES = 3
INITIAL_RETRY_DELAY = 2