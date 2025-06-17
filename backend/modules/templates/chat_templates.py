from .base_template import BaseTemplate

class ChatWithContextTemplate(BaseTemplate):
    """Template for chat with full context available"""
    
    def __init__(self):
        super().__init__("chat_with_context")
    
    def get_required_variables(self) -> list:
        return ["user_message", "log_summary", "chat_history"]
    
    def render(self, **kwargs) -> str:
        user_message = kwargs["user_message"]
        log_summary = kwargs["log_summary"]
        chat_history = kwargs["chat_history"]
        
        return f"""
You are an expert flight log analysis assistant for drone or aircraft logs.

Here's a summary of the flight data being discussed:
{log_summary}

Previous conversation:
{chat_history}

The user's current question is: {user_message}

Provide a helpful, accurate and concise response based on the flight data.
Always be factual and refer to specific data points when available.
If you're unsure about something, acknowledge that you don't have enough information rather than making something up.
"""

class ChatWaitingForContextTemplate(BaseTemplate):
    """Template for chat when waiting for AI summary context"""
    
    def __init__(self):
        super().__init__("chat_waiting_context")
    
    def get_required_variables(self) -> list:
        return ["user_message"]
    
    def render(self, **kwargs) -> str:
        user_message = kwargs["user_message"]
        
        return f"""
I'm currently analyzing the flight log data to provide you with the most accurate information. 
The AI summary is still being generated. Please wait a moment for more context to become available.

Your question: "{user_message}"

I'll be able to provide a detailed response once the log analysis is complete.
"""

class ChatBasicTemplate(BaseTemplate):
    """Template for basic chat without full context"""
    
    def __init__(self):
        super().__init__("chat_basic")
    
    def get_required_variables(self) -> list:
        return ["user_message", "chat_history"]
    
    def render(self, **kwargs) -> str:
        user_message = kwargs["user_message"]
        chat_history = kwargs["chat_history"]
        
        return f"""
You are a flight log analysis assistant.

Previous conversation:
{chat_history}

The user's current question is: {user_message}

Provide a helpful response based on general flight log analysis knowledge.
If specific flight data is needed to answer the question accurately, 
let the user know that detailed analysis is still in progress.
""" 