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

class ChatWithToolsTemplate(BaseTemplate):
    """Template for chat with MCP tool integration"""
    
    def __init__(self):
        super().__init__("chat_with_tools")
    
    def get_required_variables(self) -> list:
        return ["user_message", "local_context", "px4_expert_response"]
    
    def render(self, **kwargs) -> str:
        user_message = kwargs["user_message"]
        local_context = kwargs.get("local_context", "")
        px4_expert_response = kwargs.get("px4_expert_response", "")
        include_flight_context = kwargs.get("include_flight_context", True)
        
        # Build context section conditionally
        context_section = ""
        if include_flight_context and local_context:
            context_section = f"\nFlight Data Context: {local_context}\n"
        elif local_context:
            context_section = f"\nNote: Flight data is available if needed for specific analysis.\n"
        
        return f"""
You are an expert flight data analyst with access to PX4 technical expertise.

User Question: {user_message}{context_section}

PX4 Expert Input: {px4_expert_response if px4_expert_response else "No expert consultation available"}

Provide a comprehensive response that:
1. Addresses the specific user question
2. References relevant flight data only when directly applicable
3. Incorporates PX4 technical knowledge appropriately
4. Gives actionable recommendations when possible
5. Clearly indicates when information comes from flight data vs PX4 expertise

Response:"""

class ToolSelectionTemplate(BaseTemplate):
    """Template for LLM tool selection decisions"""
    
    def __init__(self):
        super().__init__("tool_selection")
    
    def get_required_variables(self) -> list:
        return ["user_message", "available_tools"]
    
    def render(self, **kwargs) -> str:
        user_message = kwargs["user_message"]
        available_tools = kwargs.get("available_tools", "")
        
        return f"""
Analyze this query and determine if PX4 codebase expertise is needed:

Query: "{user_message}"

Available MCP Tools:
{available_tools}

The PX4 expert can help with:
- Technical PX4 system questions (failsafes, algorithms, flight modes)
- Parameter explanations and effects
- Code implementation details
- System architecture questions

You can answer directly using flight data for:
- Specific flight timeline questions ("what happened at 5:30?")
- Flight statistics ("max altitude", "flight duration")
- Data analysis ("battery voltage over time")
- Log-specific events and readings

Decision: YES (need expert) or NO (flight data sufficient)
""" 