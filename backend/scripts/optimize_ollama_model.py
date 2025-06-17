#!/usr/bin/env python3
import requests
import logging
import time
import os
import sys
import json

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def optimize_model(base_url, model_name):
    """
    Optimize an Ollama model for better performance.
    
    Args:
        base_url: Ollama API base URL
        model_name: Name of the model to optimize
    
    Returns:
        True if successful, False otherwise
    """
    logger.info(f"Optimizing model {model_name} for better performance")
    
    # Create a Modelfile with optimized parameters
    modelfile = f"""
FROM {model_name}
PARAMETER num_ctx 2048
PARAMETER num_gpu 1
PARAMETER num_thread 4
PARAMETER repeat_penalty 1.1
PARAMETER top_k 40
PARAMETER top_p 0.9
"""
    
    try:
        # Create an optimized version of the model
        optimized_name = f"{model_name}-optimized"
        
        response = requests.post(
            f"{base_url}/api/create",
            json={
                "name": optimized_name,
                "modelfile": modelfile
            },
            timeout=300  # 5 minutes timeout
        )
        
        if response.status_code == 200:
            logger.info(f"Successfully created optimized model: {optimized_name}")
            
            # Update environment variable to use the optimized model
            os.environ["OLLAMA_MODEL"] = optimized_name
            
            return True
        else:
            logger.error(f"Failed to create optimized model: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"Error optimizing model: {str(e)}")
        return False

if __name__ == "__main__":
    base_url = os.environ.get("OLLAMA_BASE_URL", "http://ollama:11434")
    model_name = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
    
    # First make sure the model is pulled
    from pull_ollama_model import pull_model
    if not pull_model(base_url, model_name):
        logger.error("Failed to pull the model, cannot optimize")
        sys.exit(1)
    
    # Then optimize it
    if optimize_model(base_url, model_name):
        logger.info("Model optimization completed successfully")
        sys.exit(0)
    else:
        logger.warning("Model optimization failed, continuing with standard model")
        sys.exit(0)  # Non-zero exit would stop the container 