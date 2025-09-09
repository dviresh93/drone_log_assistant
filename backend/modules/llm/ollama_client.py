import logging
import requests
import json
import time
from typing import Optional, Dict, Any, List
import os
from .llm_logger import log_prompt, log_chat, log_response, log_error
from .thread_pool_manager import llm_thread_pool
import hashlib

logger = logging.getLogger(__name__)

class OllamaClient:
    """
    Optimized client for interacting with the Ollama API for local LLM inference.
    Supports multiple instances for different use cases (chat vs summary).
    """
        
    def __init__(self, base_url="http://ollama:11434", model=None, instance_name="default"):
        """
        Initialize the Ollama client.
        
        Args:
            base_url: Base URL for the Ollama API
            model: Model name to use for generation
            instance_name: Name of this instance ("chat", "summary", "default")
        """
        self.base_url = base_url
        self.instance_name = instance_name
        
        # Choose model based on instance type - using available model
        if model:
            self.model = model
        elif instance_name == "chat":
            self.model = "llama3.2:1b"  # Fast for chat interactions
            logger.info(f"🗨️ Chat instance using fast model: {self.model}")
        elif instance_name == "summary":
            self.model = "llama3.2:1b"  # Use available model for analysis
            logger.info(f"📊 Summary instance using available model: {self.model}")
        else:
            self.model = "llama3.2:1b"  # Default fallback
            logger.info(f"🔧 Default instance using model: {self.model}")
        
        self.api_endpoint = f"{base_url}/api/generate"
        self.chat_endpoint = f"{base_url}/api/chat"
        
        # Get additional parameters from environment variables
        self.num_ctx = int(os.environ.get("OLLAMA_NUM_CTX", "4096"))
        self.num_thread = int(os.environ.get("OLLAMA_NUM_THREAD", "4"))
        self.num_gpu = int(os.environ.get("OLLAMA_NUM_GPU", "1"))
        self.seed = int(os.environ.get("OLLAMA_SEED", "42"))
        
        # OPTIMIZATION: Enhanced response cache with longer TTL for different types
        self._response_cache = {}
        self._cache_timestamps = {}
        
        # Different TTL for different instance types
        if instance_name == "summary":
            self._cache_ttl = 3600  # 1 hour for summaries (longer since they change less)
        elif instance_name == "chat":
            self._cache_ttl = 1800  # 30 minutes for chat responses 
        else:
            self._cache_ttl = 1800  # 30 minutes default (increased from 5 minutes)
        
        # Verify model availability with a definitive check
        self._verify_model_availability()
        
        logger.info(f"Initialized Ollama client [{instance_name}] with model {self.model} at {base_url}")
        logger.info(f"Using context size: {self.num_ctx}, threads: {self.num_thread}, GPUs: {self.num_gpu}")
        
        self.max_prompt_size = 8000  # Increase from default
        
        # Set fallback models based on available models
        self.fallback_models = ["llama3.2:1b"]  # Only use available model
        
        # Try to find an available model
        self.active_model = self._find_available_model()
    
    def _check_model_exists(self, model_name):
        """
        Simple check if a model exists in the model list.
        
        Args:
            model_name: Name of the model to check
            
        Returns:
            bool: True if the model exists, False otherwise
        """
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [model.get("name") for model in models]
                
                return model_name in model_names
            else:
                return False
        except Exception:
            return False
    
    def _verify_model_availability(self):
        """
        Verify that the model is available and usable.
        Skip heavy verification if basic API is responsive.
        """
        # Quick check if Ollama API is responsive and model exists
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [model.get("name") for model in models]
                if self.model in model_names:
                    logger.info(f"Model '{self.model}' found in model list - assuming available")
                    return
        except Exception as e:
            logger.warning(f"Quick model check failed: {str(e)}")
        
        # Only do expensive usability check if quick check failed
        logger.info(f"Attempting usability test for model '{self.model}'")
        if self._is_model_usable(self.model):
            logger.info(f"Model '{self.model}' is available and usable")
            return
        
        logger.warning(f"Model '{self.model}' verification failed - will attempt to use anyway")
    
    def _is_model_usable(self, model_name):
        """
        Check if a model is actually usable by making a minimal test request.
        
        Args:
            model_name: Name of the model to check
            
        Returns:
            bool: True if the model is usable, False otherwise
        """
        try:
            # Make a minimal request to check if the model exists AND is usable
            payload = {
                "model": model_name,
                "prompt": "test",
                "options": {
                    "num_predict": 1  # Minimal prediction to just check existence
                }
            }
            
            response = requests.post(
                self.api_endpoint,
                json=payload,
                timeout=10  # Reduced timeout - if it takes longer, assume busy but working
            )
            
            if response.status_code == 200:
                logger.info(f"Model '{model_name}' is available and usable")
                return True
            else:
                logger.warning(f"Model '{model_name}' check failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logger.error(f"Error checking if model '{model_name}' is usable: {str(e)}")
            return False
    
    def _pull_model(self, model_name):
        """Attempt to pull a model"""
        try:
            logger.info(f"Attempting to pull model: {model_name}")
            response = requests.post(
                f"{self.base_url}/api/pull",
                json={"name": model_name},
                timeout=300  # 5 minutes timeout for pulling
            )
            if response.status_code == 200:
                logger.info(f"Successfully pulled model: {model_name}")
            else:
                logger.error(f"Failed to pull model {model_name}: {response.status_code}")
        except Exception as e:
            logger.error(f"Error pulling model {model_name}: {e}")
    
    def _get_available_models(self):
        """
        Get a list of available models that are actually usable.
        
        Returns:
            list: List of usable model names
        """
        try:
            # Get the list of models from the API
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [model.get("name") for model in models]
                
                # Filter to only include models that are actually usable
                usable_models = []
                for name in model_names:
                    if self._is_model_usable(name):
                        usable_models.append(name)
                
                if usable_models:
                    logger.info(f"Found {len(usable_models)} usable models: {usable_models}")
                    return usable_models
                else:
                    logger.warning("No usable models found")
                    return []
            else:
                logger.error(f"Failed to get model list: {response.status_code} - {response.text}")
                return []
        except Exception as e:
            logger.error(f"Error getting available models: {str(e)}")
            return []
    
    def update_model(self, model_name):
        """Update the model name to use"""
        self.model = model_name
        logger.info(f"Updated model to {model_name}")
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None, 
                 temperature: float = 0.7, max_tokens: int = 500,
                 timeout: int = 60, retry_count: int = 3, use_cache: bool = True, **kwargs):
        """
        Generate text using the Ollama API with optimized parameters.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            timeout: Request timeout in seconds
            retry_count: Number of retries on failure
            **kwargs: Additional parameters to pass to the API
            
        Returns:
            Generated text
        """
        # OPTIMIZATION: Check cache first with expiration validation (if caching enabled)
        cache_key = hashlib.md5(prompt.encode()).hexdigest()
        if use_cache and cache_key in self._response_cache:
            # Check if cache entry has expired
            cache_time = self._cache_timestamps.get(cache_key, 0)
            if time.time() - cache_time < self._cache_ttl:
                logger.info(f"[CACHE HIT] Using cached response (age: {int(time.time() - cache_time)}s)")
                return self._response_cache[cache_key]
            else:
                # Remove expired entry
                logger.info(f"[CACHE EXPIRED] Removing expired cache entry (age: {int(time.time() - cache_time)}s)")
                del self._response_cache[cache_key]
                del self._cache_timestamps[cache_key]
        elif not use_cache:
            logger.info(f"[CACHE DISABLED] Bypassing cache for tool selection request")
        
        # Log the prompt
        request_id = log_prompt(
            prompt=prompt, 
            system_prompt=system_prompt, 
            model=self.model,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        # Double-check for environment variable updates
        if os.environ.get("OLLAMA_MODEL"):
            current_env_model = os.environ.get("OLLAMA_MODEL")
            if current_env_model != self.model:
                logger.info(f"Updating model from environment: {current_env_model} (was {self.model})")
                self.model = current_env_model
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system_prompt if system_prompt else "",
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "num_ctx": self.num_ctx,
                "num_gpu": self.num_gpu,
                "num_thread": self.num_thread,
                "seed": self.seed,
                "stop": ["</s>", "Human:", "User:"],  # Stop sequences
                "top_k": 40,  # Limit vocabulary to top K options
                "top_p": 0.9,  # Nucleus sampling
                "repeat_penalty": 1.1  # Penalize repetition
            },
            "stream": False,  # Don't stream for better performance on regenerate
            "keep_alive": "0"  # Unload immediately after request to free GPU memory
        }
        
        # Add any additional options from kwargs
        for key, value in kwargs.items():
            if key not in ['prompt', 'system', 'model', 'options', 'stream']:
                payload['options'][key] = value
        
        for attempt in range(retry_count):
            try:
                start_time = time.time()
                logger.debug(f"Sending request to Ollama API with {len(prompt)} chars prompt (attempt {attempt+1}/{retry_count})")
                
                response = requests.post(
                    self.api_endpoint,
                    json=payload,
                    timeout=timeout
                )
                
                elapsed = time.time() - start_time
                logger.debug(f"Ollama response received in {elapsed:.2f} seconds")
                
                if response.status_code == 200:
                    result = response.json()
                    response_text = result.get("response", "")
                    log_response(request_id, response_text, elapsed)
                    
                    # OPTIMIZATION: Cache the result with timestamp (if caching enabled)
                    if use_cache:
                        self._response_cache[cache_key] = response_text
                        self._cache_timestamps[cache_key] = time.time()
                        logger.info(f"[CACHE STORE] Cached response for key: {cache_key[:8]}... (TTL: {self._cache_ttl}s)")
                    else:
                        logger.info(f"[CACHE DISABLED] Not storing tool selection response in cache")
                    return response_text
                else:
                    error_msg = f"Ollama API error: {response.status_code} - {response.text}"
                    log_error(request_id, error_msg, attempt+1, retry_count)
                    if attempt < retry_count - 1:
                        logger.info(f"Retrying in 2 seconds... (attempt {attempt+1}/{retry_count})")
                        time.sleep(2)
                    else:
                        error_response = f"Error: API returned {response.status_code} after {retry_count} attempts"
                        log_response(request_id, error_response, elapsed)
                        return error_response
                    
            except requests.exceptions.Timeout:
                error_msg = f"Timeout calling Ollama API after {timeout} seconds"
                log_error(request_id, error_msg, attempt+1, retry_count)
                if attempt < retry_count - 1:
                    logger.info(f"Retrying with increased timeout... (attempt {attempt+1}/{retry_count})")
                    timeout = int(timeout * 1.5)  # Increase timeout for next attempt
                    time.sleep(2)
                else:
                    error_response = f"Error: Timeout after {timeout} seconds"
                    log_response(request_id, error_response, 0)
                    return error_response
            except Exception as e:
                error_msg = f"Error calling Ollama API: {str(e)}"
                log_error(request_id, error_msg, attempt+1, retry_count)
                if attempt < retry_count - 1:
                    logger.info(f"Retrying in 2 seconds... (attempt {attempt+1}/{retry_count})")
                    time.sleep(2)
                else:
                    error_response = f"Error: {str(e)}"
                    log_response(request_id, error_response, 0)
                    return error_response
        
        error_response = f"Error: Failed to generate response after {retry_count} attempts"
        log_response(request_id, error_response, 0)
        return error_response
    
    def chat(self, messages: List[Dict[str, str]], 
             temperature: float = 0.7, max_tokens: int = 500,
             timeout: int = 60, retry_count: int = 3, **kwargs):
        """
        Chat with the Ollama API using the chat endpoint.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            timeout: Request timeout in seconds
            retry_count: Number of retries on failure
            **kwargs: Additional parameters to pass to the API
            
        Returns:
            Generated response
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "num_ctx": self.num_ctx,
                "num_gpu": self.num_gpu,
                "num_thread": self.num_thread,
                "seed": self.seed,
                "top_k": 40,
                "top_p": 0.9,
                "repeat_penalty": 1.1
            },
            "stream": False
        }
        
        # Add any additional options from kwargs
        for key, value in kwargs.items():
            if key not in ['messages', 'model', 'options', 'stream']:
                payload['options'][key] = value
        
        for attempt in range(retry_count):
            try:
                start_time = time.time()
                logger.debug(f"Sending chat request to Ollama API with {len(messages)} messages (attempt {attempt+1}/{retry_count})")
                
                response = requests.post(
                    self.chat_endpoint,
                    json=payload,
                    timeout=timeout
                )
                
                elapsed = time.time() - start_time
                logger.debug(f"Ollama chat response received in {elapsed:.2f} seconds")
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("message", {}).get("content", "")
                else:
                    logger.error(f"Ollama API error: {response.status_code} - {response.text}")
                    if attempt < retry_count - 1:
                        logger.info(f"Retrying in 2 seconds... (attempt {attempt+1}/{retry_count})")
                        time.sleep(2)
                    else:
                        return f"Error: API returned status code {response.status_code}"
                    
            except requests.exceptions.Timeout:
                logger.error(f"Ollama chat API request timed out after {timeout} seconds")
                if attempt < retry_count - 1:
                    logger.info(f"Retrying in 2 seconds... (attempt {attempt+1}/{retry_count})")
                    time.sleep(2)
                else:
                    return "Request timed out. The model may be overloaded."
            except Exception as e:
                logger.error(f"Error calling Ollama chat API: {str(e)}")
                if attempt < retry_count - 1:
                    logger.info(f"Retrying in 2 seconds... (attempt {attempt+1}/{retry_count})")
                    time.sleep(2)
                else:
                    return f"Error: {str(e)}"
        
        return "Failed to get a response after multiple attempts"
        
    def check_health(self) -> bool:
        """
        Check if the Ollama service is healthy.
        
        Returns:
            True if healthy, False otherwise
        """
        try:
            response = requests.get(f"{self.base_url}/api/version", timeout=5)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Ollama health check failed: {str(e)}")
            return False
            
    def list_models(self):
        """
        List available models from the Ollama API.
        
        Returns:
            List of model names, always including the model from OLLAMA_MODEL env var if set
        """
        # Always prioritize the environment variable model
        env_model = os.environ.get("OLLAMA_MODEL")
        if env_model:
            logger.info(f"Using model from OLLAMA_MODEL environment variable: {env_model}")
            return [env_model]
        
        # Only if no environment variable is set, try to get models from API
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            
            if response.status_code == 200:
                result = response.json()
                models = [model.get("name") for model in result.get("models", [])]
                
                if models:
                    logger.info(f"Found {len(models)} models from API: {models}")
                    return models
                else:
                    logger.warning("API returned empty model list and no OLLAMA_MODEL is set")
                    return ["llama3.2"]  # Default fallback
            else:
                logger.error(f"Failed to get model list: {response.status_code} - {response.text}")
                return ["llama3.2"]  # Default fallback
        except Exception as e:
            logger.error(f"Error getting model list: {str(e)}")
            return ["llama3.2"]  # Default fallback
    
    def generate_stream(self, prompt: str, system_prompt: Optional[str] = None, 
                       temperature: float = 0.7, max_tokens: int = 500,
                       timeout: int = 60, retry_count: int = 3, **kwargs):
        """
        Generate text with streaming response using the Ollama API.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            timeout: Request timeout in seconds
            retry_count: Number of retries on failure
            **kwargs: Additional parameters to pass to the API
            
        Yields:
            Generated text chunks as they arrive
        """
        # Log the prompt
        request_id = log_prompt(
            prompt=prompt, 
            system_prompt=system_prompt, 
            model=self.model,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system_prompt if system_prompt else "",
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "num_ctx": self.num_ctx,
                "num_gpu": self.num_gpu,
                "num_thread": self.num_thread,
                "seed": self.seed,
                "stop": ["</s>", "Human:", "User:"],
                "top_k": 40,
                "top_p": 0.9,
                "repeat_penalty": 1.1
            },
            "stream": True,  # Enable streaming
            "keep_alive": "0"
        }
        
        # Add any additional options from kwargs
        for key, value in kwargs.items():
            if key not in ['prompt', 'system', 'model', 'options', 'stream']:
                payload['options'][key] = value
        
        for attempt in range(retry_count):
            try:
                start_time = time.time()
                logger.debug(f"Sending streaming request to Ollama API with {len(prompt)} chars prompt (attempt {attempt+1}/{retry_count})")
                
                response = requests.post(
                    self.api_endpoint,
                    json=payload,
                    timeout=timeout,
                    stream=True  # Enable streaming response
                )
                
                logger.info(f"Ollama streaming response status: {response.status_code}")
                if response.status_code == 200:
                    full_response = ""
                    chunk_count = 0
                    logger.info("🚀 Starting to read streaming response...")
                    
                    for line in response.iter_lines():
                        if line:
                            try:
                                chunk_data = json.loads(line.decode('utf-8'))
                                chunk_text = chunk_data.get("response", "")
                                
                                if chunk_text:
                                    chunk_count += 1
                                    full_response += chunk_text
                                    yield chunk_text
                                
                                # Check if this is the final chunk
                                if chunk_data.get("done", False):
                                    elapsed = time.time() - start_time
                                    logger.info(f"✅ Streaming completed: {chunk_count} chunks, {len(full_response)} chars in {elapsed:.1f}s")
                                    log_response(request_id, full_response, elapsed)
                                    return
                            except json.JSONDecodeError as e:
                                logger.warning(f"JSON decode error in streaming: {e}")
                                continue
                    
                    # If we get here, the stream ended without a "done" flag
                    logger.warning(f"⚠️ Stream ended without 'done' flag. Got {chunk_count} chunks.")
                    if chunk_count == 0:
                        logger.error("❌ No chunks received from Ollama streaming")
                        yield "Error: No response chunks received from Ollama"
                        return
                else:
                    error_msg = f"Ollama API error: {response.status_code} - {response.text}"
                    logger.error(error_msg)
                    if attempt < retry_count - 1:
                        logger.info(f"Retrying in 2 seconds... (attempt {attempt+1}/{retry_count})")
                        time.sleep(2)
                    else:
                        log_error(request_id, f"API error: {response.status_code}")
                        yield f"Error: API returned status {response.status_code}"
                        return
                        
            except requests.exceptions.Timeout:
                logger.warning(f"Request timeout after {timeout} seconds (attempt {attempt+1}/{retry_count})")
                if attempt < retry_count - 1:
                    logger.info(f"Retrying with longer timeout... (attempt {attempt+1}/{retry_count})")
                    timeout = int(timeout * 1.5)  # Increase timeout for retry
                    time.sleep(2)
                else:
                    log_error(request_id, "Request timeout")
                    yield "Error: Request timeout"
                    return
                    
            except Exception as e:
                logger.error(f"Error in streaming request: {str(e)}")
                if attempt < retry_count - 1:
                    logger.info(f"Retrying in 2 seconds... (attempt {attempt+1}/{retry_count})")
                    time.sleep(2)
                else:
                    log_error(request_id, str(e))
                    yield f"Error: {str(e)}"
                    return

    def generate_async(self, prompt: str, system_prompt: Optional[str] = None, 
                      temperature: float = 0.7, max_tokens: int = 500,
                      timeout: int = 60, retry_count: int = 3, **kwargs) -> str:
        """
        Generate text asynchronously using the Ollama API
        
        Args:
            Same as generate()
            
        Returns:
            Task ID for tracking the generation
        """
        # Submit the generation task to the thread pool
        task_id = llm_thread_pool.submit_task(
            self.generate,
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            retry_count=retry_count,
            **kwargs
        )
        
        return task_id
    
    def chat_async(self, messages: List[Dict[str, str]], 
                  temperature: float = 0.7, max_tokens: int = 500,
                  timeout: int = 60, retry_count: int = 3, **kwargs) -> str:
        """
        Chat asynchronously using the Ollama API
        
        Args:
            Same as chat()
            
        Returns:
            Task ID for tracking the chat
        """
        # Submit the chat task to the thread pool
        task_id = llm_thread_pool.submit_task(
            self.chat,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            retry_count=retry_count,
            **kwargs
        )
        
        return task_id
    
    def generate_with_chunking(self, prompt: str, system_prompt: Optional[str] = None,
                              temperature: float = 0.7, max_tokens: int = 500,
                              timeout: int = 60, retry_count: int = 3, **kwargs):
        """
        Generate text using chunking for large prompts.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            timeout: Request timeout in seconds
            retry_count: Number of retries on failure
            **kwargs: Additional parameters to pass to the API
            
        Returns:
            Generated text
        """
        # Log the prompt
        request_id = log_prompt(
            prompt=prompt, 
            system_prompt=system_prompt, 
            model=self.model,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        # Check cache first using a hash of the prompt
        cache_key = hashlib.md5((prompt + str(system_prompt or "")).encode()).hexdigest()
        current_time = time.time()
        
        if cache_key in self._response_cache:
            cache_time = self._cache_timestamps.get(cache_key, 0)
            if current_time - cache_time < self._cache_ttl:
                logger.info(f"Using cached chunked response (age: {current_time - cache_time:.1f}s)")
                return self._response_cache[cache_key]
        
        # Check if the prompt is large enough to require chunking
        if len(prompt) > 2000:  # Threshold for chunking
            logger.info(f"Prompt is large ({len(prompt)} chars), using chunking approach")
            
            # Break down the prompt into chunks
            # Use smaller chunks to ensure they fit within context window
            chunk_size = 3000  # Increase from 1500 to 3000
            chunks = [prompt[i:i+chunk_size] for i in range(0, len(prompt), chunk_size)]
            
            # Process each chunk
            results = []
            for i, chunk in enumerate(chunks):
                logger.info(f"Processing chunk {i+1}/{len(chunks)} ({len(chunk)} chars)")
                
                # Create a focused prompt for this chunk
                if i == 0:
                    chunk_prompt = f"Analyze this first part of a log file:\n\n{chunk}\n\nExtract key information but wait for the rest of the log before making final conclusions."
                elif i == len(chunks) - 1:
                    chunk_prompt = f"This is the final part of the log file:\n\n{chunk}\n\nNow that you've seen the complete log, provide a comprehensive analysis in JSON format as requested."
                else:
                    chunk_prompt = f"Continue analyzing this part of the log file:\n\n{chunk}\n\nContinue extracting key information."
                
                # Process this chunk with a longer timeout for larger chunks
                chunk_timeout = min(timeout, 90)  # Cap at 90 seconds but use the provided timeout if smaller
                chunk_result = self._process_chunk(chunk_prompt, system_prompt, temperature, max_tokens, chunk_timeout, retry_count, **kwargs)
                
                if chunk_result.startswith("Error:"):
                    # If any chunk fails, try a different approach or return the error
                    logger.warning(f"Chunk processing failed: {chunk_result}")
                    if i > 0:
                        # We have some results, try to continue
                        continue
                    else:
                        # First chunk failed, return the error
                        log_response(request_id, chunk_result, 0)
                        return chunk_result
                        
                results.append(chunk_result)
                
                # Add a small delay between chunks to avoid overloading Ollama
                time.sleep(1)  # Reduce from 2 to 1 second
            
            # Combine results
            combined_result = self._combine_chunk_results(results, system_prompt, temperature, max_tokens, timeout, **kwargs)
            
            # Cache the result
            self._response_cache[cache_key] = combined_result
            self._cache_timestamps[cache_key] = current_time
            
            # Log the response
            log_response(request_id, combined_result, 0)
            
            return combined_result
        else:
            # For smaller prompts, use the regular generate method
            result = self.generate(prompt, system_prompt, temperature, max_tokens, timeout, retry_count, **kwargs)
            return result

    def _process_chunk(self, chunk_prompt, system_prompt, temperature, max_tokens, timeout, retry_count, **kwargs):
        """Process a single chunk of the prompt"""
        for attempt in range(retry_count):
            try:
                start_time = time.time()
                logger.debug(f"Sending chunk to Ollama API (attempt {attempt+1}/{retry_count})")
                
                payload = {
                    "model": self.model,
                    "prompt": chunk_prompt,
                    "system": system_prompt if system_prompt else "",
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens // 2,  # Use smaller max_tokens for chunks
                        "num_ctx": self.num_ctx,
                        "num_gpu": self.num_gpu,
                        "num_thread": self.num_thread,
                        "seed": self.seed
                    },
                    "stream": False
                }
                
                # Log the actual timeout being used
                logger.debug(f"Using timeout of {timeout} seconds for this chunk")
                
                response = requests.post(
                    self.api_endpoint,
                    json=payload,
                    timeout=timeout
                )
                
                elapsed = time.time() - start_time
                logger.debug(f"Ollama chunk response received in {elapsed:.2f} seconds")
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("response", "")
                else:
                    logger.error(f"Ollama API error: {response.status_code} - {response.text}")
                    if attempt < retry_count - 1:
                        logger.info(f"Retrying in 2 seconds... (attempt {attempt+1}/{retry_count})")
                        time.sleep(2)
                    else:
                        return f"Error: Failed to process chunk after {retry_count} attempts."
                    
            except requests.exceptions.Timeout:
                logger.error(f"Timeout calling Ollama API after {timeout} seconds (attempt {attempt+1}/{retry_count})")
                if attempt < retry_count - 1:
                    logger.info(f"Retrying with increased timeout... (attempt {attempt+1}/{retry_count})")
                    # Increase timeout for next attempt
                    timeout = int(timeout * 2)  # Increase from 1.5 to 2 for more aggressive timeout increase
                    time.sleep(2)
                else:
                    return f"Error: Timeout after {timeout} seconds."
            except Exception as e:
                logger.error(f"Error calling Ollama API: {str(e)}")
                if attempt < retry_count - 1:
                    logger.info(f"Retrying in 2 seconds... (attempt {attempt+1}/{retry_count})")
                    time.sleep(2)
                else:
                    return f"Error: {str(e)}"
        
        return "Error: Failed to process chunk."

    def _combine_chunk_results(self, results, system_prompt, temperature, max_tokens, timeout, **kwargs):
        """Combine the results from multiple chunks"""
        if not results:
            return "Error: No results to combine."
        
        # If there's only one chunk, return it directly
        if len(results) == 1:
            return results[0]
        
        # Create a prompt to combine the results
        combine_prompt = "I analyzed a log file in parts. Here are my findings from each part:\n\n"
        
        for i, result in enumerate(results):
            combine_prompt += f"Part {i+1}:\n{result}\n\n"
        
        combine_prompt += "Based on all these parts, provide a comprehensive analysis in JSON format as requested."
        
        # Process the combination prompt
        for attempt in range(3):  # Use 3 attempts for combination
            try:
                start_time = time.time()
                logger.debug(f"Sending combination prompt to Ollama API (attempt {attempt+1}/3)")
                
                payload = {
                    "model": self.model,
                    "prompt": combine_prompt,
                    "system": system_prompt if system_prompt else "You are an expert at analyzing and combining information from multiple sources.",
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens,
                        "num_ctx": self.num_ctx,
                        "num_gpu": self.num_gpu,
                        "num_thread": self.num_thread,
                        "seed": self.seed
                    },
                    "stream": False
                }
                
                response = requests.post(
                    self.api_endpoint,
                    json=payload,
                    timeout=timeout * 2  # Double timeout for combination
                )
                
                elapsed = time.time() - start_time
                logger.debug(f"Ollama combination response received in {elapsed:.2f} seconds")
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("response", "")
                else:
                    logger.error(f"Ollama API error for combination: {response.status_code} - {response.text}")
                    if attempt < 2:  # 2 = 3-1
                        logger.info(f"Retrying combination in 2 seconds... (attempt {attempt+1}/3)")
                        time.sleep(2)
                    else:
                        # If we can't combine, just concatenate the results
                        return "I analyzed the log file in parts. Here's what I found:\n\n" + "\n\n".join(results)
                    
            except Exception as e:
                logger.error(f"Error calling Ollama API for combination: {str(e)}")
                if attempt < 2:  # 2 = 3-1
                    logger.info(f"Retrying combination in 2 seconds... (attempt {attempt+1}/3)")
                    time.sleep(2)
                else:
                    # If we can't combine, just concatenate the results
                    return "I analyzed the log file in parts. Here's what I found:\n\n" + "\n\n".join(results)
        
        # If all retries fail, just concatenate the results
        return "I analyzed the log file in parts. Here's what I found:\n\n" + "\n\n".join(results)

    def get_ai_generated_summary(self, report_type):
        """
        Generate an AI summary based on the report type.
        
        Args:
            report_type: Type of report to generate ('concise' or 'detailed')
            
        Returns:
            Generated summary as a string
        """
        self.logger.info(f"Generating {report_type} AI summary")
        
        try:
            # Get the LLM client
            llm_client = self.get_llm_client()
            
            # Get the current flight data
            flight_data = self.base_log_parser_module.get_flight_data()
            
            if not flight_data:
                return {"error": "No flight data available for summary"}
            
            # Create a prompt based on the report type
            if report_type == "concise":
                prompt = f"Generate a concise summary (2-3 paragraphs) of this flight data:\n\n{json.dumps(flight_data, indent=2)}"
                system_prompt = "You are an expert flight analyst providing brief, focused summaries."
            else:  # detailed
                prompt = f"Generate a detailed analysis of this flight data, including all significant events and metrics:\n\n{json.dumps(flight_data, indent=2)}"
                system_prompt = "You are an expert flight analyst providing comprehensive, detailed analysis."
            
            # Generate the summary
            summary = llm_client.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.3,
                max_tokens=1000,
                timeout=60
            )
            
            return summary
        except Exception as e:
            self.logger.error(f"Error generating AI summary: {str(e)}", exc_info=True)
            return {"error": f"Failed to generate summary: {str(e)}"}

    def _find_available_model(self):
        """Find the first available model from the configured model and fallbacks"""
        models_to_try = [self.model] + self.fallback_models
        
        try:
            # Get list of available models
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                available_models = [model['name'] for model in response.json().get('models', [])]
                
                for model in models_to_try:
                    if model in available_models:
                        if model != self.model:
                            logger.warning(f"Model {self.model} not found, using fallback: {model}")
                        return model
                
                # If no models found, try to pull the first one
                logger.warning(f"No suitable models found. Attempting to pull {models_to_try[0]}")
                self._pull_model(models_to_try[0])
                return models_to_try[0]
            else:
                logger.error(f"Failed to get model list: {response.status_code}")
                return self.model
            
        except Exception as e:
            logger.error(f"Error checking available models: {e}")
            return self.model
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None, **kwargs) -> str:
        """
        Standardized method for generating responses.
        This provides compatibility with the agent interface expectations.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional parameters
            
        Returns:
            Generated response text
        """
        return self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            **kwargs
        ) 