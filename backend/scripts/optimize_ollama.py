#!/usr/bin/env python3
import requests
import json
import os
import yaml
import logging
import time
import sys
import signal

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Set a timeout for the entire optimization process
TIMEOUT = int(os.environ.get("OLLAMA_OPTIMIZATION_TIMEOUT", "120"))  # Default 2 minutes

def timeout_handler(signum, frame):
    """Handle timeout signal"""
    logger.warning(f"Optimization timed out after {TIMEOUT} seconds")
    sys.exit(1)

def optimize_ollama():
    """Apply optimizations to Ollama for better performance"""
    base_url = os.environ.get("OLLAMA_BASE_URL", "http://ollama:11434")
    model_name = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
    
    # Load configuration
    config_path = os.path.join(os.path.dirname(__file__), "..", "ollama.yaml")
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
            logger.info(f"Loaded configuration from {config_path}")
    except Exception as e:
        logger.error(f"Failed to load configuration: {str(e)}")
        return False
    
    # Check if Ollama is running
    try:
        response = requests.get(f"{base_url}/api/version", timeout=5)
        if response.status_code != 200:
            logger.error(f"Ollama is not running properly: {response.status_code}")
            return False
        logger.info(f"Ollama is running: {response.json()}")
    except Exception as e:
        logger.error(f"Failed to connect to Ollama: {str(e)}")
        return False
    
    # Create a custom model with optimized parameters
    optimized_model = f"{model_name}-optimized"
    
    # Build Modelfile content with proper escaping for template
    modelfile = f"""
FROM {model_name}
PARAMETER temperature {config['parameters']['temperature']}
PARAMETER top_k {config['parameters']['top_k']}
PARAMETER top_p {config['parameters']['top_p']}
PARAMETER repeat_penalty {config['parameters']['repeat_penalty']}
PARAMETER num_ctx {config['parameters']['context_window']}
PARAMETER num_thread {config['parameters']['num_thread']}
PARAMETER num_gpu {config['parameters']['num_gpu_layers']}
PARAMETER seed {config['parameters']['seed']}
PARAMETER batch_size {config['parameters']['batch_size']}
"""
    
    # Check if model already exists
    try:
        response = requests.get(f"{base_url}/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get("models", [])
            if any(model.get("name") == optimized_model for model in models):
                logger.info(f"Optimized model {optimized_model} already exists, using it")
                os.environ["OLLAMA_MODEL"] = optimized_model
                return True
    except Exception as e:
        logger.error(f"Error checking existing models: {str(e)}")
        # Continue with creation attempt
    
    # Create the optimized model
    try:
        logger.info(f"Creating optimized model: {optimized_model}")
        
        # Create optimized model without pulling first to save time
        response = requests.post(
            f"{base_url}/api/create",
            json={"name": optimized_model, "modelfile": modelfile},
            timeout=TIMEOUT - 10  # Allow time for other operations
        )
        
        if response.status_code == 200:
            logger.info(f"Successfully created optimized model: {optimized_model}")
            
            # Update environment variable to use the optimized model
            os.environ["OLLAMA_MODEL"] = optimized_model
            logger.info(f"Updated OLLAMA_MODEL environment variable to {optimized_model}")
            
            return True
        else:
            logger.error(f"Failed to create optimized model: {response.status_code} - {response.text}")
            return False
    except requests.exceptions.Timeout:
        logger.error(f"Timeout while creating optimized model (exceeded {TIMEOUT-10}s)")
        return False
    except Exception as e:
        logger.error(f"Error creating optimized model: {str(e)}")
        return False

if __name__ == "__main__":
    # Set timeout alarm
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(TIMEOUT)
    
    try:
        # Add a delay to ensure Ollama is fully started
        logger.info("Waiting for Ollama service to be fully available...")
        for i in range(3):  # Reduced number of attempts
            try:
                response = requests.get(os.environ.get("OLLAMA_BASE_URL", "http://ollama:11434") + "/api/version", timeout=2)
                if response.status_code == 200:
                    logger.info("Ollama is ready")
                    break
            except:
                logger.info(f"Ollama not ready yet, waiting... ({i+1}/3)")
                time.sleep(2)  # Reduced wait time
        
        result = optimize_ollama()
        
        # Cancel the alarm
        signal.alarm(0)
        
        if result:
            logger.info("Ollama optimization completed successfully")
            sys.exit(0)
        else:
            logger.warning("Ollama optimization failed, continuing with standard model")
            sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error in optimization script: {str(e)}")
        sys.exit(1)
    finally:
        # Ensure alarm is cancelled
        signal.alarm(0) 