import logging
import os
import json
from datetime import datetime
import threading

# Create a custom logger for LLM interactions
llm_logger = logging.getLogger("llm_interactions")
llm_logger.setLevel(logging.DEBUG)

# Create logs directory if it doesn't exist
os.makedirs("logs/llm", exist_ok=True)

# Create a file handler that logs to a dedicated LLM log file
log_file = f"logs/llm/llm_interactions.log"
file_handler = logging.FileHandler(log_file)
file_handler.setLevel(logging.DEBUG)

# Create a formatter
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)

# Add the handler to the logger
llm_logger.addHandler(file_handler)

# Thread-local storage for request IDs
thread_local = threading.local()

def get_request_id():
    """Get the current request ID or generate a new one"""
    if not hasattr(thread_local, 'request_id'):
        thread_local.request_id = datetime.now().strftime('%Y%m%d%H%M%S') + str(hash(threading.current_thread()))[-4:]
    return thread_local.request_id

def set_request_id(request_id):
    """Set the request ID for the current thread"""
    thread_local.request_id = request_id

def log_prompt(prompt, system_prompt=None, model=None, temperature=None, max_tokens=None):
    """Log a prompt being sent to the LLM"""
    request_id = get_request_id()
    log_data = {
        "request_id": request_id,
        "timestamp": datetime.now().isoformat(),
        "event": "prompt",
        "model": model,
        "prompt": prompt,
        "system_prompt": system_prompt,
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    llm_logger.info(f"REQUEST {request_id}: {json.dumps(log_data)}")
    return request_id

def log_chat(messages, model=None, temperature=None, max_tokens=None):
    """Log a chat being sent to the LLM"""
    request_id = get_request_id()
    log_data = {
        "request_id": request_id,
        "timestamp": datetime.now().isoformat(),
        "event": "chat",
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    llm_logger.info(f"REQUEST {request_id}: {json.dumps(log_data)}")
    return request_id

def log_response(request_id, response, elapsed_time=None):
    """Log a response from the LLM"""
    log_data = {
        "request_id": request_id,
        "timestamp": datetime.now().isoformat(),
        "event": "response",
        "elapsed_time": elapsed_time,
        "response": response
    }
    llm_logger.info(f"RESPONSE {request_id}: {json.dumps(log_data)}")

def log_error(request_id, error, attempt=None, max_attempts=None):
    """Log an error from the LLM"""
    log_data = {
        "request_id": request_id,
        "timestamp": datetime.now().isoformat(),
        "event": "error",
        "attempt": attempt,
        "max_attempts": max_attempts,
        "error": str(error)
    }
    llm_logger.error(f"ERROR {request_id}: {json.dumps(log_data)}") 