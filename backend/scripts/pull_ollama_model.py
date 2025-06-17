import requests
import time
import logging
import os
import sys
import json
import signal
import psutil

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Set a timeout for the entire script
SCRIPT_TIMEOUT = 600  # 10 minutes

def timeout_handler(signum, frame):
    """Handle timeout signal"""
    logger.error(f"Script execution timed out after {SCRIPT_TIMEOUT} seconds")
    sys.exit(1)

# Register the timeout handler
signal.signal(signal.SIGALRM, timeout_handler)
signal.alarm(SCRIPT_TIMEOUT)

def check_model_exists(base_url, model_name, max_retries=10, retry_delay=5):
    """
    Check if a model already exists in Ollama.
    
    Args:
        base_url: Ollama API base URL
        model_name: Name of the model to check
        max_retries: Maximum number of connection retries
        retry_delay: Delay between retries in seconds
    
    Returns:
        True if model exists, False otherwise
    """
    # First check if Ollama service is available
    for attempt in range(max_retries):
        try:
            response = requests.get(f"{base_url}/api/version", timeout=5)
            if response.status_code == 200:
                logger.info("Ollama service is available")
                break
        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                logger.warning(f"Ollama service not available yet ({str(e)}). Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
            else:
                logger.error("Failed to connect to Ollama service after maximum retries")
                return False
    
    # Check if model exists
    try:
        response = requests.get(f"{base_url}/api/tags", timeout=10)
        if response.status_code == 200:
            models = response.json().get("models", [])
            model_names = [model.get("name") for model in models]
            
            if model_name in model_names:
                logger.info(f"Model {model_name} already exists in Ollama")
                return True
            else:
                logger.info(f"Model {model_name} not found in Ollama, needs to be pulled")
                return False
        else:
            logger.error(f"Failed to list models: {response.status_code} - {response.text}")
            return False
    except requests.exceptions.RequestException as e:
        logger.error(f"Error checking if model exists: {str(e)}")
        return False

def pull_model(base_url, model_name, max_retries=10, retry_delay=5):
    """
    Pull a model from Ollama if it doesn't already exist.
    
    Args:
        base_url: Ollama API base URL
        model_name: Name of the model to pull
        max_retries: Maximum number of connection retries
        retry_delay: Delay between retries in seconds
    
    Returns:
        True if successful or model already exists, False otherwise
    """
    # Check if model already exists
    if check_model_exists(base_url, model_name, max_retries, retry_delay):
        logger.info(f"Model {model_name} already exists, skipping pull")
        return True
    
    # If model doesn't exist, pull it
    logger.info(f"Pulling model {model_name}...")
    start_time = time.time()
    
    try:
        # Use a longer timeout for the pull request
        process = psutil.Process(os.getpid())
        memory_before = process.memory_info().rss / 1024 / 1024
        logger.info(f"Memory before API call: {memory_before:.2f} MB")
        
        response = requests.post(
            f"{base_url}/api/pull",
            json={"name": model_name},
            timeout=540  # 9 minutes (leaving some buffer for the script timeout)
        )
        
        elapsed_time = time.time() - start_time
        logger.info(f"Model pull request completed in {elapsed_time:.2f} seconds")
        
        memory_after = process.memory_info().rss / 1024 / 1024
        logger.info(f"Memory after API call: {memory_after:.2f} MB")
        
        if response.status_code == 200:
            logger.info(f"Successfully pulled model {model_name}")
            return True
        else:
            logger.error(f"Failed to pull model: {response.status_code} - {response.text}")
            return False
            
    except requests.exceptions.Timeout:
        logger.error(f"Timeout while pulling model after {time.time() - start_time:.2f} seconds")
        return False
    except requests.exceptions.RequestException as e:
        logger.error(f"Error pulling model: {str(e)}")
        return False

if __name__ == "__main__":
    base_url = os.environ.get("OLLAMA_BASE_URL", "http://ollama:11434")
    model_name = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
    
    try:
        success = pull_model(base_url, model_name)
        if not success:
            logger.warning("Model pull failed, but continuing startup anyway")
        
        # Cancel the alarm since we're done
        signal.alarm(0)
        sys.exit(0)  # Exit with success to allow container to start
    except Exception as e:
        logger.error(f"Unexpected error in model pull script: {str(e)}", exc_info=True)
        sys.exit(1) 