#!/usr/bin/env python3
"""
Force refresh model status by directly updating the running Flask app instance
"""
import gc
import requests
import os
import sys
import threading
import time

def check_ollama():
    """Check if Ollama has the required model"""
    try:
        response = requests.get('http://ollama:11434/api/tags', timeout=5)
        models = response.json().get('models', [])
        model_name = 'llama3.2:1b'
        found = any(model_name in model.get('name', '') for model in models)
        print(f"Ollama check: Model {model_name} found = {found}")
        return found
    except Exception as e:
        print(f"Ollama check failed: {e}")
        return False

def find_and_update_gateway():
    """Find the running UlogApiGateway instance and update its model_ready status"""
    # Look through all objects to find the Flask app
    for obj in gc.get_objects():
        # Look for Flask app with our specific attributes
        if hasattr(obj, 'model_ready') and hasattr(obj, '_check_model_ready'):
            print(f"Found UlogApiGateway instance: {type(obj).__name__}")
            print(f"Current model_ready: {obj.model_ready}")
            
            # Force a fresh model check
            new_status = check_ollama()
            obj.model_ready = new_status
            print(f"Updated model_ready: {obj.model_ready}")
            return True
    
    print("No UlogApiGateway instance found in memory")
    return False

if __name__ == '__main__':
    print("=== Force Model Status Refresh ===")
    success = find_and_update_gateway()
    if success:
        print("✅ Model status refresh completed")
    else:
        print("❌ Failed to find running instance")